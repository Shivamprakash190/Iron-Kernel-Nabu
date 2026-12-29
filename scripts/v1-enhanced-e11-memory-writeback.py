#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# Exact Linux stable backports to the pinned ArrowOS tree.
import argparse
import json
from pathlib import Path

PATCHES = json.loads("[{\"path\":\"mm/page_alloc.c\",\"old\":\"\\tspin_lock(&zone->lock);\\n\\tisolated_pageblocks = has_isolate_pageblock(zone);\\n\\n\\twhile (count) {\\n\\t\\tstruct page *page;\\n\\t\\tstruct list_head *list;\",\"new\":\"\\tspin_lock(&zone->lock);\\n\\tisolated_pageblocks = has_isolate_pageblock(zone);\\n\\n\\t/*\\n\\t * Ensure proper count is passed which otherwise would stuck in the\\n\\t * below while (list_empty(list)) loop.\\n\\t */\\n\\tcount = min(pcp->count, count);\\n\\twhile (count) {\\n\\t\\tstruct page *page;\\n\\t\\tstruct list_head *list;\",\"source\":\"88e8ac11d2ea3acc003cf01bb5a38c8aa76c3cfd\"},{\"path\":\"mm/page_alloc.c\",\"old\":\"\\t\\t/* reset page count bias and offset to start of new frag */\\n\\t\\tnc->pagecnt_bias = PAGE_FRAG_CACHE_MAX_SIZE + 1;\\n\\t\\toffset = size - fragsz;\\n\\t}\\n\\n\\tnc->pagecnt_bias--;\",\"new\":\"\\t\\t/* reset page count bias and offset to start of new frag */\\n\\t\\tnc->pagecnt_bias = PAGE_FRAG_CACHE_MAX_SIZE + 1;\\n\\t\\toffset = size - fragsz;\\n\\t\\tif (unlikely(offset < 0)) {\\n\\t\\t\\t/*\\n\\t\\t\\t * The caller is trying to allocate a fragment\\n\\t\\t\\t * with fragsz > PAGE_SIZE but the cache isn't big\\n\\t\\t\\t * enough to satisfy the request, this may\\n\\t\\t\\t * happen in low memory conditions.\\n\\t\\t\\t * We don't release the cache page because\\n\\t\\t\\t * it could make memory pressure worse\\n\\t\\t\\t * so we simply return NULL here.\\n\\t\\t\\t */\\n\\t\\t\\treturn NULL;\\n\\t\\t}\\n\\t}\\n\\n\\tnc->pagecnt_bias--;\",\"source\":\"dac22531bbd4af2426c4e29e05594415ccfa365d\"},{\"path\":\"fs/fs-writeback.c\",\"old\":\"\\t};\\n\\tunsigned long start_time = jiffies;\\n\\tlong write_chunk;\\n\\tlong wrote = 0;  /* count both pages and inodes */\\n\\n\\twhile (!list_empty(&wb->b_io)) {\\n\\t\\tstruct inode *inode = wb_inode(wb->b_io.prev);\\n\\t\\tstruct bdi_writeback *tmp_wb;\\n\\n\\t\\tif (inode->i_sb != sb) {\\n\\t\\t\\tif (work->sb) {\",\"new\":\"\\t};\\n\\tunsigned long start_time = jiffies;\\n\\tlong write_chunk;\\n\\tlong total_wrote = 0;  /* count both pages and inodes */\\n\\n\\twhile (!list_empty(&wb->b_io)) {\\n\\t\\tstruct inode *inode = wb_inode(wb->b_io.prev);\\n\\t\\tstruct bdi_writeback *tmp_wb;\\n\\t\\tlong wrote;\\n\\n\\t\\tif (inode->i_sb != sb) {\\n\\t\\t\\tif (work->sb) {\",\"source\":\"68f4c6eba70df70a720188bce95c85570ddfcc87\"},{\"path\":\"fs/fs-writeback.c\",\"old\":\"\\n\\t\\twbc_detach_inode(&wbc);\\n\\t\\twork->nr_pages -= write_chunk - wbc.nr_to_write;\\n\\t\\twrote += write_chunk - wbc.nr_to_write;\\n\\n\\t\\tif (need_resched()) {\\n\\t\\t\\t/*\",\"new\":\"\\n\\t\\twbc_detach_inode(&wbc);\\n\\t\\twork->nr_pages -= write_chunk - wbc.nr_to_write;\\n\\t\\twrote = write_chunk - wbc.nr_to_write - wbc.pages_skipped;\\n\\t\\twrote = wrote < 0 ? 0 : wrote;\\n\\t\\ttotal_wrote += wrote;\\n\\n\\t\\tif (need_resched()) {\\n\\t\\t\\t/*\",\"source\":\"68f4c6eba70df70a720188bce95c85570ddfcc87\"},{\"path\":\"fs/fs-writeback.c\",\"old\":\"\\t\\ttmp_wb = inode_to_wb_and_lock_list(inode);\\n\\t\\tspin_lock(&inode->i_lock);\\n\\t\\tif (!(inode->i_state & I_DIRTY_ALL))\\n\\t\\t\\twrote++;\\n\\t\\trequeue_inode(inode, tmp_wb, &wbc);\\n\\t\\tinode_sync_complete(inode);\\n\\t\\tspin_unlock(&inode->i_lock);\",\"new\":\"\\t\\ttmp_wb = inode_to_wb_and_lock_list(inode);\\n\\t\\tspin_lock(&inode->i_lock);\\n\\t\\tif (!(inode->i_state & I_DIRTY_ALL))\\n\\t\\t\\ttotal_wrote++;\\n\\t\\trequeue_inode(inode, tmp_wb, &wbc);\\n\\t\\tinode_sync_complete(inode);\\n\\t\\tspin_unlock(&inode->i_lock);\",\"source\":\"68f4c6eba70df70a720188bce95c85570ddfcc87\"},{\"path\":\"fs/fs-writeback.c\",\"old\":\"\\t\\t * bail out to wb_writeback() often enough to check\\n\\t\\t * background threshold and other termination conditions.\\n\\t\\t */\\n\\t\\tif (wrote) {\\n\\t\\t\\tif (time_is_before_jiffies(start_time + HZ / 10UL))\\n\\t\\t\\t\\tbreak;\\n\\t\\t\\tif (work->nr_pages <= 0)\\n\\t\\t\\t\\tbreak;\\n\\t\\t}\\n\\t}\\n\\treturn wrote;\\n}\\n\\nstatic long __writeback_inodes_wb(struct bdi_writeback *wb,\",\"new\":\"\\t\\t * bail out to wb_writeback() often enough to check\\n\\t\\t * background threshold and other termination conditions.\\n\\t\\t */\\n\\t\\tif (total_wrote) {\\n\\t\\t\\tif (time_is_before_jiffies(start_time + HZ / 10UL))\\n\\t\\t\\t\\tbreak;\\n\\t\\t\\tif (work->nr_pages <= 0)\\n\\t\\t\\t\\tbreak;\\n\\t\\t}\\n\\t}\\n\\treturn total_wrote;\\n}\\n\\nstatic long __writeback_inodes_wb(struct bdi_writeback *wb,\",\"source\":\"68f4c6eba70df70a720188bce95c85570ddfcc87\"}]")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    updates = {}
    for h in PATCHES:
        path = args.root / h["path"]
        original = updates.get(path, path.read_text())
        if original.count(h["old"]) != 1 or h["new"] in original:
            raise SystemExit("Unexpected/already patched context: " + str(path) + " " + h["source"])
        updates[path] = original.replace(h["old"], h["new"], 1)
    if not args.check:
        for path, content in updates.items():
            path.write_text(content)
    print("Validated 3 distinct stable backports (6 hunks)" + ("; check only" if args.check else "; applied"))

if __name__ == "__main__":
    main()
