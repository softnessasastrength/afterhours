#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="$(realpath -m "${1:-$ROOT/dist/deb}")"
VERSION="$(python3 -c "import pathlib,re; print(re.search(r'^version = \"([^\"]+)\"', pathlib.Path('$ROOT/pyproject.toml').read_text(), re.M).group(1))")"
ARCH="$(dpkg --print-architecture)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$OUT" "$TMP/pkg/DEBIAN"
python3 -m PyInstaller --noconfirm --clean --onedir --name afterhours \
  --paths "$ROOT/src" --distpath "$TMP/dist" --workpath "$TMP/build" \
  --specpath "$TMP" "$ROOT/packaging/launcher.py"
PKG="$TMP/pkg"
mkdir -p "$PKG/opt" "$PKG/usr/bin" "$PKG/usr/share/applications" \
  "$PKG/usr/share/icons/hicolor/scalable/apps" "$PKG/usr/share/doc/afterhours"
mv "$TMP/dist/afterhours" "$PKG/opt/afterhours"
cat > "$PKG/usr/bin/afterhours" <<'WRAPPER'
#!/bin/sh
exec /opt/afterhours/afterhours "$@"
WRAPPER
chmod 755 "$PKG/usr/bin/afterhours"
cp "$ROOT/packaging/afterhours.desktop" "$PKG/usr/share/applications/"
cp "$ROOT/packaging/afterhours.svg" "$PKG/usr/share/icons/hicolor/scalable/apps/"
cp "$ROOT/LICENSE" "$PKG/usr/share/doc/afterhours/copyright"
cat > "$PKG/DEBIAN/control" <<CONTROL
Package: afterhours
Version: $VERSION
Section: sound
Priority: optional
Architecture: $ARCH
Maintainer: Afterhours contributors <maintainers@localhost>
Depends: libc6, libportaudio2, libsndfile1, libgl1, libegl1, libxkbcommon0, libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-render-util0, libx11-xcb1, libdbus-1-3, libfontconfig1
Description: Local procedural lo-fi radio
 Original synthesized music and animated atmospheric soundscapes.
CONTROL
dpkg-deb --build --root-owner-group "$PKG" "$OUT/afterhours-radio_${VERSION}_${ARCH}.deb"
