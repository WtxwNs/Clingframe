import json
from pathlib import Path
import socket
import threading
from time import monotonic, sleep
from uuid import uuid4

import httpx
import uvicorn

from clingframe.media import read_video
from clingframe.server import create_app


def main():
    source = Path(".cache/inputs/dot-cloth-C10-cam001.mp4")
    large_source = Path(".cache/inputs/robotap-stencil-demo.mp4")
    if not source.is_file() or not large_source.is_file():
        raise FileNotFoundError("Download the real DOT and RoboTAP example videos before running this check.")
    work = Path(".cache/server-limit-checks") / uuid4().hex
    app = create_app(work, Path(".cache/models/tapnextpp_ckpt.pt"), None, Path(".cache/no-web-assets"), max_upload_bytes=2 * 1024**2, max_decoded_bytes=256 * 1024**2, max_duration_seconds=6)
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    port = listener.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
    thread.start()
    started = monotonic()
    while not server.started:
        if not thread.is_alive() or monotonic() - started > 10:
            raise RuntimeError("The real HTTP test server did not start.")
        sleep(0.02)
    base = f"http://127.0.0.1:{port}"
    headers = {"X-Clingframe-Client": "studio"}
    results = {}
    release = threading.Event()
    transfer_thread = None
    try:
        with httpx.Client(base_url=base, headers=headers, timeout=30) as client:
            with source.open("rb") as data:
                imported = client.post("/api/videos", files={"video": (source.name, data, "video/mp4")})
            if imported.status_code != 200:
                raise AssertionError(f"Real video import returned {imported.status_code}: {imported.text}")
            metadata = imported.json()
            download = client.get(metadata["source_url"])
            download.raise_for_status()
            downloaded_path = work / "downloaded-source.mp4"
            downloaded_path.write_bytes(download.content)
            decoded = read_video(downloaded_path)
            if len(decoded.frames) != metadata["frame_count"] or decoded.frames.shape[1:3] != (metadata["height"], metadata["width"]):
                raise AssertionError("The HTTP import/download did not produce the reported video.")
            results["real_video_import_download"] = imported.status_code
            before = {path.name for path in (work / "videos").iterdir()}

            invalid = client.post("/api/videos", files={"video": ("truncated.mp4", source.read_bytes()[:100], "video/mp4")})
            if invalid.status_code != 422:
                raise AssertionError(f"A truncated real video returned {invalid.status_code}: {invalid.text}")
            if {path.name for path in (work / "videos").iterdir()} != before:
                raise AssertionError("A failed import left its directory behind or removed an existing import.")
            results["failed_import_cleanup"] = invalid.status_code

            with large_source.open("rb") as data:
                oversized = client.post("/api/videos", files={"video": (large_source.name, data, "video/mp4")})
            if oversized.status_code != 413:
                raise AssertionError(f"An oversized declared upload returned {oversized.status_code}.")
            results["content_length_limit"] = oversized.status_code

            with large_source.open("rb") as data:
                request = client.build_request("POST", "/api/videos", files={"video": (large_source.name, data, "video/mp4")})
                del request.headers["content-length"]
                request.headers["transfer-encoding"] = "chunked"
                chunked = client.send(request)
            if chunked.status_code != 413:
                raise AssertionError(f"An oversized chunked upload returned {chunked.status_code}: {chunked.text}")
            results["streamed_body_limit"] = chunked.status_code

            receiving = threading.Event()
            responses = []

            class ControlledTransfer(httpx.SyncByteStream):
                def __init__(self, original):
                    self.original = original

                def __iter__(self):
                    for index, chunk in enumerate(self.original):
                        yield chunk
                        if index == 0:
                            receiving.set()
                            if not release.wait(10):
                                raise TimeoutError("The concurrency check did not release the real upload.")

            def transfer():
                with httpx.Client(base_url=base, headers=headers, timeout=30) as uploader, source.open("rb") as data:
                    request = uploader.build_request("POST", "/api/videos", files={"video": (source.name, data, "video/mp4")})
                    request.stream = ControlledTransfer(request.stream)
                    responses.append(uploader.send(request))

            transfer_thread = threading.Thread(target=transfer)
            transfer_thread.start()
            if not receiving.wait(5):
                raise TimeoutError("The real upload did not start sending its multipart body.")
            sleep(0.1)
            with source.open("rb") as data:
                concurrent = client.post("/api/videos", files={"video": (source.name, data, "video/mp4")})
            release.set()
            transfer_thread.join(15)
            if concurrent.status_code != 409 or len(responses) != 1 or responses[0].status_code != 200:
                raise AssertionError(f"Concurrent upload responses were {concurrent.status_code} and {[response.status_code for response in responses]}.")
            results["concurrent_upload_limit"] = concurrent.status_code
            if list((work / "incoming").iterdir()):
                raise AssertionError("The multipart parser left temporary upload files behind.")

        for name, options in [
            ("decoded_byte_limit", {"max_decoded_bytes": 1024 * 1224 * 3 * 2}),
            ("decoded_duration_limit", {"max_duration_seconds": 0.2}),
        ]:
            try:
                read_video(source, **options)
            except ValueError as error:
                if "exceeds" not in str(error):
                    raise
                results[name] = str(error)
            else:
                raise AssertionError(f"The actual decoded input exceeded {name} without stopping.")
        results["input"] = str(source.resolve())
        results["work_dir"] = str(work.resolve())
        (work / "report.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(json.dumps(results, indent=2))
    finally:
        release.set()
        if transfer_thread is not None:
            transfer_thread.join(15)
        server.should_exit = True
        thread.join(10)
        listener.close()
        if thread.is_alive():
            raise RuntimeError("The isolated HTTP test server did not stop.")


if __name__ == "__main__":
    main()
