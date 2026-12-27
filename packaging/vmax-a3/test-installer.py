#!/usr/bin/env python3
"""Exercise recovery installer logic using only regular files in an isolated temp dir.
The test rewrites the template's device paths in a temporary copy. The production
installer never contains a test mode or configurable device path.
"""
from pathlib import Path
import hashlib
import os
import subprocess
import tempfile
import zipfile

TEMPLATE = Path("packaging/vmax-a3/update-binary.in").read_text()
def sha(b): return hashlib.sha256(b).hexdigest()
OLD = b"B24!" * 1024
NEW = b"VMAX" * 1024
VEN = b"VEND" * 256
DTB = b"DTBO" * 128

def run(name, change=None, good=False, rollback=False):
    with tempfile.TemporaryDirectory(prefix="vmax-a3-test-") as td:
        root = Path(td)
        for p in ("dev", "scratch", "media", "bin"):
            (root/p).mkdir()
        boot, vendor, dtbo = [root/"dev"/n for n in ("boot_b","vendor_boot_b","dtbo_b")]
        boot.write_bytes(OLD); vendor.write_bytes(VEN); dtbo.write_bytes(DTB)
        mounts=root/"mounts"; mounts.write_text("/dev/mock /data ext4 rw 0 0\n")
        props = {"ro.product.device":"nabu","ro.boot.slot_suffix":"_b",
                 "ro.boot.flash.locked":"0","ro.boot.vbmeta.device_state":"unlocked",
                 "ro.boot.verifiedbootstate":"orange"}
        payload=NEW
        fail_write=False
        if change == "locked": props["ro.boot.flash.locked"]="1"
        if change == "vbmeta_locked": props["ro.boot.vbmeta.device_state"]="locked"
        if change == "green": props["ro.boot.verifiedbootstate"]="green"
        if change == "wrong_slot": props["ro.boot.slot_suffix"]="_a"
        if change == "wrong_device": props["ro.product.device"]="other"
        if change == "boot_changed": boot.write_bytes(b"X"*len(OLD))
        if change == "vendor_changed": vendor.write_bytes(b"X"*len(VEN))
        if change == "dtbo_changed": dtbo.write_bytes(b"X"*len(DTB))
        if change == "wrong_size": dtbo.write_bytes(b"X")
        if change == "no_data": mounts.write_text("tmpfs /data tmpfs rw 0 0\n")
        if change == "tampered": payload=b"X"*len(NEW)
        if change == "partial_write": fail_write=True
        before=boot.read_bytes()
        (root/"props").write_text("".join(f"{k} {v}\n" for k,v in props.items()))
        scripts={
            "getprop": "#!/bin/sh\nawk -v k=\"$1\" '$1==k {print $2}' \"$MOCK_PROPS\"\n",
            "blockdev": "#!/bin/sh\n[ \"$1\" = --getsize64 ] || exit 1\nwc -c < \"$2\" | awk '{print $1}'\n",
            "dd": """#!/bin/sh
for a in "$@"; do
  case "$a" in if=*) from=${a#if=};; of=*) to=${a#of=};; esac
done
if [ "$to" = "$MOCK_BOOT" ]; then
  printf '%s\n' "$from" >> "$MOCK_WRITES"
  if [ "${MOCK_FAIL_WRITE:-0}" = 1 ] && [ "${from##*/}" = boot.img ]; then
    printf X > "$to"
    exit 1
  fi
fi
exec /bin/dd "$@"
"""
        }
        for file, s in scripts.items():
            dst=root/"bin"/file; dst.write_text(s); dst.chmod(0o755)
        z=root/"candidate.zip"
        with zipfile.ZipFile(z,"w") as f: f.writestr("boot.img",payload)
        s=TEMPLATE.replace("/dev/block/by-name/",str(root/"dev")+"/").replace("/tmp/vmax-a3.",str(root/"scratch"/"vmax-a3.")).replace("/data/media/0",str(root/"media")).replace("/proc/mounts",str(mounts)).replace('[ -b "$part" ]','[ -f "$part" ]')
        # Only the temporary fake fixture uses small sizes and synthetic hashes.
        for old,new in {
          "BOOT_BYTES=134217728":"BOOT_BYTES="+str(len(OLD)),
          "700e8ee25bfde9081673bfe9db43edaff2df7e53ee87b7030c197df08dd4ae63":sha(OLD),
          "a1e3985fe3a2eacd64e42f6252d7768208bfc0aa37cee98eeb0ef0ed3819005d":sha(NEW),
          "__VENDOR_BYTES__":str(len(VEN)), "__VENDOR_HASH__":sha(VEN),
          "__DTBO_BYTES__":str(len(DTB)), "__DTBO_HASH__":sha(DTB)
        }.items(): s=s.replace(old,new)
        script=root/"installer"; script.write_text(s)
        env=dict(os.environ,PATH=str(root/"bin")+":"+os.environ["PATH"],
                 MOCK_PROPS=str(root/"props"),MOCK_BOOT=str(boot),MOCK_WRITES=str(root/"writes"),
                 MOCK_FAIL_WRITE="1" if fail_write else "0")
        r=subprocess.run(["/bin/sh",str(script),"3","1",str(z)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        writes=(root/"writes").read_text().splitlines() if (root/"writes").exists() else []
        backups=list((root/"media").glob("VMAX-A3-rollback.*/boot_b-original.img"))
        if good:
            assert r.returncode==0 and boot.read_bytes()==NEW and len(writes)==1,r.stdout
            assert len(backups)==1 and backups[0].read_bytes()==OLD,r.stdout
        elif rollback:
            assert r.returncode!=0 and boot.read_bytes()==OLD and len(writes)==2,r.stdout
            assert len(backups)==1 and backups[0].read_bytes()==OLD,r.stdout
        else:
            assert r.returncode!=0 and boot.read_bytes()==before and not writes,r.stdout
            assert not backups,r.stdout
        print(f"PASS {name}")

for case in ("locked","vbmeta_locked","green","wrong_slot","wrong_device","boot_changed","vendor_changed","dtbo_changed","wrong_size","no_data","tampered"):
    run(case,change=case)
run("successful mock installation",good=True)
run("mock write failure rollback",change="partial_write",rollback=True)
print("13 mock tests passed; no actual device, no physical recovery or persistent boot verified.")
