#!/usr/bin/env python3
"""E5 staged exact donor fixes, to run only after E4 passes CI.

John Dias, schedutil raw frequency cache invalidation:
https://github.com/Rohail33/Realking_kernel_nabu/commit/c6d1ff96649b1d1a4ca7064be6247c0157d6f444
Pradeep P V K, FUSE request error on abort:
https://github.com/utziacre/android_kernel_xiaomi_nabu/commit/71070edfaabc0a8a457f5c95a9c0b0a8524f67ca

ArrowOS pinned 1f9fa708d7f57bf5c4b62329c3129b47ac538af6 base.
Retain WALT and all existing governor thresholds, clocks, filesystem format,
thermal, charging, pen, vendor and root configuration. No new FUSE ABI.
"""
import argparse
import json
from pathlib import Path

PATCHES = json.loads("[{\"path\":\"kernel/sched/cpufreq_schedutil.c\",\"old\":\"\\tif (sg_policy->next_freq == next_freq)\\n\\t\\treturn;\\n\\n\\tif (sugov_up_down_rate_limit(sg_policy, time, next_freq))\\n\\t\\treturn;\\n\\n\\tsg_policy->next_freq = next_freq;\\n\\tsg_policy->last_freq_update_time = time;\",\"new\":\"\\tif (sg_policy->next_freq == next_freq)\\n\\t\\treturn;\\n\\n\\tif (sugov_up_down_rate_limit(sg_policy, time, next_freq)) {\\n\\t\\t/* Don't cache a raw freq that didn't become next_freq */\\n\\t\\tsg_policy->cached_raw_freq = 0;\\n\\t\\treturn;\\n\\t}\\n\\n\\tsg_policy->next_freq = next_freq;\\n\\tsg_policy->last_freq_update_time = time;\"},{\"path\":\"kernel/sched/cpufreq_schedutil.c\",\"old\":\"\\traw_spin_lock(&sg_policy->update_lock);\\n\\n\\tif (flags & SCHED_CPUFREQ_RT_DL) {\\n\\t\\tnext_f = policy->cpuinfo.max_freq;\\n\\t} else {\\n\\t\\tsugov_get_util(&util, &max, sg_cpu->cpu);\",\"new\":\"\\traw_spin_lock(&sg_policy->update_lock);\\n\\n\\tif (flags & SCHED_CPUFREQ_RT_DL) {\\n\\t\\t/* clear cache when it's bypassed */\\n\\t\\tsg_policy->cached_raw_freq = 0;\\n\\t\\tnext_f = policy->cpuinfo.max_freq;\\n\\t} else {\\n\\t\\tsugov_get_util(&util, &max, sg_cpu->cpu);\"},{\"path\":\"kernel/sched/cpufreq_schedutil.c\",\"old\":\"\\t\\t\\tj_sg_cpu->iowait_boost_pending = false;\\n\\t\\t\\tcontinue;\\n\\t\\t}\\n\\t\\tif (j_sg_cpu->flags & SCHED_CPUFREQ_RT_DL)\\n\\t\\t\\treturn policy->cpuinfo.max_freq;\\n\\n\\t\\t/*\\n\\t\\t * If the util value for all CPUs in a policy is 0, just using >\",\"new\":\"\\t\\t\\tj_sg_cpu->iowait_boost_pending = false;\\n\\t\\t\\tcontinue;\\n\\t\\t}\\n\\t\\tif (j_sg_cpu->flags & SCHED_CPUFREQ_RT_DL) {\\n\\t\\t\\t/* clear cache when it's bypassed */\\n\\t\\t\\tsg_policy->cached_raw_freq = 0;\\n\\t\\t\\treturn policy->cpuinfo.max_freq;\\n\\t\\t}\\n\\n\\t\\t/*\\n\\t\\t * If the util value for all CPUs in a policy is 0, just using >\"},{\"path\":\"kernel/sched/cpufreq_schedutil.c\",\"old\":\"\\n\\tif (sugov_should_update_freq(sg_policy, time) &&\\n\\t\\t!(flags & SCHED_CPUFREQ_CONTINUE)) {\\n\\t\\tif (flags & SCHED_CPUFREQ_RT_DL)\\n\\t\\t\\tnext_f = sg_policy->policy->cpuinfo.max_freq;\\n\\t\\telse\\n\\t\\t\\tnext_f = sugov_next_freq_shared(sg_cpu, time);\\n\\n\\t\\tsugov_update_commit(sg_policy, time, next_f);\\n\\t}\",\"new\":\"\\n\\tif (sugov_should_update_freq(sg_policy, time) &&\\n\\t\\t!(flags & SCHED_CPUFREQ_CONTINUE)) {\\n\\t\\tif (flags & SCHED_CPUFREQ_RT_DL) {\\n\\t\\t\\tnext_f = sg_policy->policy->cpuinfo.max_freq;\\n\\t\\t\\t/* clear cache when it's bypassed */\\n\\t\\t\\tsg_policy->cached_raw_freq = 0;\\n\\t\\t} else {\\n\\t\\t\\tnext_f = sugov_next_freq_shared(sg_cpu, time);\\n\\t\\t}\\n\\n\\t\\tsugov_update_commit(sg_policy, time, next_f);\\n\\t}\"},{\"path\":\"fs/fuse/dev.c\",\"old\":\"\\tclear_bit(FR_LOCKED, &req->flags);\\n\\tif (!fpq->connected) {\\n\\t\\terr = -ENODEV;\\n\\t\\tgoto out_end;\\n\\t}\\n\\tif (err) {\",\"new\":\"\\tclear_bit(FR_LOCKED, &req->flags);\\n\\tif (!fpq->connected) {\\n\\t\\terr = -ENODEV;\\n\\t\\treq->out.h.error = err;\\n\\t\\tgoto out_end;\\n\\t}\\n\\tif (err) {\"}]")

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
            raise SystemExit(f"Exact-context mismatch/already applied: {h['path']}; no writes.")
        updates[p] = original.replace(h["old"], h["new"], 1)
    print(f"Verified {len(PATCHES)} exact donor hunks in {len(updates)} files.")
    if not args.check:
        for p, data in updates.items():
            p.write_text(data)
        print("E5 schedutil cache and FUSE abort corrections applied; compile and inspect packaging.")

if __name__ == "__main__":
    main()
