# Project state — 20 November 2026

## Objective

Build a technically substantial open-source product with compelling utility and
presentation, aiming for thousands of stars on its release day. Achievement
requires actual launch-day evidence. Product selection and implementation each
require a separate self-review on every iteration.

## Selected product

Clingframe turns real footage into editable video surface templates. Authors
prepare a surface's deformation, visibility and occlusion using local models;
recipients replace artwork and text in a browser without running those models.
Clothing designs, package labels and moving signs use the same representation.
The complete product includes source import, surface placement, corrections,
foreground masking, reusable layered designs, portable projects and video export.

The previous engineering project remains at D:/0work/Repo/ScadLatch with its
existing publication preserved. Current GitHub evidence on 20 November: zero
stars, zero forks, two release-asset downloads that may include our checks;
external task completion remains unverified.

The accessible machine has an RTX 5090 Laptop GPU with 24,463 MiB total VRAM,
Node.js 24.18.0 and Python 3.12.13 in the project virtual environment. Downloads
within reasonable limits are allowed.
No paid services or community outreach are authorized. New project publication
will follow the applicable authorization after concrete materials are ready.

Use full wording, direct file edits, mature format libraries and real execution.
Do not use visual inspection tools, Git rollback commands, /tmp, test mocks,
fabricated results, or code-rewriting scripts.

## Product review

Users already request deformable artwork replacement and reusable clothing
mockups. Mocha PowerMesh and Resolve Surface Tracker are substantial professional
alternatives. PlateTrack and PlateLock supply reusable tracking/compositing pieces.
The adoption hypothesis is a complete author-to-recipient template workflow:
prepare once on a GPU, edit and share many designs in a browser. Tracking models
and mesh warping are existing technology. No global novelty or popularity claim.

The main uncertainty is whether real footage can produce reliable reusable
surfaces with substantially less specialist work. An attractive editor alone
cannot settle this. Acceptance requires real nonrigid footage, foreground
occlusion, editable design replacement, saved/reopened projects and actual video
exports. A stronger claim requires additional naturally different footage.

## Engineering review and current execution

Implemented: real video upload, four-corner selection, TAPNext++ tracking,
surface fitting, SAM2.1 masks, H.264/AAC output, portable templates and CPU
rendering of replacement artwork. The browser editor supports independent image
and text layers, transformations, blending, motion correction keyframes,
undo/redo, saved editing state, source audio and real-time video recording.

The current model example uses actual DOT frames 450–513, 1224×1024, played at
12 fps. The 256 checkpoint prepared 64 frames in 14.82 seconds; including native
rendering took 22.25 seconds. Actual outputs and checks are in
.cache/runs/cloth-model. The 723 KB template is distributed under
web/public/examples/cloth.clingframe with CC0 input provenance in docs/inputs.md.
It is labelled as technical cloth footage, with no clothing-shot claim.

Mean interpolated annotation error is 3.265 px, P95 11.062 px, max 22.091 px;
2,772 pairs evaluated, reference-frame pairs and five exterior queries excluded.
Segmentation accuracy and actual hand-over-artwork quality remain unverified.
Local LK refinement did not resolve the maximum drift and was not integrated.
Manual correction preserves original tracking, applies exact control-point
constraints with smooth spatial/temporal displacement, and rejects mesh inversion.
It is an explicit editing operation, not an automatic quality result.

Fourteen Python checks pass. Real HTTP upload, model processing, progress polling,
template download/decode, concurrent-job rejection and cancellation passed:
.cache/probes/studio-complete/report.json. Upload byte limits, actual decoded-size
limits, concurrent upload rejection and failed-upload cleanup were exercised with
real requests. SQLite stores progress safely during concurrent polling.

A new project-local .venv was created with Python 3.12.13, torch 2.9.1+cu128 and
the declared dependencies. It completed the same real 64-frame pipeline in
16.27 seconds preparation / 22.57 seconds total. Output decoding, geometry and
protection checks passed in .cache/runs/clean-install/verification.json. This is
a clean virtual environment on the same Windows machine, not another host.

Local studio runs from that environment on 127.0.0.1:8768 (session 18034,
process 72476); Vite runs on 127.0.0.1:5173 (session 96564). Browser execution
remains unverified because the CUA browser access host is unavailable. No visual
tools were used. Browser file/geometry/media-cache tests and production builds
pass. An independent agent copied only distributed frontend files to
.cache/clean-web, installed dependencies, built the editor, decoded the actual
source/mask videos, and passed all 20 checks with the documented mask-data
configuration. This is installation and numerical evidence, not browser or user
acceptance. Python and static-browser build artifacts include license notices.

The actual tested checkpoint is dm-tapnet/tapnextpp/tapnextpp_ckpt.pt,
2,532,282,370 bytes, at input resolution 256. It is complete. SAM2.1 small is
184,416,285 bytes. Official sources license these models under Apache-2.0.
The distinct official 512 checkpoint is downloading to
.cache/models/tapnextpp_512.ckpt (session 60862; expected 2,532,283,010 bytes).
Do not load it before the download finishes or treat it as already tested.

Daily GitHub Trending is accessible and distinguishes today's gains from total
stars; weekly and monthly pages remain inaccessible through the web reader.
Current repository API metadata and original demand threads informed selection.

Next: verify the higher-resolution model in this product when downloaded, process
the independently identified DOT Paper input through the same mechanism, and complete actual
browser interaction/export acceptance when the host is available. The product
still needs representative practical footage beyond DOT, an actual recorded demo,
release packaging, and independent user use. Publication and impact are unverified.
