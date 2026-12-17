# Cubeon Bench desktop

The desktop app wraps the existing Cubeon Bench HTML, CSS, and JavaScript in a
Tauri window. The editor source remains shared with the website.

## Choose project storage

On first launch, Cubeon Bench asks you to choose a project folder. The folder
picker starts at `/home/fuckarch/Ylet_Productions/products` on this machine and
remembers your selection. Project state and imported pack files are saved in a
`.cubeon-bench` subfolder inside the selected directory.

Use **Settings → Workspace → Project folder** to change locations. Choosing an
empty folder copies the current workspace there and keeps the old copy. Choosing
a folder that already has a Cubeon Bench workspace opens that workspace without
overwriting either copy. Browser projects remain in the browser; use **Settings →
Backups** to export a `.cubeon.zip` and restore it in the desktop app.

## Run and build

From this directory:

```sh
npm install
npm run dev
npm run build
```

The development command serves the existing site files from
`../tools/serve.py`. The production command stages those same files under
`target/cubeon-bench-desktop` before Tauri packages them. A Rust toolchain and
Tauri's platform build dependencies are required; Linux builds need the WebKitGTK
4.1 development package.
