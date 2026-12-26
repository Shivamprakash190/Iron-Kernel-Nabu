#!/usr/bin/env python3
"""Experimental Mesa 26.0.8 Android-Clang narrowing fixes; no driver deployment."""
import argparse,difflib
from pathlib import Path

def replace(s,old,new,count=1):
    n=s.count(old)
    if n!=count:raise ValueError(f"unexpected source context ({n} != {count}): {old[:90]}")
    return s.replace(old,new)

def patch(root,out):
    changes={}
    p=root/"src/freedreno/vulkan/tu_cs.h";s=p.read_text();t=s
    t=replace(t,"   struct tu_cs_entry entry = tu_cs_end_sub_stream(cs, sub_cs);\n   return (struct tu_draw_state) {",
                 "   struct tu_cs_entry entry = tu_cs_end_sub_stream(cs, sub_cs);\n   /* Build experiment: do not silently truncate the 16-bit packet size. */\n   if (entry.size % sizeof(uint32_t) || entry.size / sizeof(uint32_t) > UINT16_MAX)\n      abort();\n   return (struct tu_draw_state) {")
    t=replace(t,".size = entry.size / sizeof(uint32_t),",".size = static_cast<uint16_t>(entry.size / sizeof(uint32_t)),")
    t=replace(t,"tu_cs_draw_state(struct tu_cs *sub_cs, struct tu_cs *cs, uint32_t size)\n{\n   struct tu_cs_memory memory;",
                 "tu_cs_draw_state(struct tu_cs *sub_cs, struct tu_cs *cs, uint32_t size)\n{\n   if (size > UINT16_MAX)\n      abort();\n   struct tu_cs_memory memory;")
    t=replace(t,".size = size,\n      .writeable = sub_cs->writeable,", ".size = static_cast<uint16_t>(size),\n      .writeable = sub_cs->writeable,")
    changes[p]=(s,t)
    p=root/"src/freedreno/fdl/freedreno_lrz_layout.h";s=p.read_text();t=s
    t=replace(t,"return {util_round_down_npot(max_extra_size, dev_info->gmem_align_w),\n                 util_round_down_npot(max_extra_size, dev_info->gmem_align_h)};",
                 "/* Both round-down results are bounded by the uint32_t input. */\n         return {static_cast<uint32_t>(util_round_down_npot(max_extra_size, dev_info->gmem_align_w)),\n                 static_cast<uint32_t>(util_round_down_npot(max_extra_size, dev_info->gmem_align_h))};")
    changes[p]=(s,t)
    p=root/"src/freedreno/vulkan/tu_acceleration_structure.cc";s=p.read_text();t=s
    t=replace(t,"   get_bvh_layout(geometry_type, state->leaf_node_count, &bvh_layout);",
                 "   get_bvh_layout(geometry_type, state->leaf_node_count, &bvh_layout);\n   /* The shader push constants encode this offset in 32 bits. */\n   if (bvh_layout.bvh_offset > UINT32_MAX) {\n      vk_command_buffer_set_error(&cmdbuf->vk, VK_ERROR_OUT_OF_DEVICE_MEMORY);\n      return;\n   }",2)
    t=replace(t,".output_bvh_offset = bvh_layout.bvh_offset,", ".output_bvh_offset = static_cast<uint32_t>(bvh_layout.bvh_offset),")
    t=replace(t,".bvh_offset = bvh_layout.bvh_offset,", ".bvh_offset = static_cast<uint32_t>(bvh_layout.bvh_offset),")
    t=replace(t,".subgroup_size = device->physical_device->info->props.supports_double_threadsize ? 128 : 64,", ".subgroup_size = device->physical_device->info->props.supports_double_threadsize ? 128u : 64u,",2)
    changes[p]=(s,t)
    # Validate every context before writing any source. Fail if reapplied or mismatched.
    diff=[]
    for p,(s,t) in changes.items():
        n=str(p.relative_to(root))
        diff.extend(difflib.unified_diff(s.splitlines(keepends=True),t.splitlines(keepends=True),fromfile="a/"+n,tofile="b/"+n))
    for p,(s,t) in changes.items():p.write_text(t)
    out.write_text("".join(diff))
    print("Applied exact-context conversions to three Mesa source files; 8 reported conversions addressed; no warning disabled.")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("diff",type=Path);a=p.parse_args();patch(a.root,a.diff)
