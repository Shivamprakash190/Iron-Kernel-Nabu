# Iron Kernel V3 — Battery Extreme (experimental)
 
Target: Xiaomi Pad 5 (nabu), ArrowOS Android 13, pinned Linux 4.14.180 source; V2 remains unchanged.
 
## Kernel changes
- Restore the original ArrowOS 100 Hz tick (V2: 300 Hz). Preserve tickless idle, CPU idle, suspend and power-efficient workqueues.
- Retain schedutil, WALT, CPU boost driver and LZ4 ZRAM.
- New `/sys/module/cpu_boost/parameters/iron_battery_mode` defaults to Y: ordinary input-event and touch-IRQ boosts are suppressed, including already queued ordinary boost work when it starts. Power-key boost remains unchanged. Writing N restores the upstream boost paths; ROM-written frequency and scheduler settings may still influence overall power.
- KGSL response window defaults to the original 10 ms instead of V2's experimental 8 ms. Set `iron_gpu_responsive` to Y only for comparison testing.
- Keep Novatek touch bounds/signed-error fixes, but do not force game mode in the kernel. Preserve the upstream touch and pen behavior.
- Experimental permissive boot requested with `androidboot.selinux=permissive`; runtime SELinux status still depends on Android's boot/init behavior. This weakens device security; not for production or public stable release.
- No overclocking, undervolting, forced CPU offline, battery gauge manipulation, charger bypass, thermal overrides, or app killing.
 
## Validation
CI checks the resolved kernel config, runs targeted preflight compilation and verifies the release string and root symbols. Build output is a raw Image, NOT FLASHABLE.
 
After a successful build and developer-controlled boot, confirm actual runtime SELinux status, CPU idle residency, idle frequency and wakeup behavior, CPU input boost parameter, GPU parameter, touch and Smart Pen, battery temperature, suspend/resume and charge reporting. Compare 30-minute screen-on reading and 1-hour screen-off tests with V2 at matched brightness, refresh rate and network state. Report battery current and temperature, plus perceived lag. A longer battery run and repeat trials are necessary before claiming battery gains. The prior device audit showed inconsistent battery health readings; software tuning cannot restore worn cells.
