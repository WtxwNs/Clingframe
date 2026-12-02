import argparse
from fractions import Fraction
import json
from pathlib import Path
import time
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

import av
import numpy as np
import requests


FPS = Fraction(30000, 1001)
START = Fraction(340, 1) / FPS
END = Fraction(420, 1) / FPS
SAMPLE_FRAMES = (0, 20, 40, 60, 79)
PIXEL_MAE_LIMIT = 5.0


def decode_clip(path: Path) -> tuple[dict, dict[int, np.ndarray]]:
    samples = {}
    errors = []
    count = 0
    with av.open(str(path)) as container:
        audio_streams = len(container.streams.audio)
        for index, frame in enumerate(container.decode(video=0)):
            if (frame.width, frame.height) != (960, 540):
                raise AssertionError("The decoded clip does not have the selected 960x540 dimensions.")
            if frame.pts is None or frame.time_base is None:
                raise AssertionError("The decoded clip has an untimed frame.")
            errors.append(abs(float(frame.pts * frame.time_base - Fraction(index, 1) / FPS)))
            if index in SAMPLE_FRAMES:
                samples[index] = frame.to_ndarray(format="rgb24")
            count += 1
    if count != 80 or max(errors) > 0.00001:
        raise AssertionError(f"The decoded clip has an incorrect frame count or timeline: {count}, {errors}")
    if audio_streams:
        raise AssertionError("The silent source unexpectedly acquired an audio stream.")
    return {"frames": count, "width": 960, "height": 540, "maximum_timestamp_error_seconds": max(errors)}, samples


def source_samples(path: Path) -> tuple[dict, dict[int, np.ndarray]]:
    samples = {}
    with av.open(str(path)) as container:
        stream = container.streams.video[0]
        metadata = {
            "width": stream.width, "height": stream.height,
            "fps_fraction": str(stream.average_rate),
            "duration_seconds": float(stream.duration * stream.time_base),
            "audio_streams": len(container.streams.audio),
        }
        if (stream.width, stream.height, stream.average_rate) != (1280, 720, FPS) or metadata["audio_streams"]:
            raise AssertionError("This check requires the documented full Cooper Hewitt video input.")
        for index, frame in enumerate(container.decode(stream)):
            clip_index = index - 340
            if clip_index in SAMPLE_FRAMES:
                samples[clip_index] = frame.reformat(width=960, height=540, format="rgb24", interpolation="LANCZOS").to_ndarray()
            if index >= 419:
                break
    if set(samples) != set(SAMPLE_FRAMES):
        raise AssertionError("The full source does not contain the selected original frames.")
    return metadata, samples


def compare_samples(expected: dict, actual: dict) -> dict:
    differences = {
        str(index): float(np.abs(expected[index].astype(np.float32) - actual[index].astype(np.float32)).mean())
        for index in SAMPLE_FRAMES
    }
    if max(differences.values()) > PIXEL_MAE_LIMIT:
        raise AssertionError(f"The clip differs from the selected original interval: {differences}")
    return {"sample_frame_mean_absolute_errors": differences, "maximum_allowed_mean_absolute_error": PIXEL_MAE_LIMIT}


def expect_status(response: requests.Response, expected: int) -> dict:
    if response.status_code != expected:
        raise AssertionError(f"Expected HTTP {expected}, received {response.status_code}: {response.text[:1500]}")
    body = response.json()
    if expected >= 400 and not body.get("detail"):
        raise AssertionError("A rejected request needs an actionable error detail.")
    return {"status": response.status_code, "detail": body.get("detail")}


def download(session: requests.Session, base: str, relative: str, path: Path) -> None:
    if not relative.startswith("/api/"):
        raise AssertionError("The local service returned an unexpected download path.")
    response = session.get(f"{base}{relative}", timeout=120)
    response.raise_for_status()
    path.write_bytes(response.content)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:8768")
    parser.add_argument("--video", type=Path, default=Path(".cache/inputs/cooper-hewitt-youtube.mp4"))
    parser.add_argument("--output", type=Path, default=Path(".cache/clip-studio-check"))
    parser.add_argument("--prepare", action="store_true", help="Run the actual tracking and masking models once.")
    args = parser.parse_args()
    folder = args.output / str(uuid4())
    folder.mkdir(parents=True, exist_ok=False)
    original, expected_samples = source_samples(args.video)
    session = requests.Session()
    session.headers["X-Clingframe-Client"] = "studio"
    base = args.base.rstrip("/")
    health_response = session.get(f"{base}/api/health", timeout=30)
    health_response.raise_for_status()
    health = health_response.json()
    wrong_host = session.get(f"{base}/api/health", headers={"Host": "example.com"}, timeout=10)
    if wrong_host.status_code != 400:
        raise AssertionError("The local service accepted an unrelated Host header.")
    denied = requests.post(f"{base}/api/sources", timeout=10)
    expect_status(denied, 403)

    with args.video.open("rb") as file:
        response = session.post(f"{base}/api/sources", files={"video": (args.video.name, file, "video/mp4")}, timeout=120)
    response.raise_for_status()
    source = response.json()
    for key in ("width", "height", "fps_fraction"):
        if source[key] != original[key]:
            raise AssertionError(f"Source metadata disagrees with the actual input: {key}")
    if abs(source["duration_seconds"] - original["duration_seconds"]) > 0.001:
        raise AssertionError("Source duration disagrees with its actual stream.")
    if source["duration_seconds"] <= health["max_duration_seconds"]:
        raise AssertionError("This check needs a full source longer than the accepted output clip duration.")
    clip_url = f"{base}/api/sources/{source['id']}/clips"
    selection = {"start_seconds": float(START), "end_seconds": float(END), "max_dimension": 960, "fps": str(FPS)}
    requests_to_reject = {
        "negative_start": {**selection, "start_seconds": -1},
        "reversed_interval": {**selection, "end_seconds": float(START) - 1},
        "outside_source": {**selection, "start_seconds": source["duration_seconds"] - 1, "end_seconds": source["duration_seconds"] + 1},
        "invalid_rate": {**selection, "fps": "invalid"},
        "decoded_budget": {"start_seconds": 0, "end_seconds": 30, "max_dimension": 0, "fps": str(FPS)},
    }
    rejected = {}
    for name, body in requests_to_reject.items():
        print(f"Checking rejected clip request: {name}", flush=True)
        rejected[name] = expect_status(session.post(clip_url, json=body, timeout=30), 422)
    if "decoded" not in str(rejected["decoded_budget"]["detail"]).lower():
        raise AssertionError("The over-budget clip was not rejected for its decoded memory requirement.")
    response = session.post(clip_url, json=selection, timeout=120)
    response.raise_for_status()
    clip = response.json()
    if (clip["width"], clip["height"], clip["frame_count"], Fraction(clip["fps_fraction"])) != (960, 540, 80, FPS):
        raise AssertionError(f"The returned clip differs from the selected output: {clip}")
    if abs(clip["source_start_seconds"] - float(START)) > 1e-9 or abs(clip["source_end_seconds"] - float(END)) > 1e-9:
        raise AssertionError("The returned clip does not preserve the selected source interval.")
    if abs(clip["duration_seconds"] - float(END - START)) > 1e-9:
        raise AssertionError("The returned clip duration does not match its selected interval.")
    clip_path = folder / "clip.mp4"
    download(session, base, clip["source_url"], clip_path)
    decoded, samples = decode_clip(clip_path)
    comparison = compare_samples(expected_samples, samples)
    credit = Path("examples/garment-SOURCE.txt").read_text(encoding="utf-8").partition("\nChanges:")[0]
    credit += (
        f"\nChanges: The complete 1280x720 source was uploaded to the local Clingframe author service.\n"
        f"The selected interval is {float(START):.9f} through {float(END):.9f} seconds,\n"
        "corresponding to source frames 340 through 419 inclusive at 30000/1001 fps.\n"
        "The service resized and re-encoded that interval to 960x540 H.264.\n"
        "The supplied source has no audio. The clip is a processed derivative.\n"
        "The optional model-preparation step adds tracked geometry and foreground masks.\n"
        "Keep this source credit and license link with shared compositions and describe further changes.\n"
    )
    (folder / "SOURCE.txt").write_text(credit, encoding="utf-8")
    report = {
        "source_input": str(args.video.resolve()), "health": health, "source": source,
        "selection": selection, "clip": clip, "decoded": decoded, "source_comparison": comparison,
        "rejected_requests": rejected, "unrelated_host_status": wrong_host.status_code,
        "missing_client_status": denied.status_code, "models_executed": False,
        "model_preparation_complete": False,
        "source_credit": "SOURCE.txt", "output_directory": str(folder.resolve()),
    }
    (folder / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Real source upload and clip checks passed: {folder}", flush=True)

    if args.prepare:
        if not health["models_ready"] or not health["mask_ready"]:
            raise AssertionError("The service needs the actual TAPNext++ and SAM2.1 models for this check.")
        payload = {
            "surface": json.loads(Path("examples/garment-fold.surface.json").read_text(encoding="utf-8")),
            "mask": json.loads(Path("examples/garment-fold.mask.json").read_text(encoding="utf-8")),
        }
        response = session.post(f"{base}/api/videos/{clip['id']}/prepare", json=payload, timeout=30)
        response.raise_for_status()
        job_id = response.json()["job_id"]
        report["job_id"] = job_id
        report["models_executed"] = True
        (folder / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Actual model preparation started: {job_id}", flush=True)
        deadline = time.monotonic() + 600
        previous_progress = None
        while time.monotonic() < deadline:
            response = session.get(f"{base}/api/jobs/{job_id}", timeout=30)
            response.raise_for_status()
            job = response.json()
            if job["state"] == "complete":
                break
            if job["state"] != "running":
                report["model_status"] = job
                (folder / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
                raise AssertionError(f"Actual model preparation did not complete: {job}")
            if job["progress"] != previous_progress:
                print(json.dumps(job["progress"]), flush=True)
                previous_progress = job["progress"]
            time.sleep(1)
        else:
            raise TimeoutError(f"Job {job_id} is still unconfirmed; inspect its status before starting another model job.")
        project_path = folder / "prepared.clingframe"
        download(session, base, job["project_url"], project_path)
        with ZipFile(project_path) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            if manifest["frame_count"] != 80 or manifest["tracking_model"] != "Google DeepMind TAPNext++":
                raise AssertionError("The project does not describe the actual requested model output.")
            if (manifest["width"], manifest["height"]) != (960, 540) or abs(manifest["fps"] - float(FPS)) > 1e-9:
                raise AssertionError("Project dimensions and rate disagree with the selected clip.")
            source_path = folder / "prepared-source.mp4"
            source_path.write_bytes(archive.read(manifest["source"]))
            prepared_decoded, prepared_samples = decode_clip(source_path)
            prepared_comparison = compare_samples(samples, prepared_samples)
            surface = json.loads(archive.read(manifest["surface"]))
            vertices = np.asarray(surface["vertices"])
            if vertices.shape != (80, 49, 2) or not np.isfinite(vertices).all():
                raise AssertionError("The actual model output has incomplete or invalid surface vertices.")
            triangles = vertices[:, np.asarray(surface["triangles"])]
            a = triangles[:, :, 1] - triangles[:, :, 0]
            b = triangles[:, :, 2] - triangles[:, :, 0]
            areas = a[:, :, 0] * b[:, :, 1] - a[:, :, 1] * b[:, :, 0]
            if np.any(areas <= 0):
                raise AssertionError("The prepared mesh contains inverted or collapsed triangles.")
            mask_path = folder / "prepared-occlusion.mp4"
            mask_path.write_bytes(archive.read(manifest["occlusion"]))
            mask_decoded, _ = decode_clip(mask_path)
            # 下载原件保持原样，另存带明确来源说明的可分享副本。
            with ZipFile(folder / "prepared-attributed.clingframe", "x", compression=ZIP_DEFLATED) as attributed:
                for name in archive.namelist():
                    if name != "SOURCE.txt":
                        attributed.writestr(name, archive.read(name))
                attributed.writestr("SOURCE.txt", credit)
        report.update({
            "model_preparation_complete": True, "model_result": job["result"],
            "prepared_decoded": prepared_decoded, "prepared_comparison": prepared_comparison,
            "mask_decoded": mask_decoded, "minimum_mesh_double_area": float(areas.min()),
        })
        (folder / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    session.close()
    print(json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
