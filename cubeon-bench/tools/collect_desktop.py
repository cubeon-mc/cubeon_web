#!/usr/bin/env python3
"""Give Bench installers stable download names and generate SHA-256 checksums."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

DESKTOP = Path(__file__).resolve().parents[1] / 'desktop'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform', choices=('linux', 'windows'), required=True)
    parser.add_argument('--bundle-dir', type=Path, default=DESKTOP / 'src-tauri/target/release/bundle')
    args = parser.parse_args()
    version = json.loads((DESKTOP / 'package.json').read_text())['version']
    output = DESKTOP / 'release'
    output.mkdir(exist_ok=True)
    formats = {'windows': [('nsis/*.exe', 'windows-x64-setup.exe')],
               'linux': [('appimage/*.AppImage', 'linux-x86_64.AppImage'), ('deb/*_amd64.deb', 'linux-amd64.deb')]}
    checksums = []
    for pattern, suffix in formats[args.platform]:
        matches = list(args.bundle_dir.glob(pattern))
        if len(matches) != 1:
            raise SystemExit(f'Expected one {pattern} installer, found {len(matches)} in {args.bundle_dir}')
        target = output / f'Cubeon-Bench-{version}-{suffix}'
        shutil.copy2(matches[0], target)
        checksums.append(f'{hashlib.sha256(target.read_bytes()).hexdigest()}  {target.name}')
        print(target)
    (output / f'SHA256SUMS-{args.platform}.txt').write_text('\n'.join(checksums) + '\n')


if __name__ == '__main__':
    main()
