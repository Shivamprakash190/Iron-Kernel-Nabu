#!/usr/bin/env python3
"""E17: four exact-context EXT4 stable backports for the pinned ArrowOS nabu tree.

Donor: dev-harsh1998/android_kernel_xiaomi_nabu. One namei hunk trims
unrelated declaration context to match the original 4.14 source; changed
lines are identical to the cited donor. No tuning or filesystem policy changes.
"""
import argparse
import json
from pathlib import Path

PATCHES = json.loads("[{\"number\":43,\"id\":\"839f30000100e2b3fb252f1755c4434cad12da0c\",\"path\":\"fs/ext4/namei.c\",\"title\":\"ext4: make sure the first directory block is not a hole\",\"chunks\":[{\"old\":\"\\n\\t\\treturn bh;\\n\\t}\\n\\tif (!bh && (type == INDEX || type == DIRENT_HTREE)) {\\n\\t\\text4_error_inode(inode, func, line, block,\\n\\t\\t\\t\\t \\\"Directory hole found for htree %s block\\\",\\n\\t\\t\\t\\t (type == INDEX) ? \\\"index\\\" : \\\"leaf\\\");\\n\\t\\treturn ERR_PTR(-EFSCORRUPTED);\\n\\t}\\n\\tif (!bh)\\n\",\"new\":\"\\n\\t\\treturn bh;\\n\\t}\\n\\t/* The first directory block must not be a hole. */\\n\\tif (!bh && (type == INDEX || type == DIRENT_HTREE || block == 0)) {\\n\\t\\text4_error_inode(inode, func, line, block,\\n\\t\\t\\t\\t \\\"Directory hole found for htree %s block %u\\\",\\n\\t\\t\\t\\t (type == INDEX) ? \\\"index\\\" : \\\"leaf\\\", block);\\n\\t\\treturn ERR_PTR(-EFSCORRUPTED);\\n\\t}\\n\\tif (!bh)\\n\"},{\"old\":\"\\t\\tEXT4_ERROR_INODE(inode, \\\"invalid size\\\");\\n\\t\\treturn true;\\n\\t}\\n\\t/* The first directory block must not be a hole,\\n\\t * so treat it as DIRENT_HTREE\\n\\t */\\n\\tbh = ext4_read_dirblock(inode, 0, DIRENT_HTREE);\\n\\tif (IS_ERR(bh))\\n\\t\\treturn true;\\n\\n\",\"new\":\"\\t\\tEXT4_ERROR_INODE(inode, \\\"invalid size\\\");\\n\\t\\treturn true;\\n\\t}\\n\\tbh = ext4_read_dirblock(inode, 0, EITHER);\\n\\tif (IS_ERR(bh))\\n\\t\\treturn true;\\n\\n\"},{\"old\":\"\\t\\t/* The first directory block must not be a hole, so\\n\\t\\t * treat it as DIRENT_HTREE\\n\\t\\t */\\n\\t\\tbh = ext4_read_dirblock(inode, 0, DIRENT_HTREE);\\n\\t\\tif (IS_ERR(bh)) {\\n\\t\\t\\t*retval = PTR_ERR(bh);\\n\\t\\t\\treturn NULL;\\n\",\"new\":\"\\t\\tbh = ext4_read_dirblock(inode, 0, EITHER);\\n\\t\\tif (IS_ERR(bh)) {\\n\\t\\t\\t*retval = PTR_ERR(bh);\\n\\t\\t\\treturn NULL;\\n\"}]},{\"number\":44,\"id\":\"5a0581e18a4b83fc0931a64224872c539457d2cd\",\"path\":\"fs/ext4/inode.c\",\"title\":\"ext4: fix incorrect tid assumption in ext4_wait_for_tail_page_commit()\",\"chunks\":[{\"old\":\"\\tstruct page *page;\\n\\tunsigned offset;\\n\\tjournal_t *journal = EXT4_SB(inode->i_sb)->s_journal;\\n\\ttid_t commit_tid = 0;\\n\\tint ret;\\n\\n\\toffset = inode->i_size & (PAGE_SIZE - 1);\\n\\t/*\\n\",\"new\":\"\\tstruct page *page;\\n\\tunsigned offset;\\n\\tjournal_t *journal = EXT4_SB(inode->i_sb)->s_journal;\\n\\ttid_t commit_tid;\\n\\tint ret;\\n\\tbool has_transaction;\\n\\n\\toffset = inode->i_size & (PAGE_SIZE - 1);\\n\\t/*\\n\"},{\"old\":\"\\t\\tput_page(page);\\n\\t\\tif (ret != -EBUSY)\\n\\t\\t\\treturn;\\n\\t\\tcommit_tid = 0;\\n\\t\\tread_lock(&journal->j_state_lock);\\n\\t\\tif (journal->j_committing_transaction)\\n\\t\\t\\tcommit_tid = journal->j_committing_transaction->t_tid;\\n\\t\\tread_unlock(&journal->j_state_lock);\\n\\t\\tif (commit_tid)\\n\\t\\t\\tjbd2_log_wait_commit(journal, commit_tid);\\n\\t}\\n}\\n\",\"new\":\"\\t\\tput_page(page);\\n\\t\\tif (ret != -EBUSY)\\n\\t\\t\\treturn;\\n\\t\\thas_transaction = false;\\n\\t\\tread_lock(&journal->j_state_lock);\\n\\t\\tif (journal->j_committing_transaction) {\\n\\t\\t\\tcommit_tid = journal->j_committing_transaction->t_tid;\\n\\t\\t\\thas_transaction = true;\\n\\t\\t}\\n\\t\\tread_unlock(&journal->j_state_lock);\\n\\t\\tif (has_transaction)\\n\\t\\t\\tjbd2_log_wait_commit(journal, commit_tid);\\n\\t}\\n}\\n\"}]},{\"number\":45,\"id\":\"668cfe934e0081e60581269d5afab127489cdfda\",\"path\":\"fs/ext4/namei.c\",\"title\":\"ext4: avoid excessive credit estimate in ext4_tmpfile()\",\"chunks\":[{\"old\":\"\\tinode = ext4_new_inode_start_handle(dir, mode,\\n\\t\\t\\t\\t\\t    NULL, 0, NULL,\\n\\t\\t\\t\\t\\t    EXT4_HT_DIR,\\n\\t\\t\\tEXT4_MAXQUOTAS_INIT_BLOCKS(dir->i_sb) +\\n\\t\\t\\t  4 + EXT4_XATTR_TRANS_BLOCKS);\\n\\thandle = ext4_journal_current_handle();\\n\\terr = PTR_ERR(inode);\\n\",\"new\":\"\\tinode = ext4_new_inode_start_handle(dir, mode,\\n\\t\\t\\t\\t\\t    NULL, 0, NULL,\\n\\t\\t\\t\\t\\t    EXT4_HT_DIR,\\n\\t\\t\\tEXT4_MAXQUOTAS_TRANS_BLOCKS(dir->i_sb) +\\n\\t\\t\\t  4 + EXT4_XATTR_TRANS_BLOCKS);\\n\\thandle = ext4_journal_current_handle();\\n\\terr = PTR_ERR(inode);\\n\"}]},{\"number\":46,\"id\":\"fb37e57b6e2f8217b201737f10af809289674469\",\"path\":\"fs/ext4/mballoc.c\",\"title\":\"ext4: fix wrong unit use in ext4_mb_find_by_goal\",\"chunks\":[{\"old\":\"\\tif (max >= ac->ac_g_ex.fe_len && ac->ac_g_ex.fe_len == sbi->s_stripe) {\\n\\t\\text4_fsblk_t start;\\n\\n\\t\\tstart = ext4_group_first_block_no(ac->ac_sb, e4b->bd_group) +\\n\\t\\t\\tex.fe_start;\\n\\t\\t/* use do_div to get remainder (would be 64-bit modulo) */\\n\\t\\tif (do_div(start, sbi->s_stripe) == 0) {\\n\\t\\t\\tac->ac_found++;\\n\",\"new\":\"\\tif (max >= ac->ac_g_ex.fe_len && ac->ac_g_ex.fe_len == sbi->s_stripe) {\\n\\t\\text4_fsblk_t start;\\n\\n\\t\\tstart = ext4_grp_offs_to_block(ac->ac_sb, &ex);\\n\\t\\t/* use do_div to get remainder (would be 64-bit modulo) */\\n\\t\\tif (do_div(start, sbi->s_stripe) == 0) {\\n\\t\\t\\tac->ac_found++;\\n\"}]}]")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    staged = {}
    for patch in PATCHES:
        path = args.root / patch["path"]
        if path not in staged:
            staged[path] = path.read_text()
        content = staged[path]
        for hunk in patch["chunks"]:
            old, new = hunk["old"], hunk["new"]
            if content.count(old) != 1 or content.count(new) != 0:
                raise SystemExit(f"E17 #{patch['number']}: unexpected context in {path}")
            content = content.replace(old, new, 1)
        staged[path] = content
        print(f"E17 #{patch['number']}: {patch['title']} ({patch['id']})")
    if not args.check:
        for path, content in staged.items():
            path.write_text(content)
    print("E17: four reviewed fixes " + ("checked" if args.check else "applied"))

if __name__ == "__main__":
    main()
