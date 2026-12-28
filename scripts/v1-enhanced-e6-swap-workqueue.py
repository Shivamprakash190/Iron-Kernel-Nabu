#!/usr/bin/env python3
"""E6 guarded Linux 4.14 stable backports.

Qian Cai: swapin_nr_pages data race (d6c1f098f2a7ba62627c9bc17cda28f534ef9e4a).
Yunfeng Ye: wake a workqueue worker only after delayed work activation
(01341fbd0d8d4e717fc1231cdffe00343088ce0b).

Both full old hunks verified once on pinned ArrowOS 1f9fa708d7f57bf5c4b62329c3129b47ac538af6.
Both exact resulting hunks verified in gregkh/linux v4.14.336.
No changes to thresholds, profiles, display, touch, pen, charging or root.
"""
import argparse
import json
from pathlib import Path

PATCHES = json.loads("[{\"path\":\"mm/swap_state.c\",\"old\":\"\\t\\treturn 1;\\n\\n\\thits = atomic_xchg(&swapin_readahead_hits, 0);\\n\\tpages = __swapin_nr_pages(prev_offset, offset, hits, max_pages,\\n\\t\\t\\t\\t  atomic_read(&last_readahead_pages));\\n\\tif (!hits)\\n\\t\\tprev_offset = offset;\\n\\tatomic_set(&last_readahead_pages, pages);\\n\\n\\treturn pages;\",\"new\":\"\\t\\treturn 1;\\n\\n\\thits = atomic_xchg(&swapin_readahead_hits, 0);\\n\\tpages = __swapin_nr_pages(READ_ONCE(prev_offset), offset, hits,\\n\\t\\t\\t\\t  max_pages,\\n\\t\\t\\t\\t  atomic_read(&last_readahead_pages));\\n\\tif (!hits)\\n\\t\\tWRITE_ONCE(prev_offset, offset);\\n\\tatomic_set(&last_readahead_pages, pages);\\n\\n\\treturn pages;\",\"source\":\"d6c1f098f2a7ba62627c9bc17cda28f534ef9e4a\"},{\"path\":\"kernel/workqueue.c\",\"old\":\"\\t * is updated and visible.\\n\\t */\\n\\tif (!freezable || !workqueue_freezing) {\\n\\t\\tpwq->max_active = wq->saved_max_active;\\n\\n\\t\\twhile (!list_empty(&pwq->delayed_works) &&\\n\\t\\t       pwq->nr_active < pwq->max_active)\\n\\t\\t\\tpwq_activate_first_delayed(pwq);\\n\\n\\t\\t/*\\n\\t\\t * Need to kick a worker after thawed or an unbound wq's\\n\\t\\t * max_active is bumped.  It's a slow path.  Do it always.\\n\\t\\t */\\n\\t\\twake_up_worker(pwq->pool);\\n\\t} else {\\n\\t\\tpwq->max_active = 0;\\n\\t}\",\"new\":\"\\t * is updated and visible.\\n\\t */\\n\\tif (!freezable || !workqueue_freezing) {\\n\\t\\tbool kick = false;\\n\\n\\t\\tpwq->max_active = wq->saved_max_active;\\n\\n\\t\\twhile (!list_empty(&pwq->delayed_works) &&\\n\\t\\t       pwq->nr_active < pwq->max_active) {\\n\\t\\t\\tpwq_activate_first_delayed(pwq);\\n\\t\\t\\tkick = true;\\n\\t\\t}\\n\\n\\t\\t/*\\n\\t\\t * Need to kick a worker after thawed or an unbound wq's\\n\\t\\t * max_active is bumped. In realtime scenarios, always kicking a\\n\\t\\t * worker will cause interference on the isolated cpu cores, so\\n\\t\\t * let's kick iff work items were activated.\\n\\t\\t */\\n\\t\\tif (kick)\\n\\t\\t\\twake_up_worker(pwq->pool);\\n\\t} else {\\n\\t\\tpwq->max_active = 0;\\n\\t}\",\"source\":\"01341fbd0d8d4e717fc1231cdffe00343088ce0b\"}]")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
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
        print("E6 applied two independent stable fixes.")

if __name__ == "__main__":
    main()
