Cubeon Bench is now available as a desktop app for Linux and Windows.

- The full texture, skin, animation, and resource-pack editor works offline.
- On first launch, Cubeon Bench opens to its welcome screen with a **Choose folder** button. Projects autosave in `.cubeon-bench` inside the folder you choose.
- Export PNGs, resource-pack ZIPs, and workspace backups through the native Save dialog.
- Move browser projects with **Settings → Backups → Download workspace backup**, then restore the backup in the desktop app.

Windows setup now uses Cubeon Bench branding, a custom sidebar and header, the app icon, and clearer welcome and finish screens. Folder selection uses an in-app confirmation dialog, and the installer automatically applies the Wine WebView2 rendering/cursor workaround when run under Wine.

Windows: download `windows-x64-setup.exe` and run setup. WebView2 is installed if needed.
Linux: make the AppImage executable and open it, or install the .deb using your package manager. AppImage needs FUSE 2 or extraction support. The .deb requires WebKitGTK 4.1.

These initial builds are unsigned. SHA-256 checksums are included in `SHA256SUMS.txt`.
