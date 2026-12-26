#!/usr/bin/env python3
"""Host-only Android 10 kernel selection and boot-packaging audit."""
import argparse
import json
import pathlib
import re
import sys

def read(path):
    return path.read_text(encoding="utf-8")

def number(text, name):
    match = re.search(r"^\s*" + re.escape(name) + r"\s*[:?]?=\s*(\d+)", text, re.M)
    return int(match.group(1)) if match else None

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()

    board = read(args.cache / "board.mk")
    kernel = read(args.cache / "kernel.mk")

    version = [number(kernel, key) for key in ("VERSION", "PATCHLEVEL", "SUBLEVEL")]
    kernel_release = ".".join(str(value) for value in version)
    checks = {
        "kernel_release": kernel_release,
        "android10_kernel_family": version[:2] == [4, 14],
        "nabu_kernel_source": "TARGET_KERNEL_SOURCE := kernel/xiaomi/nabu" in board,
        "boot_header_v3": number(board, "BOARD_BOOTIMG_HEADER_VERSION") == 3,
        "page_size_4096": number(board, "BOARD_KERNEL_PAGESIZE") == 4096,
        "dtb_in_boot_image": "BOARD_INCLUDE_DTB_IN_BOOTIMG := true" in board,
        "six_point_eighteen_used_for_android10": False,
    }
    required_checks = (
        "android10_kernel_family",
        "nabu_kernel_source",
        "boot_header_v3",
        "page_size_4096",
        "dtb_in_boot_image",
    )
    checks["all_required_checks_pass"] = all(checks[key] for key in required_checks)
    report = {
        "status": "PASS" if checks["all_required_checks_pass"] else "BLOCKED",
        "decision": {
            "android10_lineage17": "Use Nabu 4.14.180 kernel",
            "android17_mainline": "Keep 6.18 in a separate branch",
        },
        "checks": checks,
        "next_step": "Resolve Android 10 framework/vendor VINTF and VNDK compatibility before compiling a boot test image.",
        "rom_compiled": False,
        "device_tested": False,
        "flash_performed": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "PASS" else 1

if __name__ == "__main__":
    sys.exit(main())
