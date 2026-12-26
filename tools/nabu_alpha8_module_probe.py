#!/usr/bin/env python3
"""Nabu host-only ROM integration inputs. No flashing or module loading."""
import argparse
import collections
import csv
import fnmatch
import hashlib
import json
import re
import struct
import tarfile
from pathlib import Path
from nabu_alpha7_dt_probe import parse_dtb

RELEASE = "6.18.39-4k-gdf0e162191c7"
TAR_SHA256 = "60f2c4ddbdbf3f9643dda14a3adfa501cf977528e481f35041b57bc687b9c437"
SIGNATURE_MARKER = b"~Module signature appended~\n"
# Candidate dependency roots, NOT a runtime load order across profiles.
# Firmware-backed drivers must not be loaded before their firmware is available.
PROFILES = {
    "platform": ["qcom_hwspinlock", "nvmem_qcom_spmi_sdam", "qcom-pbs", "qcom-wdt", "spi-geni-qcom"],
    "touch-pen": ["spi-geni-qcom", "nt36523_ts"],
    "keyboard": ["xiaomi_keyboard", "hid-xiaomi-keyboard", "hid-xiaomi-mouse"],
    "pen-charge": ["idtp9418"],
    "remoteproc": ["qcom_q6v5_pas", "qcom_pd_mapper", "fastrpc", "qrtr", "qrtr-smd", "qrtr-tun"],
    "wifi": ["ath10k_snoc", "qcom_q6v5_pas", "pwrseq-qcom-wcn"],
    "bluetooth": ["hci_uart", "pwrseq-qcom-wcn", "hidp", "rfcomm"],
    "audio": [
        "qcom_q6v5_pas", "qcom_pd_mapper", "apr", "q6core", "q6afe", "q6afe-dai",
        "q6afe-clocks", "q6asm", "q6asm-dai", "q6adm", "q6routing",
        "slim-qcom-ngd-ctrl", "soundwire-qcom", "pinctrl-lpass-lpi",
        "wcd934x", "gpio-wcd934x", "snd-soc-wcd934x", "snd-soc-cs35l41-i2c",
        "snd-soc-sm8150", "snd-soc-qcom-sdw"
    ],
    "camera": ["camcc-sm8150", "i2c-qcom-cci", "qcom-camss", "cn3927", "ov13b10", "ov8856", "leds-qcom-flash"],
}
BUILT_IN = [
    "BLK_DEV_INITRD", "DEVTMPFS", "SCSI_UFS_QCOM", "SCSI_UFS_CRYPTO",
    "QCOM_INLINE_CRYPTO_ENGINE", "BLK_DEV_DM", "DM_DEFAULT_KEY", "DM_VERITY",
    "EXT4_FS", "F2FS_FS", "FS_ENCRYPTION", "FS_ENCRYPTION_INLINE_CRYPT",
    "DRM_MSM", "DRM_PANEL_NOVATEK_NT36523", "INPUT_EVDEV", "USB_DWC3_QCOM",
    "USB_CONFIGFS", "QCOM_RPMH", "QCOM_SMEM", "QCOM_SMP2P",
    "ANDROID_BINDER_IPC", "ANDROID_BINDERFS", "BPF_SYSCALL", "DEBUG_INFO_BTF",
    "DEBUG_INFO_BTF_MODULES", "CPU_IDLE", "CPU_FREQ_GOV_SCHEDUTIL",
    "ZRAM", "ZRAM_DEF_COMP_LZ4", "THERMAL", "BATTERY_QCOM_FG",
    "CHARGER_QCOM_SMB2", "CHARGER_LN8000", "SECURITY_SELINUX",
]
# Runtime-discovered names are represented as examples or patterns; they are
# additional to MODULE_FIRMWARE declarations and DT firmware-name properties.
RUNTIME_FW = [
    ("Adreno A640", "qcom/a630_sqe.fw", "driver catalog; legacy unprefixed fallback"),
    ("Adreno A640", "qcom/a640_gmu.bin", "driver catalog; legacy unprefixed fallback"),
    ("WCN3990 Wi-Fi", "ath10k/WCN3990/hw1.0/firmware-*.bin", "driver API selection; exact API depends on compatible firmware"),
    ("WCN3990 Wi-Fi", "ath10k/WCN3990/hw1.0/board-2.bin", "board data; board.bin fallback, exact board/calibration must match"),
    ("WCN3991 Bluetooth", "qca/crbtfw*.tlv", "runtime ROM-version selection"),
    ("WCN3991 Bluetooth", "qca/crnv*.bin", "runtime NVM selection; verify actual hardware-specific file"),
]

def require(x, msg):
    if not x:
        raise RuntimeError(msg)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def norm(name):
    return name.replace("-", "_")

def configured(path):
    return dict(line.split("=", 1) for line in path.read_text().splitlines() if line.startswith("CONFIG_") and "=" in line)

def active_nodes(nodes):
    def active(path):
        while True:
            if nodes.get(path, {}).get("status", b"okay\0").rstrip(b"\0") not in (b"ok", b"okay"):
                return False
            if path == "/":
                return True
            path = path.rsplit("/", 1)[0] or "/"
    return {path: props for path, props in nodes.items() if active(path)}

def check_alpha7(a7):
    report = json.loads((a7 / "report.json").read_text())
    require(report["status"] == "HOST_DTB_OVERLAY_VALIDATED_ONLY" and not report["flashable"], "Unexpected Alpha 7 status")
    require(report["unchanged_after_noop_overlay"] is True, "Alpha 7 selector failed")
    for name, sha in report["sha256"].items():
        require(Path(name).name == name, "Unsafe Alpha 7 path")
        require(digest((a7 / name).read_bytes()) == sha, f"Alpha 7 digest mismatch: {name}")
    dtb = a7 / "nabu-merged.dtb.NOT-FLASHABLE"
    nodes = active_nodes(parse_dtb(dtb.read_bytes()))
    require(b"xiaomi,nabu\0" in nodes["/"]["compatible"], "Wrong device tree")
    require(any("novatek,pen-support" in props and "novatek,wgp-stylus" in props for props in nodes.values()), "Pen properties missing")
    return nodes

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--alpha6", type=Path, required=True)
    p.add_argument("--alpha7", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    a6, a7, out = args.alpha6, args.alpha7, args.out
    out.mkdir(parents=True, exist_ok=True)
    nodes = check_alpha7(a7)
    config = configured(a6 / "out/.config")
    for s in BUILT_IN:
        require(config.get("CONFIG_" + s) == "y", f"Required built-in missing: {s}")
    require(config.get("CONFIG_TOUCHSCREEN_NT36523_SPI") == "m", "Unexpected touch config")
    require(config.get("CONFIG_SPI_QCOM_GENI") == "m", "Unexpected SPI config")
    require((a6 / "validation/kernelrelease.txt").read_text().strip() == RELEASE, "Wrong module release")
    require(not (a6 / "validation/depmod.txt").read_text().strip(), "Alpha 6 depmod report not clean")
    tar = a6 / "validation/nabu-modules-NOT-FLASHABLE.tar.gz"
    require(digest(tar.read_bytes()) == TAR_SHA256, "Wrong Alpha 6 module archive")
    manifest = {row["path"]: row for row in csv.DictReader((a6 / "validation/module-manifest.tsv").open(), delimiter="\t")}
    require(len(manifest) == 198, "Wrong Alpha 6 module count")
    prefix = f"lib/modules/{RELEASE}/"
    with tarfile.open(tar) as archive:
        def read(name):
            m = archive.getmember(prefix + name)
            require(m.isfile(), "Unexpected archive member type")
            return archive.extractfile(m).read()
        paths = {m.name[len(prefix + "kernel/"):] for m in archive.getmembers() if m.isfile() and m.name.startswith(prefix + "kernel/") and m.name.endswith(".ko")}
        require(paths == set(manifest), "Module archive differs from manifest")
        modules = {}
        for path in sorted(paths):
            row = manifest[path]
            blob = read("kernel/" + path)
            require(digest(blob) == row["sha256"], f"Bad module digest: {path}")
            require(blob[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", blob, 18)[0] == 183, f"Not ARM64 ELF: {path}")
            require(blob.endswith(SIGNATURE_MARKER), f"No appended signature marker: {path}")
            require(row["vermagic"].split()[0] == RELEASE, f"Wrong vermagic: {path}")
            name = norm(Path(path).stem)
            require(name not in modules, f"Duplicate module basename: {name}")
            modules[name] = path
        deps = {}
        for line in read("modules.dep").decode().splitlines():
            path, raw = line.split(":", 1)
            require(path.startswith("kernel/"), "Invalid modules.dep entry")
            path = path.removeprefix("kernel/")
            require(path in paths, "Unknown module in depmod")
            children = raw.split()
            require(all(c.startswith("kernel/") and c.removeprefix("kernel/") in paths for c in children), "Unknown hard dependency")
            deps[path] = [c.removeprefix("kernel/") for c in children]
        require(set(deps) == paths, "Incomplete dependency graph")
        soft = read("modules.softdep").decode()
        require(not any(l.strip() and not l.startswith("#") for l in soft.splitlines()), "Soft dependencies require explicit review")
        aliases = [line.split()[1:] for line in read("modules.alias").decode().splitlines() if line.startswith("alias of:")]
        matches = collections.defaultdict(set)
        for path, props in nodes.items():
            if "compatible" not in props:
                continue
            for value in props["compatible"].rstrip(b"\0").split(b"\0"):
                compat = value.decode()
                name = path.rsplit("/", 1)[-1].split("@")[0]
                typ = props.get("device_type", b"(null)\0").rstrip(b"\0").decode()
                modalias = f"of:N{name}T{typ}C{compat}"
                for pattern, mod in aliases:
                    if fnmatch.fnmatchcase(modalias, pattern):
                        require(norm(mod) in modules, "Unresolved OF alias")
                        matches[norm(mod)].add((path, compat))
        for target in ["nt36523_ts", "ath10k_snoc", "hci_uart", "idtp9418", "qcom_camss", "snd_soc_sm8150"]:
            require(target in matches, f"Expected active DT driver missing: {target}")
        with (out / "of-module-matches.tsv").open("w") as f:
            f.write("module\tdevice-tree-node\tcompatible\n")
            for mod, refs in sorted(matches.items()):
                for path, comp in sorted(refs):
                    f.write(f"{mod}\t{path}\t{comp}\n")

        def closure(roots):
            visited, visiting, result = set(), set(), []
            def visit(path):
                if path in visited:
                    return
                require(path not in visiting, "Dependency cycle")
                visiting.add(path)
                for dep in deps[path]:
                    visit(dep)
                visiting.remove(path)
                visited.add(path)
                result.append(path)
            for name in roots:
                require(norm(name) in modules, f"Candidate module not compiled: {name}")
                visit(modules[norm(name)])
            positions = {m: i for i, m in enumerate(result)}
            require(all(positions[d] < positions[m] for m in result for d in deps[m]), "Dependency order failed")
            return result

        profiles = {group: closure(roots) for group, roots in PROFILES.items()}
        profiles["all-active-of-candidates"] = closure(sorted(matches))
        selected = set().union(*[set(x) for x in profiles.values()])
        require(not any(re.search(r"(^|/)(tests?|kunit)(/|$)|(?:^|[-_])(?:kunit|test)(?:[-_.]|$)", m) for m in selected), "Test module selected")
        for group, paths_ordered in profiles.items():
            (out / f"{group}.candidate.txt").write_text("\n".join(paths_ordered) + "\n")
        with (out / "firmware-inventory.tsv").open("w") as f:
            f.write("source\tconsumer\tname-or-pattern\tstatus\n")
            for path, props in sorted(nodes.items()):
                if "firmware-name" in props:
                    for name in props["firmware-name"].rstrip(b"\0").decode().split("\0"):
                        f.write(f"DT\t{path}\t{name}\tNOT_PROVIDED_OR_VERIFIED\n")
            for path in sorted(selected):
                for name in filter(None, manifest[path]["firmware"].split(",")):
                    f.write(f"module-metadata\t{path}\t{name}\tNOT_PROVIDED_OR_VERIFIED\n")
            for consumer, name, note in RUNTIME_FW:
                f.write(f"runtime-driver\t{consumer}\t{name}\t{note}; NOT_PROVIDED_OR_VERIFIED\n")
        # Materialize a diagnostic-only candidate subset for future integration.
        # It is a standard host-style release directory, not an Android partition.
        stage = out / "candidate-stage" / prefix
        stage.mkdir(parents=True, exist_ok=True)
        for path in sorted(selected):
            dest = stage / "kernel" / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(read("kernel/" + path))
        for name in ("modules.builtin", "modules.builtin.modinfo", "modules.order"):
            data = read(name)
            if name == "modules.order":
                items = data.decode().splitlines()
                data = ("\n".join(x for x in items if x.removeprefix("kernel/") in selected)+"\n").encode()
                require(len(data.decode().splitlines()) == len(selected), "Module order incomplete")
            (stage / name).write_bytes(data)
        with (out / "candidate-modules.tsv").open("w") as f:
            f.write("path\tsha256\tvermagic\n")
            for path in sorted(selected):
                row = manifest[path]
                f.write(f"{path}\t{row['sha256']}\t{row['vermagic']}\n")
    report = {
        "status": "HOST_MODULE_INTEGRATION_CANDIDATES_ONLY",
        "kernelrelease": RELEASE,
        "archive_modules_verified": len(manifest),
        "active_of_driver_matches": len(matches),
        "candidate_subset_modules": len(selected),
        "candidate_profile_counts": {name: len(paths) for name, paths in profiles.items()},
        "built_in_config_checks": len(BUILT_IN),
        "firmware_verified_on_target": False,
        "rom_compatibility_verified": False,
        "verified_boot_or_userdata_compatibility": False,
        "flashable": False,
    }
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    (out / "NOT-FLASHABLE.txt").write_text(
        "Dependency-verified candidates only. Firmware, inter-driver probe order, HALs, signing trust, "
        "ROM, hardware and encryption are not verified. Not modules.load, not a boot ramdisk, not an installer. "
        "Do not flash or load these modules on the existing 4.14 ROM. No firmware files included.\n")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
