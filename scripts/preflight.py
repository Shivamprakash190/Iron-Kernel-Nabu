#!/usr/bin/env python3
"""Read-only static preflight and synthetic host boot-header probe. No flash output."""
import argparse
import json
import pathlib
import re
import struct
import subprocess
import sys
import tempfile
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]

def read(path):
    return path.read_text(encoding="utf-8")

def assignment(text, name):
    match = re.search(r"^\s*" + re.escape(name) + r"\s*[:?]?=\s*(\d+)", text, re.M)
    if not match:
        raise ValueError("Missing numeric assignment: " + name)
    return int(match.group(1))

def download(cache):
    sources = json.loads(read(ROOT / "sources.json"))
    for src in sources.values():
        if not re.fullmatch(r"[0-9a-f]{40}", src["ref"]):
            raise ValueError("Unpinned reference")
        for path, name in src["files"].items():
            url = f"https://raw.githubusercontent.com/{src['repo']}/{src['ref']}/{path}"
            req = urllib.request.Request(url, headers={"User-Agent": "IronOS-Legacy-preflight"})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = r.read(2_000_001)
            if len(data) > 2_000_000:
                raise ValueError("Unexpectedly large source file: " + url)
            (cache / name).write_bytes(data)

def fmt_probe(cache):
    # Intentionally fake payloads in a temporary directory, never uploaded.
    with tempfile.TemporaryDirectory() as name:
        work = pathlib.Path(name)
        for filename, payload in {
            "kernel": b"NOT-A-KERNEL", "ramdisk": b"NOT-A-RAMDISK",
            "vendor_ramdisk": b"NOT-A-VENDOR-RAMDISK", "dtb": b"NOT-A-DTB"
        }.items():
            (work / filename).write_bytes(payload)
        base = ["--header_version", "3", "--kernel", str(work / "kernel"),
                "--ramdisk", str(work / "ramdisk"), "--output", str(work / "boot")]
        q = subprocess.run([sys.executable, str(cache / "q-mkbootimg.py"), *base],
                           capture_output=True, text=True, timeout=30)
        if q.returncode == 0 or "Boot header version 3 not supported" not in q.stderr:
            raise RuntimeError("Expected explicit Android 10 header-v3 rejection")
        r = subprocess.run([sys.executable, str(cache / "r-mkbootimg.py"), *base,
                           "--vendor_boot", str(work / "vendor_boot"),
                           "--vendor_ramdisk", str(work / "vendor_ramdisk"),
                           "--dtb", str(work / "dtb")],
                           capture_output=True, text=True, timeout=30)
        if r.returncode:
            raise RuntimeError("Android 11 host tool failed: " + r.stderr)
        boot = (work / "boot").read_bytes()
        vendor = (work / "vendor_boot").read_bytes()
        if boot[:8] != b"ANDROID!" or struct.unpack_from("<I", boot, 40)[0] != 3:
            raise ValueError("Unexpected synthetic boot header")
        if vendor[:8] != b"VNDRBOOT" or struct.unpack_from("<I", vendor, 8)[0] != 3:
            raise ValueError("Unexpected synthetic vendor boot header")
        return {"q_rejects_v3": True, "r_packs_synthetic_v3": True,
                "device_boot_verified": False, "synthetic_images_retained": False}

def audit(cache):
    board = read(cache / "board.mk")
    device = read(cache / "device.mk")
    vayu_board = read(cache / "vayu-board.mk")
    vayu_common = read(cache / "vayu-common-board.mk")
    q_sdk = assignment(read(cache / "q-version.mk"), "PLATFORM_SDK_VERSION")
    target_vndk = assignment(device, "PRODUCT_TARGET_VNDK_VERSION")
    shipping = assignment(device, "PRODUCT_SHIPPING_API_LEVEL")
    header = assignment(board, "BOARD_BOOTIMG_HEADER_VERSION")
    manifest = ET.parse(cache / "vendor-manifest.xml").getroot()
    matrix = ET.parse(cache / "q-fcm.xml").getroot()
    if manifest.tag != "manifest" or matrix.tag != "compatibility-matrix":
        raise ValueError("Unexpected VINTF document")
    vendor_level, q_level = int(manifest.attrib["target-level"]), int(matrix.attrib["level"])
    vendor_hal = {}
    for item in manifest.findall("hal"):
        name = item.findtext("name")
        versions = {f.text.split("::", 1)[0].lstrip("@") for f in item.findall("fqname") if f.text}
        versions |= {v.text for v in item.findall("version") if v.text}
        if name and versions:
            vendor_hal.setdefault(name, set()).update(versions)
    # This is a simple major-version comparison, not the full checkvintf algorithm.
    major_diffs = []
    for item in matrix.findall("hal"):
        name = item.findtext("name")
        if name not in vendor_hal or item.get("format", "hidl") != "hidl":
            continue
        expected = {v.text for v in item.findall("version") if v.text}
        if expected and not ({v.split(".")[0] for v in expected} &
                             {v.split(".")[0] for v in vendor_hal[name]}):
            major_diffs.append({"hal": name, "q_versions": sorted(expected),
                                "nabu_versions": sorted(vendor_hal[name])})
    kernel = read(cache / "kernel.mk")
    version = ".".join(str(assignment(kernel, k)) for k in ("VERSION", "PATCHLEVEL", "SUBLEVEL"))
    vayu_reference = {
        "same_sm8150_common": "device/xiaomi/sm8150-common/BoardConfigCommon.mk" in board and
                              "device/xiaomi/sm8150-common/BoardConfigCommon.mk" in vayu_board and
                              "TARGET_BOARD_PLATFORM := msmnile" in vayu_common,
        "nabu_keeps_own_vendor": "vendor/xiaomi/nabu/BoardConfigVendor.mk" in board and
                                 "vendor/xiaomi/vayu/BoardConfigVendor.mk" not in board,
        "vayu_asserts_vayu_bhima": "TARGET_OTA_ASSERT_DEVICE := vayu,bhima" in vayu_board,
        "vayu_vendor_copy_allowed": False,
        "note": "Vayu is a reference for SM8150/common kernel work only; Nabu display, touch, camera, battery, DT and vendor blobs remain device-specific."
    }
    blockers = []
    if target_vndk > q_sdk:
        blockers.append("Android 11 vendor VNDK is newer than the target Android 10 framework; assess native dependencies and compatibility shims.")
    if vendor_level > q_level:
        blockers.append("Nabu VINTF target level exceeds the Android 10 framework matrix; HAL compatibility must be resolved, not merely relabeled.")
    if header > 2:
        blockers.append("Android 10 mkbootimg cannot create Nabu's header-v3 boot layout; a verified tooling adaptation is required.")
    if "ENABLE_VIRTUAL_AB := true" in board or "system_ext" in board:
        blockers.append("Android 11 virtual A/B and system_ext layout need an explicit partition/OTA adaptation. Preserve stock bootloader and firmware.")
    return {"status": "BLOCKED" if blockers else "REQUIRES_FULL_VALIDATION",
            "target": {"device": "nabu", "lineage": "17.1", "sdk": q_sdk},
            "reference": {"vendor_vndk": target_vndk, "shipping_api": shipping,
                          "fcm_level": vendor_level, "q_fcm_level": q_level,
                          "boot_header": header, "kernel_version": version},
            "hidl_major_version_differences": major_diffs, "vayu_reference": vayu_reference,
            "blockers": blockers,
            "host_probe": fmt_probe(cache), "rom_compiled": False, "device_tested": False}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cache", type=pathlib.Path, required=True)
    p.add_argument("--offline", action="store_true")
    p.add_argument("--output", type=pathlib.Path, required=True)
    args = p.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    if not args.offline:
        download(args.cache)
    report = audit(args.cache)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    # Completed diagnostic, not a ROM build. The report retains BLOCKED status.
    return 0

if __name__ == "__main__":
    sys.exit(main())
