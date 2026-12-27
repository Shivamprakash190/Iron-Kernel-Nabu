# crDroid 17 to ArrowOS 13 on Xiaomi Pad 5

27 December 2026 · Source comparison and stock boot image inspection

The available original boot image matches SHA-256 d5d4924eb845d7efbb3f8ace132e23aebb76a2ce7c3fbcb2f56ec39c1c2aabf5. It contains a 4.14.357 kernel and ramdisk. It does not include the installed SystemUI or vendor partition. Findings below describe the linked source revisions. They do not establish installed defaults, FPS, thermals or battery gains.

## Highest priority for Iron Sliders

[crDroid slider implementation](https://github.com/crdroidandroid/android_frameworks_base/blob/ed4d0982f50502ae3e2ffe3bfc20267151d3cd0b/packages/SystemUI/src/com/android/systemui/brightness/ui/compose/BrightnessSlider.kt) · [Quick Settings preferences](https://github.com/crdroidandroid/android_packages_apps_crDroidSettings/blob/4fb8c81b789b8677338f5ad79904a0172cc68843/res/xml/crdroid_settings_quicksettings.xml) · [ArrowOS QSPanel](https://github.com/ArrowOS/android_frameworks_base/blob/1bf73920b40a80e5fecb3ba72378fe32b984e09e/packages/SystemUI/src/com/android/systemui/qs/QSPanel.java)

1. Use mode 3 as the ArrowOS design target. The screenshot shows media below brightness. The crDroid source default is 1. Values of qs_show_volume_slider are 0 brightness, 1 beside, 2 volume, 3 below. These are crDroid values only. Writing this key on ArrowOS does not implement the feature.
2. Keep the ArrowOS brightness controller and mirror. Use the music stream for the lower slider. Replace the beta's 500 ms polling with visible-only volume, mute and route change listeners. Read current volume and maximum from AudioManager after an event. Ignore updates while dragging, refresh on release and detach listeners when hidden.
3. Offer stacked and side-by-side layouts, optional haptics and shape selection. Preserve equal track widths and the auto-brightness control. Test visibility during tile edit, rotation, media playback, lock and unlock, text scaling and panel collapse. Avoid an extra row in the collapsed shade.
4. Consider a notification-side data usage indicator and tile label controls separately. Per-app volume and Game Space are separate framework projects. See [settings strings](https://github.com/crdroidandroid/android_packages_apps_crDroidSettings/blob/4fb8c81b789b8677338f5ad79904a0172cc68843/res/values/cr_strings.xml). A settings label alone cannot establish working device support.

## Refresh rate and power

[crDroid overlay](https://github.com/crdroidandroid/android_device_xiaomi_nabu/blob/a3ddc20934f0ae5222a95ae5691510599a67087f/overlay/frameworks/base/core/res/res/values/config.xml) · [Arrow overlay](https://github.com/ArrowOS-Devices/android_device_xiaomi_nabu/blob/c760e592fb15c109ff340c736901842730acbbcf/rro_overlays/FrameworkResOverlayNabu/res/values/config.xml) · [Arrow properties](https://github.com/ArrowOS-Devices/android_device_xiaomi_nabu/blob/c760e592fb15c109ff340c736901842730acbbcf/properties/product.prop)

crDroid specifies 120 Hz default and peak. Arrow specifies 0 for default to defer to peak, 120 Hz peak and content detection enabled. Neither proves a fixed panel rate or a game's frame rate. Compare actual display modes and frame times during identical sessions before changes. A per-game preference should restore prior values on exit and respect battery saver and thermal limits.

[crDroid power hints](https://github.com/crdroidandroid/android_device_xiaomi_nabu/blob/a3ddc20934f0ae5222a95ae5691510599a67087f/configs/powerhint.json) · [Arrow power service](https://github.com/ArrowOS-Devices/android_device_xiaomi_nabu/blob/c760e592fb15c109ff340c736901842730acbbcf/power/Power.cpp)

crDroid describes 58 ms interaction boosts and a series of low-power CPU profiles. Arrow already has interaction and launch handling with a different power service. Avoid copying the JSON or replacing the vendor partition. The archived Arrow kernel configuration and original crDroid kernel both enable WALT, PSI, ZRAM and NT36523 host download SPI. This does not establish identical touch firmware or runtime tuning. Retest pen and palm rejection before any driver change.

## Optional read-only comparison on the running crDroid tablet

Run in a root shell. The selected keys exclude app lists, notification text and device identifiers. A null value means no explicit value was returned. Resolve defaults from the matching installed build.

```sh
getprop ro.crdroid.version
for key in qs_show_volume_slider qs_brightness_slider_position qs_brightness_slider_shape qs_brightness_slider_haptic qs_show_auto_brightness shade_layout qs_panel_style qs_tile_shape qs_show_data_usage peak_refresh_rate min_refresh_rate; do
  printf '%s = ' "$key"
  settings --user current get system "$key"
done
```

No device settings were changed in this review.

## Device-confirmed preferences and 1.1 scope

The crDroid 17.0 settings sample confirms stacked media below brightness (3), rounded-square slider (2), slider and tile haptics enabled, card panel (0), smooth rounded-square tiles (1), labels visible, usage visible, ringer hidden and edit, power and settings footer buttons enabled. Status bar brightness is on when unlocked and off on the lock screen. Minimum refresh preference is 120 Hz. This does not measure actual refresh or game FPS.

Iron Sliders 1.1 beta retains the stacked rounded tracks and adds rate-limited drag ticks and event-driven music volume updates. Haptics depend on hardware and Android preferences. Other panel and display preferences are reference points only. No refresh-rate override. Test signing keys are per build. Disable the prior module and remove the previous test APK before installing. The System UI hook is limited to Android 13. Physical tests pending.
