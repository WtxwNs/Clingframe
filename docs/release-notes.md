# Clingframe 0.1.0 alpha

Clingframe turns moving surfaces into editable video mockups. Prepare motion
locally, then share a template that another person can customize and export in
a supported browser without model inference.

This release includes the local GPU authoring service, CLI, browser editor,
portable project format, motion corrections and complete-frame video export.
Real cloth and paper templates are included. The 42-second demonstration comes
from actual editor operation and includes its saved project and exported video.

The actual browser workflow has passed editing, saving/reopening, correction,
cancellation and independent output decoding. Source authoring has completed
through the real UI and model service. The documented environment is Windows
with an RTX 5090 Laptop GPU; static template editing requires a supported
WebGL 2 / WebCodecs browser. See [validation.md](validation.md) for measured
errors, timing, input exclusions and tested audio formats.

This alpha's quality evidence covers two technical DOT sequences. Tracking on
ordinary clothing, packaging and hand occlusion remains unverified. Blur,
weak texture and large folds can require correction or prevent preparation.
Independent user adoption has not been established.

Download **Clingframe.html** from the GitHub release and open it in a current
desktop Chrome or Edge. This single file includes the application, both real
templates, sample artwork and complete license notices. Actual file-protocol
checks completed editing, saving/reopening and full video export for both
templates with zero HTTP requests. Independent decoding confirmed 64 frames,
1224 × 1024 resolution and exact nominal video timestamps for each export.

The release also includes a static browser ZIP for HTTP localhost or HTTPS
hosting, a Python wheel and the actual demonstration recording. The Python
package uses separately installed dependencies and model downloads described
in the authoring guide. GitHub-hosted CI and the hosted preview are currently
unavailable; local execution and independent reproduction are documented.

Source: Apache-2.0. Model code/weights, DOT footage and browser dependencies keep
their own licenses. Distributed browser notices include Mediabunny's MPL-2.0
license and source location.
