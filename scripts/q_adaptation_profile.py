#!/usr/bin/env python3
"""Generate a guarded Android Q/Nabu adaptation profile.

The profile is diagnostic only. It never edits upstream device files, builds a ROM,
or creates a flashable image.
"""
import argparse
import json
import pathlib
import re


def read(path):
    return path.read_text(encoding="utf-8")


def assignment(source, name):
    match = re.search(r"^\s*" + re.escape(name) + r"\s*[:?]?=\s*(\d+)", source, re.M)
    return int(match.group(1)) if match else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()

    device = read(args.cache / "device.mk")
    board = read(args.cache / "board.mk")
    q_sdk = assignment(read(args.cache / "q-version.mk"), "PLATFORM_SDK_VERSION")
    vendor_vndk = assignment(device, "PRODUCT_TARGET_VNDK_VERSION")
    shipping_api = assignment(device, "PRODUCT_SHIPPING_API_LEVEL")
    boot_header = assignment(board, "BOARD_BOOTIMG_HEADER_VERSION")

    profile = {
        "profile": "android10-nabu-guarded",
        "framework": {
            "lineage": "17.1",
            "android_release": "Q",
            "sdk": q_sdk,
        },
        "device": "nabu",
        "kernel": "4.14.180",
        "vendor": {
            "keep_nabu_blobs": True,
            "declared_vndk": vendor_vndk,
            "declared_shipping_api": shipping_api,
        },
        "boot": {
            "declared_header": boot_header,
            "use_header_v3_tooling": boot_header == 3,
            "flash_allowed": False,
        },
        "guardrails": [
            "Do not lower VINTF target level by editing only the number.",
            "Do not relabel VNDK/API values without dependency and symbol validation.",
            "Do not copy Vayu vendor blobs or device-specific BoardConfig values.",
            "Do not enable virtual A/B or system_ext assumptions until Nabu partitions are inventoried.",
            "Do not produce or flash an image from this profile.",
        ],
        "next_gate": "Run vendor-compat-audit.json and resolve every BLOCKED item before enabling a source build.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(profile, indent=2))


if __name__ == "__main__":
    main()
