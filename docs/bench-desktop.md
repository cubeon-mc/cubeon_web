# Cubeon Bench desktop delivery

Completed December 17, 2026. All implementation changes are confined to Bench,
its website discovery checks/sitemap, and a dedicated Bench release workflow.
Cubeon Launcher sources and delivery routes were not changed.

## Delivered

- Linux AppImage and Debian package; Windows NSIS setup, version 0.1.0.
- Branded NSIS sidebar/header artwork, installer icon and Cubeon Bench welcome
  and finish copy.
- Shared editor staged into Bench's own `dist` folder; opens the workspace.
- Platform icons derived from Bench's existing supplied artwork.
- On first launch the app opens to the Cubeon Bench welcome screen with a
  Choose folder button instead of immediately showing a native folder picker.
  Documents-based folder picker, remembered project folder, in-app folder
  confirmation, native Save dialogs for exports/backups.
- Bundled desktop offline mode without browser PWA installation or analytics.
- `/cubeon-bench/downloads`, with Windows/Linux choices, setup instructions,
  browser-workspace migration, direct release download links, and metadata.
- Landing announcement, dismissible workspace announcement, editor download
  link, and settings download link. Promotions are hidden inside desktop.
- Matching changes in the local standalone `../cubeon_bench` copy.
- Dedicated Linux/Windows CI and Bench-only tagged releases with checksums.

## Verification

- Linux release build: AppImage and `.deb` generated successfully.
- Windows x86_64 GNU cross-build: NSIS setup generated successfully; validated
  executable sections/imports and `7z t` installer contents, including
  `WebView2Loader.dll`. Windows execution was not tested on a Windows host.
- Final Linux binary launched in Xvfb; separately exercised first-run folder
  picker and confirmed the chosen folder was persisted.
- Four Rust tests passed: complete atomic replacement, workspace copying with
  original preserved, opening existing workspaces, and asset path validation.
- Full existing editor Playwright suite passed: edits/layers/animation,
  PNG and pack ZIP export, backup/restore, offline reload, keyboard, mobile,
  image import, and logout/save failure handling.
- Existing landing browser suite passed, including mobile/offline navigation.
- `test_desktop_browser.py` passed at 1440px and 390px: installer links,
  announcement dismissal, desktop folder settings, no desktop service-worker
  requests, and native export success/cancel/failure using a simulated bridge.
- Entry/service-worker route tests, desktop contracts, all 15 website SEO
  tests, and `git diff --check` passed.
- Installers copied to `cubeon-bench/desktop/release/` and standalone
  `../cubeon_bench/desktop/release/`; SHA-256 digests verified after copying.

## Release status

Builds are local and unsigned; the Windows installer has not been run on a
Windows machine. Local Linux artifacts were built on Arch, so they are useful
for testing here; use the committed Ubuntu 22.04 CI job for broadly compatible
public Linux releases. The Windows CI job builds natively with MSVC.

No commit, push, public release, or website deployment was performed. Publishing
a matching `bench-v0.1.0` tag runs both platform builds, then creates the public
Bench release only after both jobs pass. Manual workflow runs produce artifacts
without publishing. The download page links directly to the published release
assets, so downloads never depend on the rate-limited GitHub API. See
`cubeon-bench/desktop/README.md` for commands.

Build outputs were moved to `/tmp/cubeon-bench-build-target` after local home
filesystem writes stalled. The final builds used an isolated source copy at
`/tmp/cubeon-bench-final-source`; byte comparisons confirmed that its shipped
sources match the working repository. The final installers are copied back to
the persistent release folders above.
