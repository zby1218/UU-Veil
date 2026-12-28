#!/bin/bash
set -eu
dir="$HOME/.local/share/uu-display-privacy"
name=io.local.UUPrivacy
if test -f "$HOME/.config/systemd/user/uu-display-watch.service"; then
  systemctl --user disable --now uu-display-watch.service
fi
if test -f "$dir/app.py"; then
  /usr/bin/python3 "$dir/app.py" --restore
fi
for f in "$dir/visible.png" "$dir/private.png" "$dir/scene.py" "$dir/veil.svg" "$dir/watcher.py" "$HOME/.config/systemd/user/uu-display-watch.service" "$dir/engine.py" "$dir/app.py" "$dir/$name.svg" "$HOME/.local/share/applications/$name.desktop" "$HOME/.local/share/icons/hicolor/scalable/apps/$name.svg" "$HOME/.config/systemd/user/uu-display-privacy.service"; do
  if test -f "$f"; then unlink "$f"; fi
done
for f in "$dir"/__pycache__/scene.cpython-*.pyc "$dir"/__pycache__/engine.cpython-*.pyc "$dir"/__pycache__/watcher.cpython-*.pyc; do
  if test -f "$f"; then unlink "$f"; fi
done
rmdir "$dir/__pycache__" "$dir" 2>/dev/null || true
systemctl --user daemon-reload
update-desktop-database "$HOME/.local/share/applications"
