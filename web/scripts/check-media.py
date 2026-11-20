import argparse
import io
import json
import zipfile
import zlib
from pathlib import Path

import av


def check_media(project_path: Path, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(project_path) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        report = {"width": manifest["width"], "height": manifest["height"], "fps": manifest["fps"], "frame_count": manifest["frame_count"], "media": {}, "masks": []}
        for kind in ["source", "occlusion"]:
            if kind not in manifest:
                continue
            with av.open(io.BytesIO(archive.read(manifest[kind]))) as container:
                count = 0
                for index, frame in enumerate(container.decode(video=0)):
                    if (frame.width, frame.height) != (manifest["width"], manifest["height"]):
                        raise ValueError(f"{kind} frame {index} has unexpected dimensions")
                    timestamp = float(frame.pts * frame.time_base)
                    if abs(timestamp - index / manifest["fps"]) > .25 / manifest["fps"]:
                        raise ValueError(f"{kind} frame {index} does not match the constant-frame-rate timeline")
                    if kind == "occlusion":
                        red = frame.to_ndarray(format="rgb24")[:, :, 0].copy()
                        encoder = zlib.compressobj(level=1, wbits=-15)
                        compressed = encoder.compress(red.tobytes()) + encoder.flush()
                        name = f"mask-{index:04d}.deflate"
                        (output_dir / name).write_bytes(compressed)
                        report["masks"].append({"file": name, "sum": int(red.sum()), "min": int(red.min()), "max": int(red.max()), "compressed_bytes": len(compressed)})
                    count += 1
                if count != manifest["frame_count"]:
                    raise ValueError(f"{kind} contains {count} frames; expected {manifest['frame_count']}")
                report["media"][kind] = {"decoded_frames": count, "constant_frame_rate": True}
        (output_dir / "media.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps({"media": report["media"], "mask_cache_bytes": sum(item["compressed_bytes"] for item in report["masks"]), "report": str(output_dir / "media.json")}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    check_media(args.project, args.output)
