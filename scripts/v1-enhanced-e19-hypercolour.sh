#!/system/bin/sh
# Iron HyperColour E19 — manual, reversible ArrowOS 13 display trial.
# Verified source: ArrowOS/android_frameworks_native arrow-13.0 blob
# 0a498e2ba40dd3a2c2fba9ee7acedb3af8021cc1 (transaction 1022);
# ArrowOS/android_frameworks_base arrow-13.0 DisplayTransformManager.java
# blob 112ee766116a079386089c1d3e79a6902056dd9d (persistent property).
# Not a permanent boot module. Never changes model, resolution or refresh rate.
set -u
PROP=persist.sys.sf.color_saturation
STATE=/data/adb/iron-hypercolour
TARGET=1.35
if [ "$(id -u)" != 0 ]; then echo "Requires root"; exit 1; fi
case "$(uname -r)" in
  4.14.180-IronV1-Enhanced-E5|4.14.180-IronV1-Enhanced-E6|4.14.180-IronV1-Enhanced-E7|4.14.180-IronV1-Enhanced-E8|4.14.180-IronV1-Enhanced-E9|4.14.180-IronV1-Enhanced-E10|4.14.180-IronV1-Enhanced-E11|4.14.180-IronV1-Enhanced-E12|4.14.180-IronV1-Enhanced-E13|4.14.180-IronV1-Enhanced-E14|4.14.180-IronV1-Enhanced-E15|4.14.180-IronV1-Enhanced-E16|4.14.180-IronV1-Enhanced-E17|4.14.180-IronV1-Enhanced-E18|4.14.180-IronV1-Enhanced-E19) ;;
  *) echo "Unsupported kernel"; exit 1 ;;
esac
if [ "$(getprop ro.product.device)" != nabu ] && [ "$(getprop ro.product.vendor.device)" != nabu ]; then
  echo "Requires nabu"; exit 1
fi
[ "$(getprop ro.build.version.sdk)" = 33 ] || { echo "Requires Android 13"; exit 1; }
if ! { getprop ro.arrow.version; getprop ro.arrow.build.version; getprop ro.build.fingerprint; getprop ro.build.flavor; } | grep -qi arrow; then
  echo "Cannot identify ArrowOS; no changes"; exit 1
fi
show_status() {
  echo "Kernel: $(uname -r)"
  echo "Saturation property: $(getprop "$PROP")"
  echo "Native mode property: $(getprop persist.sys.sf.native_mode)"
  echo "Display minimum/peak: $(settings get system min_refresh_rate) / $(settings get system peak_refresh_rate)"
  wm size
  wm density
  dumpsys color_display | grep -E 'Color mode:|Activated:' || :
}
valid_number() {
  printf '%s\n' "$1" | awk '/^[0-9]+([.][0-9]+)?$/ && $0 >= 0 && $0 <= 2 {good=1} END{exit !good}'
}
apply_runtime() {
  result=$(service call SurfaceFlinger 1022 f "$1" 2>&1) || { echo "$result"; return 1; }
  printf '%s\n' "$result"
  if printf '%s\n' "$result" | grep -Eqi 'exception|denied|failed|error|not found|unknown transaction'; then return 1; fi
}
restore_saved() {
  [ -f "$STATE/original" ] || { echo "No original saturation saved"; return 1; }
  old=$(cat "$STATE/original")
  valid_number "$old" || { echo "Invalid saved value; no changes"; return 1; }
  setprop "$PROP" "$old" || return 1
  apply_runtime "$old" || return 1
  [ "$(getprop "$PROP")" = "$old" ] || return 1
  rm -f "$STATE/original"
  echo "Restoration requested: $old; verify visually."
}
case "${1:-status}" in
  status) show_status ;;
  apply)
    [ "$(getprop sys.boot_completed)" = 1 ] || { echo "Wait for boot completion"; exit 1; }
    for opt in night_display_activated reduce_bright_colors_activated accessibility_display_daltonizer_enabled accessibility_display_inversion_enabled; do
      [ "$(settings get secure "$opt")" != 1 ] || { echo "$opt active; no change"; exit 1; }
    done
    old=$(getprop "$PROP")
    valid_number "$old" || { echo "Missing/unknown original saturation; use status first; no change"; exit 1; }
    umask 077
    mkdir -p "$STATE" || exit 1
    [ ! -L "$STATE" ] && chmod 700 "$STATE" || exit 1
    if [ ! -f "$STATE/original" ]; then
      printf '%s\n' "$old" > "$STATE/original" || exit 1
    fi
    if ! setprop "$PROP" "$TARGET" || ! apply_runtime "$TARGET" || [ "$(getprop "$PROP")" != "$TARGET" ]; then
      echo "Request failed; attempting restoration"
      restore_saved || echo "Restore pending; run restore"
      exit 1
    fi
    show_status
    echo "Requested 1.35 saturation. Property readback alone does not establish panel output."
    echo "Use restore to revert. Android may later reapply its colour mode."
    ;;
  restore) restore_saved ;;
  *) echo "Usage: sh hypercolour.sh status|apply|restore"; exit 2 ;;
esac
