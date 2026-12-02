# Clingframe 0.1.0 alpha.3

Choose a shot from your original video, prepare its surface motion locally,
and share a template that another person can customize in a browser.

The local studio accepts original videos up to 512 MB. Preview a continuous
shot, set its start/end, resolution and frame rate, and select **Apply clip**.
The interface shows the frame count and decoded memory before conversion.
Then choose a reference frame, surface corners and optional mask points.
Prepared clips support up to 30 seconds and 2 GiB decoded RGB.

Conversion handles variable frame rate, quarter-turn display rotation and
mono/stereo audio timing through FFmpeg. Native original-file preview needs
a supported codec and a zero-origin video timeline; unavailable previews are
explained, with relative numeric clip selection available. Applied clips use
a zero-origin H.264 timeline. Audio becomes 48 kHz AAC.

Hidden surface points follow the overall motion through affine-coordinate
interpolation. Trusted observations remain exact. Actual saved tracks from
seven model/input paths satisfy the existing geometry checks. Hidden-point
accuracy and visibility-transition movement have measured tradeoffs in the
[validation record](validation.md#motion-error-and-scope).

The full 40.57-second licensed garment source completed upload, selected-clip
conversion, model preparation, editing, save/reopen and 80-frame export. The
cloth path completed the same workflow with all 64 frames. The authored garment's
small text remains below the existing 500-pixel design-change criterion at the
three checked samples; cloth passes it. Media completeness and timestamps pass
for both. [Exact results and reproduction](validation.md#original-video-clip-authoring).

[Open the online editor](https://wtxwns.github.io/Clingframe/) in current desktop
Chrome or Edge to edit the three included templates. Download **Clingframe.html**
for a single-file editor with those templates, artwork and license notices.
Actual offline edit/save/reopen/export checks produce zero HTTP requests.
The existing [34-second walkthrough](media/README.md) demonstrates template
editing and export; original-video preparation requires the local service.

Downloads also include a static hosting ZIP and Python wheel. See the
[authoring guide](authoring.md) for dependencies, about 2.72 GB of model weights,
the tested Windows / NVIDIA CUDA environment and input limits. Browser editing
requires WebGL 2 and WebCodecs. Weak texture, blur and large folds can prevent
preparation or require correction. External adoption remains unverified.

Clingframe source is Apache-2.0. Models, dependencies and footage retain their
own licenses. Source credit stays in saved projects and exported video metadata;
keep the downloaded notice with shared compositions. The local FFmpeg executable
is installed separately through imageio-ffmpeg. [Third-party notices](../THIRD_PARTY.md).
