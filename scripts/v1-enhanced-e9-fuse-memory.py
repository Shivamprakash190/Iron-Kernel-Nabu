#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Iron V1 E9: reviewed Linux 4.14 stable FUSE and memory correctness fixes.
Includes the SLUB freechain fix and its required correction as one logical fix.
Apply after E3-E8; validate all exact contexts before writes.
"""
import argparse
import json
from pathlib import Path

PATCHES = json.loads("[{\"path\":\"fs/fuse/file.c\",\"old\":\"#include <linux/swap.h>\\n#include <linux/falloc.h>\\n#include <linux/uio.h>\\n\",\"new\":\"#include <linux/swap.h>\\n#include <linux/falloc.h>\\n#include <linux/uio.h>\\n#include <linux/fs.h>\\n\",\"source\":\"31070f6ccec09f3bd4f1e28cd1e592fa4f3ba0b6\"},{\"path\":\"fs/fuse/file.c\",\"old\":\"\\t\\tstruct iovec *iov = iov_page;\\n\\n\\t\\tiov->iov_base = (void __user *)arg;\\n\\t\\tiov->iov_len = _IOC_SIZE(cmd);\\n\\n\\t\\tif (_IOC_DIR(cmd) & _IOC_WRITE) {\\n\\t\\t\\tin_iov = iov;\",\"new\":\"\\t\\tstruct iovec *iov = iov_page;\\n\\n\\t\\tiov->iov_base = (void __user *)arg;\\n\\n\\t\\tswitch (cmd) {\\n\\t\\tcase FS_IOC_GETFLAGS:\\n\\t\\tcase FS_IOC_SETFLAGS:\\n\\t\\t\\tiov->iov_len = sizeof(int);\\n\\t\\t\\tbreak;\\n\\t\\tdefault:\\n\\t\\t\\tiov->iov_len = _IOC_SIZE(cmd);\\n\\t\\t\\tbreak;\\n\\t\\t}\\n\\n\\t\\tif (_IOC_DIR(cmd) & _IOC_WRITE) {\\n\\t\\t\\tin_iov = iov;\",\"source\":\"31070f6ccec09f3bd4f1e28cd1e592fa4f3ba0b6\"},{\"path\":\"fs/fuse/dir.c\",\"old\":\"\\tif (!parent)\\n\\t\\treturn -ENOENT;\\n\\n\\tinode_lock(parent);\\n\\tif (!S_ISDIR(parent->i_mode))\\n\\t\\tgoto unlock;\\n\",\"new\":\"\\tif (!parent)\\n\\t\\treturn -ENOENT;\\n\\n\\tinode_lock_nested(parent, I_MUTEX_PARENT);\\n\\tif (!S_ISDIR(parent->i_mode))\\n\\t\\tgoto unlock;\\n\",\"source\":\"bda9a71980e083699a0360963c0135657b73f47a\"},{\"path\":\"mm/memory.c\",\"old\":\"\\t\\t\\tunsigned long addr, unsigned long end,\\n\\t\\t\\tunsigned long pfn, pgprot_t prot)\\n{\\n\\tpte_t *pte;\\n\\tspinlock_t *ptl;\\n\\tint err = 0;\\n\\n\\tpte = pte_alloc_map_lock(mm, pmd, addr, &ptl);\\n\\tif (!pte)\\n\\t\\treturn -ENOMEM;\\n\\tarch_enter_lazy_mmu_mode();\",\"new\":\"\\t\\t\\tunsigned long addr, unsigned long end,\\n\\t\\t\\tunsigned long pfn, pgprot_t prot)\\n{\\n\\tpte_t *pte, *mapped_pte;\\n\\tspinlock_t *ptl;\\n\\tint err = 0;\\n\\n\\tmapped_pte = pte = pte_alloc_map_lock(mm, pmd, addr, &ptl);\\n\\tif (!pte)\\n\\t\\treturn -ENOMEM;\\n\\tarch_enter_lazy_mmu_mode();\",\"source\":\"90a3e375d324b2255b83e3dd29e99e2b05d82aaf\"},{\"path\":\"mm/memory.c\",\"old\":\"\\t\\tpfn++;\\n\\t} while (pte++, addr += PAGE_SIZE, addr != end);\\n\\tarch_leave_lazy_mmu_mode();\\n\\tpte_unmap_unlock(pte - 1, ptl);\\n\\treturn err;\\n}\\n\",\"new\":\"\\t\\tpfn++;\\n\\t} while (pte++, addr += PAGE_SIZE, addr != end);\\n\\tarch_leave_lazy_mmu_mode();\\n\\tpte_unmap_unlock(mapped_pte, ptl);\\n\\treturn err;\\n}\\n\",\"source\":\"90a3e375d324b2255b83e3dd29e99e2b05d82aaf\"},{\"path\":\"mm/slub.c\",\"old\":\"\\tva_end(args);\\n}\\n\\nstatic void print_trailer(struct kmem_cache *s, struct page *page, u8 *p)\\n{\\n\\tunsigned int off;\\t/* Offset of last byte */\",\"new\":\"\\tva_end(args);\\n}\\n\\nstatic bool freelist_corrupted(struct kmem_cache *s, struct page *page,\\n\\t\\t\\t       void **freelist, void *nextfree)\\n{\\n\\tif ((s->flags & SLAB_CONSISTENCY_CHECKS) &&\\n\\t    !check_valid_pointer(s, page, nextfree) && freelist) {\\n\\t\\tobject_err(s, page, *freelist, \\\"Freechain corrupt\\\");\\n\\t\\t*freelist = NULL;\\n\\t\\tslab_fix(s, \\\"Isolate corrupted freechain\\\");\\n\\t\\treturn true;\\n\\t}\\n\\n\\treturn false;\\n}\\n\\nstatic void print_trailer(struct kmem_cache *s, struct page *page, u8 *p)\\n{\\n\\tunsigned int off;\\t/* Offset of last byte */\",\"source\":\"52f23478081ae0dcdb95d1650ea1e7d52d586829+dc07a728d49cf025f5da2c31add438d839d076c0\"},{\"path\":\"mm/slub.c\",\"old\":\"static inline void dec_slabs_node(struct kmem_cache *s, int node,\\n\\t\\t\\t\\t\\t\\t\\tint objects) {}\\n\\n#endif /* CONFIG_SLUB_DEBUG */\\n\\n/*\",\"new\":\"static inline void dec_slabs_node(struct kmem_cache *s, int node,\\n\\t\\t\\t\\t\\t\\t\\tint objects) {}\\n\\nstatic bool freelist_corrupted(struct kmem_cache *s, struct page *page,\\n\\t\\t\\t       void **freelist, void *nextfree)\\n{\\n\\treturn false;\\n}\\n#endif /* CONFIG_SLUB_DEBUG */\\n\\n/*\",\"source\":\"52f23478081ae0dcdb95d1650ea1e7d52d586829+dc07a728d49cf025f5da2c31add438d839d076c0\"},{\"path\":\"mm/slub.c\",\"old\":\"\\t\\tvoid *prior;\\n\\t\\tunsigned long counters;\\n\\n\\t\\tdo {\\n\\t\\t\\tprior = page->freelist;\\n\\t\\t\\tcounters = page->counters;\",\"new\":\"\\t\\tvoid *prior;\\n\\t\\tunsigned long counters;\\n\\n\\t\\t/*\\n\\t\\t * If 'nextfree' is invalid, it is possible that the object at\\n\\t\\t * 'freelist' is already corrupted.  So isolate all objects\\n\\t\\t * starting at 'freelist'.\\n\\t\\t */\\n\\t\\tif (freelist_corrupted(s, page, &freelist, nextfree))\\n\\t\\t\\tbreak;\\n\\n\\t\\tdo {\\n\\t\\t\\tprior = page->freelist;\\n\\t\\t\\tcounters = page->counters;\",\"source\":\"52f23478081ae0dcdb95d1650ea1e7d52d586829+dc07a728d49cf025f5da2c31add438d839d076c0\"}]")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    root = args.source.resolve()
    updates = {}
    for h in PATCHES:
        p = root / h["path"]
        original = updates.get(p, p.read_text())
        if original.count(h["old"]) != 1 or h["new"] in original:
            raise SystemExit(f"Exact-context mismatch/already applied: {h['path']}; no writes")
        updates[p] = original.replace(h["old"], h["new"], 1)
        print(f"Verified {h['path']} from {h['source']}")
    if not args.check:
        for p, data in updates.items():
            p.write_text(data)
        print("E9 applied four logical fixes, eight exact hunks.")

if __name__ == "__main__":
    main()
