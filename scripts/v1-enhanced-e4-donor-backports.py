#!/usr/bin/env python3
"""E4 staged donor backports for Iron V1 Enhanced (after E3, not yet built).

Sources:
 - Sultan Alsawaf, Mahiro KGSL fence fast path:
   https://github.com/utziacre/android_kernel_xiaomi_nabu/commit/07ceef1f94c8d761a39cc64a305d39244ba1e615
 - Mark-PK Tsai, Mahiro ZRAM full-page copy:
   https://github.com/utziacre/android_kernel_xiaomi_nabu/commit/856c208826b01d6b2feff15f8900b9e6ddcc9866
   Adapted to check both mappings are page-aligned before calling copy_page.
 - Rokudo Yan, stable zsmalloc compaction accounting:
   https://github.com/gregkh/linux/commit/2395928158059b8f9858365fce7713ce7fef62e4
   Preserve public struct zs_pool_stats and vendor ZRAM mm_stat layout: use
   private atomic cumulative counter and return actual per-call reclaimed pages.

Base: ArrowOS-Devices/android_kernel_xiaomi_nabu
1f9fa708d7f57bf5c4b62329c3129b47ac538af6 with E1/E2/E3 changes.
No thermal, charging, touch, pen, clock, root or scheduler-policy changes.
"""
import argparse
import json
import subprocess
from pathlib import Path

PATCHES = json.loads("[{\"path\":\"drivers/gpu/msm/kgsl_sync.c\",\"old\":\"\\tfence = sync_file_get_fence(fd);\\n\\tif (fence == NULL)\\n\\t\\treturn ERR_PTR(-EINVAL);\\n\\n\\t/* create the callback */\\n\\tkcb = kzalloc(sizeof(*kcb), GFP_ATOMIC);\",\"new\":\"\\tfence = sync_file_get_fence(fd);\\n\\tif (fence == NULL)\\n\\t\\treturn ERR_PTR(-EINVAL);\\n\\n\\tif (test_bit(DMA_FENCE_FLAG_SIGNALED_BIT, &fence->flags)) {\\n\\t\\tdma_fence_put(fence);\\n\\t\\treturn NULL;\\n\\t}\\n\\n\\t/* create the callback */\\n\\tkcb = kzalloc(sizeof(*kcb), GFP_ATOMIC);\"},{\"path\":\"mm/zsmalloc.c\",\"old\":\"\\tatomic_long_t pages_allocated;\\n\\n\\tstruct zs_pool_stats stats;\\n\\n\\t/* Compact classes */\",\"new\":\"\\tatomic_long_t pages_allocated;\\n\\n\\t/* Cumulative storage is atomic; exported stats remain unchanged. */\\n\\tatomic_long_t pages_compacted;\\n\\n\\t/* Compact classes */\"},{\"path\":\"mm/zsmalloc.c\",\"old\":\"static void __zs_compact(struct zs_pool *pool, struct size_class *class)\\n{\\n\\tstruct zs_compact_control cc;\\n\\tstruct zspage *src_zspage;\\n\\tstruct zspage *dst_zspage = NULL;\\n\\n\\tspin_lock(&class->lock);\",\"new\":\"static unsigned long __zs_compact(struct zs_pool *pool,\\n\\t\\t\\t\\t  struct size_class *class)\\n{\\n\\tstruct zs_compact_control cc;\\n\\tstruct zspage *src_zspage;\\n\\tstruct zspage *dst_zspage = NULL;\\n\\tunsigned long pages_freed = 0;\\n\\n\\tspin_lock(&class->lock);\"},{\"path\":\"mm/zsmalloc.c\",\"old\":\"\\t\\t\\tfree_zspage(pool, class, src_zspage);\\n\\t\\t\\tpool->stats.pages_compacted += class->pages_per_zspage;\\n\\t\\t}\",\"new\":\"\\t\\t\\tfree_zspage(pool, class, src_zspage);\\n\\t\\t\\tpages_freed += class->pages_per_zspage;\\n\\t\\t}\"},{\"path\":\"mm/zsmalloc.c\",\"old\":\"\\tif (src_zspage)\\n\\t\\tputback_zspage(class, src_zspage);\\n\\n\\tspin_unlock(&class->lock);\\n}\\n\\nunsigned long zs_compact(struct zs_pool *pool)\\n{\\n\\tint i;\\n\\tstruct size_class *class;\\n\\n\\tfor (i = ZS_SIZE_CLASSES - 1; i >= 0; i--) {\",\"new\":\"\\tif (src_zspage)\\n\\t\\tputback_zspage(class, src_zspage);\\n\\n\\tspin_unlock(&class->lock);\\n\\n\\treturn pages_freed;\\n}\\n\\nunsigned long zs_compact(struct zs_pool *pool)\\n{\\n\\tint i;\\n\\tstruct size_class *class;\\n\\tunsigned long pages_freed = 0;\\n\\n\\tfor (i = ZS_SIZE_CLASSES - 1; i >= 0; i--) {\"},{\"path\":\"mm/zsmalloc.c\",\"old\":\"\\t\\t__zs_compact(pool, class);\\n\\t}\\n\\n\\treturn pool->stats.pages_compacted;\\n}\\nEXPORT_SYMBOL_GPL(zs_compact);\\n\\nvoid zs_pool_stats(struct zs_pool *pool, struct zs_pool_stats *stats)\\n{\\n\\tmemcpy(stats, &pool->stats, sizeof(struct zs_pool_stats));\\n}\",\"new\":\"\\t\\tpages_freed += __zs_compact(pool, class);\\n\\t}\\n\\tatomic_long_add(pages_freed, &pool->pages_compacted);\\n\\n\\treturn pages_freed;\\n}\\nEXPORT_SYMBOL_GPL(zs_compact);\\n\\nvoid zs_pool_stats(struct zs_pool *pool, struct zs_pool_stats *stats)\\n{\\n\\tstats->pages_compacted = atomic_long_read(&pool->pages_compacted);\\n}\"},{\"path\":\"mm/zsmalloc.c\",\"old\":\"\\tpages_freed = pool->stats.pages_compacted;\\n\\t/*\\n\\t * Compact classes and calculate compaction delta.\\n\\t * Can run concurrently with a manually triggered\\n\\t * (by user) compaction.\\n\\t */\\n\\tpages_freed = zs_compact(pool) - pages_freed;\",\"new\":\"\\t/*\\n\\t * Return only pages freed by this compaction, which can run\\n\\t * concurrently with a manually triggered (by user) compaction.\\n\\t */\\n\\tpages_freed = zs_compact(pool);\"},{\"path\":\"mm/zsmalloc.c\",\"old\":\"\\tpool = kzalloc(sizeof(*pool), GFP_KERNEL);\\n\\tif (!pool)\\n\\t\\treturn NULL;\\n\\n\\tinit_deferred_free(pool);\",\"new\":\"\\tpool = kzalloc(sizeof(*pool), GFP_KERNEL);\\n\\tif (!pool)\\n\\t\\treturn NULL;\\n\\n\\tatomic_long_set(&pool->pages_compacted, 0);\\n\\tinit_deferred_free(pool);\"},{\"path\":\"drivers/block/zram/zram_drv.c\",\"old\":\"\\tif (size == PAGE_SIZE) {\\n\\t\\tdst = kmap_atomic(page);\\n\\t\\tmemcpy(dst, src, PAGE_SIZE);\\n\\t\\tkunmap_atomic(dst);\\n\\t\\tret = 0;\\n\\t} else {\",\"new\":\"\\tif (size == PAGE_SIZE) {\\n\\t\\tdst = kmap_atomic(page);\\n\\t\\t/* Only full, page-aligned mappings use the fast path. */\\n\\t\\tif (IS_ALIGNED((unsigned long)src, PAGE_SIZE) &&\\n\\t\\t    IS_ALIGNED((unsigned long)dst, PAGE_SIZE))\\n\\t\\t\\tcopy_page(dst, src);\\n\\t\\telse\\n\\t\\t\\tmemcpy(dst, src, PAGE_SIZE);\\n\\t\\tkunmap_atomic(dst);\\n\\t\\tret = 0;\\n\\t} else {\"}]")

EXPECTED_USERS = {
    "kgsl_sync_fence_async_wait": {
        "drivers/gpu/msm/kgsl_sync.c", "drivers/gpu/msm/kgsl_sync.h",
        "drivers/gpu/msm/kgsl.c", "drivers/gpu/msm/kgsl_drawobj.c",
    },
    "zs_compact": {
        "include/linux/zsmalloc.h", "mm/zsmalloc.c", "drivers/block/zram/zram_drv.c",
    },
    "zs_pool_stats": {
        "include/linux/zsmalloc.h", "mm/zsmalloc.c", "drivers/block/zram/zram_drv.c",
    },
    "pages_compacted": {
        "include/linux/zsmalloc.h", "mm/zsmalloc.c", "drivers/block/zram/zram_drv.c",
    },
}

def require(root, path, snippet):
    if snippet not in (root / path).read_text():
        raise SystemExit(f"Prerequisite mismatch: {path}: {snippet!r}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    root = args.source.resolve()
    for name, expected in EXPECTED_USERS.items():
        cmd = ["git", "-C", str(root), "grep", "-l", "-w", name, "--", "*.c", "*.h"]
        found = set(subprocess.check_output(cmd, text=True).splitlines())
        if found != expected:
            raise SystemExit(f"Unreviewed or missing callers of {name}: {found ^ expected}")
    require(root, "drivers/gpu/msm/kgsl.c",
            "if (handle == NULL)\n\t\tgpuobj_free_fence_func(entry);")
    require(root, "drivers/gpu/msm/kgsl_drawobj.c",
            "if (IS_ERR_OR_NULL(event->handle)) {")
    require(root, "drivers/gpu/msm/kgsl_drawobj.c",
            "syncobj->synclist = kcalloc(count,")
    require(root, "drivers/gpu/msm/kgsl_drawobj.c",
            "clear_bit(event->id, &syncobj->pending);")
    require(root, "include/linux/dma-fence.h",
            "DMA_FENCE_FLAG_SIGNALED_BIT,")
    require(root, "drivers/block/zram/zram_drv.c",
            "zs_compact(zram->mem_pool);\n\tup_read(&zram->init_lock);")
    require(root, "include/linux/zsmalloc.h",
            "struct zs_pool_stats {\n\t/* How many pages were migrated (freed) */\n\tunsigned long pages_compacted;")
    require(root, "drivers/block/zram/zram_drv.c",
            "pool_stats.pages_compacted,\n\t\t\tzram_dedup_dup_size(zram),")
    require(root, "arch/arm64/include/asm/page.h",
            "extern void copy_page(void *to, const void *from);")
    updates = {}
    for h in PATCHES:
        p = root / h["path"]
        original = updates.get(p, p.read_text())
        if original.count(h["old"]) != 1 or h["new"] in original:
            raise SystemExit(f"Exact-context mismatch/already applied: {h['path']}; no writes.")
        updates[p] = original.replace(h["old"], h["new"], 1)
    if "pool->stats" in updates[root / "mm/zsmalloc.c"]:
        raise SystemExit("Unexpected private stats references remain.")
    print(f"Verified {len(PATCHES)} exact hunks in {len(updates)} files and reviewed caller sets.")
    if not args.check:
        for p, data in updates.items():
            p.write_text(data)
        print("E4 staged backports applied; run git diff --check, compile, and inspect packaging.")

if __name__ == "__main__":
    main()
