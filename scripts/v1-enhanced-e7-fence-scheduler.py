#!/usr/bin/env python3
"""E7: guarded Linux 4.14 stable sync-file and CPU scheduling fixes.
Jason Ekstrand ffe000217c5068c5da07ccb1c0f8cce7ad767435
Vincent Donnefort 42dc938a590c96eeb429e1830123fef2366d9c80
Linus Torvalds 6015b1aca1a233379625385feb01dd014aca60b5
Exact old contexts checked against pinned ArrowOS; exact new contexts against v4.14.336.
The native and compat affinity fixes are kept together. No clock or input mapping changes.
"""
import argparse
import json
from pathlib import Path
PATCHES = json.loads("[{\"path\":\"drivers/dma-buf/sync_file.c\",\"old\":\"\\t\\t\\t\\t\\t struct sync_file *b)\\n{\\n\\tstruct sync_file *sync_file;\\n\\tstruct dma_fence **fences, **nfences, **a_fences, **b_fences;\\n\\tint i, i_a, i_b, num_fences, a_num_fences, b_num_fences;\\n\\n\\tsync_file = sync_file_alloc();\\n\\tif (!sync_file)\",\"new\":\"\\t\\t\\t\\t\\t struct sync_file *b)\\n{\\n\\tstruct sync_file *sync_file;\\n\\tstruct dma_fence **fences = NULL, **nfences, **a_fences, **b_fences;\\n\\tint i = 0, i_a, i_b, num_fences, a_num_fences, b_num_fences;\\n\\n\\tsync_file = sync_file_alloc();\\n\\tif (!sync_file)\",\"source\":\"ffe000217c5068c5da07ccb1c0f8cce7ad767435\"},{\"path\":\"drivers/dma-buf/sync_file.c\",\"old\":\"\\t * If a sync_file can only be created with sync_file_merge\\n\\t * and sync_file_create, this is a reasonable assumption.\\n\\t */\\n\\tfor (i = i_a = i_b = 0; i_a < a_num_fences && i_b < b_num_fences; ) {\\n\\t\\tstruct dma_fence *pt_a = a_fences[i_a];\\n\\t\\tstruct dma_fence *pt_b = b_fences[i_b];\\n\",\"new\":\"\\t * If a sync_file can only be created with sync_file_merge\\n\\t * and sync_file_create, this is a reasonable assumption.\\n\\t */\\n\\tfor (i_a = i_b = 0; i_a < a_num_fences && i_b < b_num_fences; ) {\\n\\t\\tstruct dma_fence *pt_a = a_fences[i_a];\\n\\t\\tstruct dma_fence *pt_b = b_fences[i_b];\\n\",\"source\":\"ffe000217c5068c5da07ccb1c0f8cce7ad767435\"},{\"path\":\"drivers/dma-buf/sync_file.c\",\"old\":\"\\t\\tfences = nfences;\\n\\t}\\n\\n\\tif (sync_file_set_fence(sync_file, fences, i) < 0) {\\n\\t\\tkfree(fences);\\n\\t\\tgoto err;\\n\\t}\\n\\n\\tstrlcpy(sync_file->user_name, name, sizeof(sync_file->user_name));\\n\\treturn sync_file;\\n\\nerr:\\n\\tfput(sync_file->file);\\n\\treturn NULL;\\n\",\"new\":\"\\t\\tfences = nfences;\\n\\t}\\n\\n\\tif (sync_file_set_fence(sync_file, fences, i) < 0)\\n\\t\\tgoto err;\\n\\n\\tstrlcpy(sync_file->user_name, name, sizeof(sync_file->user_name));\\n\\treturn sync_file;\\n\\nerr:\\n\\twhile (i)\\n\\t\\tdma_fence_put(fences[--i]);\\n\\tkfree(fences);\\n\\tfput(sync_file->file);\\n\\treturn NULL;\\n\",\"source\":\"ffe000217c5068c5da07ccb1c0f8cce7ad767435\"},{\"path\":\"kernel/sched/core.c\",\"old\":\"\\nbool cpus_share_cache(int this_cpu, int that_cpu)\\n{\\n\\treturn per_cpu(sd_llc_id, this_cpu) == per_cpu(sd_llc_id, that_cpu);\\n}\\n\",\"new\":\"\\nbool cpus_share_cache(int this_cpu, int that_cpu)\\n{\\n\\tif (this_cpu == that_cpu)\\n\\t\\treturn true;\\n\\n\\treturn per_cpu(sd_llc_id, this_cpu) == per_cpu(sd_llc_id, that_cpu);\\n}\\n\",\"source\":\"42dc938a590c96eeb429e1830123fef2366d9c80\"},{\"path\":\"kernel/compat.c\",\"old\":\"\\tif (len & (sizeof(compat_ulong_t)-1))\\n\\t\\treturn -EINVAL;\\n\\n\\tif (!alloc_cpumask_var(&mask, GFP_KERNEL))\\n\\t\\treturn -ENOMEM;\\n\\n\\tret = sched_getaffinity(pid, mask);\",\"new\":\"\\tif (len & (sizeof(compat_ulong_t)-1))\\n\\t\\treturn -EINVAL;\\n\\n\\tif (!zalloc_cpumask_var(&mask, GFP_KERNEL))\\n\\t\\treturn -ENOMEM;\\n\\n\\tret = sched_getaffinity(pid, mask);\",\"source\":\"6015b1aca1a233379625385feb01dd014aca60b5\"},{\"path\":\"kernel/sched/core.c\",\"old\":\"\\tif (len & (sizeof(unsigned long)-1))\\n\\t\\treturn -EINVAL;\\n\\n\\tif (!alloc_cpumask_var(&mask, GFP_KERNEL))\\n\\t\\treturn -ENOMEM;\\n\\n\\tret = sched_getaffinity(pid, mask);\",\"new\":\"\\tif (len & (sizeof(unsigned long)-1))\\n\\t\\treturn -EINVAL;\\n\\n\\tif (!zalloc_cpumask_var(&mask, GFP_KERNEL))\\n\\t\\treturn -ENOMEM;\\n\\n\\tret = sched_getaffinity(pid, mask);\",\"source\":\"6015b1aca1a233379625385feb01dd014aca60b5\"},{\"path\":\"kernel/sched/core.c\",\"old\":\"\\tif (ret == 0) {\\n\\t\\tsize_t retlen = min_t(size_t, len, cpumask_size());\\n\\n\\t\\tif (copy_to_user(user_mask_ptr, mask, retlen))\\n\\t\\t\\tret = -EFAULT;\\n\\t\\telse\\n\\t\\t\\tret = retlen;\",\"new\":\"\\tif (ret == 0) {\\n\\t\\tsize_t retlen = min_t(size_t, len, cpumask_size());\\n\\n\\t\\tif (copy_to_user(user_mask_ptr, cpumask_bits(mask), retlen))\\n\\t\\t\\tret = -EFAULT;\\n\\t\\telse\\n\\t\\t\\tret = retlen;\",\"source\":\"6015b1aca1a233379625385feb01dd014aca60b5\"}]")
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
        print("E7 applied three independent fixes, seven exact hunks.")
if __name__ == "__main__":
    main()
