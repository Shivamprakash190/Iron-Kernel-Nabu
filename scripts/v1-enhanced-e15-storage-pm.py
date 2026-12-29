#!/usr/bin/env python3
"""E15: guarded backports from independently reviewed Nabu 4.14 donor commits.

Pinned ArrowOS base: 1f9fa708d7f57bf5c4b62329c3129b47ac538af6.
Donor: https://github.com/dev-harsh1998/android_kernel_xiaomi_nabu
No configuration or profile changes. Apply only after all earlier Enhanced stages.
"""
import argparse
from pathlib import Path

PATCHES = [
    {
        "number": 36,
        "sha": "56e0026c206d4c416e835fd578bd6635c18d7a1d",
        "title": "scsi: ufs: Fix imbalanced scsi_block_reqs_cnt caused by ufshcd_hold()",
        "changes": [
            [
                "drivers/scsi/ufs/ufshcd.c",
                "\t\t * work and to enable clocks.\n\t\t */\n\tcase CLKS_OFF:\n\t\t__ufshcd_scsi_block_requests(hba);\n\t\thba->clk_gating.state = REQ_CLKS_ON;\n\t\ttrace_ufshcd_clk_gating(dev_name(hba->dev),\n\t\t\t\t\thba->clk_gating.state);\n\t\tqueue_work(hba->clk_gating.clk_gating_workq,\n\t\t\t\t&hba->clk_gating.ungate_work);\n\t\t/*\n\t\t * fall through to check if we should wait for this\n\t\t * work to be done or not.\n",
                "\t\t * work and to enable clocks.\n\t\t */\n\tcase CLKS_OFF:\n\t\thba->clk_gating.state = REQ_CLKS_ON;\n\t\ttrace_ufshcd_clk_gating(dev_name(hba->dev),\n\t\t\t\t\thba->clk_gating.state);\n\t\tif (queue_work(hba->clk_gating.clk_gating_workq,\n\t\t\t\t&hba->clk_gating.ungate_work))\n\t\t\t__ufshcd_scsi_block_requests(hba);\n\t\t/*\n\t\t * fall through to check if we should wait for this\n\t\t * work to be done or not.\n"
            ]
        ]
    },
    {
        "number": 37,
        "sha": "f9dbebef38d42d25a05ec2536c689894ade5c1c8",
        "title": "block: pm: Fix possible unbalanced nr_pending",
        "changes": [
            [
                "block/blk-core.c",
                "#ifdef CONFIG_PM\nstatic void blk_pm_put_request(struct request *rq)\n{\n\tif (rq->q->dev && !(rq->rq_flags & RQF_PM) && !--rq->q->nr_pending)\n\t\tpm_runtime_mark_last_busy(rq->q->dev);\n}\n#else\nstatic inline void blk_pm_put_request(struct request *rq) {}\n",
                "#ifdef CONFIG_PM\nstatic void blk_pm_put_request(struct request *rq)\n{\n\tif (rq->q->dev && !(rq->rq_flags & RQF_PM) &&\n\t    (rq->rq_flags & RQF_PM_ADDED)) {\n\t\trq->rq_flags &= ~RQF_PM_ADDED;\n\t\tif (!--rq->q->nr_pending)\n\t\t\tpm_runtime_mark_last_busy(rq->q->dev);\n\t}\n}\n#else\nstatic inline void blk_pm_put_request(struct request *rq) {}\n"
            ],
            [
                "block/elevator.c",
                "#ifdef CONFIG_PM\nstatic void blk_pm_requeue_request(struct request *rq)\n{\n\tif (rq->q->dev && !(rq->rq_flags & RQF_PM))\n\t\trq->q->nr_pending--;\n}\n\nstatic void blk_pm_add_request(struct request_queue *q, struct request *rq)\n{\n\tif (q->dev && !(rq->rq_flags & RQF_PM) && q->nr_pending++ == 0 &&\n\t    (q->rpm_status == RPM_SUSPENDED || q->rpm_status == RPM_SUSPENDING))\n\t\tpm_request_resume(q->dev);\n}\n#else\nstatic inline void blk_pm_requeue_request(struct request *rq) {}\n",
                "#ifdef CONFIG_PM\nstatic void blk_pm_requeue_request(struct request *rq)\n{\n\tif (rq->q->dev && !(rq->rq_flags & RQF_PM) &&\n\t    (rq->rq_flags & (RQF_PM_ADDED | RQF_FLUSH_SEQ))) {\n\t\trq->rq_flags &= ~RQF_PM_ADDED;\n\t\trq->q->nr_pending--;\n\t}\n}\n\nstatic void blk_pm_add_request(struct request_queue *q, struct request *rq)\n{\n\tif (q->dev && !(rq->rq_flags & RQF_PM)) {\n\t\trq->rq_flags |= RQF_PM_ADDED;\n\t\tif (q->nr_pending++ == 0 &&\n\t\t    (q->rpm_status == RPM_SUSPENDED ||\n\t\t     q->rpm_status == RPM_SUSPENDING))\n\t\t\tpm_request_resume(q->dev);\n\t}\n}\n#else\nstatic inline void blk_pm_requeue_request(struct request *rq) {}\n"
            ],
            [
                "include/linux/blkdev.h",
                "/* Look at ->special_vec for the actual data payload instead of the\n   bio chain. */\n#define RQF_SPECIAL_PAYLOAD\t((__force req_flags_t)(1 << 18))\n\n/* flags that prevent us from merging requests: */\n#define RQF_NOMERGE_FLAGS \\\n",
                "/* Look at ->special_vec for the actual data payload instead of the\n   bio chain. */\n#define RQF_SPECIAL_PAYLOAD\t((__force req_flags_t)(1 << 18))\n/* increased nr_pending for this request */\n#define RQF_PM_ADDED\t\t((__force req_flags_t)(1 << 19))\n\n/* flags that prevent us from merging requests: */\n#define RQF_NOMERGE_FLAGS \\\n"
            ]
        ]
    },
    {
        "number": 38,
        "sha": "a315b4e3e3c901b5373c82ed652105a795e538ce",
        "title": "drivers/block/zram/zram_drv.c: fix error return codes not being returned in writeback_store (preserve successful sysfs byte count; do not overwrite with bio status)",
        "changes": [
            [
                "drivers/block/zram/zram_drv.c",
                "\tstruct bio bio;\n\tstruct bio_vec bio_vec;\n\tstruct page *page;\n\tssize_t ret;\n\tint mode;\n\tunsigned long blk_idx = 0;\n\n",
                "\tstruct bio bio;\n\tstruct bio_vec bio_vec;\n\tstruct page *page;\n\tssize_t ret = len;\n\tint mode;\n\tunsigned long blk_idx = 0;\n\n"
            ],
            [
                "drivers/block/zram/zram_drv.c",
                "\t\tret = submit_bio_wait(&bio);\n\t\tif (ret) {\n",
                "\t\tif (submit_bio_wait(&bio)) {\n"
            ],
            [
                "drivers/block/zram/zram_drv.c",
                "\n\tif (blk_idx)\n\t\tfree_block_bdev(zram, blk_idx);\n\tret = len;\n\t__free_page(page);\nrelease_init_lock:\n\tup_read(&zram->init_lock);\n",
                "\n\tif (blk_idx)\n\t\tfree_block_bdev(zram, blk_idx);\n\t__free_page(page);\nrelease_init_lock:\n\tup_read(&zram->init_lock);\n"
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
    print(f"E15: {len(PATCHES)} individually reviewed fixes; " + ("check only" if args.check else "applied"))

if __name__ == "__main__":
    main()
