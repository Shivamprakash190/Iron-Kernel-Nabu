# Nabu crDroid BakaSU A2

Kernel compile test only. Do not flash the raw Image.gz or a diagnostics archive.

The compressed configuration comes from the embedded IKCONFIG in boot image SHA-256 d5d4924eb845d7efbb3f8ace132e23aebb76a2ce7c3fbcb2f56ec39c1c2aabf5. The source revision matches the kernel banner. The first build uses LLVM 18 instead of the original Android Clang 22.0.2. Review the config diff and module ABI before device testing.

The legacy integration uses BakaSU 4ccbfff022d30158990098e915066f10dc273534 with preinit disabled as in VMAX A3. The execution hooks skip file-only calls. No boot image, ramdisk, signing keys or partition data are included.

Pending validation includes the kernel release, module compatibility, matching BakaSU manager, SELinux behavior, verified fallback, pen, touch, Wi-Fi and suspend. No device tests have been performed on this candidate.

## Alpha 2 compile result

[Run 52105447865](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/52105447865) passed on commit 5a2dca25de479aff017fd6b83e1f8656d6935260. Both A1 attempts stopped with exit 143 during full LTO. The shutdown cause was not established. A2 enabled ThinLTO with two backend workers and saved prelink evidence separately. The Image build, BakaSU object and System.map checks, gzip test and SHA256SUMS creation passed.

Release string `4.14.357-perf-gf3f07e3a4178-dirty` differs from stock. Check module compatibility before packaging. No DTB, boot image, installer or device validation is claimed. The artifact is a kernel-only engineering build. Root and manager operation remain untested.
