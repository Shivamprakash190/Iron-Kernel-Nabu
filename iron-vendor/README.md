# Iron Vendor — Alpha 2 (Nabu / ArrowOS Android 13.1)

**Status: source-only engineering preview. NOT a flashable package and NOT an Android HAL build.**
No partition image is provided. No device is flashed, no firmware is replaced, and no thermal, charger, security or verified-boot configuration is modified.

## Baseline and attribution

- Device tree: [ArrowOS-Devices/android_device_xiaomi_nabu](https://github.com/ArrowOS-Devices/android_device_xiaomi_nabu/tree/7e9a0055afb8e9f5c4d647216bf796b42225e593), commit `7e9a0055afb8e9f5c4d647216bf796b42225e593` (arrow-13.1).
- Vendor source dependency: [ArrowOS-Devices/android_vendor_xiaomi_nabu](https://github.com/ArrowOS-Devices/android_vendor_xiaomi_nabu/tree/8a8c9846b4dd20803d07ee6c2d50cb6c56afe4af), commit `8a8c9846b4dd20803d07ee6c2d50cb6c56afe4af`. This dependency is recorded, not copied or modified.
- BoardConfig.mk selects prebuilt vendor.img and odm.img through device/xiaomi/nabu-prebuilt and BUILD_WITHOUT_VENDOR. The Nabu Power HAL is built from the device tree and installed on the system partition, not directly into vendor.img. It talks to Qualcomm's vendor performance service.
- Existing Power HAL files carry Linux Foundation BSD notices, retained in upstream. Iron Vendor additions are new targeted fixes against this source, not cherry-picks from other kernels.

## Alpha 1 implemented changes

| Feature | Source / attribution | Expected behavior | Status |
|---|---|---|---|
| Screen-off interaction gating | ArrowOS Nabu Power.cpp; Iron Vendor fix | No redundant interaction boost during screen-off transition; retain screen-on boost | Host mock regression passed |
| Touch HAL retry safety | ArrowOS Nabu Power.cpp; Iron Vendor fix | Non-blocking discovery, handle null and transport/rejected result, retry after a lost service | Host mock regression passed |
| HBTP display-state writing | ArrowOS Nabu power-msmnile.c; Iron Vendor fix | Write the first transition instead of only opening the node; close fd after each write; retry on subsequent calls | Host mock regression passed |

The regression harness extracts the exact patched functions and compiles them in a mock host environment. It does **not** test Android headers, Binder service registration, actual touch hardware, kernel sysfs access, SELinux or device power. No power savings or gaming FPS improvements are claimed.

## Alpha 2 implemented changes

| Feature | Source / attribution | Expected behavior | Status |
|---|---|---|---|
| Battery Saver aware wake boost | Iron Vendor modification of ArrowOS Power.cpp/Power.h | Android LOW_POWER mode suppresses this HAL's optional screen-on interaction boost; existing finite boost is not canceled | Host mock regression passed |
| Duplicate wake suppression | Iron Vendor modification of ArrowOS Power.cpp/Power.h | Repeated INTERACTIVE=true does not request another boost; display notifications are still forwarded for retry | Host mock regression passed |
| Normal operation recovery | Iron Vendor modification of ArrowOS Power.cpp/Power.h | Next real screen-on transition restores the normal boost after exiting Battery Saver; mode state is protected by a mutex | Host mock regression passed |
| Source service inventory | Iron Vendor audit of ArrowOS BoardConfig.mk, device.mk and init files | Detect system-side HAL and existing vendor overrides; no service removed | Source audit passed |

No frequency, governor, GPU, charging, thermal, refresh-rate or security settings are modified by Alpha 2. LOW_POWER is recognized when the Android framework supplies the mode; until received, default behavior is normal. Battery drain, responsiveness and VMAX compatibility on a real device remain unmeasured. Existing sustained/fixed-performance paths are not changed; they require actual perf HAL verification, because the baseline currently passes a null hint data pointer for both enable and disable.

See [source audit and VMAX compatibility review](docs/source-audit-alpha2.md).

## Reproduce source verification

From this repository's root, run the branch-specific GitHub Actions workflow or apply the patch in an Android 13.1 ArrowOS source checkout. With a pristine pinned device tree:

```sh
git -C device/xiaomi/nabu apply --check "$PWD/iron-vendor/patches/0001-power-display-touch-reliability.patch"
git -C device/xiaomi/nabu apply "$PWD/iron-vendor/patches/0001-power-display-touch-reliability.patch"
git -C device/xiaomi/nabu apply --check "$PWD/iron-vendor/patches/0002-saver-aware-wake-boost.patch"
git -C device/xiaomi/nabu apply "$PWD/iron-vendor/patches/0002-saver-aware-wake-boost.patch"
python3 iron-vendor/tests/test_power.py device/xiaomi/nabu
python3 iron-vendor/tools/audit_source.py device/xiaomi/nabu
```

The paths assume this repo's iron-vendor directory is available at the current working directory and the pinned ArrowOS device tree at device/xiaomi/nabu.

## Next gates

1. Acquire the exact matching ArrowOS build manifest and original prebuilt vendor/odm image provenance; inspect VINTF, init service graph, power hint support, audio/display/WLAN config. Do not substitute Android 14+ blobs.
2. Compile the actual Nabu HAL using the complete matching ArrowOS build environment, including its system-side HAL and vendor dependency. Validate interface and SELinux policy.
3. Validate a matching recovery/OTA or other reversible installation method. Preserve stock rollback path and original firmware. Never flash unvalidated partition images.
4. Device testing with original and patched build: screen off/on cycles, DT2W, suspend, connectivity, speakers, Bluetooth, charging, thermal limits, system stability. Compare standby drain and sustained frame time under identical conditions.
5. Only then consider mode-aware power policy, Wi-Fi and audio changes. Do not enable fixed-performance or indefinite perf locks blindly; coordinate with Iron VMAX and the existing V1 companion to avoid competing frequency writes.

## Release policy

No proprietary vendor/odm blobs are redistributed by this branch. No automatic flashing. Alpha 2 artifacts are source patches, tests and audit reports only. Keep normal mode and native thermal/charging protections intact. A real vendor/ROM image remains blocked on matching build dependencies and device validation.
