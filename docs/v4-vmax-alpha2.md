# VMAX Alpha 2 — BakaSU diagnostic milestone

[Build 51977529354](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/51977529354) succeeded at commit 848cc2ba9f5d79bcfa05fba67e7ca6ac5f02d957. ARM64 Image 37515776 bytes, SHA256 ee32f025ded301498fd23d04fee2048b089376bb8272580d6bc85851ae9ad313, release 4.14.180-Iron-VMAX-V4-A2. Artifact 17924660308, not flashable. Preflight with preinit disabled and three linked hook symbols verified. Root manager, root permissions, boot, vendor/DTB, modules, rollback and hardware behavior unverified. BakaSU is diagnostic; no permissive cmdline, SUSFS, hardware tuning or changes to V1/V2.1.

Next: offline A1/A2 image, config and symbol comparison plus exact A2 profile binding and repeat mock tests. No installable package. No device flash or partition changes.

## Hardware compilation audit

[Run 51985686880](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/51985686880) succeeded on 2026-12-26. Nabu DTB/DTBO build and candidate inventory of 11 kernel modules passed. Module.symvers SHA256: `f133c9d65e201304e6be0fafd7cb373585e45467dfe71f0d1b3f465bea9fc963`. [Audit artifact 17927941566](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/51985686880/artifacts/17927941566) contains metadata only and is NOT FLASHABLE. This is compilation evidence, not proof of vendor module ABI compatibility, runtime hardware support, charging or thermal behavior. No device was accessed or flashed. The separate Alpha 3 workflow remains in progress; no replacement build is needed until its result is known.
