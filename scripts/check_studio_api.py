import argparse
import json
import time
from pathlib import Path
from zipfile import ZipFile

import requests

from clingframe.media import read_video


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("--base", default="http://127.0.0.1:8768")
    parser.add_argument("--output", type=Path, default=Path(".cache/probes/studio-api"))
    parser.add_argument("--surface", type=Path)
    parser.add_argument("--mask", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    health = requests.get(f"{args.base}/api/health", timeout=30)
    health.raise_for_status()
    denied = requests.post(f"{args.base}/api/videos", timeout=10)
    if denied.status_code != 403:
        raise AssertionError("A request without the studio header was accepted.")
    wrong_host = requests.get(f"{args.base}/api/health", headers={"Host": "example.com"}, timeout=10)
    if wrong_host.status_code != 400:
        raise AssertionError("An unrelated Host header was accepted.")
    with args.video.open("rb") as source:
        uploaded = requests.post(
            f"{args.base}/api/videos", files={"video": (args.video.name, source, "video/mp4")},
            headers={"X-Clingframe-Client": "studio"}, timeout=120,
        )
    uploaded.raise_for_status()
    video = uploaded.json()
    source = requests.get(f"{args.base}{video['source_url']}", timeout=30)
    source.raise_for_status()
    source_path = args.output / "imported.mp4"
    source_path.write_bytes(source.content)
    decoded = read_video(source_path)
    if decoded.frames.shape[:3] != (video["frame_count"], video["height"], video["width"]):
        raise AssertionError("Uploaded video metadata does not describe the actual decoded frames.")
    invalid = requests.post(
        f"{args.base}/api/videos/{video['id']}/prepare",
        json={"surface": {"corners": [[1, 1], [1, 1], [1, 1], [1, 1]]}},
        headers={"X-Clingframe-Client": "studio"}, timeout=10,
    )
    if invalid.status_code != 422:
        raise AssertionError("Invalid surface geometry did not fail at the request boundary.")
    report = {"health": health.json(), "video": video, "decoded_frames": len(decoded.frames), "invalid_geometry_status": invalid.status_code, "missing_client_status": denied.status_code, "unrelated_host_status": wrong_host.status_code}
    if args.surface is not None:
        headers = {"X-Clingframe-Client": "studio"}
        selection = {"surface": json.loads(args.surface.read_text(encoding="utf8"))}
        if args.mask is not None:
            selection["mask"] = json.loads(args.mask.read_text(encoding="utf8"))
        prepare_url = f"{args.base}/api/videos/{video['id']}/prepare"
        started = requests.post(prepare_url, json=selection, headers=headers, timeout=30)
        started.raise_for_status()
        job_url = f"{args.base}/api/jobs/{started.json()['job_id']}"
        duplicate = requests.post(prepare_url, json=selection, headers=headers, timeout=30)
        if duplicate.status_code != 409:
            raise AssertionError("Concurrent GPU preparation was accepted.")
        incomplete = requests.get(f"{job_url}/project", timeout=30)
        if incomplete.status_code != 409:
            raise AssertionError("An unfinished project was offered for download.")
        deadline = time.monotonic() + 300
        while time.monotonic() < deadline:
            status = requests.get(job_url, timeout=30)
            status.raise_for_status()
            job = status.json()
            if job["state"] == "complete":
                break
            if job["state"] != "running":
                raise AssertionError(f"Real model preparation failed: {job}")
            time.sleep(0.5)
        else:
            raise TimeoutError("Real model preparation did not finish within five minutes.")
        project = requests.get(f"{args.base}{job['project_url']}", timeout=30)
        project.raise_for_status()
        project_path = args.output / "prepared.clingframe"
        project_path.write_bytes(project.content)
        with ZipFile(project_path) as archive:
            manifest = json.loads(archive.read("manifest.json"))
            if manifest["frame_count"] != len(decoded.frames) or manifest["tracking_model"] != "Google DeepMind TAPNext++":
                raise AssertionError("The real model output does not match the uploaded video.")
            actual_video = args.output / "prepared-source.mp4"
            actual_video.write_bytes(archive.read(manifest["source"]))
            if len(read_video(actual_video).frames) != manifest["frame_count"]:
                raise AssertionError("The downloaded project contains an incomplete video.")
        cancel_started = requests.post(prepare_url, json=selection, headers=headers, timeout=30)
        cancel_started.raise_for_status()
        cancel_url = f"{args.base}/api/jobs/{cancel_started.json()['job_id']}"
        cancelled = requests.post(f"{cancel_url}/cancel", headers=headers, timeout=30)
        cancelled.raise_for_status()
        if requests.get(cancel_url, timeout=30).json()["state"] != "cancelled":
            raise AssertionError("Cancelled preparation did not retain its cancellation state.")
        if requests.get(f"{cancel_url}/project", timeout=30).status_code != 409:
            raise AssertionError("A cancelled preparation was offered as a complete project.")
        report["preparation"] = job["result"]
        report["downloaded_project_bytes"] = len(project.content)
        report["cancelled_job"] = cancel_started.json()["job_id"]
    (args.output / "report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
