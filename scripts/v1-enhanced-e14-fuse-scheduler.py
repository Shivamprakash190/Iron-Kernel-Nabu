#!/usr/bin/env python3
"""E14: guarded backports from independently reviewed Nabu 4.14 donor commits.

Pinned ArrowOS base: 1f9fa708d7f57bf5c4b62329c3129b47ac538af6.
Donor: https://github.com/dev-harsh1998/android_kernel_xiaomi_nabu
No configuration or profile changes. Apply only after all earlier Enhanced stages.
"""
import argparse
from pathlib import Path

PATCHES = [
    {
        "number": 33,
        "sha": "0ab55e14cf5fd40c39109969c8b04a25870f5d1e",
        "title": "fuse: fix pipe buffer lifetime for direct_io",
        "changes": [
            [
                "fs/fuse/dev.c",
                "\n\twhile (count) {\n\t\tif (cs->write && cs->pipebufs && page) {\n\t\t\treturn fuse_ref_page(cs, page, offset, count);\n\t\t} else if (!cs->len) {\n\t\t\tif (cs->move_pages && page &&\n\t\t\t    offset == 0 && count == PAGE_SIZE) {\n",
                "\n\twhile (count) {\n\t\tif (cs->write && cs->pipebufs && page) {\n\t\t\t/*\n\t\t\t * Can't control lifetime of pipe buffers, so always\n\t\t\t * copy user pages.\n\t\t\t */\n\t\t\tif (cs->req->user_pages) {\n\t\t\t\terr = fuse_copy_fill(cs);\n\t\t\t\tif (err)\n\t\t\t\t\treturn err;\n\t\t\t} else {\n\t\t\t\treturn fuse_ref_page(cs, page, offset, count);\n\t\t\t}\n\t\t} else if (!cs->len) {\n\t\t\tif (cs->move_pages && page &&\n\t\t\t    offset == 0 && count == PAGE_SIZE) {\n"
            ],
            [
                "fs/fuse/file.c",
                "\t\t\t(PAGE_SIZE - ret) & (PAGE_SIZE - 1);\n\t}\n\n\tif (write)\n\t\treq->in.argpages = 1;\n\telse\n",
                "\t\t\t(PAGE_SIZE - ret) & (PAGE_SIZE - 1);\n\t}\n\n\treq->user_pages = true;\n\tif (write)\n\t\treq->in.argpages = 1;\n\telse\n"
            ],
            [
                "fs/fuse/fuse_i.h",
                "\t/** refcount */\n\trefcount_t count;\n\n\t/** Unique ID for the interrupt request */\n\tu64 intr_unique;\n\n",
                "\t/** refcount */\n\trefcount_t count;\n\n\tbool user_pages;\n\n\t/** Unique ID for the interrupt request */\n\tu64 intr_unique;\n\n"
            ]
        ]
    },
    {
        "number": 34,
        "sha": "128ea7b1fdfadedccd6d283175821da18b9f0137",
        "title": "ANDROID: sched: Fix off-by-one with cpupri MAX_RT_PRIO evaluation",
        "changes": [
            [
                "kernel/sched/cpupri.c",
                "{\n\tint idx = 0;\n\tint task_pri = convert_prio(p->prio);\n\tbool drop_nopreempts = task_pri <= MAX_RT_PRIO;\n\n\tBUG_ON(task_pri >= CPUPRI_NR_PRIORITIES);\n\n",
                "{\n\tint idx = 0;\n\tint task_pri = convert_prio(p->prio);\n\tbool drop_nopreempts = task_pri <= MAX_RT_PRIO + 1;\n\n\tBUG_ON(task_pri >= CPUPRI_NR_PRIORITIES);\n\n"
            ]
        ]
    },
    {
        "number": 35,
        "sha": "e93d73452b6e71499494aa38ed59cd102f5f8f52",
        "title": "cpufreq: schedutil: fix check for stale utilization values",
        "changes": [
            [
                "kernel/sched/cpufreq_schedutil.c",
                "{\n\tstruct sugov_policy *sg_policy = sg_cpu->sg_policy;\n\tstruct cpufreq_policy *policy = sg_policy->policy;\n\tu64 last_freq_update_time = sg_policy->last_freq_update_time;\n\tunsigned long util = 0, max = 1;\n\tunsigned int j;\n\n",
                "{\n\tstruct sugov_policy *sg_policy = sg_cpu->sg_policy;\n\tstruct cpufreq_policy *policy = sg_policy->policy;\n\tunsigned long util = 0, max = 1;\n\tunsigned int j;\n\n"
            ],
            [
                "kernel/sched/cpufreq_schedutil.c",
                "\t\t * enough, don't take the CPU into account as it probably is\n\t\t * idle now (and clear iowait_boost for it).\n\t\t */\n\t\tdelta_ns = last_freq_update_time - j_sg_cpu->last_update;\n\t\tif (delta_ns > stale_ns) {\n\t\t\tj_sg_cpu->iowait_boost = 0;\n\t\t\tj_sg_cpu->iowait_boost_pending = false;\n",
                "\t\t * enough, don't take the CPU into account as it probably is\n\t\t * idle now (and clear iowait_boost for it).\n\t\t */\n\t\tdelta_ns = time - j_sg_cpu->last_update;\n\t\tif (delta_ns > stale_ns) {\n\t\t\tj_sg_cpu->iowait_boost = 0;\n\t\t\tj_sg_cpu->iowait_boost_pending = false;\n"
            ]
        ]
    }
]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    paths = {}
    for patch in PATCHES:
        for name, old, new in patch["changes"]:
            if name not in paths:
                paths[name] = (args.root / name).read_text()
            content = paths[name]
            if content.count(old) != 1 or content.count(new) != 0:
                raise SystemExit(f"Patch #{patch['number']}: unexpected or already-patched context in {name}")
            paths[name] = content.replace(old, new, 1)
        print(f"#{patch['number']}: {patch['title']} ({len(patch['changes'])} hunks)")
    if not args.check:
        for name, content in paths.items():
            (args.root / name).write_text(content)
    print(f"E14: {len(PATCHES)} individually reviewed fixes; " + ("check only" if args.check else "applied"))

if __name__ == "__main__":
    main()
