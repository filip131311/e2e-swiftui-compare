#!/bin/bash -e
# Rebuilds Detox.framework with patches/detoxsync-nsnull-animation.patch applied.
# Why: on iOS 26, UIViewPropertyAnimator calls animationDidStop:finished: with NSNull
# instead of a CAAnimation; DetoxSync 20.51.4 sends it a CAAnimation-only selector and
# the app under test dies. The patch adds a class check (2 places).
cd "$(dirname "$0")"
detox=node_modules/detox
ver=$(node -p "require('./$detox/package.json').version")
sha=$( (echo "$ver" && xcodebuild -version) | shasum | awk '{print $1}')
out="$HOME/Library/Detox/ios/framework/$sha"
src=$(mktemp -d)
tar -xjf "$detox/Detox-ios-src.tbz" -C "$src"
patch -d "$src" -p1 < patches/detoxsync-nsnull-animation.patch
# Xcode 27 refuses deployment targets below iOS 15; the shipped sources ask for 11-13.
find "$src" -name project.pbxproj -exec sed -i '' -E 's/IPHONEOS_DEPLOYMENT_TARGET = 1[0-4]\.[0-9]+;/IPHONEOS_DEPLOYMENT_TARGET = 15.0;/' {} +
# ...and the higher target turns deprecation warnings into errors.
find "$src" -name project.pbxproj -exec sed -i '' -E 's/(SWIFT_TREAT_WARNINGS_AS_ERRORS|GCC_TREAT_WARNINGS_AS_ERRORS) = YES;/\1 = NO;/' {} +
[ -d "$out" ] && [ ! -d "$out.orig" ] && mv "$out" "$out.orig"
log="$src/build.log"
"$detox/scripts/build_framework.ios.sh" "$src/Detox.xcodeproj" "$out" > "$log" 2>&1 || { grep -E "error:|BUILD" "$log" | head -30; exit 1; }
ls -d "$out/Detox.framework"
