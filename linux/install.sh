#!/bin/bash
set -eu
cd "$(dirname "$0")"
dir="$HOME/.local/share/uu-display-privacy"
apps="$HOME/.local/share/applications"
icons="$HOME/.local/share/icons/hicolor/scalable/apps"
units="$HOME/.config/systemd/user"
name=io.local.UUPrivacy
if systemctl --user is-active --quiet uu-display-privacy.service; then
  echo '请先恢复本地显示，再更新软件。' >&2
  exit 1
fi
mkdir -p "$dir" "$apps" "$icons" "$units"
install -m 644 engine.py app.py watcher.py scene.py "$dir/"
install -m 644 ../assets/veil.svg "$icons/$name.svg"
install -m 644 ../assets/veil.svg "$dir/veil.svg"
install -m 644 ../assets/{visible,private}.png "$dir/"
first=0
if ! test -f "$units/uu-display-watch.service"; then first=1; fi
install -m 644 uu-display-privacy.service uu-display-watch.service "$units/"
sed "s|@DIR@|$dir|g" "$name.desktop" > "$apps/$name.desktop"
chmod 644 "$apps/$name.desktop"
desktop-file-validate "$apps/$name.desktop"
systemctl --user daemon-reload
update-desktop-database "$apps"
if [ "$first" = 1 ]; then
  systemctl --user enable --now uu-display-watch.service
elif systemctl --user is-enabled --quiet uu-display-watch.service; then
  systemctl --user restart uu-display-watch.service
fi
