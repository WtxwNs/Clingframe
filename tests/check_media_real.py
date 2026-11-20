import argparse
import json
from pathlib import Path

import av
import numpy as np

from clingframe.media import read_video, write_video


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    reports = []
    for source in args.inputs:
        decoded = read_video(source, limit=16)
        destination = args.output / f"{source.stem}-reencoded.mp4"
        has_audio = write_video(destination, decoded.frames, decoded.fps, audio_source=source)
        actual = read_video(destination)
        if actual.frames.shape != decoded.frames.shape or actual.fps != decoded.fps:
            raise AssertionError("Real-video roundtrip changed the frame count, dimensions or rate.")
        mean_error = float(np.mean(np.abs(actual.frames.astype(np.float32) - decoded.frames)))
        if mean_error > 5:
            raise AssertionError(f"Mean RGB reconstruction error is unexpectedly high: {mean_error}.")
        with av.open(str(destination)) as container:
            if bool(container.streams.audio) != has_audio:
                raise AssertionError("The reported audio result does not match the encoded file.")
            streams = [{"type": stream.type, "codec": stream.codec_context.name, "duration": float(stream.duration * stream.time_base)} for stream in container.streams]
        reports.append({"source": str(source.resolve()), "output": str(destination.resolve()), "shape": list(actual.frames.shape), "fps": str(actual.fps), "has_audio": has_audio, "mean_rgb_absolute_error": mean_error, "streams": streams})
    (args.output / "report.json").write_text(json.dumps(reports, indent=2), encoding="utf-8")
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
