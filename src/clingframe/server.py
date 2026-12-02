import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from contextlib import asynccontextmanager
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from uuid import UUID, uuid4
from zipfile import is_zipfile

import av
import numpy as np
import torch
import uvicorn
from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from starlette.datastructures import Headers
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from clingframe.media import read_video, write_video
from clingframe.ingest import probe_video, transcode_clip
from clingframe.project import MaskRequest, SurfaceRequest
from clingframe.progress import read_progress, write_progress


class PrepareRequest(BaseModel):
    surface: SurfaceRequest
    mask: MaskRequest | None = None


class ClipRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    start_seconds: float = Field(ge=0)
    end_seconds: float = Field(gt=0)
    max_dimension: int = Field(default=0, ge=0, le=7680, strict=True)
    fps: str = Field(min_length=1, max_length=40, pattern=r"^[0-9]+(?:\.[0-9]+|/[1-9][0-9]*)?$")


@dataclass
class Job:
    path: Path
    process: subprocess.Popen
    cancelled: bool = False


class UploadGuard:
    def __init__(self, app: ASGIApp, max_upload_bytes: int):
        self.app = app
        self.body_limit = max_upload_bytes + 64 * 1024
        self.upload_lock = threading.Lock()
        self.limit_message = f"Choose a video no larger than {max_upload_bytes / 1024**2:g} MB. The multipart upload exceeded its request limit."

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        path = scope.get("path", "").rstrip("/")
        is_clip = path.startswith("/api/sources/") and path.endswith("/clips")
        if scope["type"] != "http" or scope["method"] != "POST" or (path not in {"/api/videos", "/api/sources"} and not is_clip):
            await self.app(scope, receive, send)
            return
        body_limit = 64 * 1024 if is_clip else self.body_limit
        content_length = Headers(scope=scope).get("content-length")
        if content_length is not None:
            if not content_length.isascii() or not content_length.isdecimal():
                await JSONResponse({"detail": "The upload has an invalid Content-Length header."}, status_code=400)(scope, receive, send)
                return
            if int(content_length) > body_limit:
                await JSONResponse({"detail": self.limit_message}, status_code=413)(scope, receive, send)
                return
        if not self.upload_lock.acquire(blocking=False):
            await JSONResponse({"detail": "Another video is uploading or being converted. Wait for that import to finish."}, status_code=409)(scope, receive, send)
            return
        received = 0
        released = False

        def release_upload() -> None:
            nonlocal released
            if not released:
                self.upload_lock.release()
                released = True

        async def bounded_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > body_limit:
                    raise HTTPException(413, self.limit_message)
            return message

        async def completed_send(message: Message) -> None:
            if message["type"] == "http.response.body" and not message.get("more_body", False):
                release_upload()
            await send(message)

        try:
            await self.app(scope, bounded_receive, completed_send)
        finally:
            release_upload()


def create_app(
    work_dir: Path,
    checkpoint: Path,
    mask_checkpoint: Path | None,
    web_dir: Path,
    *,
    max_upload_bytes: int = 512 * 1024**2,
    max_decoded_bytes: int = 2 * 1024**3,
    max_duration_seconds: float = 30,
    tracking_resolution: int = 256,
) -> FastAPI:
    if any(not isinstance(value, int) or value < 1 for value in [max_upload_bytes, max_decoded_bytes]):
        raise ValueError("Studio upload and decoded-video limits must be positive integer byte counts.")
    if not np.isfinite(max_duration_seconds) or max_duration_seconds <= 0:
        raise ValueError("The studio duration limit must be a positive finite number.")
    work_dir = work_dir.resolve()
    checkpoint = checkpoint.resolve()
    mask_checkpoint = mask_checkpoint.resolve() if mask_checkpoint is not None else None
    work_dir.mkdir(parents=True, exist_ok=True)
    videos_dir = (work_dir / "videos").resolve()
    if not videos_dir.is_relative_to(work_dir) or videos_dir == work_dir:
        raise ValueError("The studio videos directory must remain inside its work directory.")
    videos_dir.mkdir(exist_ok=True)
    incoming = work_dir / "incoming"
    incoming.mkdir(exist_ok=True)
    tempfile.tempdir = str(incoming)
    jobs: dict[str, Job] = {}
    job_lock = threading.Lock()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        for job in jobs.values():
            if job.process.poll() is None:
                job.process.terminate()
                job.process.wait()

    app = FastAPI(title="Clingframe local studio", lifespan=lifespan)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]"])
    app.add_middleware(UploadGuard, max_upload_bytes=max_upload_bytes)

    @app.middleware("http")
    async def local_client(request: Request, call_next):
        if request.method == "POST" and request.headers.get("x-clingframe-client") != "studio":
            return JSONResponse({"detail": "Open the local Clingframe studio to submit this request."}, status_code=403)
        return await call_next(request)

    @app.exception_handler(ValueError)
    async def invalid_input(request: Request, error: ValueError):
        return JSONResponse({"detail": str(error)}, status_code=422)

    @app.get("/api/health")
    def health():
        return {
            "models_ready": checkpoint.is_file() and is_zipfile(checkpoint) and torch.cuda.is_available(),
            "mask_ready": mask_checkpoint is not None and mask_checkpoint.is_file() and is_zipfile(mask_checkpoint),
            "cuda": torch.cuda.is_available(),
            "tracking_resolution": tracking_resolution,
            "max_upload_mb": max_upload_bytes / 1024**2,
            "max_duration_seconds": max_duration_seconds,
            "max_decoded_mb": max_decoded_bytes / 1024**2,
        }

    def save_video(video: UploadFile, *, convert: bool):
        if video.size is None or video.size < 1 or video.size > max_upload_bytes:
            raise HTTPException(413, f"Choose a video between 1 byte and {max_upload_bytes / 1024**2:g} MB.")
        identifier = str(uuid4())
        directory = videos_dir / identifier
        directory.mkdir(exist_ok=False)
        completed = False
        try:
            original = directory / "original"
            with original.open("xb") as target:
                while chunk := video.file.read(1024 * 1024):
                    target.write(chunk)
            if not convert:
                metadata = probe_video(original)
                result = {
                    **metadata, "id": identifier,
                    "name": Path(video.filename or "Video").stem,
                    "source_url": f"/api/sources/{identifier}/original",
                }
                (directory / "source.json").write_text(json.dumps(result), encoding="utf8")
                completed = True
                return result
            with av.open(str(original)) as container:
                if not container.streams.video:
                    raise HTTPException(422, "This file has no video stream. Choose a playable video.")
                stream = container.streams.video[0]
                if stream.duration is None or stream.time_base is None or stream.average_rate is None or stream.average_rate <= 0:
                    raise HTTPException(422, "The video duration or frame rate is missing. Export it as a constant-frame-rate MP4.")
                if stream.average_rate > 240:
                    raise HTTPException(422, "Surface projects support up to 240 frames per second. Convert the input to a lower frame rate.")
                duration = float(stream.duration * stream.time_base)
                estimated_frames = int(np.ceil(duration * float(stream.average_rate)))
                if duration <= 0 or duration > max_duration_seconds:
                    raise HTTPException(422, f"Choose a shot of {max_duration_seconds:g} seconds or less. Trim the source before importing it.")
                if estimated_frames * stream.width * stream.height * 3 > max_decoded_bytes:
                    raise HTTPException(422, f"Decoded video exceeds {max_decoded_bytes / 1024**2:g} MB. Use a shorter shot or reduce its resolution.")
            decoded = read_video(original, max_decoded_bytes=max_decoded_bytes, max_duration_seconds=max_duration_seconds)
            source = directory / "source.mp4"
            has_audio = write_video(source, decoded.frames, decoded.fps, audio_source=original)
            result = {
                "id": identifier, "name": Path(video.filename or "Video").stem,
                "width": int(decoded.frames.shape[2]), "height": int(decoded.frames.shape[1]),
                "fps": float(decoded.fps), "frame_count": len(decoded.frames),
                "audio": "source" if has_audio else "silent",
                "source_url": f"/api/videos/{identifier}/source.mp4",
            }
            (directory / "video.json").write_text(json.dumps(result), encoding="utf8")
            completed = True
            return result
        finally:
            if not completed:
                resolved = directory.resolve(strict=True)
                if resolved.parent != videos_dir or resolved.name != identifier or directory.is_symlink():
                    raise RuntimeError("Refusing to clean an import directory outside this upload's assigned location.")
                shutil.rmtree(resolved)

    @app.post("/api/videos")
    def upload_video(video: UploadFile):
        return save_video(video, convert=True)

    @app.post("/api/sources")
    def upload_source(video: UploadFile):
        return save_video(video, convert=False)

    @app.get("/api/sources/{identifier}/original")
    def source_original(identifier: UUID):
        directory = videos_dir / str(identifier)
        if not (directory / "source.json").is_file():
            raise HTTPException(404, "The source video was not found. Choose your video again.")
        return FileResponse(directory / "original", media_type="application/octet-stream")

    @app.post("/api/sources/{identifier}/clips")
    def create_clip(identifier: UUID, selection: ClipRequest):
        directory = videos_dir / str(identifier)
        metadata_path = directory / "source.json"
        if not metadata_path.is_file():
            raise HTTPException(404, "The source video was not found. Choose your video again.")
        metadata = json.loads(metadata_path.read_text(encoding="utf8"))
        fps = Fraction(selection.fps)
        if fps <= 0 or fps > 240:
            raise ValueError("Choose an output frame rate above zero and no higher than 240 fps.")
        ratio = min(1, selection.max_dimension / max(metadata["width"], metadata["height"])) if selection.max_dimension else 1
        width = int(metadata["width"] * ratio / 2) * 2
        height = int(metadata["height"] * ratio / 2) * 2
        clip_id = str(uuid4())
        clip_dir = videos_dir / clip_id
        clip_dir.mkdir(exist_ok=False)
        completed = False
        try:
            result = transcode_clip(
                directory / "original", clip_dir / "source.mp4",
                start_seconds=selection.start_seconds, end_seconds=selection.end_seconds,
                width=width, height=height, fps=fps,
                max_decoded_bytes=max_decoded_bytes, max_duration_seconds=max_duration_seconds,
            )
            result.update({
                "id": clip_id, "name": metadata["name"],
                "source_url": f"/api/videos/{clip_id}/source.mp4",
                "source_start_seconds": selection.start_seconds,
                "source_end_seconds": selection.start_seconds + result["frame_count"] / float(fps),
            })
            (clip_dir / "video.json").write_text(json.dumps(result), encoding="utf8")
            completed = True
            return result
        finally:
            if not completed:
                resolved = clip_dir.resolve(strict=True)
                if resolved.parent != videos_dir or resolved.name != clip_id or clip_dir.is_symlink():
                    raise RuntimeError("The incomplete clip directory is outside its assigned location.")
                shutil.rmtree(resolved)

    @app.get("/api/videos/{identifier}/source.mp4")
    def source_video(identifier: UUID):
        path = work_dir / "videos" / str(identifier) / "source.mp4"
        if not path.is_file():
            raise HTTPException(404, "The imported video was not found. Import it again.")
        return FileResponse(path, media_type="video/mp4")

    @app.post("/api/videos/{identifier}/prepare")
    def prepare(identifier: UUID, selection: PrepareRequest):
        video_dir = work_dir / "videos" / str(identifier)
        metadata_path = video_dir / "video.json"
        if not metadata_path.is_file():
            raise HTTPException(404, "The imported video was not found. Import it again.")
        metadata = json.loads(metadata_path.read_text(encoding="utf8"))
        if selection.surface.reference_frame >= metadata["frame_count"]:
            raise HTTPException(422, "The selected reference frame is outside this video.")
        corners = np.asarray(selection.surface.corners)
        if np.any(corners < 0) or np.any(corners >= [metadata["width"], metadata["height"]]):
            raise HTTPException(422, "Keep all four surface corners within the video frame.")
        if not checkpoint.is_file() or not is_zipfile(checkpoint) or not torch.cuda.is_available():
            raise HTTPException(409, "Surface preparation needs the TAPNext++ checkpoint and CUDA-enabled PyTorch.")
        if selection.mask is not None:
            if mask_checkpoint is None or not mask_checkpoint.is_file():
                raise HTTPException(409, "Mask preparation needs the SAM2.1 small checkpoint. Restart studio with --mask-checkpoint.")
            points = np.asarray(selection.mask.points)
            if not np.isfinite(points).all() or np.any(points < 0) or np.any(points >= [metadata["width"], metadata["height"]]):
                raise HTTPException(422, "Keep mask points within the video frame.")
        with job_lock:
            if any(job.process.poll() is None for job in jobs.values()):
                raise HTTPException(409, "Another surface is being prepared. Wait for it to finish.")
            job_id = str(uuid4())
            directory = work_dir / "jobs" / job_id
            directory.mkdir(parents=True)
            surface_path = directory / "surface.json"
            surface_path.write_text(selection.surface.model_dump_json(), encoding="utf8")
            progress_path = directory / "progress.sqlite"
            write_progress(progress_path, "Loading models")
            command = [
                sys.executable, "-m", "clingframe.cli", "prepare", str(video_dir / "source.mp4"),
                "--surface", str(surface_path), "--checkpoint", str(checkpoint),
                "--tracking-resolution", str(tracking_resolution),
                "--output", str(directory / "output"), "--progress", str(progress_path),
            ]
            if selection.mask is not None:
                mask_path = directory / "mask.json"
                mask_path.write_text(selection.mask.model_dump_json(), encoding="utf8")
                command.extend(["--mask", str(mask_path), "--mask-checkpoint", str(mask_checkpoint)])
            environment = os.environ.copy()
            environment["PYTHONUTF8"] = "1"
            environment["PYTHONUNBUFFERED"] = "1"
            with (directory / "processing.log").open("wb") as log:
                process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env=environment)
            jobs[job_id] = Job(directory, process)
        return {"job_id": job_id}

    @app.get("/api/jobs/{identifier}")
    def job_status(identifier: UUID):
        job_id = str(identifier)
        directory = work_dir / "jobs" / job_id
        if not directory.is_dir():
            raise HTTPException(404, "This preparation job was not found.")
        progress_path = directory / "progress.sqlite"
        progress = read_progress(progress_path) if progress_path.is_file() else {"stage": "Loading models", "current": 0, "total": 1}
        job = jobs.get(job_id)
        if job is not None and job.cancelled:
            return {"state": "cancelled", "progress": progress}
        if job is not None and job.process.poll() is None:
            return {"state": "running", "progress": progress}
        project = directory / "output" / "template.clingframe"
        result = directory / "output" / "result.json"
        if (job is None or job.process.returncode == 0) and result.is_file() and project.is_file():
            return {"state": "complete", "progress": progress, "project_url": f"/api/jobs/{job_id}/project", "result": json.loads(result.read_text(encoding="utf8"))}
        log = (directory / "processing.log").read_text(encoding="utf8", errors="replace")
        error = log.strip().splitlines()[-1] if log.strip() else "Processing ended without an output. Prepare the surface again."
        return {"state": "failed", "progress": progress, "error": error}

    @app.post("/api/jobs/{identifier}/cancel")
    def cancel_job(identifier: UUID):
        with job_lock:
            job = jobs.get(str(identifier))
            if job is None:
                raise HTTPException(404, "This running preparation job was not found.")
            if job.process.poll() is not None:
                raise HTTPException(409, "This preparation job has already finished.")
            job.process.terminate()
            job.process.wait()
            job.cancelled = True
        return {"state": "cancelled"}

    @app.get("/api/jobs/{identifier}/project")
    def project_file(identifier: UUID):
        status = job_status(identifier)
        if status["state"] != "complete":
            raise HTTPException(409, "The surface template is not complete.")
        path = work_dir / "jobs" / str(identifier) / "output" / "template.clingframe"
        return FileResponse(path, media_type="application/zip", filename="template.clingframe")

    if web_dir.is_dir():
        app.mount("/", StaticFiles(directory=web_dir, html=True), name="studio")
    return app


def serve(args: argparse.Namespace) -> None:
    app = create_app(args.work_dir, args.checkpoint, args.mask_checkpoint, args.web_dir, tracking_resolution=args.tracking_resolution)
    uvicorn.run(app, host="127.0.0.1", port=args.port)
