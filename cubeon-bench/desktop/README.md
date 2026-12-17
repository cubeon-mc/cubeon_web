# Cubeon Bench desktop

The Linux and Windows app uses the same editor source as the website, packaged
with Tauri 2. The packaged editor, textures, fonts, and 3D preview work offline.

## Project storage and exports

On first launch, Cubeon Bench opens to its welcome screen with a **Choose
folder** button. The picker starts in Documents and remembers the chosen
folder. Projects and imported pack files are saved in a `.cubeon-bench`
subfolder inside it. Use **Settings → Workspace → Project folder** to change
locations. Choosing an empty folder copies the current workspace there; choosing
a folder with an existing Bench workspace opens it. The old copy stays intact.

Browser projects remain in the browser. Use **Settings → Backups** to download a
`.cubeon.zip` and restore it in desktop. PNGs, resource packs, and backups use the
native Save dialog. Canceling an export leaves the project unchanged.

## Development and builds

Install Node.js, Python 3 (available as `python`), stable Rust and the platform
build dependencies. Linux needs WebKitGTK 4.1, GTK 3, librsvg and patchelf. Windows
needs the Visual Studio C++ build tools and WebView2.

From `cubeon-bench/desktop`:

```sh
npm ci
npm run dev
npm run build:linux     # Linux host: .deb and .AppImage
npm run build:windows   # Windows host: NSIS .exe installer
```

`tools/prepare_desktop.py` stages shared static files in `cubeon-bench/dist` and
removes website analytics and service-worker registration. The desktop window
opens the packaged `cubeon-bench/workspace.html`. Native drag/drop is disabled
so the editor's existing HTML file-drop import works.

Installers are written under `desktop/src-tauri/target/release/bundle`. The
Windows NSIS installer uses the Cubeon Bench sidebar and header artwork in
`desktop/src-tauri/nsis/` (regenerate with `python tools/make_installer_assets.py`)
with `installer-hooks.nsh` supplying the welcome and finish text, plus the app
icon. Collect stable public filenames and SHA-256 checksums with:

```sh
python ../tools/collect_desktop.py --platform linux
# On Windows use --platform windows.
```

## Releases

`.github/workflows/bench-desktop.yml` builds on Ubuntu 22.04 and Windows, runs
contract checks, and uploads installers as workflow artifacts. Manual workflow
runs build artifacts without publishing. Pushing a `bench-v0.1.0` tag builds both
platforms and publishes the dedicated Bench release after both builds succeed.
Keep the tag, Cargo/package/Tauri versions, and `js/desktop-download.js` release
version together when releasing a new version. First releases are unsigned.

The public `/cubeon-bench/downloads` page links directly to the published
release assets, with no GitHub API request at browse time. Linux filenames are
`Cubeon-Bench-0.1.0-linux-x86_64.AppImage` and
`Cubeon-Bench-0.1.0-linux-amd64.deb`; Windows uses
`Cubeon-Bench-0.1.0-windows-x64-setup.exe`. Public release notes are in
`RELEASE_NOTES.md`.

Run checks from `cubeon-bench`:

```sh
node tools/test_entry.mjs
node tools/test_desktop.mjs
cargo test --release --manifest-path desktop/src-tauri/Cargo.toml
python tools/test_desktop_browser.py
```
