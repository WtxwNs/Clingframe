# Clingframe 0.1.0 alpha.2

Prepare a video's surface motion once, then share an editable template that
another person can customize and export in a browser without model inference.

This release adds a garment panel-marker example from a real Cooper Hewitt
folding demonstration. Editable text follows a raised panel and becomes
covered by fingers. The source clip, model selections, portable template and
full video result are included. A 33.72-second recording shows actual editing,
playback, saving/reopening, source-credit viewing and complete export.

[Open the online editor](https://wtxwns.github.io/Clingframe/) in a current desktop
Chrome or Edge, or download **Clingframe.html** for offline use.
Choose **Try garment marker**, change its text and export. The file includes
the application, three real templates, sample artwork and full license notices.
Editing prepared templates works directly from the file without a server,
model downloads or network requests.

**Source credit** displays an included `SOURCE.txt` and downloads its original
bytes. Project saves retain the notice, and video exports include it in comment
metadata. Keep the credit with published compositions: destination services can
remove video metadata. The garment footage is CC BY 3.0; its source, license and
changes are documented in [the input record](inputs.md).

The garment workflow retained all 80 frames at 960 × 540 and their original
timestamps. Actual exported MP4 metadata contained the full source notice.
Cloth and paper save/reopen/export checks also passed with all 64 frames each.
The real garment recording and its reusable project are in [media](media/README.md).

The garment's small white marker falls below the generic 500-pixel design-change
criterion at one partly occluded sample. That check remains unpassed. An
independent agent inspected all 80 frames and found no obvious sudden transfer
of the marker onto a hand. Fine drift, pixel-level mask accuracy, broad clothing
quality and independent user adoption remain unverified. See the complete
[validation record](validation.md).

The release also provides a static hosting ZIP and a Python wheel. New-footage
preparation uses separately installed dependencies and model weights; the
[authoring guide](authoring.md) documents the tested Windows / RTX 5090 Laptop
environment, downloads and resource measurements. Use one continuous shot.
Blur, weak texture, large folds and surfaces turning away can require correction
or prevent preparation. Browser editing requires WebGL 2 and WebCodecs.

The online editor is published through GitHub Pages from prebuilt static files.
Its actual HTTPS garment workflow passed editing, saving/reopening and complete
export. The project's GitHub-hosted CI checks remain unavailable; local checks
and independent reproduction are recorded in the repository.

Clingframe source is Apache-2.0. Model code, weights, footage and dependencies
keep their own licenses. Bundled notices include Mediabunny's MPL-2.0 license
and source location.
