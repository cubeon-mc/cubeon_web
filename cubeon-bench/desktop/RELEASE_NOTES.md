Cubeon Bench is now available as a desktop app for Linux and Windows.

- The full texture, skin, animation, and resource-pack editor works offline.
- Choose a project folder on first launch. Projects autosave in `.cubeon-bench` inside that folder.
- Export PNGs, resource-pack ZIPs, and workspace backups through the native Save dialog.
- Move browser projects with **Settings → Backups → Download workspace backup**, then restore the backup in the desktop app.

Windows: download `windows-x64-setup.exe` and run setup. WebView2 is installed if needed.
Linux: make the AppImage executable and open it, or install the .deb using your package manager. AppImage requires FUSE 2 or extraction support. The .deb requires WebKitGTK 4.1.

These initial builds are unsigned. SHA-256 checksums are included in `SHA256SUMS.txt`.
