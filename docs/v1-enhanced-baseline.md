# Iron V1 Enhanced — baseline and compatibility contract

Status: **development branch created, not built or flashable**.

## Source of truth

- Base: the existing `main` branch (IronFist Reforged B24, Linux 4.14.180, ArrowOS Android 13), preserved unchanged.
- Kernel source pin: `ArrowOS-Devices/android_kernel_xiaomi_nabu@1f9fa708d7f57bf5c4b62329c3129b47ac538af6`.
- BakaSU pin: `Baka-SU/BakaSU@4ccbfff022d30158990098e915066f10dc273534`.
- Build recipe: `.github/workflows/baseline.yml`; original source export: `.github/workflows/source-export-b24.yml`.
- This repository primarily contains build recipes, not a full checked-in kernel source tree. Changes to actual kernel code must be applied by the build recipe or sourced from a reproducible, attributed patch set.
- Do not reinterpret the VMAX kernel or Linux 6.18 as the base. Do not alter the known-good B24 release or other branches.

## Must preserve and retest

- V1 companion module `iron_v1_auto_profiles` and `Iron Toolbox` compatibility; game auto-detection, normal, extreme saver and foreground/background app cleanup. These are largely userspace components, **not features inside the kernel image**. The existing workflow `.github/workflows/iron-kernel-v1-auto-profiles.yml` must remain usable.
- 120 Hz screen, Novatek touch, Smart Pen, audio and Bluetooth, WLAN, charging, suspend/resume, BakaSU root and working fallback.
- Stability, thermal limits, power and charging protections; no forced changes to performance knobs.
- Existing provenance, source notices and licenses.

## Patch gate

1. Pin and reproduce the exact V1/B24 baseline first, capturing kernel release, config, and artifact checksums.
2. Inspect prospective upstream SM8150 and Xiaomi 4.14 patches individually, recording commit SHA, author and original license in a patch manifest.
3. Start with ZRAM/ZSMALLOC and reclaim **correctness/low-risk** changes. Check actual version/context/config before adding. Measure RAM benefit and CPU overhead. Avoid unsupported MGLRU or unrelated newer-tree drivers.
4. Audit KGSL, scheduler, UFS/F2FS, networking, touch and suspend fixes separately; no blanket cherry-picks.
5. Compile each incremental change and run static checks; package non-flashable artifacts for review until the device-specific boot/install preflight passes.
6. Hardware test on the user's device only with explicit test image and safe backup/rollback. Do not flash the device via ChatGPT.

**No performance, battery or memory improvements are claimed until measured.**
