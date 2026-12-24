# Changelog

All changes are documented by build number. IronFist is an experimental downstream project for Xiaomi Pad 5 (nabu); these notes do not imply compatibility with other ROMs or devices.

## B24 Reforged — 2026-12-24 (developer-tested beta)

**Kernel:** `4.14.180-IronFist-Reforged`  
**Build:** [GitHub Actions #24](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51504517978) — successful  
**Recipe commit:** [e0efb61](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/tree/e0efb61d7c3fb73d8aea824020a8af592889aa8f)

### Kernel changes
- Changed the ZRAM default compressor from LZO to LZ4 and enabled ZRAM and CRYPTO_LZ4 in the build configuration. The developer's ArrowOS installation uses a 2 GiB ZRAM device; the size is not fixed by this kernel change.
- Retained B23's Novatek touch game-mode defaults, wake/recovery handling, range validation and signed return-value fix.
- Retained native touchscreen and Smart Pen input support.
- Retained BakaSU manual hooks and the Clang 14 compatibility fixes from earlier builds.
- Kept CPU/GPU frequencies, governor choices and thermal protection unchanged by the B24 patch. No GPU overclock, thermal bypass, aim modification or game FPS unlock is included.

### Developer device validation
- Booted from the active slot on Xiaomi Pad 5 with ArrowOS Android 13 using a boot image repacked for that exact installation; successfully rebooted.
- BakaSU root remained available (`uid=0`, KSU SELinux context).
- LZ4 was selected on the existing 2 GiB ZRAM device.
- 1600 × 2560 display reported active 120 Hz mode; this is not proof of 120 FPS in a game.
- Touchscreen and Smart Pen input detected; pen charging popup tested with the separate companion app.
- Gyroscope detected by Android. No quantitative touch latency, gyro accuracy, gaming FPS, power efficiency or battery benchmarks have been completed.

### Separate optional userspace features (not built into the kernel)
- HyperColour: SurfaceFlinger saturation set to 1.35 using a rooted startup script.
- Game Isolation: foreground-triggered app stopping during BGMI, with protected system packages and companion apps. Automatic startup verified on the developer's device. Other ROMs and VPN configurations are not validated.
- [Smart Pen companion APK build](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51510065308): wireless pen attachment and charge/percentage notification tested on developer hardware.
- [Audio EQ companion APK build](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51511456607): experimental ±12 dB controls; game/route effectiveness not validated.
- Bluetooth audio latency reduction and bypass charging are not implemented.

### Known issues and release limits
- **SELinux permissive** is intentionally configured for boot diagnosis. This weakens Android's security isolation; B24 is not a hardened production kernel.
- BakaSU preinit is disabled for diagnosis. Root and startup were verified only on the developer's installation; this does not imply all module managers or init paths work.
- Boot log reports an unbalanced display ESD IRQ enable (IRQ 209 on the tested device). No recurring warning was observed in the sampled wake cycles; intermittent flicker has been reported previously. The cause is not confirmed.
- Initial generic test packaging was not suitable for permanent boot. Successful packaging reused the exact current ROM/slot boot ramdisk. No universally flashable boot image or installer is released.
- A duplicate startup script was removed from the service directory; confirmation after another ordinary reboot remains pending.
- Bluetooth routing occasionally needed reconnecting; delayed audio remains unresolved.
- No support or testing claimed for other ROMs, Android versions, hardware variants or game anti-cheat compatibility.

## B23 — Touch Engine V1 (2026-12-24)
- [Build #23](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51492412807) succeeded.
- Enabled Novatek touch game-mode requested/default values and reapplied game mode after wake and recovery.
- Corrected invalid touch mode bounds check and changed a touch-feature return variable to signed integer.
- Restricted one previously world-writable power sysfs attribute to mode 0644.
- Touch and pen input were reported working on developer hardware; no latency benchmark.

## B22 / B21 — Reforged / BakaSU integration (2026-12-23/24)
- [B22](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51484752007) and [B21](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51478816498) completed compilation.
- Integrated pinned BakaSU with manual hook compatibility work and diagnostic preinit handling. Intermediate build success does not establish boot compatibility.
- B19 and B20 were unsuccessful development builds.

## B18 — ArrowOS / Clang 14 build baseline (2026-12-23)
- [Build #18](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51470008889) succeeded.
- Applied ARM64 vDSO, AES assembly, weak-symbol and vservices compatibility fixes.
- Introduced scoped preflight checks and reproducible upstream pinning in CI.

Earlier builds were experimental compilation iterations; they are not public flashable releases.
