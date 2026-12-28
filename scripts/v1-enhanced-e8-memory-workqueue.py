#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Iron V1 E8: exact-context Linux 4.14 stable SLUB and workqueue backports.
References recorded per hunk. Apply after E3-E7; no source writes on mismatch.
"""
import argparse
import json
from pathlib import Path

PATCHES = json.loads("[{\"path\":\"mm/slub.c\",\"old\":\"\\n\\tc->page = NULL;\\n\\tc->freelist = NULL;\\n}\\n\\n/*\",\"new\":\"\\n\\tc->page = NULL;\\n\\tc->freelist = NULL;\\n\\tc->tid = next_tid(c->tid);\\n}\\n\\n/*\",\"source\":\"eeaa345e128515135ccb864c04482180c08e3259\"},{\"path\":\"mm/slub.c\",\"old\":\"{\\n\\tstat(s, CPUSLAB_FLUSH);\\n\\tdeactivate_slab(s, c->page, c->freelist, c);\\n\\n\\tc->tid = next_tid(c->tid);\\n}\\n\\n/*\",\"new\":\"{\\n\\tstat(s, CPUSLAB_FLUSH);\\n\\tdeactivate_slab(s, c->page, c->freelist, c);\\n}\\n\\n/*\",\"source\":\"eeaa345e128515135ccb864c04482180c08e3259\"},{\"path\":\"mm/slub.c\",\"old\":\"\\n\\tif (!freelist) {\\n\\t\\tc->page = NULL;\\n\\t\\tstat(s, DEACTIVATE_BYPASS);\\n\\t\\tgoto new_slab;\\n\\t}\",\"new\":\"\\n\\tif (!freelist) {\\n\\t\\tc->page = NULL;\\n\\t\\tc->tid = next_tid(c->tid);\\n\\t\\tstat(s, DEACTIVATE_BYPASS);\\n\\t\\tgoto new_slab;\\n\\t}\",\"source\":\"eeaa345e128515135ccb864c04482180c08e3259\"},{\"path\":\"mm/slub.c\",\"old\":\"\\tchar *name = kmalloc(ID_STR_LENGTH, GFP_KERNEL);\\n\\tchar *p = name;\\n\\n\\tBUG_ON(!name);\\n\\n\\t*p++ = ':';\\n\\t/*\",\"new\":\"\\tchar *name = kmalloc(ID_STR_LENGTH, GFP_KERNEL);\\n\\tchar *p = name;\\n\\n\\tif (!name)\\n\\t\\treturn ERR_PTR(-ENOMEM);\\n\\n\\t*p++ = ':';\\n\\t/*\",\"source\":\"7e9c323c52b379d261a72dc7bd38120a761a93cd\"},{\"path\":\"mm/slub.c\",\"old\":\"\\t\\t * for the symlinks.\\n\\t\\t */\\n\\t\\tname = create_unique_id(s);\\n\\t}\\n\\n\\ts->kobj.kset = kset;\",\"new\":\"\\t\\t * for the symlinks.\\n\\t\\t */\\n\\t\\tname = create_unique_id(s);\\n\\t\\tif (IS_ERR(name))\\n\\t\\t\\treturn PTR_ERR(name);\\n\\t}\\n\\n\\ts->kobj.kset = kset;\",\"source\":\"7e9c323c52b379d261a72dc7bd38120a761a93cd\"},{\"path\":\"mm/slub.c\",\"old\":\"\\t\\t */\\n\\t\\tif (buffer)\\n\\t\\t\\tbuf = buffer;\\n\\t\\telse if (root_cache->max_attr_size < ARRAY_SIZE(mbuf))\\n\\t\\t\\tbuf = mbuf;\\n\\t\\telse {\\n\\t\\t\\tbuffer = (char *) get_zeroed_page(GFP_KERNEL);\",\"new\":\"\\t\\t */\\n\\t\\tif (buffer)\\n\\t\\t\\tbuf = buffer;\\n\\t\\telse if (root_cache->max_attr_size < ARRAY_SIZE(mbuf) &&\\n\\t\\t\\t !IS_ENABLED(CONFIG_SLUB_STATS))\\n\\t\\t\\tbuf = mbuf;\\n\\t\\telse {\\n\\t\\t\\tbuffer = (char *) get_zeroed_page(GFP_KERNEL);\",\"source\":\"a68ee0573991e90af2f1785db309206408bad3e5\"},{\"path\":\"kernel/workqueue.c\",\"old\":\"\\tbool is_last;\\n\\n\\tif (WARN_ON_ONCE(!(wq->flags & WQ_UNBOUND)))\\n\\t\\treturn;\\n\\n\\tmutex_lock(&wq->mutex);\\n\\tlist_del_rcu(&pwq->pwqs_node);\\n\\tis_last = list_empty(&wq->pwqs);\\n\\tmutex_unlock(&wq->mutex);\\n\",\"new\":\"\\tbool is_last = false;\\n\\n\\t/*\\n\\t * when @pwq is not linked, it doesn't hold any reference to the\\n\\t * @wq, and @wq is invalid to access.\\n\\t */\\n\\tif (!list_empty(&pwq->pwqs_node)) {\\n\\t\\tif (WARN_ON_ONCE(!(wq->flags & WQ_UNBOUND)))\\n\\t\\t\\treturn;\\n\\n\\t\\tmutex_lock(&wq->mutex);\\n\\t\\tlist_del_rcu(&pwq->pwqs_node);\\n\\t\\tis_last = list_empty(&wq->pwqs);\\n\\t\\tmutex_unlock(&wq->mutex);\\n\\t}\\n\",\"source\":\"b42b0bddcbc87b4c66f6497f66fc72d52b712aa7\"}]")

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
        print("E8 applied four independent fixes, seven exact hunks.")

if __name__ == "__main__":
    main()
