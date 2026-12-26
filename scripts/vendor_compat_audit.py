#!/usr/bin/env python3
"""Produce an explicit Android Q/Nabu vendor-framework compatibility report.

This is a host-only diagnostic. It does not build, flash, or alter any device.
"""
import argparse
import json
import pathlib
import re
import sys
import xml.etree.ElementTree as ET


def text(path):
    return path.read_text(encoding="utf-8")


def value(source, name):
    match = re.search(r"^\s*" + re.escape(name) + r"\s*[:?]?=\s*(\d+)", source, re.M)
    return int(match.group(1)) if match else None


def hal_versions(root):
    found = {}
    for hal in root.findall("hal"):
        name = hal.findtext("name")
        if not name:
            continue
        versions = set()
        for node in hal.findall("version"):
            if node.text:
                versions.add(node.text.strip())
        for node in hal.findall("fqname"):
            if node.text:
                versions.add(node.text.split("::", 1)[0].lstrip("@"))
        if versions:
            found.setdefault(name, set()).update(versions)
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()

    device = text(args.cache / "device.mk")
    board = text(args.cache / "board.mk")
    q_sdk = value(text(args.cache / "q-version.mk"), "PLATFORM_SDK_VERSION")
    vndk = value(device, "PRODUCT_TARGET_VNDK_VERSION")
    shipping = value(device, "PRODUCT_SHIPPING_API_LEVEL")
    boot_header = value(board, "BOARD_BOOTIMG_HEADER_VERSION")
    manifest = ET.parse(args.cache / "vendor-manifest.xml").getroot()
    matrix = ET.parse(args.cache / "q-fcm.xml").getroot()
    vendor_level = int(manifest.attrib.get("target-level", "0"))
    q_level = int(matrix.attrib.get("level", "0"))

    vendor_hals = hal_versions(manifest)
    q_hals = hal_versions(matrix)
    hal_differences = []
    for name, expected in q_hals.items():
        actual = vendor_hals.get(name)
        if not actual:
            continue
        expected_major = {item.split(".", 1)[0] for item in expected}
        actual_major = {item.split(".", 1)[0] for item in actual}
        if expected_major.isdisjoint(actual_major):
            hal_differences.append({
                "hal": name,
                "q_expected": sorted(expected),
                "nabu_vendor": sorted(actual),
                "action": "adapt or provide a compatible implementation; do not relabel only",
            })

    checks = {
        "target_framework": "Android 10 / LineageOS 17.1 / SDK 29",
        "q_sdk_is_29": q_sdk == 29,
        "vendor_vndk": vndk,
        "vendor_vndk_matches_q": vndk == q_sdk,
        "shipping_api_level": shipping,
        "shipping_api_is_29": shipping == 29,
        "vendor_fcm_level": vendor_level,
        "q_fcm_level": q_level,
        "vendor_fcm_matches_q": vendor_level == q_level,
        "nabu_boot_header": boot_header,
        "q_boot_header_supported": boot_header <= 2,
    }
    blockers = []
    if not checks["vendor_vndk_matches_q"]:
        blockers.append("Vendor VNDK/API is newer than the Android 10 framework target.")
    if not checks["vendor_fcm_matches_q"]:
        blockers.append("Vendor VINTF target level is newer than the Android 10 framework matrix.")
    if not checks["q_boot_header_supported"]:
        blockers.append("Android 10 mkbootimg cannot emit the Nabu header-v3 layout; use a verified compatible packaging path.")
    if hal_differences:
        blockers.append("At least one HAL major version differs between the Q matrix and the Nabu vendor manifest.")

    report = {
        "status": "BLOCKED" if blockers else "READY_FOR_SOURCE_BUILD",
        "scope": "static host audit only",
        "checks": checks,
        "hal_major_differences": hal_differences,
        "blockers": blockers,
        "next_step": "Adapt the Android Q product/vendor configuration and rerun this report before attempting a minimal source build.",
        "rom_compiled": False,
        "device_tested": False,
        "flash_performed": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        # Keep the diagnostic workflow publishable even when an input is missing.
        output = None
        argv = sys.argv
        if "--output" in argv and argv.index("--output") + 1 < len(argv):
            output = pathlib.Path(argv[argv.index("--output") + 1])
        report = {
            "status": "INPUT_ERROR",
            "scope": "static host audit only",
            "error": f"{type(exc).__name__}: {exc}",
            "next_step": "Inspect the pinned-source preflight and rerun after restoring the missing input.",
            "rom_compiled": False,
            "device_tested": False,
            "flash_performed": False,
        }
        if output:
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2))
        sys.exit(0)
