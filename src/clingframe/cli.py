import argparse
import json
import time
from pathlib import Path

import numpy as np

from clingframe.media import read_video, write_video
from clingframe.occlusion import propagate_foreground
from clingframe.project import SurfaceRequest, MaskRequest, grid, pack_project
from clingframe.progress import write_progress
from clingframe.surface import solve_surface
from clingframe.render import read_artwork, render_frames, render_project
from clingframe.tracker import track_surface


def prepare(args: argparse.Namespace) -> None:
    def progress(stage: str, current: int = 0, total: int = 1) -> None:
        print(f"{stage} {current}/{total}", flush=True)
        if args.progress is not None:
            write_progress(args.progress, stage, current, total)

    request = SurfaceRequest.model_validate_json(args.surface.read_text(encoding="utf8"))
    if args.output.exists():
        raise FileExistsError(f"Output already exists: {args.output}. Choose a new directory.")
    if not args.checkpoint.is_file():
        raise FileNotFoundError(f"TAPNext++ checkpoint is missing: {args.checkpoint}")
    prompt = None
    if args.mask is not None:
        if args.mask_checkpoint is None or not args.mask_checkpoint.is_file():
            raise ValueError("A mask selection requires --mask-checkpoint with SAM2.1 small weights.")
        prompt = MaskRequest.model_validate_json(args.mask.read_text(encoding="utf8"))
    rgba = None
    if args.art is not None:
        rgba = read_artwork(args.art)
    progress("Reading video")
    video = read_video(args.video, args.frames)
    if video.fps > 240:
        raise ValueError("Surface projects support up to 240 frames per second. Convert the input to a lower frame rate.")
    height, width = video.frames.shape[1:3]
    reference, uv, triangles = grid(request)
    if np.any(reference < 0) or np.any(reference >= [width, height]):
        raise ValueError("Selected surface extends beyond the reference frame.")
    args.output.mkdir(parents=True)
    started = time.perf_counter()
    tracks, confidence = track_surface(
        video.frames, reference, args.checkpoint, reference_frame=request.reference_frame,
        input_resolution=args.tracking_resolution,
        progress=lambda done, total: progress("Tracking surface", done, total),
    )
    np.savez_compressed(
        args.output / "tracks.npz", tracks=tracks, confidence=confidence,
        reference=reference, uv=uv, triangles=triangles,
    )
    progress("Fitting surface")
    solution = solve_surface(reference, triangles, tracks, confidence)
    source = args.output / "source.mp4"
    has_audio = write_video(source, video.frames, video.fps, audio_source=args.video)
    occlusion_path = None
    occlusion_masks = None
    if prompt is not None:
        progress("Preparing visibility")
        masks = propagate_foreground(
            video.frames, np.asarray(prompt.points), np.asarray(prompt.labels),
            checkpoint_path=args.mask_checkpoint, work_dir=args.output,
            reference_frame=request.reference_frame,
        )
        occlusion_masks = 255 - masks if prompt.mode == "surface" else masks
        occlusion_path = args.output / "occlusion.mp4"
        write_video(occlusion_path, np.repeat(occlusion_masks[..., None], 3, axis=-1), video.fps)
    progress("Writing template")
    project = args.output / "template.clingframe"
    pack_project(
        project, source, width=width, height=height, fps=float(video.fps),
        request=request, vertices=solution.vertices, uv=uv, triangles=triangles,
        confidence=confidence, occlusion=occlusion_path, has_audio=has_audio,
        tracking_resolution=args.tracking_resolution,
    )
    result = {
        "project": str(project), "frames": len(video.frames), "points": len(reference),
        "preparation_seconds": time.perf_counter() - started,
        "visible_fraction": float(confidence.mean()),
        "tracking_resolution": args.tracking_resolution,
        "input": str(args.video.resolve()),
        "occlusion": "SAM2.1 mask" if occlusion_path else "not prepared", "audio": "source" if has_audio else "silent",
    }
    if rgba is not None:
        render_started = time.perf_counter()
        rendered = render_frames(
            video, solution.vertices, uv, triangles, rgba, occlusion=occlusion_masks,
            confidence=solution.confidence,
            progress=lambda current, total: progress("Rendering design", current, total),
        )
        write_video(args.output / "design.mp4", rendered, video.fps, audio_source=args.video)
        result["render_seconds"] = time.perf_counter() - render_started
    result["total_seconds"] = time.perf_counter() - started
    (args.output / "result.json").write_text(json.dumps(result, indent=2), encoding="utf8")
    print(json.dumps(result, indent=2), flush=True)
    progress("Complete", 1, 1)


def main() -> None:
    parser = argparse.ArgumentParser(prog="clingframe")
    subparsers = parser.add_subparsers(dest="command", required=True)
    command = subparsers.add_parser("prepare", help="Prepare an editable surface template from a real video")
    command.add_argument("video", type=Path)
    command.add_argument("--surface", type=Path, required=True, help="JSON containing reference frame and four corners")
    command.add_argument("--checkpoint", type=Path, required=True)
    command.add_argument("--tracking-resolution", type=int, choices=[256, 512], default=256)
    command.add_argument("--output", type=Path, required=True)
    command.add_argument("--frames", type=int)
    command.add_argument("--art", type=Path)
    command.add_argument("--mask", type=Path, help="JSON mask points, labels and foreground/surface mode")
    command.add_argument("--mask-checkpoint", type=Path)
    command.add_argument("--progress", type=Path, help=argparse.SUPPRESS)
    command.set_defaults(action=prepare)
    render = subparsers.add_parser("render", help="Render new artwork using an existing template, without model inference")
    render.add_argument("project", type=Path)
    render.add_argument("--art", type=Path, required=True)
    render.add_argument("--output", type=Path, required=True)
    render.set_defaults(action=lambda args: render_project(args.project, args.art, args.output))
    studio = subparsers.add_parser("studio", help="Start the local video authoring studio")
    studio.add_argument("--checkpoint", type=Path, required=True)
    studio.add_argument("--tracking-resolution", type=int, choices=[256, 512], default=256)
    studio.add_argument("--mask-checkpoint", type=Path)
    studio.add_argument("--work-dir", type=Path, default=Path(".cache/studio"))
    studio.add_argument("--web-dir", type=Path, default=Path("web/dist"))
    studio.add_argument("--port", type=int, default=8768)
    studio.set_defaults(action=studio_server)
    args = parser.parse_args()
    args.action(args)


def studio_server(args: argparse.Namespace) -> None:
    from clingframe.server import serve

    serve(args)


if __name__ == "__main__":
    main()
