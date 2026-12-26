#!/usr/bin/env python3
"""Host-only Nabu Alpha 7 device-tree compatibility probe; never a flasher."""
import argparse
import hashlib
import json
import shutil
import struct
import subprocess
from pathlib import Path

FDT_MAGIC = 0xD00DFEED
DT_TABLE_MAGIC = 0xD7B7AB1E
ALPHA6_SHA = "c88ce82e404667760b96f7ceb0c804004aca264ede5c0532562b33c5933a0368"
STOCK_SOC_ID = (0x153, 0x20000)
STOCK_BASE_BOARD = (0, 0)
NABU_BOARD = (0x30, 0)
OVERLAY_DTS = """/dts-v1/;
/plugin/;

/ {
    compatible = "qcom,sm8150-cdp", "qcom,sm8150", "qcom,cdp";
    qcom,board-id = <0x30 0>;

    fragment@0 {
        target = <&soc>;
        __overlay__ {
        };
    };
};
"""

def parse_dtb(data):
    """Parse names and properties without copying any private ramdisk contents."""
    magic, total, soff, stroff, _, version, _, _, strlen, structlen = struct.unpack_from(">10I", data)
    if magic != FDT_MAGIC or version < 17 or total > len(data):
        raise ValueError("Invalid FDT header")
    if soff + structlen > total or stroff + strlen > total:
        raise ValueError("FDT section out of range")
    names = data[stroff:stroff + strlen]
    i = soff
    end = soff + structlen
    stack, nodes = [], {}
    while i < end:
        token, = struct.unpack_from(">I", data, i)
        i += 4
        if token == 1:
            n = data.index(b"\0", i, end)
            stack.append(data[i:n].decode("ascii"))
            i = (n + 4) & ~3
            nodes["/" + "/".join(stack[1:])] = {}
        elif token == 2:
            if not stack:
                raise ValueError("Unbalanced FDT")
            stack.pop()
        elif token == 3:
            size, offset = struct.unpack_from(">II", data, i)
            i += 8
            if not stack or i + size > end or offset >= len(names):
                raise ValueError("Invalid FDT property")
            n = names.index(b"\0", offset)
            prop = names[offset:n].decode("ascii")
            nodes["/" + "/".join(stack[1:])][prop] = data[i:i + size]
            i = (i + size + 3) & ~3
        elif token == 4:
            continue
        elif token == 9:
            if stack or "/" not in nodes:
                raise ValueError("Unbalanced FDT")
            return nodes
        else:
            raise ValueError(f"Unknown FDT token {token}")
    raise ValueError("Missing FDT end token")

def cells(data):
    if len(data) % 4:
        raise ValueError("Non-cell-aligned data")
    return struct.unpack(">" + "I" * (len(data) // 4), data)

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def run(*argv):
    subprocess.run([str(x) for x in argv], check=True)

def sha256(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def verify_source(source):
    require(sha256(source) == ALPHA6_SHA, "Unexpected Alpha 6 DTB digest")
    original = parse_dtb(source.read_bytes())
    root = original["/"]
    require(b"xiaomi,nabu\0" in root["compatible"], "Not Nabu")
    require(cells(root["qcom,msm-id"]) == (0x153, 0x20002), "Unexpected fork SoC ID")
    require(cells(root["qcom,board-id"]) == NABU_BOARD, "Unexpected fork board ID")
    target = original["/__symbols__"]["soc"].rstrip(b"\0").decode()
    require(target == "/soc@0", "Unexpected SoC target")
    require(any("novatek,pen-support" in props for props in original.values()), "Missing pen support")
    return original, target

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--alpha6-dtb", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--inspect-only", action="store_true")
    args = parser.parse_args()
    original, target = verify_source(args.alpha6_dtb)
    if args.inspect_only:
        print("Input verified:", args.alpha6_dtb, "nodes", len(original), "overlay target", target)
        return

    # Only a host-test candidate. The real ABL and ROM integration are unverified.
    args.out.mkdir(parents=True, exist_ok=True)
    base = args.out / "nabu-base.dtb.NOT-FLASHABLE"
    overlay = args.out / "nabu-select.dtbo.NOT-FLASHABLE"
    merged = args.out / "nabu-merged.dtb.NOT-FLASHABLE"
    table = args.out / "nabu-selector-table.img.NOT-FLASHABLE"
    dts = args.out / "nabu-select.dts"
    shutil.copyfile(args.alpha6_dtb, base)
    run("fdtput", "-t", "x", base, "/", "qcom,msm-id", *(f"{x:x}" for x in STOCK_SOC_ID))
    run("fdtput", "-t", "x", base, "/", "qcom,board-id", *(f"{x:x}" for x in STOCK_BASE_BOARD))

    # Upstream comments specify a symbol-based libufdt overlay. The fork's
    # manually defined soc symbol does not automatically create a phandle.
    # Allocate a unique one only if the base does not already have it.
    current = parse_dtb(base.read_bytes())
    used = set()
    for props in current.values():
        for key in ("phandle", "linux,phandle"):
            if key in props:
                value, = cells(props[key])
                require(0 < value < 0xffffffff, "Invalid phandle")
                used.add(value)
    values = [cells(current[target][key])[0] for key in ("phandle", "linux,phandle") if key in current[target]]
    require(len(set(values)) <= 1, "Conflicting target phandles")
    phandle = values[0] if values else max(used, default=0) + 1
    require(0 < phandle < 0xffffffff, "Phandle overflow")
    if "phandle" not in current[target]:
        run("fdtput", "-t", "x", base, target, "phandle", f"{phandle:x}")
    corrected = parse_dtb(base.read_bytes())
    require(cells(corrected["/"]["qcom,msm-id"]) == STOCK_SOC_ID, "SoC ID write failed")
    require(cells(corrected["/"]["qcom,board-id"]) == STOCK_BASE_BOARD, "Base board ID write failed")
    require(cells(corrected[target]["phandle"]) == (phandle,), "SoC phandle failed")
    # Apart from board/SoC IDs and target phandle, preserve all node properties.
    expect = {node: dict(props) for node, props in original.items()}
    expect["/"]["qcom,msm-id"] = struct.pack(">2I", *STOCK_SOC_ID)
    expect["/"]["qcom,board-id"] = struct.pack(">2I", *STOCK_BASE_BOARD)
    expect[target]["phandle"] = struct.pack(">I", phandle)
    require(corrected == expect, "Unexpected DTB modification")

    dts.write_text(OVERLAY_DTS)
    run("dtc", "-@", "-I", "dts", "-O", "dtb", "-o", overlay, dts)
    blob = overlay.read_bytes()
    ov = parse_dtb(blob)
    require(cells(ov["/"]["qcom,board-id"]) == NABU_BOARD, "Overlay selection ID mismatch")
    require(set(ov["/__fixups__"]) == {"soc"}, "Unexpected overlay fixups")
    require(ov["/fragment@0/__overlay__"] == {}, "Overlay must be empty")
    run("fdtoverlay", "-i", base, "-o", merged, overlay)
    merged_nodes = parse_dtb(merged.read_bytes())
    require(merged_nodes == corrected, "No-op overlay unexpectedly changed DTB properties")

    # AOSP v0 DT table structure, matching the observed stock entry layout.
    offset = 64
    header = struct.pack(">8I", DT_TABLE_MAGIC, offset + len(blob), 32, 32, 1, 32, 4096, 0)
    entry = struct.pack(">8I", len(blob), offset, 0, 0, 0, 0, 0, 0)
    table.write_bytes(header + entry + blob)
    data = table.read_bytes()
    require(struct.unpack_from(">8I", data) == (DT_TABLE_MAGIC, len(data), 32, 32, 1, 32, 4096, 0), "DT table invalid")
    length, start = struct.unpack_from(">2I", data, 32)
    require(data[start:start + length] == blob and start + length == len(data), "Overlay roundtrip mismatch")

    report = {
        "status": "HOST_DTB_OVERLAY_VALIDATED_ONLY",
        "flashable": False,
        "source_dtb_sha256": sha256(args.alpha6_dtb),
        "base_soc_id": [hex(x) for x in STOCK_SOC_ID],
        "base_board_id": [hex(x) for x in STOCK_BASE_BOARD],
        "overlay_board_id": [hex(x) for x in NABU_BOARD],
        "overlay_fixups": ["soc"],
        "target_phandle": phandle,
        "mainline_node_count": len(merged_nodes),
        "unchanged_after_noop_overlay": True,
        "sha256": {p.name: sha256(p) for p in (base, overlay, merged, table)}
    }
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    (args.out / "NOT-FLASHABLE.txt").write_text(
        "Host probe only. No AVB footer, no boot or vendor_boot image, no ROM compatibility, "
        "no actual bootloader test. Never flash these files.\n")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
