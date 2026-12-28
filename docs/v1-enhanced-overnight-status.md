# V1 Enhanced development checkpoint — 28 December 2026

Scope: branch `v1-enhanced` only. Known-working E1 unchanged. No physical-device or partition changes.

| Stage | Evidence | Status |
|---|---|---|
| E1 | Physical boot and KSU root reported by user; LZ4 ZRAM; dedup compiled, runtime savings not established | Fallback |
| E2 | [Corrected CI run 52352250750](https://github.com/Shivamprakash190/Iron-Kernel-Nabu/actions/runs/52352250750) | Compilation and temporary-boot packaging passed. Physical tests pending. |
| E3 | [Guarded stable-backport script](../scripts/v1-enhanced-e3-memory-stable.py), [E3 workflow](../.github/workflows/v1-enhanced-e3.yml) | Committed/CI pending. |

E2 temporary-boot artifact ID 18072354307, archive SHA256 c9fb1732ed5c6e747979ad550370f9e47b3ef07cfcdeea7d2f0485a351c659e9; image SHA256 eff1f762979c6c7d7a08bea2d2040e4eba4eb6a7a64dd7d279fa67123c34bbd6. Preserved B24 ramdisk SHA256 bce73bb7267d58be0feeccfd82f0dbeb77fb709e807613fa19be21ab1d30d8a8. AVB NONE checksum verification passed; not key-authenticated or physically tested; no permanent flashing.

## E3 stable patch review
Compared upstream v4.14.180 and v4.14.336 against exact ArrowOS source 1f9fa708d7f57bf5c4b62329c3129b47ac538af6. Verified eight unique exact old-context hunks in vendor mm/zsmalloc.c and mm/vmscan.c; patch script passes syntax and simulated apply/reapply-failure checks.
- Sultan Alsawaf: [zspage migration/free race](https://github.com/gregkh/linux/commit/2505a981114dcb715f8977b8433f7540854851d8), native migrate_read_lock and unlock are present.
- Miaohe Lin: [isolated-page drain race](https://github.com/gregkh/linux/commit/afe8605ca45424629fdddfd85984b442c763dc47), paired smp_mb() exists in zs_unregister_migration.
- Qian Cai: [kswapd classzone/order data races](https://github.com/gregkh/linux/commit/5644e1fbbfe15ad06785502bbfe5751223e5841d), adjusted only to 4.14-stable exact contexts.
Excluded unrelated memcg API rename, physmem macro changes, and zsmalloc compaction accounting patch until all cross-file callers and stats ABI are checked. Do not change LMK thresholds randomly.

## Next
1. Check E3 build and packaging; do not start duplicate CI.
2. Review zsmalloc compaction-accounting fix (Rokudo Yan [2395928158059b8f9858365fce7713ce7fef62e4](https://github.com/gregkh/linux/commit/2395928158059b8f9858365fce7713ce7fef62e4)). It changes include/linux/zsmalloc.h, mm/zsmalloc.c and zram stats consumer; audit every caller with git grep, preserve vendor dedup stats format. Skip if not safe.
3. Audit CPU/GPU power/idle and compatible stable patches. Do not force CPU/GPU clocks or disable thermal protection.
4. Charging: pinned SMB5 driver uses BATT_PROFILE_VOTER for constant_charge_current_max and thermal/JEITA voters; FCC also has override paths (CC_MODE_VOTER), so do not write the battery profile property or assume an independent cap is safe without device-specific arbitration/lifecycle proof. Preserve original charger code until verified.
5. Keep pen/touch, root, ArrowOS vendor/DT, ramdisk and enforcing SELinux. MIUI proprietary services are not kernel features; only compatible native interfaces are candidates.
6. Update exact-whitelist companion for final candidate; preserve installed suite preferences and code. Deliver only structurally verified temporary fastboot IMG/ZIP plus companion; hardware testing remains pending.

User will check in the morning. State genuine progress and deferred features; no unverified performance claims.

## Additional Nabu donor review — 28 Dec 2026
Research only; these candidates are **not** applied yet. Continue after E3 completes; prioritize only individually vetted changes, one build in flight.

- **Mahiro** (likely the user's "Mario"): `utziacre/android_kernel_xiaomi_nabu` default tree is 4.14.190; releases: https://github.com/utziacre/android_kernel_xiaomi_nabu/releases . Highest priority: [KGSL already-signaled fence fast path](https://github.com/utziacre/android_kernel_xiaomi_nabu/commit/07ceef1f94c8d761a39cc64a305d39244ba1e615). The exact insertion context exists in pinned ArrowOS `drivers/gpu/msm/kgsl_sync.c:496`; existing `kgsl_drawobj.c:404` handles NULL as successful already-signaled with pending-bit/ref cleanup; review all callers, fence flag and trace-info lifetime before guarded backport. Potentially cuts callback allocations and CPU overhead, not guaranteed FPS.
- [zram use copy_page](https://github.com/utziacre/android_kernel_xiaomi_nabu/commit/856c208826b01d6b2feff15f8900b9e6ddcc9866): exact read-path context at pinned `zram_drv.c:1333`; ARM64 copy_page exists, but verify source/destination alignment/size and dedup mapping assumptions, since this optimizes only incompressible full-page reads.
- [zram lock ordering](https://github.com/utziacre/android_kernel_xiaomi_nabu/commit/bfe8853fb08aae539034383aec8f2549d2a9d180): old-context matches pinned code, but donor PREEMPT_RT fixes differ from the non-RT ArrowOS zcomp get_cpu_ptr/put_cpu_ptr implementation. Defer until entire lock/mapping lifetime and E2 dedup interactions reviewed (not a mandatory port).
- [ION worker concurrency](https://github.com/utziacre/android_kernel_xiaomi_nabu/commit/e1b2a02002074bc1fe07458f00a8d003fe17b8ca): reject direct port, pinned ArrowOS uses ion_heap_init_deferred_free, not donor heap workqueue. [GMU busy-wait](https://github.com/utziacre/android_kernel_xiaomi_nabu/commit/04fdc35de0559b0bd031c5f68d1e609a13a0144d): three-file spinlock/power-lifetime change, defer until complete prerequisites/atomic context verified. [memcg swappiness](https://github.com/utziacre/android_kernel_xiaomi_nabu/commit/5d07bb71b5d491481457a0850b942e74f04bd728) requires earlier reclaim algorithm allowing values >100; do not independently increase limit. Do not import PREEMPT_RT, MGLRU series or reverted SCHED_RR worker patches as isolated commits; no security mitigation removal.
- **Dragon** (Yue Nan, v4 2025-06-25): public port release notes identify 4.19 lock backports, EROFS worker prioritization, F2FS contention fixes and pen/keyboard support for HyperOS A14/15 (https://t.me/s/NabuPortsHub/952). Direct release source not verified. Seek original stable 4.14 patches and check filesystem/driver dependencies. No bulk lock/FS backports.
- **Moon** (Amktiao, 2026-01-09 & 02-09): release notes (https://t.me/s/NabuPortsHub?q=%23HyperOS) report focused-task scheduling, GPU frequency prediction, FUSE/F2FS and UI latency changes; exact Nabu release source not verified. Public related `Amktiao/kernel_xiaomi_sm8150` default dev is 4.14.173, not proof of the new Moon build. Audit original individual patches if obtainable. Reject disabling touch ESD protection, game module blocking, incompatible HyperOS service nodes, and blanket 5.10/6.19 sync. Keep V1 auto profiles and current touch firmware.
- **Other trees**: checked Makefile versions `dev-harsh1998/android_kernel_xiaomi_nabu` 4.14.356, `Kuugo2002/xiaomi_kernel_nabu` 4.14.336, `Dark-Matter7232/kernel_msm-4.14-nabu` 4.14.329, `Rohail33/Realking_kernel_nabu` 4.14.320, `AviderMin/android_kernel_xiaomi_nabu` 4.14.336. Dev-harsh [pen accuracy](https://github.com/dev-harsh1998/android_kernel_xiaomi_nabu/commit/d763d2292213006a6abeb10b314dda1869339149) explicitly requires [matched HyperOS touch firmware](https://github.com/dev-harsh1998/android_kernel_xiaomi_nabu/commit/cf11b2975266fe334190974d7246302de419a23e) or severe stylus drift; defer (preserve working pen). Kuugo recent changes were largely workflow/packaging; Realking and Dark Matter audio changes not priority. Continue E3 stable work first and verify real measured effects after final device test.
