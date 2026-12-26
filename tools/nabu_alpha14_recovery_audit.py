#!/usr/bin/env python3
"""Host-only boot v3 recovery-preservation audit. Never writes a boot image."""
import argparse
import gzip
import hashlib
import json
import stat
import struct
from pathlib import Path

PAGE = 4096
MAX_RAMDISK = 128 * 1024 * 1024
ALPHA9_SHA = "1f98f87b155f190c6431d88ab9104ac97b10e556b2f6041b9381d3497794720c"

def sha(blob):
    return hashlib.sha256(blob).hexdigest()

def align(n, a=PAGE):
    return (n + a - 1) // a * a

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def arm64(blob):
    return len(blob) >= 64 and blob[56:60] == b"ARMd"

def parse_boot(data):
    require(len(data) >= PAGE and data[:8] == b"ANDROID!", "not Android boot")
    k, r, osver, hsize = struct.unpack_from("<4I", data, 8)
    require(hsize == 1580 and struct.unpack_from("<I", data, 40)[0] == 3, "not boot v3")
    start = PAGE + align(k)
    end = start + align(r)
    require(k > 0 and r > 0 and end <= len(data), "invalid component extent")
    return data[:PAGE], data[PAGE:PAGE+k], data[start:start+r], end

def check_cpio(blob):
    require(blob.startswith(b"\x1f\x8b"), "expected gzip ramdisk")
    import io
    with gzip.GzipFile(fileobj=io.BytesIO(blob)) as f:
        data = f.read(MAX_RAMDISK + 1)
    require(len(data) <= MAX_RAMDISK, "ramdisk exceeds audit limit")
    names = {}
    pos = 0
    trailer = False
    while pos + 110 <= len(data):
        require(data[pos:pos+6] in (b"070701", b"070702"), "bad newc header")
        vals = [int(data[pos+6+8*i:pos+14+8*i], 16) for i in range(13)]
        ns, size = vals[11], vals[6]
        require(0 < ns <= 65536 and pos+110+ns <= len(data), "bad name extent")
        rawname = data[pos+110:pos+110+ns]
        require(rawname.endswith(b"\0") and b"\0" not in rawname[:-1], "bad name")
        name = rawname[:-1].decode("utf-8")
        pos = align(pos+110+ns, 4)
        require(pos+size <= len(data), "bad content extent")
        payload = data[pos:pos+size]
        pos = align(pos+size, 4)
        if name == "TRAILER!!!":
            trailer = True
            break
        require(name not in names, "duplicate CPIO name")
        names[name] = (stat.S_IFMT(vals[1]), payload[:4] == b"\x7fELF")
    require(trailer and not any(data[pos:]), "missing trailer or unexpected trailing data")
    return {"entries": len(names), "uncompressed_bytes": len(data),
            "twrp_recovery_elf": names.get("system/bin/recovery") == (stat.S_IFREG, True),
            "twrp_cli_elf": names.get("system/bin/twrp") == (stat.S_IFREG, True),
            "recovery_fstab_present": "system/etc/recovery.fstab" in names,
            "init_present": "init" in names}

def audit(reference, kernel):
    header, oldk, rd, original_end = parse_boot(reference)
    require(arm64(oldk), "reference kernel is not raw ARM64")
    require(arm64(kernel), "replacement kernel is not raw ARM64")
    markers = check_cpio(rd)
    require(markers["twrp_recovery_elf"] and markers["twrp_cli_elf"] and markers["recovery_fstab_present"] and markers["init_present"], "missing recovery markers")
    cases = {}
    for name, k in (("raw_arm64", kernel), ("gzip_arm64", gzip.compress(kernel, mtime=0))):
        # Ephemeral byte representation held in RAM, with no AVB or partition footer.
        # Deliberately never serializes or returns an image.
        header2 = bytearray(header)
        struct.pack_into("<I", header2, 8, len(k))
        pad = lambda x: x + b"\0" * (align(len(x)) - len(x))
        envelope = bytes(header2) + pad(k) + pad(rd)
        h, k2, rd2, end = parse_boot(envelope)
        require(h[:8] == header[:8] and h[12:] == header[12:], "unexpected header modification")
        require(k2 == k and rd2 == rd and end == len(envelope), "round trip mismatch")
        require((gzip.decompress(k2) if name == "gzip_arm64" else k2) == kernel, "incorrect kernel")
        require(envelope[-64:-60] != b"AVBf", "unexpected footer")
        cases[name] = {"kernel_bytes": len(k), "envelope_bytes": end,
                       "delta_from_reference_payload_bytes": end - original_end,
                       "within_reference_partition_bytes": end <= len(reference),
                       "within_reference_payload_bytes": end <= original_end,
                       "ramdisk_exact_match": True, "header_only_kernel_size_changed": True}
    return {"status": "OFFLINE_RECOVERY_CONTAINER_ROUND_TRIP_ONLY",
            "reference_partition_bytes": len(reference), "reference_payload_bytes": original_end,
            "reference_kernel_bytes": len(oldk), "reference_ramdisk_bytes": len(rd),
            "reference_kernel_format": "raw_arm64", "recovery_markers": markers,
            "cases": cases, "images_written": False, "avb_verified": False,
            "bootloader_compatibility_verified": False, "recovery_execution_verified": False,
            "android_userspace_verified": False, "device_boot_tested": False, "flashable": False}

def synthetic(kernel):
    # Minimal fake ELF markers are only parser fixtures, not executable files.
    archive = bytearray()
    for i, (name, data) in enumerate((("init", b"fixture"), ("system/bin/recovery", b"\x7fELFfixture"), ("system/bin/twrp", b"\x7fELFfixture"), ("system/etc/recovery.fstab", b"fixture"), ("TRAILER!!!", b"")), 1):
        n = name.encode() + b"\0"
        fields = (i, stat.S_IFREG|0o755, 0, 0, 1, 0, len(data), 0, 0, 0, 0, len(n), 0)
        archive.extend(("070701"+"".join(f"{v:08x}" for v in fields)).encode()+n)
        archive.extend(b"\0"*(-len(archive)%4)); archive.extend(data); archive.extend(b"\0"*(-len(archive)%4))
    rd = gzip.compress(archive, mtime=0)
    header = bytearray(PAGE); header[:8] = b"ANDROID!"
    struct.pack_into("<4I", header, 8, len(kernel), len(rd), 0, 1580)
    struct.pack_into("<I", header, 40, 3)
    return bytes(header) + kernel + b"\0"*(-len(kernel)%PAGE) + rd + b"\0"*(-len(rd)%PAGE)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--kernel", type=Path, required=True)
    p.add_argument("--reference", type=Path)
    args=p.parse_args()
    kernel=args.kernel.read_bytes()
    require(sha(kernel)==ALPHA9_SHA, "unexpected Alpha 9 kernel")
    result=audit(args.reference.read_bytes() if args.reference else synthetic(kernel), kernel)
    result["reference_kind"]="private_reference" if args.reference else "synthetic_parser_fixture"
    print(json.dumps(result, indent=2))
    # Regression: corrupt a reference extent and ensure fail-closed.
    bad=bytearray(synthetic(kernel)[:PAGE]); struct.pack_into("<I",bad,8,0xffffffff)
    try: parse_boot(bad)
    except ValueError: pass
    else: raise RuntimeError("invalid extent was accepted")
if __name__=="__main__":
    main()
