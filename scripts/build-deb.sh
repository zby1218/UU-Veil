#!/bin/bash
set -euo pipefail
umask 022
cd "$(dirname "$0")/.."
d=$(mktemp -d)
trap 'rm -r -- "$d"' EXIT
mkdir -p dist "$d"/{DEBIAN,usr/{bin,lib/{uu-veil,systemd/user},share/{applications,doc/uu-veil,icons/hicolor/scalable/apps}}}
cat > "$d/DEBIAN/control" <<'DEB'
Package: uu-veil
Version: 1.0.0
Section: utils
Priority: optional
Architecture: all
Maintainer: zby1218 <50407075+zby1218@users.noreply.github.com>
Depends: python3 (>= 3.10), python3-gi, python3-gi-cairo, python3-cairo, gir1.2-gtk-3.0, librsvg2-common, libx11-6, libxrandr2, x11-xserver-utils, systemd, libnotify-bin
Description: Veil local display privacy switch for X11
 Keep a single local output black during remote desktop access.
 Includes a per-user session detector for NetEase UU Remote on Linux.
DEB
cat > "$d/usr/bin/uu-veil" <<'ENTRY'
#!/bin/sh
exec /usr/bin/python3 /usr/lib/uu-veil/app.py "$@"
ENTRY
chmod 755 "$d/usr/bin/uu-veil"
install -m644 linux/{app,scene,engine,watcher}.py assets/veil.svg "$d/usr/lib/uu-veil/"
cp LICENSE "$d/usr/share/doc/uu-veil/copyright"
cp assets/veil.svg "$d/usr/share/icons/hicolor/scalable/apps/io.local.UUPrivacy.svg"
for unit in linux/*.service; do
 sed 's@%h/.local/share/uu-display-privacy@/usr/lib/uu-veil@g' "$unit" >"$d/usr/lib/systemd/user/${unit##*/}"
done
sed 's|/usr/bin/python3 @DIR@/app.py|/usr/bin/uu-veil|g' linux/io.local.UUPrivacy.desktop > "$d/usr/share/applications/io.local.UUPrivacy.desktop"
desktop-file-validate "$d/usr/share/applications/io.local.UUPrivacy.desktop"
chmod 755 "$d"
dpkg-deb --root-owner-group -Zxz --build "$d" dist/uu-veil_1.0.0_all.deb
