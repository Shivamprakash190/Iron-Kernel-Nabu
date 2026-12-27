# Nabu crDroid BakaSU A1

Kernel compile test only. Do not flash the raw Image.gz or a diagnostics archive.

The compressed configuration comes from the embedded IKCONFIG in boot image SHA-256 d5d4924eb845d7efbb3f8ace132e23aebb76a2ce7c3fbcb2f56ec39c1c2aabf5. The source revision matches the kernel banner. The first build uses LLVM 18 instead of the original Android Clang 22.0.2. Review the config diff and module ABI before device testing.

The legacy integration uses BakaSU 4ccbfff022d30158990098e915066f10dc273534 with preinit disabled as in VMAX A3. The execution hooks skip file-only calls. No boot image, ramdisk, signing keys or partition data are included.

Pending validation includes the kernel release, module compatibility, matching BakaSU manager, SELinux behavior, verified fallback, pen, touch, Wi-Fi and suspend. No device tests have been performed on this candidate.
