#!/bin/bash
# Fresh install: uninstall + install, so every run starts from first-launch state
# (notification prompt, Add Account sheet, default theme).
source "$(dirname "$0")/env.sh"
xcrun simctl terminate "$UDID" "$BUNDLE" 2>/dev/null || true
xcrun simctl uninstall "$UDID" "$BUNDLE" 2>/dev/null || true
xcrun simctl install "$UDID" "$APP_PATH"
