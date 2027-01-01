# Iron Nabu development archive — 2027-01-01

Historical research and device-test summary reconstructed from development discussions. This is not a complete source or artifact inventory. Reported device results are not independent validation.

## Development branches
- V1 IronFist Reforged: reported working normal, gaming and saver profiles.
- V1 Enhanced E1–E11: LZ4 zram, optional ZSTD, scheduler and KGSL work investigated. E11 reported working pen, GPU 257–675 MHz, CPU cluster maxima 1785.6/2419.2/2956.8 MHz. E12–E14 requested; completion unverified.
- [V2.1 Linux 6.18](../../tree/v2.1-linux-6.18): experimental ACK port; BTF build issues investigated. No confirmed ArrowOS boot in this archive. Do not flash non-flashable artifacts.
- [V4 VMAX](../../tree/v4-vmax): A3 reported Wi-Fi, Bluetooth, touchscreen, 120 Hz, audio, charging and lock/wake working. Later build status unverified.
- [Legacy Android 10](../../tree/ironos-legacy-android10): experimental port, boot status unverified.

## MIUI and ROM research
MIUI 12.5.7.0 CN was subjectively preferred for speaker audio and Bluetooth latency. This is not a measured latency or frequency-response comparison. MIUI quick charging was reported faster than AOSP; compare charger negotiation, battery temperature and current under controlled conditions. Vendor interfaces must be checked before porting.
Recent audio dump: effect ID 19, UUID 5b8e36a5-144a-4c38-b1d7-0002a5d5c51b, type f46b26a0-dddd-11db-8afd-0002a5d5c51b, registered yes, enabled no, suspended no. Speaker playback was the intended test. This does not establish that MiSound is active or identify the effect implementation. Inspect audio_effects configuration, controller APK and AudioFlinger before and after toggling. Do not redistribute proprietary libraries without permission.
ArrowOS Android 13 and crDroid 17.0 were tested. crDroid settings observed: qs_show_volume_slider=3, qs_brightness_slider_shape=2, qs_brightness_slider_haptic=1. These settings alone do not port SystemUI features.
Touch: NVTCapacitivePen reported detected and working on Enhanced builds. Verify pen, palm rejection and suspend/resume after changes.
Display: 60/120 Hz; investigate refresh persistence across suspend. 120 Hz display does not guarantee 120 FPS rendering.
Bluetooth: SBC 44.1 kHz and A2DP offload observed historically; actual end-to-end latency remains unmeasured.
Zram: E10 backing_dev none and bd_stat 0 0 0; RAM-only zram does not itself write to UFS. E11 reported LZ4 active and ZSTD available.

## Iron Toolbox
1.5 beta 3 reported automatic normal/gaming/saver profiles. Historical saver maxima: CPU 1036.8/1401.6/1497.6 MHz, GPU 345 MHz. One cleanup test reported 12 force-stopped and verified, zero failures. Some Enhanced builds rejected frequency writes; verify actual sysfs values. Gaming audio/network requested status is not proof of effective QoS.
Keep thermal and charging protections. Prefer reversible changes and explicit user authorization before persistent flashing.

## Research references
- https://github.com/q2wip/android_device_xiaomi_nabu
- Xiaomi OSS nabu-r-oss, LineageOS/crDroid sm8150 trees, Mario/Dragon/Water Dragon/DT/BK and utziacre releases: comparison targets, not claims of completed integration.

## Publication checklist
Preserve existing development branches and commit history. Archive reproducible patches, build manifests, sanitized logs, checksums, test results and source attribution. Mark experimental artifacts clearly. Exclude credentials, personal data and unlicensed proprietary binaries. Actual source files and build artifacts require separate inventory and verification; this document does not replace them.
