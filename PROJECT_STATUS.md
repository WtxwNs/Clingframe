# Clingframe project state

Updated 2 December 2026.

## Product and authorization

Clingframe prepares reusable video surface templates. Authors compute motion
and visibility locally; recipients edit images and text and export in a browser.
Target users are creators, merchandise designers and small brands making design
variations. Reuse of the portable editable artifact is the adoption hypothesis.

GitHub publication, public repository access and the online editor are authorized.
Community posts, direct outreach and new paid services are not authorized.
The previous ScadLatch project remains preserved.

## Current delivery

Public repository: https://github.com/WtxwNs/Clingframe.
Online editor: https://wtxwns.github.io/Clingframe/.
Release: https://github.com/WtxwNs/Clingframe/releases/tag/v0.1.0-alpha.3.
Published on 2 December 2026 at 19:31:41 Asia/Shanghai from source commit
109fe789fdc62eb36eea420df25b868155a25f84. Pages deployment 46872044477 passed
for branch commit be6d6e296a38465fc7d0aed98a9bc9ebccec6f1c. Its actual HTTPS
workflow loaded the new assets and completed editing, save/reopen, source-credit
download and full 80-frame export, with four same-origin static requests.

Alpha.3 provides a 4,967,075-byte standalone HTML, a 3,312,204-byte static ZIP,
and a 42,615-byte Python wheel. Archive contents, all packaged source modules,
dependency metadata, README and licenses match the current build inputs. The
installed wheel completed actual 64-frame conversion using separately installed
dependencies. English and Chinese instructions describe the complete authoring
and editing paths. Sources and licenses are in THIRD_PARTY.md.

An independent agent anonymously downloaded all three alpha.3 attachments.
Each matches the verified local artifact byte for byte; ZIP integrity checks
pass for the browser bundle and Python wheel. Anonymous API reads confirm the
repository is public and the release is published.

## Verified behavior

- Original-video upload, interval selection, explicit size/rate selection,
  conversion and local template preparation are connected end to end.
  Source uploads support 512 MB; selected clips support 30 seconds and 2 GiB
  decoded RGB. Original duration and VFR do not impose those clip limits.
- Actual full Cooper Hewitt input produces the selected 80-frame clip, source,
  mask and 49-point mesh. Model preparation took 13.93 seconds after decoding.
  Browser upload/model/edit/save/reopen/export retains all 80 frames. Cloth
  completes the same path with all 64 frames and passes the existing design
  pixel checks. Reference-frame and time-origin handling are exercised.
- Bounded hidden-point interpolation follows affine motion coordinates.
  Seven actual saved track sets pass the existing geometry checks; trusted
  observations remain exact. Current cloth/paper256 overall errors are
  3.368/2.367 px. Hidden-point accuracy and transition movement have explicit
  tradeoffs documented in docs/validation.md and docs/project-format.md.
- Thirty-three Python tests pass, including actual clip conversion and the
  saved real-tracker regression. Twenty frontend checks pass with real decoded
  masks. Actual upload limits, concurrent rejection and serial completion pass.
- Browser and standalone builds pass. All three standalone template workflows
  pass save/reopen/export with zero HTTP requests and page errors. Independent
  cloth/paper decoding retains every frame and passes design-change checks.
- Original templates, a real 34-second garment walkthrough, complete exported
  videos, source attribution and editable projects remain available. Project
  saves retain SOURCE.txt, and exported video includes its notice in metadata.
- GitHub-hosted CI run 46871791629 has passed CPU geometry/media/clip conversion, actual template decoding,
  project/mask checks and both builds. Actual model inference and browser
  encoding use the separate local checks described in docs/validation.md.

The environment is Windows, Python 3.12.13, Node 24.18.0, PyTorch 2.9.1+cu128,
and RTX 5090 Laptop GPU with 24,463 MiB VRAM. Model weights total about 2.72 GB.
Models, media and intermediate evidence stay in ignored .cache. A prior fresh
Python/frontend environment reproduced the documented installation on this
same machine; other-machine compatibility remains unverified.

## Limits and adoption evidence

The new authored garment text changes 346/337/179 eligible pixels at the three
samples and does not pass the existing 500-pixel minimum. Media completeness
and persistence pass independently. Garment hidden-point accuracy lacks point
annotations; broad clothing quality and pixel-level segmentation accuracy remain
unverified. The earlier small white marker also has its documented partially
occluded sample below that criterion. No threshold changed or visual review was
added in this round.

GitHub traffic for 18 November–1 December shows 12 views / 1 unique and 46 clones /
19 unique, all on 20 November. Development and delivery checks overlap those counts. Attachment
downloads also include internal checks. These figures establish neither external
task completion nor adoption. The latest observed stars, forks and issues are
zero. No community announcement or direct outreach was sent. An optional GitHub
issue form accepts actual use reports; the product submits no feedback itself.

Next: address concrete incoming use evidence. Engineering checks, publication,
external task completion, repeat use, integration and impact are separate states.
External adoption and release-day impact remain unverified; the overall goal
remains active.
