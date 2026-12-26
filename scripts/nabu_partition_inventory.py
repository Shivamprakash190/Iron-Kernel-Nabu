#!/usr/bin/env python3
"""Inventory Nabu Android 10 partition/layout declarations without building or flashing."""
import argparse
import json
import pathlib
import re

def read(path):
    return path.read_text(encoding="utf-8")

def values(text, key):
    out = []
    for line in text.splitlines():
        if re.match(r"^\s*" + re.escape(key) + r"\s*[:?]?=", line):
            out.append(line.strip())
    return out

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cache", type=pathlib.Path, required=True)
    p.add_argument("--output", type=pathlib.Path, required=True)
    a = p.parse_args()
    board = read(a.cache / "board.mk")
    device = read(a.cache / "device.mk")
    combined = board + "\n" + device
    inventory = {
        "profile": "nabu-android10-layout-inventory",
        "device": "nabu",
        "source_only": True,
        "partitions": {
            "boot_size": values(combined, "BOARD_BOOTIMAGE_PARTITION_SIZE"),
            "vendor_boot_size": values(combined, "BOARD_VENDOR_BOOTIMAGE_PARTITION_SIZE"),
            "dtbo_size": values(combined, "BOARD_DTBOIMG_PARTITION_SIZE"),
            "super_partition": values(combined, "BOARD_SUPER_PARTITION_SIZE"),
            "dynamic_partitions": values(combined, "BOARD_SUPER_PARTITION_GROUPS"),
            "ab_update": values(combined, "AB_OTA_UPDATER"),
            "virtual_ab": values(combined, "ENABLE_VIRTUAL_AB"),
        },
        "nabu_only_guards": {
            "vayu_board_reference": "vendor/xiaomi/vayu" in combined,
            "vayu_ota_assert": "vayu,bhima" in combined,
            "status": "BLOCKED" if ("vendor/xiaomi/vayu" in combined or "vayu,bhima" in combined) else "REQUIRES_DEVICE_METADATA",
        },
        "next_gate": "Provide verified Nabu partition metadata before enabling Q OTA or virtual-A/B flags.",
    }
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(inventory, indent=2))

if __name__ == "__main__":
    main()
