#!/bin/bash
set -e


# Usage: ./scripts/publish-flathub.sh <path-to-flathub-fork>
# Example: ./scripts/publish-flathub.sh ../flathub

FLATHUB_DIR="$1"
MANIFEST_SRC="flatpak/io.github.IshuSinghSE.aurynk.yml"
MANIFEST_DEST="$FLATHUB_DIR/io.github.IshuSinghSE.aurynk.yml"

if [ -z "$FLATHUB_DIR" ]; then
    echo "Usage: $0 <path-to-flathub-fork>"
    exit 1
fi


if [ ! -d "$FLATHUB_DIR" ]; then
    echo "Destination directory '$FLATHUB_DIR' does not exist"
    exit 1
fi

trap 'rm -f /tmp/aurynk.tar.gz' EXIT

# Get version from pyproject.toml
VERSION=$(python3 - <<'PY'
import tomllib
from pathlib import Path

with Path('pyproject.toml').open('rb') as fp:
    data = tomllib.load(fp)

print(data['project']['version'])
PY
)
echo "🚀 Preparing Flathub release for version v$VERSION..."
echo "Detected version: $VERSION"

# 1. Calculate SHA256 of the release tarball
TARBALL_URL="https://github.com/IshuSinghSE/aurynk/archive/refs/tags/v$VERSION.tar.gz"
echo "📥 Downloading tarball to calculate SHA256..."
wget -q -O /tmp/aurynk.tar.gz "$TARBALL_URL"
SHA256=$(sha256sum /tmp/aurynk.tar.gz | awk '{print $1}')
echo "✅ SHA256: $SHA256"

# The Python dependency list has to match the manifest
cp "$(dirname "$MANIFEST_SRC")/python-dependencies.json" "$(dirname "$MANIFEST_DEST")/"

# The manifest refers to this patch, so it has to travel with it
mkdir -p "$(dirname "$MANIFEST_DEST")/patches"
cp "$(dirname "$MANIFEST_SRC")/patches/scrcpy-notch.patch" "$(dirname "$MANIFEST_DEST")/patches/"

# The icon helper is built from these two files
mkdir -p "$(dirname "$MANIFEST_DEST")/device-helper"
cp device-helper/AppIcons.java device-helper/build.sh "$(dirname "$MANIFEST_DEST")/device-helper/"

# 2. Perform the transformation
echo "🔄 Transforming manifest..."

# Use python helper to parse and transform the YAML structure
python3 -c "
import sys

src_file = '$MANIFEST_SRC'
dest_file = '$MANIFEST_DEST'

version = 'v$VERSION'
tarball_url = '$TARBALL_URL'
sha256 = '$SHA256'

with open(src_file, 'r') as f:
    lines = f.readlines()

output = []

# Definitions
ayatana_modules = {'intltool', 'libdbusmenu', 'ayatana-ido', 'libayatana-indicator', 'libayatana-appindicator','scrcpy-source'}
shared_ayatana_block = [
    '  # Use flathub shared-modules for Ayatana AppIndicator\n',
    '  - shared-modules/libayatana-appindicator/libayatana-appindicator-gtk3.json\n',
    '\n'
]
scrcpy_block = [
    '  # scrcpy - hybrid build: native client + prebuilt server\n',
    '  - name: scrcpy\n',
    '    buildsystem: meson\n',
    '    config-opts:\n',
    '      - -Dprebuilt_server=scrcpy-server\n',
    '      - -Dcompile_server=true\n',
    '      - -Db_lto=true\n',
    '      - -Dbuildtype=release\n',
    '    sources:\n',
    '      - type: archive\n',
    '        url: https://github.com/Genymobile/scrcpy/archive/refs/tags/v5.2.tar.gz\n',
    '        sha256: c920f5d70b2eec242cf8f227e68ad01a8e75e2e7328ee579940d937986f2ff34\n',
    '      - type: file\n',
    '        url: https://github.com/Genymobile/scrcpy/releases/download/v5.2/scrcpy-server-v5.2\n',
    '        sha256: 24c077cb675b72adfa759e9d46a561585201a999fba172e196de85c71aae7e56\n',
    '        dest-filename: scrcpy-server\n',
    '      - type: patch\n',
    '        path: patches/scrcpy-notch.patch\n',
    '\n'
]
aurynk_block = [
    '  # Main application\n',
    '  - name: aurynk\n',
    '    buildsystem: meson\n',
    '    sources:\n',
    '      - type: archive\n',
    f'        url: {tarball_url}\n',
    f'        sha256: {sha256}\n',
    f'        strip-components: 1\n'
]

ayatana_replaced = False

i = 0
while i < len(lines):
    line = lines[i]
    stripped = line.strip()
    
    # Remove specific comment
    if stripped == '# Build Ayatana stack manually since CI clone skips submodules':
        i += 1
        continue

    # Check for module start
    if stripped.startswith('- name:'):
        name = stripped.split(':')[1].strip()
        
        if name in ayatana_modules:
            if not ayatana_replaced:
                output.extend(shared_ayatana_block)
                ayatana_replaced = True
            # Skip this module
            indent = len(line) - len(line.lstrip())
            i += 1
            while i < len(lines):
                next_line = lines[i]
                next_indent = len(next_line) - len(next_line.lstrip())
                # End of module is when we hit a line with same indent starting with '-' or lower indent
                if next_line.strip() and next_indent <= indent:
                     if next_indent < indent or next_line.strip().startswith('-'):
                         break
                i += 1
            continue
            
        elif name == 'scrcpy':
            output.extend(scrcpy_block)
            indent = len(line) - len(line.lstrip())
            i += 1
            while i < len(lines):
                next_line = lines[i]
                next_indent = len(next_line) - len(next_line.lstrip())
                if next_line.strip() and next_indent <= indent:
                     if next_indent < indent or next_line.strip().startswith('-'):
                         break
                i += 1
            continue

        elif name == 'aurynk':
            output.extend(aurynk_block)
            indent = len(line) - len(line.lstrip())
            i += 1
            while i < len(lines):
                next_line = lines[i]
                next_indent = len(next_line) - len(next_line.lstrip())
                if next_line.strip() and next_indent <= indent:
                     if next_indent < indent or next_line.strip().startswith('-'):
                         break
                i += 1
            continue

    output.append(line)
    i += 1

with open(dest_file, 'w') as f:
    if output and not output[-1].endswith('\n'):
        output[-1] += '\n'
    f.writelines(output)
"

sed "s|path: ../device-helper/|path: device-helper/|" "$MANIFEST_DEST" > "$MANIFEST_DEST.tmp" && mv "$MANIFEST_DEST.tmp" "$MANIFEST_DEST"
echo "✅ Manifest created at $MANIFEST_DEST"
echo "   Now go to $FLATHUB_DIR, commit, and push!"