# IronOS Legacy | Nabu Android 10
Experimental LineageOS 17.1 (Android Q) bring-up for Xiaomi Pad 5 (nabu / SM8150).
This branch is an isolated investigation, not a release. Do not install anything from it.

## Alpha 0: compatibility audit
Run the GitHub Actions preflight. It fetches small, pinned upstream source files, compares the Android Q framework with the Android R Nabu device configuration, and tests header-v3 host tooling using deliberately invalid synthetic payloads. It does not compile Android, download vendor binaries or produce flashable images.

The upstream Android 11 Nabu reference is explicitly experimental and not a validated device tree. Android 10 has API 29; the reference uses VNDK 30, VINTF FCM 5, boot header v3 and an Android 11 partition layout. Android 10's stock mkbootimg only supports headers through v2. The Android 11 host packer can be evaluated independently without replacing Nabu firmware.

## Current next step\n\nThe workflow now emits `vendor-compat-audit.json` separately from the kernel audit. It intentionally remains `BLOCKED` until the Android Q product configuration is adapted to the Nabu Android 11 vendor interface (VNDK/API level, VINTF FCM level, HAL versions and header-v3 packaging). A green Actions run means the diagnostics completed; it does not mean a ROM was compiled or booted.\n\n## Bring-up gates
1. Establish reproducible source references and run the host preflight.
2. Resolve Android Q device configuration, partition/boot packaging, VNDK dependencies, HAL version differences and SELinux policy; retain accurate device metadata and preserve the original Nabu firmware and charging safeguards.
3. Prepare a disk-capable remote Android build runner and attempt a minimal boot target. Standard hosted runner storage is unlikely to fit a full Android source build. Do not assume Q GSI plus R vendor is compatible.
4. Validate real Nabu kernel/DTB/vendor_boot packaging, recovery and diagnostics before device testing. No device flash is authorized in this project setup.
5. First boot, then display/touch/storage, Wi-Fi/Bluetooth/audio, 60/120 Hz, charging/thermal checks. Root and performance tuning only after stability.

## Source selection
See sources.json for pinned references. The ArrowOS Nabu 4.14.180 baseline is a kernel candidate, not the already-built Iron Kernel binary. The Android 11 proprietary vendor repository is listed solely for analysis; its blobs are not copied or redistributed here. Any further use needs appropriate authorization/licensing.

## Status
- Android Q platform sources located: yes
- Source/format audit: workflow
- Native port assembled: no
- ROM compiled: no
- Hardware tested: no

Android 10 is obsolete for security-sensitive use. The long-term target is learning and experimental bring-up, not a secure daily driver.

## Vayu reference policy

POCO X3 Pro (vayu globally, bhima in India) is included as a pinned SM8150 comparison source. Its common Qualcomm/kernel structure may help identify portable patches. The Nabu build must retain `vendor/xiaomi/nabu`, Nabu display/touch/camera/battery configuration, Nabu DT/DTBO and Nabu proprietary blobs. Vayu vendor blobs and device-specific partitions are not copied into IronOS Legacy.

The preflight reports whether Nabu and Vayu share the expected `sm8150-common` base and verifies that Nabu still points to its own vendor tree. This is source analysis only; no Vayu or Nabu image is produced.
