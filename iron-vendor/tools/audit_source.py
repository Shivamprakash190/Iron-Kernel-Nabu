#!/usr/bin/env python3
"""Inventory only the pinned ArrowOS device-tree init/service and display setup.
This is NOT an inventory of the prebuilt vendor/odm partition.
"""
import json
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
def read(p):
    return (root / p).read_text()

board = read("BoardConfig.mk")
device = read("device.mk")
services = []
paths = ["rootdir/etc/init.nabu.rc", "power/android.hardware.power-service.rc"]
for path in paths:
    current = None
    for raw in read(path).splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if not raw[:1].isspace():
            current = None
            if line.startswith("service "):
                tokens = line.split()
                current = {"name": tokens[1], "executable": tokens[2],
                           "source": path, "flags": []}
                services.append(current)
        elif current is not None:
            current["flags"].append(line)

def make_value(name):
    match = re.search(r"^" + re.escape(name) + r"\s*:?=\s*(.+)$", board, re.M)
    return match.group(1).strip() if match else None

assert make_value("BOARD_PREBUILT_VENDORIMAGE")
assert make_value("BOARD_PREBUILT_ODMIMAGE")
assert make_value("BUILD_WITHOUT_VENDOR") == "true"
assert "android.hardware.power-service.nabu" in device
assert any(s["executable"] == "/system/bin/hw/android.hardware.power-service" for s in services)
assert any(s["name"] == "vendor.power-qti" and "disabled" in s["flags"] and
           "override" in s["flags"] for s in services)

result = {
    "scope": "device-tree source only; no vendor.img/odm.img inspection or device measurement",
    "partition_setup": {k: make_value(k) for k in (
        "BOARD_PREBUILT_VENDORIMAGE", "BOARD_PREBUILT_ODMIMAGE", "BUILD_WITHOUT_VENDOR",
        "BOARD_VNDK_VERSION", "TARGET_BOARD_PLATFORM")},
    "services": services,
    "existing_post_fs_bind_mounts": [line.strip() for line in read(paths[0]).splitlines()
                                     if line.strip().startswith("mount none /dev/null")],
    "existing_vm_writes": [line.strip() for line in read(paths[0]).splitlines()
                          if line.strip().startswith("write /sys/block/zram") or
                          line.strip().startswith("write /proc/sys/vm/")],
    "policy": "inventory only; no service disabling, sysfs tuning, or firmware replacement",
}
print(json.dumps(result, indent=2))
