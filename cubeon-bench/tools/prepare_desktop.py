#!/usr/bin/env python3
"""Stage Cubeon Bench's existing static files for the Tauri desktop shell."""
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "target" / "cubeon-bench-desktop"


def main() -> None:
    if OUTPUT != ROOT / "target" / "cubeon-bench-desktop":
        raise RuntimeError("Refusing to stage desktop assets outside the build target.")
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    app = OUTPUT / "cubeon-bench"
    shutil.copytree(
        SOURCE,
        app,
        ignore=shutil.ignore_patterns("README.md", "tools", "desktop", "__pycache__"),
    )
    for page in ("index.html", "landing.html", "workspace.html"):
        path = app / page
        html = path.read_text(encoding="utf-8")
        html = re.sub(
            r'<script>if\("serviceWorker" in navigator&&.*?navigator\.serviceWorker\.register\("sw\.js".*?</script>',
            "",
            html,
            flags=re.DOTALL,
        )
        html = re.sub(r'<link rel="manifest" href="manifest\.webmanifest">', "", html)
        html = re.sub(r'<script>window\.va = window\.va \|\| function \(\) \{.*?</script>', "", html)
        html = html.replace('<script defer src="/_vercel/insights/script.js"></script>', "")
        path.write_text(html, encoding="utf-8")
    (OUTPUT / "index.html").write_text(
        "<!doctype html><html lang=\"en\"><meta charset=\"utf-8\">"
        "<meta http-equiv=\"refresh\" content=\"0;url=/cubeon-bench/\">"
        "<title>Cubeon Bench</title><script>location.replace('/cubeon-bench/')</script>"
        "<a href=\"/cubeon-bench/\">Open Cubeon Bench</a></html>\n",
        encoding="utf-8",
    )
    print(f"Staged Cubeon Bench desktop assets in {OUTPUT}")


if __name__ == "__main__":
    main()
