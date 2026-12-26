# Iron Kernel V4 VMAX — ArrowOS legacy baseline

**Current base decision (26 Dec 2026): Linux 4.14.180**, pinned to ArrowOS-Devices/android_kernel_xiaomi_nabu @ 1f9fa708d7f57bf5c4b62329c3129b47ac538af6. User requested a 4.x option; use the existing ArrowOS-compatible source family, not a speculative 6.x or 7.x replacement. Prior 6.18 plan below is historical; its first workflow [run 51972387905](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/51972387905) failed YAML parsing before a job started (line 175). No compilation occurred.

V4 Alpha 1 uses the original ArrowOS config blob 5ebcbf0343d0baad3c9f0248d5de8e488504cdd2 and the already-used B18 toolchain compatibility edits, Clang 14 on Ubuntu 22.04, no root, no gaming tweaks, no altered charging/thermal settings and no permissive cmdline. Validate source/config, ARM64 Image, enabled legacy touch/KGSL/charging/thermal/SELinux options, and config drift. Diagnostic artifact only. V1, main and V2.1 remain untouched.

Safe selective backports from Q2WIP and other sources require independent pinned review, preserving the legacy KGSL and hardware ABI. Compare 4.14.336 source for relevant fixes after baseline, but do not blindly merge vendor trees. 4.14 is an old kernel series; newer version strings alone do not establish security coverage. No boot or charging safety claim from compilation.

---

## Historical modern-kernel source audit (retained for reference)

# Iron Kernel V4 VMAX — Alpha 1 source selection and safety gates

Status: experimental cloud-only diagnostic build; NOT FLASHABLE. No device action. The V1, main and v2.1-linux-6.18 refs are not edited by this project. This branch starts from the successful Alpha 6 project commit 4bca5bfc7705c03a71077d481d30d16ddc2aed9b.

## Audited candidates (source Makefile versions, not runtime claims)

| Repository / ref | Version | Disposition |
| --- | --- | --- |
| mytiantian001/android_kernel_xiaomi_sm8150_nabu-ack-6.18 @ df0e162191c7e4d483f91b0f823210dd5960b9a1 | 6.18.39 | Alpha 1 baseline; exact earlier successful compile, not physical compatibility |
| dev-harsh1998/android_kernel_xiaomi_nabu-ACK-6.18 @ ed88c0f80017edc345b81a04daf410ca711215f5 | 6.18.32 | compare candidate; no merge |
| q2wip/kernel_xiaomi_nabu_ack73 @ 83338b47490ed1bbc37e0772dd4c2f5f4fc7d2fa | 7.3.2 | candidate for selective driver review; not a direct replacement |
| q2wip/android_device_xiaomi_nabu @ 3b7f0fe37e505ba3d1f503a2694b34e718c789db | ROM device tree | hardware/HAL/firmware references; Android 17, Mesa DRM/MSM, separate vendor integration |
| ArrowOS-Devices/android_kernel_xiaomi_nabu @ 1f9fa708d7f57bf5c4b62329c3129b47ac538af6 | 4.14.180 | existing legacy compatibility reference |
| Rave-Project/android_kernel_nabu_sm8150-ac @ main | 4.14.336 | candidate screening only |
| NekoMymaomao/Xiaomi-Kernel-SM8150-nabu-5.4.302ACK @ main | 5.4.302 | candidate screening only |
| map220v/sm8150-mainline @ nabu-6.11 | 6.11.0 | candidate screening only |
| mytiantian001/mytiantian_sm8150_nabu_kernel @ 6.12 | 6.12.81 | candidate screening only |
| MCC45TR/nabu-linux-kernel @ 7.2.2 | 7.2.2 | candidate screening only |

Mutable branch references are for screening, not approved build inputs. No source from those references is merged. BK/Googlebook source and licensing must be verified before importing anything.

## Selection evidence

[Alpha 6](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/51874523508) succeeded; artifact 17884405464 (Iron-V2.1-Alpha6-NOT-FLASHABLE) and all job steps including signed-module staging verified via GitHub. [Alpha 9 BakaSU](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/51880147793) also completed successfully, but root is intentionally excluded from V4 Alpha 1. Pin the 6.18.39 source, clang-r596125 commit b160de1dcc166a9502a69b68b89987319ba12b44, and pahole 1.30 commit 52e071dbb1b6886471bf2c90eab95de89c5b3e0d.

Alpha 1 reproduces the earlier config/build with strict source pins, BTF, arm64 Image, Nabu DTB/pen properties, signed module inventory, dependency and release checks. No feature patches or tuning. Artifact diagnostic only.

## Mandatory stop gates

- Existing [Alpha 16 vendor audit](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/blob/v2.1-linux-6.18/docs/v2.1-alpha16-vendor-gate.md) documents legacy KGSL vs DRM/MSM vendor ABI mismatch, missing secure-service compatibility evidence and inherited LN8000 protection/monitor/regulation disabling properties. The actual legacy device reports a different charge-pump supply. No charging tests, protection changes, tuning or image packaging until hardware topology and safety are established.
- Q2WIP ACK73 BoardConfig includes bring-up debug flags and permissive SELinux; do not import those. Its DT and driver changes require individual review and matched userspace. Do not assume either modern kernel boots ArrowOS 13.
- Import candidates only via pinned commits, license/attribution review, isolated diffs and reproducible CI gates. Priority: battery reporting correctness, touch/pen, suspend, GPU compatibility, then measured efficiency; no overclock, thermal bypass, or game modification.
- Later BakaSU-only integration must verify official manager identity and preserve SELinux, signed modules and hardware config. No root compatibility claims based on compilation.
- No boot.img, flashable ZIP, recovery or partition write from Alpha 1. Hardware validation requires separately approved test plan and verified rollback assets.

## Verified CI results — 26 December 2026

- [Baseline run 51972740687](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/51972740687), commit 3adc7629eec0ddc1b5dd12268799f31fa05664e9: success. Source download, eight B18 fixes, compilation and diagnostics upload passed. Log: `4.14.180-Iron-VMAX-V4-A1`; `Valid ARM64 Image; bytes: 37515776`. Image SHA256: d8f73c39e745b88234a92581fba20658d00056a38f5f9709bd4459934c87fa85. Diagnostic artifact 17922262221, Iron-V4-VMAX-Alpha1-4.14-NOT-FLASHABLE, 16089889 bytes, expires 2027-01-09.
- [Profile run 51973132657](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/51973132657), commit 6c1a5decf4d4e91465a92084952ea0e360887fb3: success. Shell syntax and mocked behavior passed: gaming cleanup, normal passthrough, saver entry/follow, visible apps, active roles, third-party scope, unknown-state refusal, zero hardware writes. Source-only artifact 17920679562, 9863 bytes, expires 2027-03-26.

Both independent cloud CI gates passed. They do not establish an integrated bootable kernel/profile package. Root integration, matching ROM/vendor ABI, real Android profile execution, boot/rollback validation, and measured FPS, temperature, suspend and battery life remain unverified. No flashable package or device changes. Pause baseline monitor at this milestone.
