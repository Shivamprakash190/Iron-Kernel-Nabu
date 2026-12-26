# LineageOS on Linux 6.x — Nabu research track

This is separate from the Android 10/LineageOS 17.1 branch.

## Target

- Device: Xiaomi Pad 5 (nabu / SM8150)
- Kernel candidate: Linux 6.1.10-nabu or newer mainline SM8150 work
- Framework target: a current LineageOS release only after vendor and boot compatibility is proven
- Android 10: remains on the 4.14.180 branch

## Why this is not a direct kernel swap

The Android 11 Nabu vendor stack was built around the downstream 4.14 interface. A Linux 6.x kernel needs a matching Android device tree, DTB/DTBO, firmware loading, display/touch/audio/GPU drivers, SELinux policy and boot/vendor_boot packaging. A 6.x Linux kernel used by Arch or postmarketOS is not automatically an Android kernel.

## Gates

1. Inventory the 6.x Nabu device tree, DTB/DTBO, firmware and boot format.
2. Select a LineageOS base whose vendor interface matches the available Nabu firmware.
3. Build the kernel and validate kernelrelease, required configs, modules and DTB on the host.
4. Add Android init, vendor modules, VINTF and SELinux integration.
5. Produce a non-flash host artifact first.
6. Only after logs and recovery paths are ready, consider device testing.

## Current rule

No 6.x image is flashable or boot-tested. Do not use the 6.x track for Android 10. Do not copy Poco X3 Pro device-specific blobs.
