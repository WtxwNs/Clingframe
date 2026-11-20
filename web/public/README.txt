Clingframe browser editor — 0.1.0 alpha

Serve this directory over HTTPS or an HTTP localhost address. For example,
with Python installed, run this command from the extracted directory:

python -m http.server 8000 --bind 127.0.0.1

Open http://127.0.0.1:8000 in a browser with WebGL 2 and WebCodecs video encoding.
Choose the cloth or paper template, edit its text or add an image, and export.
Opening index.html through file:// is unsupported.

Template editing and export run in the browser. Preparing motion from your own
footage uses the separately installed local author service and model weights.
The repository's docs/authoring.md describes that workflow.

LICENSE.txt covers Clingframe's own code. THIRD_PARTY.txt and licenses/ include
the source locations and licenses of bundled dependencies and example media.
