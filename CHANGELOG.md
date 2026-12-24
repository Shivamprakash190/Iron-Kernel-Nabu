# Iron Kernel Changelog

All changes are documented by build number. Iron Kernel is an experimental downstream project for Xiaomi Pad 5 (nabu); these notes do not imply compatibility with other ROMs or devices.

## B24 corresponding-source export - 2026-12-24

- [Source export run #1](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51529306213) completed successfully.
- Published source-only pre-release: [vB24-beta](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/releases/tag/vB24-beta).
- Artifact: IronFist-B24-Corresponding-Source (182 MB); GitHub artifact digest: sha256:d4309dff384cb446dfb4066de5e72ec37e2716ab5be8a5ede4921d8c6bfd62ea.
- Embedded tarball checksum: 89ada8eaba37520306c9c5c47bf18482a1f1994dbddc893eac74019faab005bb.
- The archive contains the patched kernel tree, BakaSU source and licenses, COPYING, build metadata, exact pins, configs and patches.
- This release is source-only and is not a flashable installer.

## B24 Reforged - 2026-12-24 (developer-tested beta)

**Visible project name:** Iron Kernel  
**Internal B24 kernel string:** 4.14.180-IronFist-Reforged  
**Naming plan:** the internal kernel string changes to Iron Kernel in the next rebuild.  
**Build:** [GitHub Actions #24](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51504517978) - successful  
**Recipe commit:** [e0efb61](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/tree/e0efb61d7c3fb73d8aea824020a8af592889aa8f)

### Kernel changes
- Changed the ZRAM default compressor from LZO to LZ4 and enabled ZRAM and CRYPTO_LZ4 in the build configuration.
- Retained B23 Novatek touch game-mode defaults, wake/recovery handling, range validation and signed return-value fix.
- Retained native touchscreen and Smart Pen input support.
- Retained BakaSU manual hooks and Clang 14 compatibility fixes.
- Kept CPU/GPU frequencies, governors and thermal protection unchanged. No GPU overclock, thermal bypass, aim modification or game FPS unlock is included.

### Developer device validation
- Booted from the active slot on Xiaomi Pad 5 with ArrowOS Android 13 using a boot image repacked for that exact installation; successfully rebooted.
- BakaSU root remained available.
- LZ4 was selected on the existing 2 GiB ZRAM device.
- 1600 × 2560 display reported active 120 Hz mode; this is not proof of 120 FPS in a game.
- Touchscreen, Smart Pen and gyroscope were detected. No quantitative touch latency, gyro accuracy, gaming FPS, power efficiency or battery benchmarks have been completed.

### Known issues and release limits
- **SELinux permissive** is intentionally configured for boot diagnosis and is not production hardened.
- BakaSU preinit is disabled for diagnosis; root was verified only on the developer installation.
- Display ESD IRQ warning remains under investigation.
- No universally flashable boot image or installer is released.
- No support is claimed for other ROMs, Android versions, hardware variants or game anti-cheat compatibility.

## B23 - Touch Engine V1 (2026-12-24)
- [Build #23](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51492412807) succeeded.
- Enabled Novatek touch game-mode defaults and reapplied game mode after wake and recovery.
- Corrected touch mode bounds checking and signed return handling.
- Touch and pen input were reported working on developer hardware; no latency benchmark.

## B22 / B21 - Reforged / BakaSU integration (2026-12-23/24)
- [B22](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51484752007) and [B21](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51478816498) completed compilation.
- Integrated pinned BakaSU with manual hook compatibility work and diagnostic preinit handling.

## B18 - ArrowOS / Clang 14 build baseline (2026-12-23)
- [Build #18](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51470008889) succeeded.
- Applied ARM64 vDSO, AES assembly, weak-symbol and vservices compatibility fixes.
- Introduced scoped preflight checks and reproducible upstream pinning in CI.

Earlier builds were experimental compilation iterations; they are not public flashable releases.
