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
