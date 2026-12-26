#!/usr/bin/env python3
"""Decide whether the guarded Android 10 source build may start.

This is a report-only gate. It never compiles, packages, or flashes an image.
"""
import argparse
import json
import pathlib

def load(path):
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--reports", type=pathlib.Path, required=True)
    p.add_argument("--output", type=pathlib.Path, required=True)
    a = p.parse_args()
    compat = load(a.reports / "vendor-compat-audit.json")
    layout = load(a.reports / "nabu-partition-inventory.json")
    blockers = list(compat.get("blockers", []))
    if layout.get("nabu_only_guards", {}).get("status") == "BLOCKED":
        blockers.append("Nabu-only layout guard detected a Vayu-specific declaration.")
    result = {
        "profile": "android10-source-build-readiness",
        "device": "nabu",
        "framework": "LineageOS 17.1 / Android Q",
        "kernel": "4.14.180",
        "source_build_allowed": not blockers,
        "rom_compiled": False,
        "flashable_image_created": False,
        "device_tested": False,
        "blockers": blockers,
        "next_action": (
            "Resolve every blocker, then run a minimal host source build."
            if blockers else
            "Start the minimal host source build; retain artifacts for review."
        ),
    }
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
