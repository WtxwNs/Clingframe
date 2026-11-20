# Clingframe

Decision date: 20 November 2026. This document defines the product being built. Product quality, independent adoption and launch impact remain unverified.

Clingframe turns a surface in a real video into a reusable creative template. A creator prepares the surface once; another person opens the template in a browser, places their own artwork or text, and exports a video with the original movement and foreground occlusion.

The initial direct users are independent video creators, merchandise designers and small brands making several versions of the same footage. Their recurring task is to put a design onto moving clothing, packaging, props or a physical display while keeping the design editable. One source clip can become a collection of product variants or a template that other creators adapt.

## The complete product promise

For a creator adapting their own footage, Clingframe provides a local workflow from video and artwork to a reusable surface template and exported video. The template retains surface deformation, visibility and separate creative layers. Subsequent artwork changes reuse the prepared motion. Template recipients can compose and replay without running the tracking models.

The engineering contribution is the reusable surface representation and its complete authoring, correction, sharing and rendering workflow. Existing tracking, segmentation and numerical libraries supply mature components. A surface package must preserve reference coordinates, the temporal mesh, confidence, foreground occlusion, asset placement and independent layers consistently across the local processor and browser renderer. Unsupported or unreliable motion must produce an actionable failure.

The same mechanism supports shirt artwork, moving product labels and graphics attached to props or walls. These uses share surface coordinates and visibility; they do not require separate task-specific systems.

## Evidence and current alternatives

Sources below were inspected on 20 November 2026. Repository capabilities are attributed to their maintainers and were not independently benchmarked during selection.

| Source | Established capability or user task | Product implication |
| --- | --- | --- |
| [PlateTrack README](https://raw.githubusercontent.com/edgarciavfx/comfyui-platetrack/master/README.md) | ComfyUI nodes provide planar tracking, corner-pin inserts, stabilization, deformation-aware grid mask propagation and an embedded track-correction interface. | A planar insert or mask propagation interface alone provides insufficient differentiation. |
| [PlateLock README](https://raw.githubusercontent.com/OpenSourceFilms/opensourcefilms-platelock/main/README.md) | Point tracks, robust mesh fitting, temporal refinement, occlusion handling and STMap export support VFX registration and Nuke workflows. Its authors identify their own code as MIT. | Reuse applicable numerical components after source-level license review. Track-to-mesh conversion is established prior work. A portable, independently editable browser template is the product capability to establish. |
| [sam-ui README](https://raw.githubusercontent.com/VolksRat71/sam-ui/main/README.md) | Object masking, corrections, cached tracks, browser inference and After Effects exports already form an accessible roto product. | The promised output must contain editable graphics attached to moving surfaces and a finished composition. |
| [Mocha Pro](https://borisfx.com/products/mocha-pro/) | The 2026.5 product offers learned point tracking inside PowerMesh, deformation, occlusion, inserts and professional exports. Its processing is local. | This is a strong commercial substitute. Clingframe's prospective advantage is a directly reusable open template and a complete browser creation path; tracking superiority is unproven. |
| [Blender plane tracking](https://docs.blender.org/manual/en/5.0/movie_clip/tracking/clip/editing/track.html) | The documented plane tracker uses at least four tracked points on a planar surface and projects an image using Plane Track Deform. | Blender supplies a free route for planar inserts. Deformable surfaces require additional surface modelling, motion and compositing work. |
| [User request: moving flag](https://www.reddit.com/r/davinciresolve/comments/1vp7vkl/trying_to_add_transparent_png_to_video_of_flag/) | A user requested a graphic on a strongly deforming flag and reported trouble with Resolve Surface Tracker. The discussion addresses missing texture and alternative workflows. Search metadata dates the post to 15 August 2026. | Surface appearance and deformation limit reliability. This is an independent user task, without establishing that Clingframe will solve that particular footage. |
| [User request: jersey effect](https://www.reddit.com/r/davinciresolve/comments/1wbvt0c/vfx_help_in_resolve/) | A creator coming from Final Cut Pro wanted a jersey graphic effect and described the required workflow as complex. Replies explain surface tracking and free planar/displacement workflows. | Accessibility matters alongside geometric quality. The source's cached relative dates disagree, so its exact publication date is unverified. |

The discussions establish recurring creative tasks and workflow friction. They do not establish the size of an addressable audience, willingness to adopt Clingframe or any expected star count. Recent social exposure and launch-day adoption remain separate questions.

## Available components and distribution

[TAPNext++](https://raw.githubusercontent.com/google-deepmind/tapnet/main/tapnet/tapnextpp/votsp2026/README.md), documented as a CVPR 2026 model, supplies causal point tracking and visibility. The [official TAP repository](https://raw.githubusercontent.com/google-deepmind/tapnet/main/README.md) explicitly licenses its software and listed pretrained TAPIR, BootsTAPIR, TAPNext and TAPNext++ checkpoints under Apache-2.0. The model provides a current component for tracking through appearance changes and occlusion; its published performance is an upstream claim.

[SAM2.1](https://raw.githubusercontent.com/facebookresearch/sam2/main/README.md) provides point-prompted video segmentation and independent per-object inference. Its official README explicitly licenses the model checkpoints, model code and demo code under Apache-2.0. SAM2.1 is a mature component, released in September 2024. Additional library notices and any reused source files retain their own licenses.

The selected implementation uses TAPNext++ and SAM2.1 with NumPy, SciPy and OpenCV. Model preparation and full-resolution rendering must fit the actual available GPU. The reported 24 GB laptop GPU is an engineering resource; throughput and peak memory for Clingframe require measurement. Sequential model execution and reusable motion data avoid requiring model inference for every artwork variation.

## A sixty-second demonstration

1. Show a real short clip of a person wearing a textured shirt, including a hand passing in front.
2. Select the shirt surface, import original artwork, and place it on the reference frame.
3. Show the completed clip with deformation and hand occlusion. Disclose the actual preparation time.
4. Replace the artwork and change its text or colour while reusing the prepared surface.
5. Open the saved template in a browser without a tracking service, customize it again, and export the result.

The demonstration succeeds when someone can recognize their own creative task and reproduce it with their own assets. The prepared template is also the shareable artifact.

## Acceptance and risks

The core experiment must produce a real registered video and a reloadable template from real footage. Check trajectory agreement against available annotations, mesh orientation, visible-region coverage, occluder exclusion, consistent placement between preparation and browser rendering, and unchanged motion when the artwork is replaced. Mathematical tests use explicitly identified geometry and pixel inputs. They provide evidence about geometry and compositing; they do not substitute for footage quality or user adoption.

Three conditions can defeat the product promise: unreliable deformation on ordinary footage, foreground occlusion that damages the design, or a preparation workflow that still requires extensive professional intervention. Low-texture cloth, severe blur, self-occlusion and surfaces turning away are material technical risks. A model confidence value alone cannot certify a valid surface. The implementation must check its geometry and report insufficient trustworthy observations.

Clingframe is a working name. An exact-name search on the decision date found no obvious software project conflict; trademark clearance has not been performed.
