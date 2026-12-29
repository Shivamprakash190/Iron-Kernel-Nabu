#!/usr/bin/env python3
"""E13: guarded backports from independently reviewed Nabu 4.14 donor commits.

Pinned ArrowOS base: 1f9fa708d7f57bf5c4b62329c3129b47ac538af6.
Donor: https://github.com/dev-harsh1998/android_kernel_xiaomi_nabu
No configuration or profile changes. Apply only after all earlier Enhanced stages.
"""
import argparse
from pathlib import Path

PATCHES = [
    {
        "number": 29,
        "sha": "fcb5aec66ce07e8329a51583b152150aa659236a",
        "title": "fuse: Initialize beyond-EOF page contents before setting uptodate",
        "changes": [
            [
                "fs/fuse/dev.c",
                "\n\t\tthis_num = min_t(unsigned, num, PAGE_SIZE - offset);\n\t\terr = fuse_copy_page(cs, &page, offset, this_num, 0);\n\t\tif (!err && offset == 0 &&\n\t\t    (this_num == PAGE_SIZE || file_size == end))\n\t\t\tSetPageUptodate(page);\n\t\tunlock_page(page);\n\t\tput_page(page);\n\n",
                "\n\t\tthis_num = min_t(unsigned, num, PAGE_SIZE - offset);\n\t\terr = fuse_copy_page(cs, &page, offset, this_num, 0);\n\t\tif (!PageUptodate(page) && !err && offset == 0 &&\n\t\t    (this_num == PAGE_SIZE || file_size == end)) {\n\t\t\tzero_user_segment(page, this_num, PAGE_SIZE);\n\t\t\tSetPageUptodate(page);\n\t\t}\n\t\tunlock_page(page);\n\t\tput_page(page);\n\n"
            ]
        ]
    },
    {
        "number": 30,
        "sha": "a1c63b08672ac56e8b42d2cd968ae7032a18cc71",
        "title": "ANDROID: fuse: Allocate zeroed memory for canonical path",
        "changes": [
            [
                "fs/fuse/dir.c",
                "\tif (IS_ERR(req))\n\t\tgoto default_path;\n\n\tpath_name = (char*)__get_free_page(GFP_KERNEL);\n\tif (!path_name) {\n\t\tfuse_put_request(fc, req);\n\t\tgoto default_path;\n",
                "\tif (IS_ERR(req))\n\t\tgoto default_path;\n\n\tpath_name = (char*)get_zeroed_page(GFP_KERNEL);\n\tif (!path_name) {\n\t\tfuse_put_request(fc, req);\n\t\tgoto default_path;\n"
            ]
        ]
    },
    {
        "number": 31,
        "sha": "c1657f43b65099d04f5c672e1bc807497b700647",
        "title": "fs: fuse: account fuse_inode slab memory as reclaimable",
        "changes": [
            [
                "fs/fuse/inode.c",
                "\tint err;\n\n\tfuse_inode_cachep = kmem_cache_create(\"fuse_inode\",\n\t\t\t\t\t      sizeof(struct fuse_inode), 0,\n\t\t\t\t\t      SLAB_HWCACHE_ALIGN|SLAB_ACCOUNT,\n\t\t\t\t\t      fuse_inode_init_once);\n\terr = -ENOMEM;\n\tif (!fuse_inode_cachep)\n\t\tgoto out;\n",
                "\tint err;\n\n\tfuse_inode_cachep = kmem_cache_create(\"fuse_inode\",\n\t\t\tsizeof(struct fuse_inode), 0,\n\t\t\tSLAB_HWCACHE_ALIGN|SLAB_ACCOUNT|SLAB_RECLAIM_ACCOUNT,\n\t\t\tfuse_inode_init_once);\n\terr = -ENOMEM;\n\tif (!fuse_inode_cachep)\n\t\tgoto out;\n"
            ]
        ]
    },
    {
        "number": 32,
        "sha": "a5a11287ead5951b4549f86b5d2abcc44a5efd6b",
        "title": "fuse: use unsigned type for getxattr/listxattr size truncation",
        "changes": [
            [
                "fs/fuse/xattr.c",
                "\t}\n\tret = fuse_simple_request(fc, &args);\n\tif (!ret && !size)\n\t\tret = min_t(ssize_t, outarg.size, XATTR_SIZE_MAX);\n\tif (ret == -ENOSYS) {\n\t\tfc->no_getxattr = 1;\n\t\tret = -EOPNOTSUPP;\n",
                "\t}\n\tret = fuse_simple_request(fc, &args);\n\tif (!ret && !size)\n\t\tret = min_t(size_t, outarg.size, XATTR_SIZE_MAX);\n\tif (ret == -ENOSYS) {\n\t\tfc->no_getxattr = 1;\n\t\tret = -EOPNOTSUPP;\n"
            ],
            [
                "fs/fuse/xattr.c",
                "\t}\n\tret = fuse_simple_request(fc, &args);\n\tif (!ret && !size)\n\t\tret = min_t(ssize_t, outarg.size, XATTR_LIST_MAX);\n\tif (ret > 0 && size)\n\t\tret = fuse_verify_xattr_list(list, ret);\n\tif (ret == -ENOSYS) {\n",
                "\t}\n\tret = fuse_simple_request(fc, &args);\n\tif (!ret && !size)\n\t\tret = min_t(size_t, outarg.size, XATTR_LIST_MAX);\n\tif (ret > 0 && size)\n\t\tret = fuse_verify_xattr_list(list, ret);\n\tif (ret == -ENOSYS) {\n"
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
    print(f"E13: {len(PATCHES)} individually reviewed fixes; " + ("check only" if args.check else "applied"))

if __name__ == "__main__":
    main()
