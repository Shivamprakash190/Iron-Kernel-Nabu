# Nabu crDroid BakaSU A2

Kernel compile test only. Do not flash the raw Image.gz or a diagnostics archive.

The compressed configuration comes from the embedded IKCONFIG in boot image SHA-256 d5d4924eb845d7efbb3f8ace132e23aebb76a2ce7c3fbcb2f56ec39c1c2aabf5. The source revision matches the kernel banner. The first build uses LLVM 18 instead of the original Android Clang 22.0.2. Review the config diff and module ABI before device testing.

The legacy integration uses BakaSU 4ccbfff022d30158990098e915066f10dc273534 with preinit disabled as in VMAX A3. The execution hooks skip file-only calls. No boot image, ramdisk, signing keys or partition data are included.

Pending validation includes the kernel release, module compatibility, matching BakaSU manager, SELinux behavior, verified fallback, pen, touch, Wi-Fi and suspend. No device tests have been performed on this candidate.

## Alpha 2 compile result

[Run 52105447865](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/52105447865) passed on commit 5a2dca25de479aff017fd6b83e1f8656d6935260. Both A1 attempts stopped with exit 143 during full LTO. The shutdown cause was not established. A2 enabled ThinLTO with two backend workers and saved prelink evidence separately. The Image build, BakaSU object and System.map checks, gzip test and SHA256SUMS creation passed.

Release string `4.14.357-perf-gf3f07e3a4178-dirty` differs from stock. Check module compatibility before packaging. No DTB, boot image, installer or device validation is claimed. The artifact is a kernel-only engineering build. Root and manager operation remain untested.

## A2 private boot test preparation

The downloaded Image.gz matched the Actions checksum 1275a77fd8eb74ace2bfeeeb071342ecfcec7ef7750d5a65f1caea291e266fc6. Decoded both embedded kallsyms tables and compared the named exports by section and CRC. All 7,373 regular and 5,018 GPL exports matched, including module_layout. Both kernels enable MODVERSIONS. In this revision kernel/module.c same_magic skips the release token for modules with CRCs. Actual vendor modules, unversioned modules and runtime behavior remain untested.

A private 128 MiB v3 boot test image was assembled from the matching original with the same ramdisk (SHA-256 b31e7ca6144244b36ed88e6c78c3d791e18a85547f2b4308d34210e652976ff0). Verified the kernel bytes, ramdisk bytes, layout and updated SHA-256 boot descriptor using the original AVB algorithm NONE. This does not confer a trusted signature. Output SHA-256 b121197cae34978a615bf11951affa13613be20f130e20af3b9e654aa1b1b9d0. No boot image is posted here. No device write, boot or root confirmation. Only consider temporary boot on the matching build with confirmed unlocked bootloader and working recovery access.

## A2 device boot report — 2026-12-27

The tester reached Termux and reported `uname -r` = `4.14.357-perf-gf3f07e3a4178-dirty`, matching the A2 release. This supersedes the earlier pending boot status. Unprivileged `getenforce` returned permission denied. SELinux mode, BakaSU manager access, root grants, hardware behavior and persistence across reboot remain unverified.

## A2 root confirmation — 2026-12-27

The tester reported working su after force-stopping apps. The cause of the initial failure is unknown. Termux opened a root shell and /system/bin/su returned uid=0(root), gid=0(root), context=u:r:ksu:s0. The privileged getenforce check returned Enforcing. This confirms root and SELinux mode for the reported session. Reboot persistence and hardware testing remain unverified.

### A2 snapshot at 12 minutes uptime

The tester reported the matching A2 release with root and SELinux enforcing. Load averages were 3.54, 3.25 and 2.16. Battery readings were 76%, 29.5 °C, current_now 986815 µA and voltage_now 3966054 µV. Charging state and workload were not recorded. KGSL exposed 257, 345, 427, 499.2, 585 and 675 MHz, matching the earlier frequency list. This sample does not measure sustained GPU clocks, frame rate, battery life or stability under load.
