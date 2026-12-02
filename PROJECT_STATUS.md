# Clingframe project state

Updated 2 December 2026.

## Product and authorization

Clingframe prepares reusable video surface templates. Authors compute motion
and visibility locally; recipients edit images and text and export in a browser.
The target users are creators, merchandise designers and small brands making
multiple design versions of footage. The portable editable artifact is the
product's adoption hypothesis. Broad adoption remains unverified.

GitHub publication is authorized. Community posts, direct outreach and new paid
services are not authorized. The previous ScadLatch project remains preserved.
The current repository is private. Its visibility is preserved pending the
owner's answer about restoring public access and Pages.

## Verified implementation

- Actual TAPNext++/SAM2.1 preparation on cloth and paper, both model resolutions.
- Current 256-model complete paths: cloth 13.23 s preparation / 19.71 s including
  native render; paper 13.42 s / 20.55 s. Timings exclude input decoding/downloads.
- One complete 64-frame cloth preparation measured 1.600 GiB peak PyTorch
  allocation and 1.996 GiB peak reservation. Device-wide sampled use reached
  6,276 MiB from a 4,180 MiB baseline that includes other applications. Minimum
  VRAM and smaller-GPU operation remain unverified.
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
- Directly opened HTML includes the app, three real templates, artwork and
  full licenses. Isolated file-protocol operation completes editing,
  saving/reopening and full export with zero HTTP requests. Cloth and paper
  exports retain all 64 frames with exact nominal timestamps and checked
  design changes.
- A continuous 80-frame Cooper Hewitt garment closeup was prepared in 14.92 s
  with the default models. Its small editable panel marker follows the cloth
  and is covered by fingers. An independent agent inspected all 80 frames;
  the scoped result and generic design-check limitation are in docs/validation.md.
- Source credit is available in the editor, preserved in saved projects and
  written into video comment metadata. Actual MP4 metadata was read back.
- Actual 33.72-second garment and 41.88-second cloth/paper demonstrations,
  editable projects and exported videos are in docs/media. Recordings retain
  real playback and export time. The garment preview includes all 80 frames
  at original speed, with the detail crop and source credit disclosed.

## Published release

Repository (currently private): https://github.com/WtxwNs/Clingframe.
Current release: https://github.com/WtxwNs/Clingframe/releases/tag/v0.1.0-alpha.2.
Published on 21 November 2026 at 01:05:11 Asia/Shanghai from commit
`6d9d1fe1a62b30332cbe08e6c66e2385a1758295`.

Release attachments are the directly opened HTML (4,956,018 bytes), static
hosting ZIP (3,309,269 bytes), Python wheel (37,058 bytes), garment template
(1,088,531 bytes), and actual demonstration (6,888,231 bytes). Package integrity
and 34 comparisons with current source/distribution files passed. Actual demo
export retains 80 frames, exact nominal timestamps and the complete source credit.
English and Chinese instructions, source licenses and contribution guidance are
included. Mediabunny's MPL-2.0 license and source location are distributed.

The deployment address https://wtxwns.github.io/Clingframe/ currently returns
HTTP 404, and the authenticated Pages configuration endpoint returns 404.
Prebuilt files on `gh-pages` with `.nojekyll` were verified in build `1387685057`, commit
`fd2a85be04e3ff6a412ae05615b6ce4df748a556`. An independent actual HTTPS workflow
completed editing, saving/reopening, source-credit download and 80-frame export.
Requests were four same-origin static GETs; no uploads, author API calls or page
errors occurred. Hosted creation shows local-author instructions.

GitHub-hosted CI run `44785572068`, attempt 2, passed on 2 December 2026 for
commit `0b85b6be8e1153ea3d4b9bd290b5ad1969154a36`. CPU media/geometry checks,
distributed-template decoding, all 20 project/mask checks with zero skips,
the browser build and the standalone HTML build succeeded. Actual model
inference and browser editing/export are outside this workflow's scope.

An independent agent anonymously downloaded the public alpha.2 HTML and opened
that file alone in isolated Chromium. Editing the garment label, saving/reopening,
downloading source credit and complete video export succeeded, with zero HTTP
requests and page errors. Independent decoding found 80/80 frames, correct timing
and exact agreement among video comment, downloaded credit and project SOURCE.txt.

The actual development environment is Windows, Node 24.18.0, Python 3.12.13,
PyTorch 2.9.1+cu128 and RTX 5090 Laptop GPU (24,463 MiB VRAM). Models and working
media are in ignored .cache; project dependencies are in .venv and web/node_modules.

## Remaining evidence

The garment result establishes a small panel marker in one continuous shot.
General clothing, packaging, fine tracking drift and pixel-level segmentation
quality remain unverified. The white marker's partly occluded sample at frame
60 remains below the generic 500-pixel design-change criterion. The independent
frame review is a separate, scoped observation. No validation threshold changed.

The current GitHub check finds zero stars, forks and issues. With the repository
private and Pages unavailable, this supplies no evidence of exposed users
rejecting the product. Internal attachment downloads are delivery checks.
No community announcement or direct outreach was sent.

The user authorized visual inspection of the licensed garment case and its
generated outputs. That review is complete. Alpha.2 assets are retained in the
private repository; prior independent download and HTTPS verification passed.
Restoring public access and the online editor awaits the owner's response.
A voluntary GitHub issue form asks about actual task completion, help,
recipient results and a second task.
No feedback is submitted automatically. Next: resolve the intended publication
state, then address incoming evidence about usefulness and reuse. Independent
user use, repeat use, third-party integration and release-day impact remain
unverified.
