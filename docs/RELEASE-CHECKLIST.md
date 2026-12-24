# B24 release preparation

Current status: **developer-tested diagnostic beta; no public flashable installer**.

## 1. Export corresponding source

1. Add `.github/workflows/source-export-b24.yml` to the main branch.
2. In [Actions](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions), select **IronFist B24 Source Export**, run it on main, then wait for success.
3. Download the **IronFist-B24-Corresponding-Source** artifact. It includes a tar.gz plus SHA-256 and archive manifest. Confirm the archive contains the complete patched kernel tree, BakaSU checkout, licenses, build recipe, exact pins, input and final config, and build patches. Preserve the original upstream notices.
4. Verify the new build logs and compare its recorded kernel Image SHA-256 with the original [B24 run](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/actions/runs/51504517978). Build metadata may affect binary identity; investigate any difference before claiming reproducibility.
5. If offering a kernel binary, provide corresponding source with equivalent persistent access (not just an expiring Actions artifact). Publish the source archive and checksum with the applicable notices after checking redistribution rights. The new workflow has not yet been executed or verified on GitHub.

## 2. Before a flashable public beta

- [ ] Review and test an SELinux-enforcing kernel configuration; document any diagnostic build that remains permissive.
- [ ] Review BakaSU preinit and manager compatibility.
- [ ] Investigate the display ESD IRQ warning without disabling protection.
- [ ] Construct and test an installer that obtains the user's own matching boot image and repacks it with the correct headers, ramdisk and boot parameters. Validate the exact ROM and boot layout, abort for unsupported devices or formats, preserve recovery backups and do not switch slots automatically.
- [ ] Verify test boot, persistent boot, reboot and restore on supported hardware; do not claim compatibility with untested ROMs.
- [ ] Audit installer and packaged content for license compatibility, personal information and proprietary material.
- [ ] Review companion app/script sources and security implications separately.
- [ ] Validate release assets and checksums.

Do not upload a personal stock boot backup, slot-specific repacked boot image, proprietary ramdisk without redistribution permission, or unreviewed third-party root/game modules.

## 3. GitHub release

After the source export is verified and all relevant packaging gates are satisfied, open [New release](https://github.com/Shivamprakash190/IronFist-Kernel-Nabu/releases/new).

Suggested tag: `vB24-beta` (or a new build number if code is changed). Target the exact corresponding build commit. Mark experimental releases as pre-release, attach appropriate source archive and checksum, and use the B24 section of `CHANGELOG.md` for notes.

Until the installer is ready, publish source and documentation only; do not label a raw kernel Image or personal boot image flashable. No public flashable B24 installer has been produced.
