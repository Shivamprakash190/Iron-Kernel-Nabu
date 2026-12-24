# Iron Kernel v2

Iron Kernel v2 is a performance-and-stability update for Xiaomi Pad 5 (nabu). It is intentionally focused on fair, device-side improvements. It does not include aim assist, recoil automation, input injection, or any other game cheat.

## v2 changes

- 300 Hz scheduler tick for smoother frame pacing and touch latency.
- `schedutil` as the default CPU-frequency governor so boost is responsive while avoiding the unnecessary heat of an always-performance policy.
- Keep WALT scheduling, ZRAM, and LZ4 compression enabled for the ArrowOS 4.14 base used by this project.
- Keep the existing Smart Pen and Novatek Touch Engine changes isolated from the new scheduler configuration.
- Add build-time checks for the v2 config and kernel release string.

## Safety and testing

The v2 build is a development artifact until it has been boot-tested on the developer's own nabu with a matching ArrowOS ramdisk. Back up the original boot image first. Do not flash a GitHub artifact directly unless it is explicitly packaged and verified for the exact ROM build.

Recommended validation order:

1. Build and inspect the artifact and config diff.
2. Boot it temporarily with a known-good recovery path.
3. Test touch, Smart Pen, Wi-Fi, audio, suspend/resume, and 30 minutes of BGMI.
4. Compare temperature, frame pacing, battery drain, and crash logs with B24.

## Scope boundary

An aim-assist or automatic-aim feature is not part of Iron Kernel. It would modify game input to gain an unfair advantage and could trigger an account ban. The safe alternative is a low-latency touch/display profile and a transparent performance governor that works for all applications.
