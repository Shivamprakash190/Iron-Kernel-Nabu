# Android 10 Nabu adaptation plan

This document defines the next source-only phase for the IronOS Legacy Android 10 branch. It is a plan and audit contract, not a ROM or flashable image.

## Fixed decisions

- Device: Xiaomi Pad 5 (nabu)
- Framework: LineageOS 17.1 / Android Q / SDK 29
- Kernel: Nabu 4.14.180
- Vendor: keep Nabu-specific proprietary blobs and device configuration
- Vayu: comparison-only; never copy Vayu device-specific blobs, DT, display, touch, camera or battery configuration
- Safety: no device flashing; no claim of boot until a real image is built and tested

## Current incompatibilities

| Area | Observed | Required work |
| --- | --- | --- |
| VNDK/API | Nabu reference declares vendor VNDK/API 30 | Create a Q-compatible product configuration and inventory native vendor dependencies |
| VINTF | Vendor target FCM level 5; Q framework matrix level 4 | Resolve manifest/matrix requirements with real HAL compatibility; do not lower the number only |
| HALs | Audio and audio-effect major versions differ in the static audit | Verify Q HIDL interfaces and provide compatible declarations/implementations |
| Boot packaging | Nabu uses header-v3/vendor_boot layout | Use the Android 11 mkbootimg tooling only as a controlled host packaging path and verify against Nabu boot metadata |
| Partition layout | Android 11 reference uses system_ext/virtual A/B assumptions | Map partitions from Nabu metadata before enabling any Q product flags |
| SELinux | Not yet validated against the Q framework/vendor policy | Run policy compilation and VINTF checks before any boot-image attempt |

## Phase gates

1. **Source inventory**: complete. Pinned Nabu, Q framework, kernel and reference files are recorded.
2. **Static compatibility audit**: complete. The workflow publishes `vendor-compat-audit.json`.
3. **Configuration adaptation**: next. Add only source changes backed by the inventory above.
4. **Minimal source build**: blocked until configuration adaptation is complete and a disk-capable runner is available.
5. **Boot packaging validation**: host-only first; no device flash.
6. **Hardware test**: only after a reproducible, signed test image and explicit diagnostic checklist.

A successful Actions run means the audit or build step completed; it does not prove that Android 10 boots on Nabu.
