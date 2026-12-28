#!/bin/bash
set -euo pipefail
APP=dist/Veil.app/Contents
mkdir -p "$APP/MacOS" "$APP/Resources" build/Veil.iconset
cp assets/{private,visible}.png LICENSE "$APP/Resources/"
for s in 16 32 128 256 512; do
  sips -z "$s" "$s" assets/veil.png --out "build/Veil.iconset/icon_${s}x${s}.png" >/dev/null
  sips -z "$((s*2))" "$((s*2))" assets/veil.png --out "build/Veil.iconset/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns build/Veil.iconset -o "$APP/Resources/Veil.icns"
plutil -create xml1 "$APP/Info.plist"
plist(){ plutil -insert "$1" -string "$2" "$APP/Info.plist"; }
plist CFBundleName Veil
plist CFBundleExecutable Veil
plist CFBundleIconFile Veil
plist CFBundleIdentifier io.github.zby1218.UUVeil
plist CFBundlePackageType APPL
plist CFBundleShortVersionString 1.1.0
plist CFBundleVersion 2
plist LSMinimumSystemVersion 13.0
for arch in arm64 x86_64;do
 xcrun swiftc -O -swift-version 5 -target "$arch-apple-macosx13.0" macos/Veil.swift -o "build/Veil-$arch"
done
lipo -create build/Veil-* -output "$APP/MacOS/Veil"
lipo "$APP/MacOS/Veil" -verify_arch arm64 x86_64
codesign --force --sign - dist/Veil.app
codesign --verify --strict dist/Veil.app
"$APP/MacOS/Veil" --smoke
ditto -c -k --keepParent dist/Veil.app dist/Veil-macOS-universal.zip
