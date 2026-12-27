# Iron Vendor Alpha 2: source audit and VMAX boundary

## Verified source provenance

- ArrowOS Nabu device tree [7e9a0055](https://github.com/ArrowOS-Devices/android_device_xiaomi_nabu/tree/7e9a0055afb8e9f5c4d647216bf796b42225e593).
- ArrowOS Nabu vendor source dependency [8a8c9846](https://github.com/ArrowOS-Devices/android_vendor_xiaomi_nabu/tree/8a8c9846b4dd20803d07ee6c2d50cb6c56afe4af). Its nabu-vendor.mk mainly installs system/system_ext and product/vendor overlay components, not a complete vendor partition.
- Iron VMAX profile companion audit against [6f873cb2](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/tree/6f873cb29eb54546a729714144c7e8b974afb09e/vmax-profiles/module); at that commit its README and daemon describe an app-only profile module that observes Android Battery Saver and game visibility; it is diagnostic and not approved for installation.

## Services visible in device-tree source

| Service / mechanism | Finding | Decision |
|---|---|---|
| vendor.power | Runs /system/bin/hw/android.hardware.power-service | Modify source-side optional wake boost only |
| vendor.power-qti | Existing disabled override of vendor-side power service | Retain original init behavior |
| vendor.light-qti | Existing disabled override of vendor-side lights service | Retain original init behavior |
| embmsslServer | Existing bind mounts on server and its init file | Retain original behavior; no added masks |
| ZRAM | Existing lz4, 2 GiB and swappiness configuration | No change without measured swap pressure and device baseline |
| Display | Existing SurfaceFlinger refresh/timer configuration, plus HBTP power node | Fix wake interaction only; do not force display modes |

This is a partial source inventory. The proprietary vendor.img and odm.img were not inspected. No conclusion about additional vendor services or their dispensability can be drawn from these files.

## Responsibility boundary

- Iron Vendor system-side HAL: observes Android LOW_POWER and interactive state, throttles its own optional wake boosts, forwards display state as before. Does not write frequency limits, kill apps, disable thermal services, change charging, or change SELinux or AVB.
- VMAX profile companion: observes the same Android Battery Saver setting and manages eligible app cleanup per its independently tested policy. It is not modified by this branch.
- Kernel/stock vendor firmware: remains responsible for CPU/GPU scheduler behavior, native thermals, charging and hardware interface implementation. No device test establishes interoperability yet.

## Remaining blockers

- Exact prebuilt image provenance and matching ArrowOS Android 13.1 build manifest; obtain the original images legally from the matching ROM or authorized source, not arbitrary newer vendor blobs.
- Build actual Android HAL in the matching full source environment; host mocks do not test Android binder headers/linkage, HAL or SELinux.
- Verify supported Qualcomm perf hints and thermal behavior, VINTF compatibility, touch/wake, audio, WLAN and baseline standby drain before creating any flashable release.
- No device access, flashing, or partition replacement in this stage.
