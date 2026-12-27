# Xiaomi Pad 5 (nabu) development handover

Snapshot of 27 December 2026 • Snapdragon 860 • 1600 × 2560 • 60/120 Hz

## Resume from another account

> Read this handover and the linked branch for the target ROM. Check the latest commit and Actions logs first. Separate device reports from compile results. Work in the cloud, preserve the working fallback, and do not flash a device. Use English for progress reports.

The most recent reported installation was crDroid Android 17. The active root experiment is **crdroid-nabu-bakasu**. Confirm the installed build again after any ROM change. Public read access does not confer permission to push changes. The links below pin the reviewed code. Check [branches](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/branches/all) and [Actions](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions) for newer work.

## ArrowOS Android 13

- **Known working baseline** — [B24 notes](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/blob/73b4b799af8654e187d896b02083c49c7ca2bce4/README.md) and [build recipe](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/blob/73b4b799af8654e187d896b02083c49c7ca2bce4/.github/workflows/baseline.yml). The reported release was `4.14.180-IronFist-Reforged`. The device booted with the matching ArrowOS ramdisk and the pen worked. Clang 14, manual BakaSU hooks, preinit disabled, LZ4 ZRAM and a Novatek touch driver were used. SELinux was permissive for diagnosis.
- **Version identification** — the ArrowOS display ID was `TQ1A.230105.001.A2`. Xiaomi vendor version `V14.0.22.12.21.DEV` and a global system fingerprint containing `V13.0.4.0.RKXMIXM` appeared in earlier reports. These properties alone cannot identify the installed ROM.
- **Profiles** — [main branch recipe](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/blob/73b4b799af8654e187d896b02083c49c7ca2bce4/.github/workflows/iron-kernel-v1-auto-profiles.yml) declares 1.0-beta. A later device report showed 1.2-beta. The tablet log recorded normal, saver and gaming modes. One saver pass protected 16 of 28 apps and verified 12 stops. Do not assume the later module is archived by this recipe. Read `/dev/.iron-v1-profiles/mode` and `/dev/.iron-v1-profiles/status.log` when the module is installed.
- **Performance** — one reported gaming session felt smooth around 100 FPS. Another reported 60–115 FPS with lag at a 120 FPS target. Panel refresh rate and rendered FPS are separate measurements. Recheck frame times, temperature and battery drain under matching conditions. No sustained FPS, charging or battery gain is established.
- **VMAX** — [v4-vmax test record](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/blob/b6612ab0a58959021eb3f3b7f68bb16edb45af55/docs/v4-vmax-feature-credits.md). A3 booted in a temporary test with SELinux enforcing. Installer simulations passed. Persistent installation and cross-ROM compatibility remain unverified.

## MIUI 12.5 and Smart Pen

| Branch | What the code does | What still needs testing |
| --- | --- | --- |
| [v1-miui-pen-test2](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/blob/af4bbef538a53bea4389786ae770d70a7d81503f/.github/workflows/miui-pen.yml) | Starts Novatek pen input enabled and retains charge and explicit mode controls. Kernel only. | Writing after cold boot, detach, reattach and suspend. |
| [v1-miui-pen-notification](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/blob/879e11792af2976fbda428ea96cf17a0a13c715b/.github/workflows/miui-notify.yml) | Optional battery monitor with a read-only fallback and full-charge indication. | Battery reading accuracy and notification permissions. |
| [miui-smart-pen-v2](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/blob/b3e2188da77e8282a86e8cabad3e6801a0369680/.github/workflows/pen-v2.yml) | Attachment sensing, charging overlay, optional boot start, low-battery alert at 15% and adaptive sampling. | Hall event timing, battery updates and idle drain. |

The companion code reads under `/sys/class/power_supply/` using `idt/reverse_chg_hall`, `idt/reverse_pen_soc` or the `wireless/reverse_pen_` prefix depending on version. Check availability and read permissions on each ROM. A missing reading does not prove a pen hardware fault. The reported preference for MIUI 12 touch response is subjective. No second touch firmware or permanent game firmware mode has been confirmed.

## crDroid Android 17

The uploaded boot image reported `4.14.357-perf-gf3f07e3a4178`, boot header v3 and a gzip ramdisk. A LineageOS fingerprint was present. The installed ROM was identified by the tester as crDroid and the revision matched [crDroid kernel source](https://github.com/crdroidandroid/android_kernel_xiaomi_sm8150/commit/f3f07e3a41785202e990bcd87e6087264fe31d96).

- [A1 workflow](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/blob/66d0a7741349e971459e20a9f8f626091bd74e4c/.github/workflows/crdroid-bakasu.yml) • [stock configuration](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/blob/66d0a7741349e971459e20a9f8f626091bd74e4c/crdroid/nabu.config.xz.b64) • [build provenance](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/blob/66d0a7741349e971459e20a9f8f626091bd74e4c/crdroid/README.md)
- The stock configuration has KPROBES disabled. A1 adapts the manual execution hooks to `__do_execve_file`, skipping file-only calls. It uses BakaSU with preinit disabled. The trial compiler is LLVM 18. The original banner reports Android Clang 22.0.2.
- Check [first run](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/52102777653) and [documentation-triggered repeat](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/52102822305). No device boot or root result is recorded here. Check the configuration diff, kernel release, module compatibility, manager access, SELinux, pen, 120 Hz, Wi-Fi, audio and suspend before considering a release.

## Other independent work

- [Linux 6.18 Alpha 22 diagnostic audit](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/blob/383db7831bc2623106fecc557bbad07cd7c33bb3/docs/v2.1-alpha22-success-audit.md)
- [Android 10 adaptation plan](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/blob/dee13b7cf56901a05138f72e171f64a670a25ba2/docs/android10-adaptation-plan.md)
- [Iron Vendor Alpha 2 audit](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/blob/15cdfbc5576be28467fc2f59f9b10aa25c57e585/iron-vendor/docs/source-audit-alpha2.md)

## Backup boundaries

This document preserves technical notes and references. GitHub Actions artifacts can expire. Keep original matching boot images and recovery backups privately. A kernel-only Image.gz or diagnostic ZIP is not a boot image. Never assume an old slot, bootloader state, ramdisk or vendor layout still applies. Keep private logs, credentials, hardware identifiers and partition dumps out of public commits.
