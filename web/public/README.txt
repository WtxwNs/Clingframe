Clingframe browser editor — 0.1.0 alpha.2

Serve this directory over HTTPS or an HTTP localhost address. For example,
with Python installed, run this command from the extracted directory:

python -m http.server 8000 --bind 127.0.0.1

Open http://127.0.0.1:8000 in a browser with WebGL 2 and WebCodecs video encoding.
Choose the garment, cloth or paper template, edit its text or add an image, and export.
Opening index.html through file:// is unsupported.

Template editing and export run in the browser. Preparing motion from your own
footage uses the separately installed local author service and model weights.
The repository's docs/authoring.md describes that workflow.

Source credit displays and downloads a template's included SOURCE.txt. Saved
projects preserve it and video exports include it in comment metadata. Retain
the credit alongside compositions when sharing through services that strip
metadata. The garment example uses Cooper Hewitt footage under CC BY 3.0.

LICENSE.txt covers Clingframe's own code. THIRD_PARTY.txt and licenses/ include
the source locations and licenses of bundled dependencies and example media.
