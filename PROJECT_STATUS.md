# Clingframe project state

Updated 20 November 2026.

## Product and authorization

Clingframe prepares reusable video surface templates. Authors compute motion
and visibility locally; recipients edit images and text and export in a browser.
The target users are creators, merchandise designers and small brands making
multiple design versions of footage. The portable editable artifact is the
product's adoption hypothesis. Broad adoption remains unverified.

GitHub publication is authorized. Community posts, direct outreach and new paid
services are not authorized. The previous ScadLatch project remains preserved.

## Verified implementation

- Actual TAPNext++/SAM2.1 preparation on cloth and paper, both model resolutions.
- Current 256-model complete paths: cloth 13.23 s preparation / 19.71 s including
  native render; paper 13.42 s / 20.55 s. Timings exclude input decoding/downloads.
- Mean mesh interpolation error: cloth 3.361 px, paper 2.376 px. Full exclusions,
  maximum errors and fitting tradeoffs are in docs/validation.md.
- Reliable observations remain unchanged; bounded invisible intervals use PCHIP.
  Endpoint motion requires continuously visible support. All checked meshes
  retain positive triangle areas. The optional 512 model helps paper and harms
  cloth; 256 remains the default.
- Browser layers, corrections, save/reopen, cancellation and full-frame encoding
  passed actual Chromium operation and independent PyAV decoding. Nonzero AAC
  start and Opus timing were also checked. Opus tail differs by 16 samples/channel.
- Real browser authoring completed upload, corner/mask selection, model processing,
  opening, saving and 64-frame export. The default grid is 7 × 7.
- Static subpath hosting passed real HTTP/DOM tests with zero author API,
  non-GET or external-origin requests. Hosted authoring shows local setup
  instructions. File submission requires a confirmed local service.
- Nineteen Python checks pass. Browser numerical tests pass including the real
  decoded mask contract when explicitly supplied. Production builds pass.
- A separate fresh Python environment reproduced model execution on the same
  Windows machine. An independent clean frontend copy completed npm installation,
  20 numerical checks, build, actual browser editing/persistence/export and
  independent 64-frame output decoding using the public instructions.
- Directly opened 3.50 MB HTML includes the app, real templates, artwork and
  full licenses. Isolated file-protocol operation completes both template
  workflows with zero HTTP requests. Independently decoded exports contain
  all 64 frames with exact nominal timestamps and checked design changes.
- Actual 41.88-second demonstration, editable design and video export are in
  docs/media. Its eight-second animated preview is 422 KB. No visual inspection
  tools were used to certify appearance.

## Current release work

English README, Chinese quick start, installation instructions, reproduction,
source licenses and contribution guide are prepared. Browser dependencies
include unmodified Mediabunny under MPL-2.0, with its full license and source
location included. GitHub checks and Pages deployment workflow are prepared.
The public repository is https://github.com/WtxwNs/Clingframe.
GitHub-hosted Actions could not start on the publishing account; remote CI and
Pages deployment remain unavailable. Local checks and the public source were
verified. Release files include the directly opened single-HTML editor, static
hosting ZIP, Python wheel and actual demonstration. Public attachment download
and execution are the remaining distribution checks.

The actual development environment is Windows, Node 24.18.0, Python 3.12.13,
PyTorch 2.9.1+cu128 and RTX 5090 Laptop GPU (24,463 MiB VRAM). Models and working
media are in ignored .cache; project dependencies are in .venv and web/node_modules.

## Remaining evidence

Ordinary clothing, packaging and real hand occlusion remain unverified. The
licensed Cooper Hewitt garment input has been obtained from the official
YouTube source and decoded. Its continuous 10–14 second interval contains
120 frames at the original 30000/1001 fps, resized to 960 × 540. Surface
preparation and placement quality on that input have not been established.
Do not label the DOT examples as ordinary clothing footage.

Next: publish the authorized GitHub release artifacts, verify the actual public
download and execution, and continue
with permitted practical footage and incoming GitHub feedback. Independent
user use, repeat use, third-party integration and release-day impact all remain
unverified. Engineering acceptance does not establish those outcomes.
