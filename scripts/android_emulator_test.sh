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
until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ]; do sleep 2; done
adb install -r "$APK" || exit 1
sleep 5
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard || true
adb shell settings put system screen_off_timeout 1800000 || true

# the fixture disc is bundled in the APK and copied on first start (no adb push needed)

adb logcat -c
adb shell rm -rf "$DEST" 2>/dev/null || true
adb shell am start -W -n com.ps2x.runner/android.app.NativeActivity
for i in $(seq 1 60); do
  if [ "$i" = 20 ] && ! adb logcat -d -s ps2x:* | grep -q ps2x_boot; then
    echo "no output after 40 s; restarting the activity once"
    adb shell dumpsys window | grep -E "mCurrentFocus|mFocusedApp" | head -2
    adb shell am force-stop com.ps2x.runner
    adb shell am start -W -n com.ps2x.runner/android.app.NativeActivity
  fi
  sleep 2
  if adb logcat -d -s ps2x:* raylib:* | grep -q 'PS2X_FIXTURE_OK'; then
    adb logcat -d -s ps2x:* raylib:* > "$LOG"
    echo "PASS after $((i * 2)) s"; grep -E 'PS2 printf|Entry point|ps2x_boot|ps2x_touch' "$LOG"
    adb exec-out screencap -p > build/android-screen.png
    sleep 9
    adb exec-out screencap -p > build/android-screen-idle.png
    python3 scripts/check_overlay.py build/android-screen.png build/android-screen-idle.png || exit 1
    exit 0
  fi
done
adb logcat -d > "$LOG"
echo "FAIL: PS2X_FIXTURE_OK not seen in 120 s"; grep -E 'ps2x|raylib|AndroidRuntime|DEBUG' "$LOG" | tail -80
exit 1
