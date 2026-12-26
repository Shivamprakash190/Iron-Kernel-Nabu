#!/usr/bin/env python3
"""Produce a concrete, non-speculative Android 10 remediation plan."""
import argparse
import json
import pathlib

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--reports", type=pathlib.Path, required=True)
    p.add_argument("--output", type=pathlib.Path, required=True)
    a = p.parse_args()
    compat = json.loads((a.reports / "vendor-compat-audit.json").read_text(encoding="utf-8"))
    plan = {
        "profile": "nabu-android10-remediation-plan",
        "device": "nabu",
        "framework": "LineageOS 17.1 / Android Q (SDK 29)",
        "kernel": "4.14.180",
        "steps": [
            {"id": 1, "area": "vendor", "action": "Inventory every Nabu vendor shared-library dependency against the Q linker/VNDK set.", "status": "required"},
            {"id": 2, "area": "vintf", "action": "Resolve target-level and HAL declarations with real compatibility evidence; do not lower XML levels alone.", "status": "required"},
            {"id": 3, "area": "audio", "action": "Select a tested audio/audio-effect compatibility implementation for the Q HIDL 5.0 interface.", "status": "required"},
            {"id": 4, "area": "boot", "action": "Validate Android 11 host mkbootimg/vendor_boot tooling against Nabu metadata using synthetic images only.", "status": "host-only"},
            {"id": 5, "area": "layout", "action": "Obtain verified Nabu partition metadata before enabling Q OTA or virtual-A/B assumptions.", "status": "required"},
            {"id": 6, "area": "build", "action": "Run a minimal host source build only after all required items are resolved.", "status": "blocked"},
        ],
        "observed_blockers": compat.get("blockers", []),
        "rom_compiled": False,
        "flashable_image_created": False,
        "device_tested": False,
    }
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(plan, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(plan, indent=2))

if __name__ == "__main__":
    main()
