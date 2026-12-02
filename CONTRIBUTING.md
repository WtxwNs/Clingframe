# Contributing

Clingframe accepts reproducible fixes, clearly licensed footage, useful templates
and integrations with the project format. Describe the task and the observable
result your change makes possible.

## Run the relevant checks

Install the Python environment using [authoring.md](docs/authoring.md). To run
input acquisition and real HTTP checks, install the declared development extras:

```powershell
$env:SAM2_BUILD_CUDA = '0'
uv pip install --python .venv/Scripts/python.exe --no-build-isolation -e '.[dev]'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
npm --prefix web ci
npm --prefix web test
npm --prefix web run build
```

The [browser guide](web/README.md#check) documents the actual Chromium workflow
and independent exported-video decoding. Use those checks when changing media,
rendering, project persistence or editor interactions. A successful download
alone does not establish a valid export.

The CI workflow runs CPU geometry/media checks, template decoding, editable
project checks and both browser builds on GitHub-hosted Ubuntu. These checks
passed in [run 44785572068, attempt 2](https://github.com/WtxwNs/Clingframe/actions/runs/44785572068/attempts/2).
Model inference and actual browser codec checks have separate hardware
requirements and recorded commands; the CI workflow does not run those paths.

## Report a problem

Include the command or UI steps, OS/browser, exact error, input frame rate and
dimensions, and the expected output. Provide a short permitted clip or template
when possible. State whether the problem occurs during preparation, editing,
saving, reopening or export. A minimal real reproduction is more useful than a
large unshareable project.

Keep working media, models and intermediate outputs under `.cache/`. Do not
commit model weights, credentials or other people's files without distribution
rights. Credit the source, license and transformations of contributed media.

## Change the format carefully

The portable package is documented in [project-format.md](docs/project-format.md).
Preserve source motion and correction metadata so reopening does not apply an
edit twice. Changes to stored data need an explicit version and a clear reader
behavior. Surface coordinates, masks and video timestamps must use the same
frame index.

Contributions to Clingframe's own files use Apache-2.0. Retain third-party license
notices and identify any copied or modified upstream code.
