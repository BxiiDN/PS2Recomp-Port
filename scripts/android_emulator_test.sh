#!/usr/bin/env bash
# Install the fixture APK on a running emulator, push the fixture disc into the
# app's files folder, launch it and wait for the fixture's success line in logcat.
#   scripts/android_emulator_test.sh <artifact dir holding dist/fixture-android and apk-disc>
set -uo pipefail
A=$1
APK=$(find "$A" -name 'app-release.apk' | head -1)
DISC=$(find "$A" -type d -name apk-disc | head -1)
DEST=/storage/emulated/0/Android/data/com.ps2x.runner/files
LOG=build/android-logcat.txt
mkdir -p build
adb wait-for-device
adb install -r "$APK" || exit 1
adb shell mkdir -p "$DEST"
adb push "$DISC/." "$DEST/" || exit 1
adb shell ls -l "$DEST"
adb logcat -c
adb shell am start -W -n com.ps2x.runner/android.app.NativeActivity
for i in $(seq 1 60); do
  sleep 2
  if adb logcat -d -s ps2x:* raylib:* | grep -q 'PS2X_FIXTURE_OK'; then
    adb logcat -d -s ps2x:* raylib:* > "$LOG"
    echo "PASS after $((i * 2)) s"; grep -E 'PS2 printf|Entry point' "$LOG"
    exit 0
  fi
done
adb logcat -d > "$LOG"
echo "FAIL: PS2X_FIXTURE_OK not seen in 120 s"; grep -E 'ps2x|raylib|AndroidRuntime|DEBUG' "$LOG" | tail -80
exit 1
