# VMAX — staged feature integration

Goal: maximize proven useful capabilities while keeping V1-style smoothness, battery and hardware safety. Linux 4.14.180 ArrowOS pinned base, BakaSU pinned at 4ccbfff022d30158990098e915066f10dc273534, V1 and V2.1 untouched. Public name: VMAX. Alpha 3 kernel release: 4.14.180-VMAX-V4-A3.

## A3 native-feature candidate
- Build existing source-native TCP BBR, Westwood, FQ qdisc, BFQ, ZSTD; keep CUBIC TCP and CFQ storage defaults. No forced runtime tuning; BBR does not lower game UDP latency by itself.
- Restore V1 LZ4 ZRAM default; preserve ROM control and do not force swap reconfiguration.
- Restore two V1 Novatek correctness fixes: range validation and signed return handling. Do not force game mode, change input sensitivity, inject input or touch CPU/GPU.
- Retain existing BakaSU diagnostic configuration; no SUSFS, permissive cmdline, game cheating, or process hiding.
- Check exact A2 config drift and source patch; only named native feature/dependency differences permitted. Build diagnostics only. Profiles 0.3 source stays bound to A2 until A3 validation passes.
- Prior A2 hardware build remains independent; no actual boot, root, charging, FPS or battery evidence from A3 compilation.

## Subsequent isolated evaluation queue (not merged)
| Candidate | Source evidence | Condition |
|---|---|---|
| ZRAM dedup | Pinned Arrow source Kconfig; CosmicFresh/Clover configuration | Separate candidate; benchmark metadata/CPU overhead before adoption. |
| MGLRU | Mahiro/BK configurations | Requires exact backport series, dependencies and memory-pressure tests; not in pinned source Kconfig. |
| F2FS compression | Pinned source Kconfig; CosmicFresh configuration | Separate filesystem compatibility review; no changes to on-disk user data or mount policy. |
| EROFS/exFAT, WireGuard | Other legacy configurations; corresponding pinned source Kconfig paths not available | Identify attributable minimal patches; no blind merge. |
| Modern security fixes | LineageOS/Harsh/crDroid legacy trees | Review exact applicable patches/dependencies and license; Linux 4.14 is old, no security coverage claim. |
| LTO/CFI | LineageOS/BlueOS | Separate toolchain/boot/module ABI test. |
| Root reliability fixes | BK release notes and pinned BakaSU code | Test manager compatibility and authorization; no process hiding or permissive cmdline. |
| Device fixes | Nabu 4.14 maintainers; Q2WIP and ACK references | Review legacy interfaces, no transplant of DRM/MSM onto KGSL vendor stack. |
| Charging, thermal, CPU/GPU | Existing Arrow settings | Protected; no tuning or safety bypass. |

Do not claim superiority on FPS, heat or battery without comparative hardware measurements. No flashable package or device partition changes.

Maintain the [feature attribution ledger](v4-vmax-feature-credits.md) with each new candidate or import. Record exact source commit, license/author credits, affected files, change status and test evidence. Never describe an inspiration reference as imported code.

## Physical A3 validation — 2026-12-27 IST
A3 extracted IMG now boots; user confirmed kernel identity, KSU root, enforcing SELinux and eight basic hardware checks. Earlier invalid/failed attempts do not represent the successful retest. Retain the exact tested image hash. Persistent install remains gated by bootloader trust/state and exact active boot/vendor_boot/dtbo hashes, rollback path and guarded recovery installer testing. No performance changes or new feature imports while preparing installation. See feature attribution ledger for evidence. No independent endurance benchmarks.
