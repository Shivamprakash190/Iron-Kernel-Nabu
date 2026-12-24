# Iron Kernel - Xiaomi Pad 5 (nabu)

**Developer-tested B24 beta - ArrowOS Android 13 - Linux 4.14.180**

Iron Kernel is an experimental downstream kernel project focused on responsiveness and maintaining Smart Pen support. This is not an official Xiaomi or ArrowOS release.

> **Not a public flashable release.** B24 boots on the developer’s own ArrowOS installation using its matching ramdisk. SELinux permissive is enabled for diagnosis and weakens security. Keep original boot backups and do not flash GitHub build artifacts as boot images.

## B24 Reforged

| Item | Details |
| --- | --- |
| Device | Xiaomi Pad 5 (nabu), Snapdragon 860 |
| Kernel | 4.14.180-IronFist-Reforged (B24 internal release string; Iron Kernel naming starts with the next rebuild) |
| ROM tested | ArrowOS Android 13, developer’s installation only |
| Toolchain | Clang/LLVM 14 |
| Root | Pinned BakaSU, manual hooks; preinit disabled |
| ZRAM | LZ4 default; 2 GiB observed on developer ROM |
| Touch | Novatek Touch Engine V1 |
| Display | Native 1600 × 2560; 120 Hz detected |
| Security | Diagnostic permissive SELinux; not production hardened |

See [CHANGELOG.md](CHANGELOG.md) for detailed build changes, tests and limitations.

### Optional companion features

HyperColour 1.35, foreground-triggered Game Isolation, Smart Pen charging notification and the experimental audio equalizer are separate userspace components. They are not bundled into the kernel. The existing companion app workflows are [Smart Pen](.github/workflows/smart-pen.yml) and [Audio](.github/workflows/audio-engine.yml). Audio latency, bypass charging, game FPS improvements and battery gains are not established. Third-party gaming modules are not included or endorsed.

## Build and source

The current repository is a build-recipe repository, not a full patched kernel source tree.

- Exact successful [B24 workflow run](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51504517978)
- [Pinned B24 build recipe](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/blob/e0efb61d7c3fb73d8aea824020a8af592889aa8f/.github/workflows/baseline.yml) and [input config](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/blob/e0efb61d7c3fb73d8aea824020a8af592889aa8f/arrow_kernel_config.txt)
- [ArrowOS kernel source](https://github.com/ArrowOS-Devices/android_kernel_xiaomi_nabu/tree/1f9fa708d7f57bf5c4b62329c3129b47ac538af6)
- [BakaSU source](https://github.com/Baka-SU/BakaSU/tree/4ccbfff022d30158990098e915066f10dc273534)

The **Iron Kernel B24 Source Export** workflow reconstructs the pinned B24 source, builds the kernel again, and archives the complete patched source, original notices, build recipe and final configuration. The export was verified successfully in [run #1](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51529306213). Its `IronFist-B24-Corresponding-Source` artifact is 182 MB, with GitHub digest `sha256:d4309dff384cb446dfb4066de5e72ec37e2716ab5be8a5ede4921d8c6bfd62ea`; the embedded tarball checksum matches its recorded SHA-256. See [release preparation](docs/RELEASE-CHECKLIST.md). The source-only release is available under the `vB24-beta` tag. Existing CI artifacts are **not flashable** and have limited retention.

## About me

I am a beginner with limited coding experience, developing this project with AI assistance. My goal is to learn kernel development and contribute something useful to the Xiaomi Pad 5 community.

## Credits and acknowledgements

This project builds upon the work of many developers. I do not claim ownership of their original work.

Direct upstream sources: Linux kernel contributors; Xiaomi/MiCode; ArrowOS kernel maintainers; BakaSU and its KernelSU upstream contributors. Source pinning and build details are above.

Additional inspiration and development references: LineageOS, OpenELA, BK Kernel, SukiSU Ultra and independent Nabu developers. These acknowledgements do not imply their code has been integrated.

## License and contributions

The Linux kernel is distributed under GPL-2.0-only, with its syscall exception and original per-file licensing notices. Preserve the upstream `COPYING` files, BakaSU licensing and all original notices. Provide complete corresponding source for released kernel binaries, including the configuration and build scripts. No rights over third-party proprietary firmware or ramdisks are claimed.

If an attribution is incomplete or a mistake is found, please open a GitHub issue. Include the device, ROM version, build number, reproduction steps, and a redacted log. Do not upload personal identifiers or partition dumps.

Respect every developer. Credit every contribution. Keep open source alive.
