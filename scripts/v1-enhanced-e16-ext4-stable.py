#!/usr/bin/env python3
"""Iron V1 Enhanced E16: guarded EXT4 reliability fixes #39–42.
Source: dev-harsh1998/android_kernel_xiaomi_nabu, exact pinned ArrowOS 4.14 contexts.
No filesystem policy, mount, format, or tuning changes.
"""
import argparse
from pathlib import Path

PATCHES = [
    {
        "number": 39,
        "sha": "47c536f76d494c3b5e14839b5857c8f8dbba1242",
        "title": "ext4: fix double brelse() the buffer of the extents path",
        "changes": [
            [
                "fs/ext4/extents.c",
                "\tpath[0].p_hdr->eh_max = cpu_to_le16(max_root);\n\n\tbrelse(path[1].p_bh);\n\text4_free_blocks(handle, inode, NULL, blk, 1,\n\t\t\t EXT4_FREE_BLOCKS_METADATA | EXT4_FREE_BLOCKS_FORGET);\n}\n",
                "\tpath[0].p_hdr->eh_max = cpu_to_le16(max_root);\n\n\tbrelse(path[1].p_bh);\n\tpath[1].p_bh = NULL;\n\text4_free_blocks(handle, inode, NULL, blk, 1,\n\t\t\t EXT4_FREE_BLOCKS_METADATA | EXT4_FREE_BLOCKS_FORGET);\n}\n"
            ]
        ]
    },
    {
        "number": 40,
        "sha": "199f7d837409f78087fde12a33c486d4d866c16e",
        "title": "ext4: fix mb_cache_entry's e_refcnt leak in ext4_xattr_block_cache_find()",
        "changes": [
            [
                "fs/ext4/xattr.c",
                "\n\t\tbh = ext4_sb_bread(inode->i_sb, ce->e_value, REQ_PRIO);\n\t\tif (IS_ERR(bh)) {\n\t\t\tif (PTR_ERR(bh) == -ENOMEM)\n\t\t\t\treturn NULL;\n\t\t\tbh = NULL;\n\t\t\tEXT4_ERROR_INODE(inode, \"block %lu read error\",\n\t\t\t\t\t (unsigned long)ce->e_value);\n",
                "\n\t\tbh = ext4_sb_bread(inode->i_sb, ce->e_value, REQ_PRIO);\n\t\tif (IS_ERR(bh)) {\n\t\t\tif (PTR_ERR(bh) == -ENOMEM) {\n\t\t\t\tmb_cache_entry_put(ea_block_cache, ce);\n\t\t\t\treturn NULL;\n\t\t\t}\n\t\t\tbh = NULL;\n\t\t\tEXT4_ERROR_INODE(inode, \"block %lu read error\",\n\t\t\t\t\t (unsigned long)ce->e_value);\n"
            ]
        ]
    },
    {
        "number": 41,
        "sha": "ffe3a60234391b1045ee3ed64896bf14da3613b3",
        "title": "ext4: propagate errors from ext4_find_extent() in ext4_insert_range()",
        "changes": [
            [
                "fs/ext4/extents.c",
                "\tpath = ext4_find_extent(inode, offset_lblk, NULL, 0);\n\tif (IS_ERR(path)) {\n\t\tup_write(&EXT4_I(inode)->i_data_sem);\n\t\tgoto out_stop;\n\t}\n\n",
                "\tpath = ext4_find_extent(inode, offset_lblk, NULL, 0);\n\tif (IS_ERR(path)) {\n\t\tup_write(&EXT4_I(inode)->i_data_sem);\n\t\tret = PTR_ERR(path);\n\t\tgoto out_stop;\n\t}\n\n"
            ]
        ]
    },
    {
        "number": 42,
        "sha": "6982e3324dbcc51b1cec4f5488fc6a0bbf7be4ad",
        "title": "ext4: fix i_data_sem unlock order in ext4_ind_migrate()",
        "changes": [
            [
                "fs/ext4/migrate.c",
                "\t\tei->i_data[i] = cpu_to_le32(blk++);\n\text4_mark_inode_dirty(handle, inode);\nerrout:\n\text4_journal_stop(handle);\n\tup_write(&EXT4_I(inode)->i_data_sem);\nout_unlock:\n\tpercpu_up_write(&sbi->s_writepages_rwsem);\n\treturn ret;\n",
                "\t\tei->i_data[i] = cpu_to_le32(blk++);\n\text4_mark_inode_dirty(handle, inode);\nerrout:\n\tup_write(&EXT4_I(inode)->i_data_sem);\n\text4_journal_stop(handle);\nout_unlock:\n\tpercpu_up_write(&sbi->s_writepages_rwsem);\n\treturn ret;\n"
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
    print(f"E16: {len(PATCHES)} individually reviewed fixes; " + ("check only" if args.check else "applied"))

if __name__ == "__main__":
    main()
