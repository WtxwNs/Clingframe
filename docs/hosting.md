# Publish the browser editor

The editor's deployment address is [https://wtxwns.github.io/Clingframe/](https://wtxwns.github.io/Clingframe/).
On 2 December 2026, the repository is private and this address returns HTTP 404.
Local source builds and the standalone release remain available to repository
members. The deployment serves the browser application and three templates. New
footage uses the separately installed local author service. The hosted editor
shows those setup instructions and keeps source upload disabled.

## GitHub Pages

Configure Pages to use the `gh-pages` branch, with `/` as its publishing directory.
The branch contains the complete `web/dist` output and `.nojekyll`. Build locally
from reviewed source, then publish those static files. GitHub documents this
[prebuilt branch publishing method](https://github.blog/changelog/2024-07-08-pages-legacy-worker-sunset/).
The application uses relative asset URLs and supports the repository subpath.

For maintainers with write access, these PowerShell commands prepare a new
deployment directory under the ignored `.cache` folder:

```powershell
npm --prefix web ci
npm --prefix web run build
git clone --single-branch --branch gh-pages https://github.com/WtxwNs/Clingframe.git .cache/pages-publish
Copy-Item -Path web/dist/* -Destination .cache/pages-publish -Recurse -Force
Copy-Item -LiteralPath web/dist/.nojekyll -Destination .cache/pages-publish/.nojekyll -Force
git -C .cache/pages-publish add -- .
git -C .cache/pages-publish diff --cached --stat
git -C .cache/pages-publish commit -m "Publish browser editor"
git -C .cache/pages-publish push origin gh-pages
```

Use the configured maintainer Git identity. For subsequent deployments, reuse
the directory after `git -C .cache/pages-publish pull --ff-only`; repeat the build,
copy, review, commit and push steps. The `.nojekyll` file is included in the
source public directory and copied by Vite. Existing release attachments retain
their tagged versions.

Confirm the Pages build reports `built`, then open the published HTTPS URL and
complete a real template edit, save/reopen and video export. Inspect the exported
video and source credit. The recorded public-host check is in
[validation.md](validation.md#public-https-editor).

The project CI workflow checks source and builds independently of this publishing
branch. GitHub-hosted checks and both browser builds passed in
[run 44785572068, attempt 2](https://github.com/WtxwNs/Clingframe/actions/runs/44785572068/attempts/2).
Pages availability requires a separately enabled deployment.
