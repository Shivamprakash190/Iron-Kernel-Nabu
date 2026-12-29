#!/usr/bin/env python3
"""E18: four reviewed F2FS/JBD2 stable fixes (#47–50).

Donor: dev-harsh1998/android_kernel_xiaomi_nabu.
F2FS rename hunk adapted for brace-free original; semantics unchanged.
JBD2 cleanup fix follows transaction-ID fix as in donor.
"""
import argparse
import json
from pathlib import Path
PATCHES = json.loads("[{\"number\":47,\"id\":\"27f9505abcdef5527ce43c5c21ecf89bc76f2278\",\"title\":\"f2fs: fix to don't dirty inode for readonly filesystem\",\"files\":[{\"path\":\"fs/f2fs/inode.c\",\"chunks\":[{\"old\":\"\\tif (is_inode_flag_set(inode, FI_NEW_INODE))\\n\\t\\treturn;\\n\\n\\tif (f2fs_inode_dirtied(inode, sync))\\n\\t\\treturn;\\n\\n\",\"new\":\"\\tif (is_inode_flag_set(inode, FI_NEW_INODE))\\n\\t\\treturn;\\n\\n\\tif (f2fs_readonly(F2FS_I_SB(inode)->sb))\\n\\t\\treturn;\\n\\n\\tif (f2fs_inode_dirtied(inode, sync))\\n\\t\\treturn;\\n\\n\"}]}]},{\"number\":48,\"id\":\"bbf60e5c55914a70605910a108192c9eaf502907\",\"title\":\"f2fs: fix to avoid dirent corruption\",\"files\":[{\"path\":\"fs/f2fs/namei.c\",\"chunks\":[{\"old\":\"\\tif (old_dir_entry) {\\n\\t\\tif (old_dir != new_dir && !whiteout)\\n\\t\\t\\tf2fs_set_link(old_inode, old_dir_entry,\\n\\t\\t\\t\\t\\t\\told_dir_page, new_dir);\\n\",\"new\":\"\\tif (old_dir_entry) {\\n\\t\\tif (old_dir != new_dir)\\n\\t\\t\\tf2fs_set_link(old_inode, old_dir_entry,\\n\\t\\t\\t\\t\\t\\told_dir_page, new_dir);\\n\"}]}]},{\"number\":49,\"id\":\"d493509e9bd943f52ecb658bce751a5665491843\",\"title\":\"ext4: fix incorrect tid assumption in __jbd2_log_wait_for_space()\",\"files\":[{\"path\":\"fs/jbd2/checkpoint.c\",\"chunks\":[{\"old\":\"\\t\\tif (space_left < nblocks) {\\n\\t\\t\\tint chkpt = journal->j_checkpoint_transactions != NULL;\\n\\t\\t\\ttid_t tid = 0;\\n\\n\\t\\t\\tif (journal->j_committing_transaction)\\n\\t\\t\\t\\ttid = journal->j_committing_transaction->t_tid;\\n\\t\\t\\tspin_unlock(&journal->j_list_lock);\\n\\t\\t\\twrite_unlock(&journal->j_state_lock);\\n\\t\\t\\tif (chkpt) {\\n\\t\\t\\t\\tjbd2_log_do_checkpoint(journal);\\n\\t\\t\\t} else if (jbd2_cleanup_journal_tail(journal) == 0) {\\n\\t\\t\\t\\t/* We were able to recover space; yay! */\\n\\t\\t\\t\\t;\\n\\t\\t\\t} else if (tid) {\\n\\t\\t\\t\\t/*\\n\\t\\t\\t\\t * jbd2_journal_commit_transaction() may want\\n\\t\\t\\t\\t * to take the checkpoint_mutex if JBD2_FLUSHED\\n\",\"new\":\"\\t\\tif (space_left < nblocks) {\\n\\t\\t\\tint chkpt = journal->j_checkpoint_transactions != NULL;\\n\\t\\t\\ttid_t tid = 0;\\n\\t\\t\\tbool has_transaction = false;\\n\\n\\t\\t\\tif (journal->j_committing_transaction) {\\n\\t\\t\\t\\ttid = journal->j_committing_transaction->t_tid;\\n\\t\\t\\t\\thas_transaction = true;\\n\\t\\t\\t}\\n\\t\\t\\tspin_unlock(&journal->j_list_lock);\\n\\t\\t\\twrite_unlock(&journal->j_state_lock);\\n\\t\\t\\tif (chkpt) {\\n\\t\\t\\t\\tjbd2_log_do_checkpoint(journal);\\n\\t\\t\\t} else if (jbd2_cleanup_journal_tail(journal) == 0) {\\n\\t\\t\\t\\t/* We were able to recover space; yay! */\\n\\t\\t\\t\\t;\\n\\t\\t\\t} else if (has_transaction) {\\n\\t\\t\\t\\t/*\\n\\t\\t\\t\\t * jbd2_journal_commit_transaction() may want\\n\\t\\t\\t\\t * to take the checkpoint_mutex if JBD2_FLUSHED\\n\"}]}]},{\"number\":50,\"id\":\"d3355be0380a6ec95a835e359a68d4f42af056b8\",\"title\":\"jbd2: stop waiting for space when jbd2_cleanup_journal_tail() returns error\",\"files\":[{\"path\":\"fs/jbd2/checkpoint.c\",\"chunks\":[{\"old\":\"\\t\\t\\twrite_unlock(&journal->j_state_lock);\\n\\t\\t\\tif (chkpt) {\\n\\t\\t\\t\\tjbd2_log_do_checkpoint(journal);\\n\\t\\t\\t} else if (jbd2_cleanup_journal_tail(journal) == 0) {\\n\\t\\t\\t\\t/* We were able to recover space; yay! */\\n\\t\\t\\t\\t;\\n\\t\\t\\t} else if (has_transaction) {\\n\\t\\t\\t\\t/*\\n\",\"new\":\"\\t\\t\\twrite_unlock(&journal->j_state_lock);\\n\\t\\t\\tif (chkpt) {\\n\\t\\t\\t\\tjbd2_log_do_checkpoint(journal);\\n\\t\\t\\t} else if (jbd2_cleanup_journal_tail(journal) <= 0) {\\n\\t\\t\\t\\t/*\\n\\t\\t\\t\\t * We were able to recover space or the\\n\\t\\t\\t\\t * journal was aborted due to an error.\\n\\t\\t\\t\\t */\\n\\t\\t\\t\\t;\\n\\t\\t\\t} else if (has_transaction) {\\n\\t\\t\\t\\t/*\\n\"}]}]}]")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    staged = {}
    for patch in PATCHES:
        for file in patch["files"]:
            path = args.root / file["path"]
            if path not in staged:
                staged[path] = path.read_text()
            s = staged[path]
            for h in file["chunks"]:
                if s.count(h["old"]) != 1 or s.count(h["new"]) != 0:
                    raise SystemExit(f"E18 #{patch['number']}: unexpected context in {path}")
                s = s.replace(h["old"], h["new"], 1)
            staged[path] = s
        print(f"E18 #{patch['number']}: {patch['title']} ({patch['id']})")
    if not args.check:
        for path, s in staged.items():
            path.write_text(s)
    print("E18 four reviewed fixes " + ("checked" if args.check else "applied"))

if __name__ == "__main__":
    main()
