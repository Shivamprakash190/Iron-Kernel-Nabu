# VMAX Alpha 2 boot layout audit

26 December 2026. [Audit run 51984467150](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/51984467150) passed, job 160728248883. [Metadata artifact 17925789910](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/51984467150/artifacts/17925789910). Profile CI 51984467060 also succeeded.

Reference V1 B24 SHA256: `700e8ee25bfde9081673bfe9db43edaff2df7e53ee87b7030c197df08dd4ae63`. Alpha 2 Image SHA256: `ee32f025ded301498fd23d04fee2048b089376bb8272580d6bc85851ae9ad313`. BoardConfig pinned at `7e9a0055afb8e9f5c4d647216bf796b42225e593`.

- Header v3, 1580 bytes, page 4096; partition 134217728 bytes.
- Both kernel payloads 37515776 bytes; reference ramdisk 26841504 bytes, SHA256 `bce73bb7267d58be0feeccfd82f0dbeb77fb709e807613fa19be21ab1d30d8a8`.
- Reference and estimated candidate payload end 64368640 bytes, equal to original AVB image extent and vbmeta offset; vbmeta size 704 bytes.
- Both ARM64 text offsets 524288 and image size fields 43921408.

Log: `PASS: pinned reference and candidate hashes, header v3, ARM64 image and layout capacity; no repack performed.`

This is a layout-only check. AVB footer structure is not signature verification; the old signature cannot authenticate a changed payload. Vendor_boot, DTBO, module ABI, exact ROM compatibility, BakaSU manager/root runtime (diagnostic preinit disabled), real profile behavior, physical boot and rollback remain unverified. No flashable package, repack, partition changes or device flashing. No hardware tuning. Monitoring pauses at this milestone.
