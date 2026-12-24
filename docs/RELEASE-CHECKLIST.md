# Iron Kernel B24 release preparation

Current status: **source export verified; Iron Kernel branding applied; source-only pre-release published; no public flashable installer**.

## 1. Export corresponding source

1. Add `.github/workflows/source-export-b24.yml` to the main branch.
2. In [Actions](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions), select the **Iron Kernel B24 Source Export** workflow, run it on main, then wait for success.
3. Download the **IronFist-B24-Corresponding-Source** artifact. It includes a tar.gz plus SHA-256 and archive manifest. Confirm the archive contains the complete patched kernel tree, BakaSU checkout, licenses, build recipe, exact pins, input and final config, and build patches. Preserve the original upstream notices.
4. Verify the new build logs and compare its recorded kernel Image SHA-256 with the original [B24 run](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51504517978). Build metadata may affect binary identity; investigate any difference before claiming reproducibility.
5. **Completed for B24:** source export run [#1](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51529306213) succeeded, the archive checksum matched, and the source-only [vB24-beta release](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/releases/tag/vB24-beta) was published.

### Naming policy

- Visible project/release branding is **Iron Kernel**.
- The B24 binary still reports its original internal string `4.14.180-IronFist-Reforged`.
- The internal kernel release string will change to Iron Kernel in the next rebuild; that rebuild must produce a new source export and release asset.

## 2. Before a flashable public beta

- [ ] Review and test an SELinux-enforcing kernel configuration; document any diagnostic build that remains permissive.
- [ ] Review BakaSU preinit and manager compatibility.
- [ ] Investigate the display ESD IRQ warning without disabling protection.
- [ ] Construct and test an installer that obtains the user’s own matching boot image and repacks it with the correct headers, ramdisk and boot parameters. Validate the exact ROM and boot layout, abort for unsupported devices or formats, preserve recovery backups and do not switch slots automatically.
- [ ] Verify test boot, persistent boot, reboot and restore on supported hardware; do not claim compatibility with untested ROMs.
- [ ] Audit installer and packaged content for license compatibility, personal information and proprietary material.
- [ ] Review companion app/script sources and security implications separately.
- [x] Validate source release asset and checksums.

Do not upload a personal stock boot backup, slot-specific repacked boot image, proprietary ramdisk without redistribution permission, or unreviewed third-party root/game modules.

## 3. GitHub release

The verified source-only [vB24-beta release](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/releases/tag/vB24-beta) is published. Suggested tag for the next rebuilt internal Iron Kernel version: `vB25-beta` (or a new build number if code changes). Target the exact corresponding build commit. Mark experimental releases as pre-release and attach the matching source archive and checksum.

Until the installer is ready, publish source and documentation only; do not label a raw kernel Image or personal boot image flashable. No public flashable Iron Kernel installer has been produced.
