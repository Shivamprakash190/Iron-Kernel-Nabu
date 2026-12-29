#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Iron V1 E10: reviewed scheduler fairness and bandwidth fixes.
Four contexts match Linux 4.14.336; the vendor misfit-task hunk matches
the original upstream commit because ArrowOS backports that feature.
Apply after E3-E9; validate all exact contexts before writing.
"""
import argparse
import json
from pathlib import Path

PATCHES = json.loads("[{\"path\":\"kernel/sched/fair.c\",\"source\":\"72d0ad7cb5bad265adb2014dbe46c4ccb11afaba\",\"old\":\"static int runtime_refresh_within(struct cfs_bandwidth *cfs_b, u64 min_expire)\\n{\\n\\tstruct hrtimer *refresh_timer = &cfs_b->period_timer;\\n\\tu64 remaining;\\n\\n\\t/* if the call-back is running a quota refresh is already occurring */\\n\\tif (hrtimer_callback_running(refresh_timer))\",\"new\":\"static int runtime_refresh_within(struct cfs_bandwidth *cfs_b, u64 min_expire)\\n{\\n\\tstruct hrtimer *refresh_timer = &cfs_b->period_timer;\\n\\ts64 remaining;\\n\\n\\t/* if the call-back is running a quota refresh is already occurring */\\n\\tif (hrtimer_callback_running(refresh_timer))\",\"match\":\"4.14.336\"},{\"path\":\"kernel/sched/fair.c\",\"source\":\"72d0ad7cb5bad265adb2014dbe46c4ccb11afaba\",\"old\":\"\\n\\t/* is a quota refresh about to occur? */\\n\\tremaining = ktime_to_ns(hrtimer_expires_remaining(refresh_timer));\\n\\tif (remaining < min_expire)\\n\\t\\treturn 1;\\n\\n\\treturn 0;\",\"new\":\"\\n\\t/* is a quota refresh about to occur? */\\n\\tremaining = ktime_to_ns(hrtimer_expires_remaining(refresh_timer));\\n\\tif (remaining < (s64)min_expire)\\n\\t\\treturn 1;\\n\\n\\treturn 0;\",\"match\":\"4.14.336\"},{\"path\":\"kernel/sched/fair.c\",\"source\":\"01cfcde9c26d8555f0e6e9aea9d6049f87683998\",\"match\":\"upstream misfit hunk in vendor backport\",\"old\":\"\\t\\treturn;\\n\\t}\\n\\n\\trq->misfit_task_load = task_h_load(p);\\n}\\n\",\"new\":\"\\t\\treturn;\\n\\t}\\n\\n\\t/*\\n\\t * Make sure that misfit_task_load will not be null even if\\n\\t * task_h_load() returns 0.\\n\\t */\\n\\trq->misfit_task_load = max_t(unsigned long, task_h_load(p), 1);\\n}\\n\"},{\"path\":\"kernel/sched/fair.c\",\"source\":\"01cfcde9c26d8555f0e6e9aea9d6049f87683998\",\"old\":\"\\t\\tif (!can_migrate_task(p, env))\\n\\t\\t\\tgoto next;\\n\\n\\t\\tload = task_h_load(p);\\n\\n\\t\\tif (sched_feat(LB_MIN) && load < 16 && !env->sd->nr_balance_failed)\\n\\t\\t\\tgoto next;\",\"new\":\"\\t\\tif (!can_migrate_task(p, env))\\n\\t\\t\\tgoto next;\\n\\n\\t\\t/*\\n\\t\\t * Depending of the number of CPUs and tasks and the\\n\\t\\t * cgroup hierarchy, task_h_load() can return a null\\n\\t\\t * value. Make sure that env->imbalance decreases\\n\\t\\t * otherwise detach_tasks() will stop only after\\n\\t\\t * detaching up to loop_max tasks.\\n\\t\\t */\\n\\t\\tload = max_t(unsigned long, task_h_load(p), 1);\\n\\n\\n\\t\\tif (sched_feat(LB_MIN) && load < 16 && !env->sd->nr_balance_failed)\\n\\t\\t\\tgoto next;\",\"match\":\"4.14.336\"},{\"path\":\"kernel/sched/fair.c\",\"source\":\"0dd37d6dd33a9c23351e6115ae8cdac7863bc7de\",\"old\":\"\\t\\t.sd\\t\\t= sd,\\n\\t\\t.dst_cpu\\t= this_cpu,\\n\\t\\t.dst_rq\\t\\t= this_rq,\\n\\t\\t.dst_grpmask    = sched_group_span(sd->groups),\\n\\t\\t.idle\\t\\t= idle,\\n\\t\\t.loop_break\\t= sched_nr_migrate_break,\\n\\t\\t.cpus\\t\\t= cpus,\",\"new\":\"\\t\\t.sd\\t\\t= sd,\\n\\t\\t.dst_cpu\\t= this_cpu,\\n\\t\\t.dst_rq\\t\\t= this_rq,\\n\\t\\t.dst_grpmask    = group_balance_mask(sd->groups),\\n\\t\\t.idle\\t\\t= idle,\\n\\t\\t.loop_break\\t= sched_nr_migrate_break,\\n\\t\\t.cpus\\t\\t= cpus,\",\"match\":\"4.14.336\"}]")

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
        print(f"Verified {h['path']} from {h['source']} ({h['match']})")
    if not args.check:
        for p, data in updates.items():
            p.write_text(data)
        print("E10 applied three independent scheduler fixes, five exact hunks.")

if __name__ == "__main__":
    main()
