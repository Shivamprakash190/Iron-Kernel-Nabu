#!/usr/bin/env python3
"""Build an ephemeral VM ramdisk of verified matching modules and test with strict signatures."""
import argparse,csv,gzip,hashlib,json,os,re,selectors,stat,struct,subprocess,tarfile,tempfile,time
from pathlib import Path,PurePosixPath
RELEASE="6.18.39-4k-Iron-V2.1-A9-Baka-gdf0e162191c7-dirty"
IMAGE_SHA="1f98f87b155f190c6431d88ab9104ac97b10e556b2f6041b9381d3497794720c"
ROOTS={
 "touch_pen":["drivers/input/touchscreen/nt36523/nt36523_ts.ko","drivers/spi/spi-geni-qcom.ko","drivers/power/supply/idtp9418.ko"],
 "wifi":["drivers/net/wireless/ath/ath10k/ath10k_snoc.ko","drivers/power/sequencing/pwrseq-qcom-wcn.ko"],
 "audio":["sound/soc/qcom/snd-soc-sm8150.ko","sound/soc/codecs/snd-soc-wcd934x.ko","sound/soc/codecs/snd-soc-cs35l41-i2c.ko","sound/soc/qcom/qdsp6/q6afe-dai.ko","sound/soc/qcom/qdsp6/q6asm-dai.ko","sound/soc/qcom/qdsp6/q6routing.ko","sound/soc/qcom/qdsp6/q6afe-clocks.ko","drivers/soundwire/soundwire-qcom.ko","drivers/slimbus/slim-qcom-ngd-ctrl.ko"],
 "bluetooth":["drivers/bluetooth/hci_uart.ko","net/bluetooth/hidp/hidp.ko","net/bluetooth/rfcomm/rfcomm.ko"],
 "dsp":["drivers/remoteproc/qcom_q6v5_pas.ko","drivers/soc/qcom/qcom_pd_mapper.ko"]}
CONFIGS=["CONFIG_ANDROID_BINDER_IPC","CONFIG_ANDROID_BINDERFS","CONFIG_MEMFD_CREATE","CONFIG_MEMCG","CONFIG_CGROUP_FREEZER","CONFIG_SECCOMP","CONFIG_FS_ENCRYPTION","CONFIG_DM_DEFAULT_KEY","CONFIG_DM_VERITY","CONFIG_SECURITY_SELINUX","CONFIG_EXT4_FS","CONFIG_F2FS_FS","CONFIG_MODULES","CONFIG_MODVERSIONS","CONFIG_MODULE_SIG","CONFIG_INPUT_EVDEV","CONFIG_DRM_MSM"]
def require(check,msg):
    if not check:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def build(a):
    image=a/"out/arch/arm64/boot/Image"
    require(sha(image.read_bytes())==IMAGE_SHA,"kernel hash mismatch")
    cfg=dict(x.split("=",1) for x in (a/"out/.config").read_text().splitlines() if x.startswith("CONFIG_") and "=" in x)
    require(all(cfg.get(k)=="y" for k in CONFIGS),"Android core config regression")
    with (a/"validation/module-manifest.tsv").open() as f:
        manifest={x["path"]:x for x in csv.DictReader(f,delimiter="\t")}
    require(len(manifest)==198,"module manifest count differs")
    root=f"lib/modules/{RELEASE}/"
    with tarfile.open(a/"validation/nabu-modules-NOT-FLASHABLE.tar.gz","r:gz") as tar:
        members={x.name:x for x in tar.getmembers() if x.isfile()}
        def get(name):
            require(name in members and members[name].size<32*1024*1024,"missing/oversized archive member "+name)
            return tar.extractfile(members[name]).read()
        def rel(x):
            require(x.startswith("kernel/") and not ".." in PurePosixPath(x).parts and x.endswith(".ko"),"invalid module path")
            return x.removeprefix("kernel/")
        deps={}
        for line in get(root+"modules.dep").decode().splitlines():
            k,v=line.split(":",1);deps[rel(k)]=[rel(x) for x in v.split()]
        require(set(deps)==set(manifest),"module inventory mismatch")
        order=[]; visiting=set(); verified={}
        def visit(p):
            if p in verified:return
            require(p in deps and p not in visiting,"missing dependency or cycle: "+p);visiting.add(p)
            for dep in deps[p]:visit(dep)
            b=get(root+"kernel/"+p);m=manifest[p]
            require(sha(b)==m["sha256"] and m["vermagic"].split()[0]==RELEASE,"module manifest mismatch: "+p)
            require(b[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",b,18)[0]==183,"not ARM64 module: "+p)
            require(b.endswith(b"~Module signature appended~\n"),"missing module signature trailer: "+p)
            verified[p]=b;order.append(p);visiting.remove(p)
        for roots in ROOTS.values():
            for path in roots:visit(path)
    return image,order,verified,{k:cfg[k] for k in CONFIGS}
def ramdisk(init,order,modules):
    b=init.read_bytes()
    require(b[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",b,18)[0]==183,"wrong init architecture")
    paths={str(PurePosixPath("mods/"+p).parent) for p in order}
    dirs={"dev","proc","sys","mods"}
    for p in paths:dirs.update(str(x) for x in PurePosixPath(p).parents if str(x)!=".");dirs.add(p)
    entries=[(p,stat.S_IFDIR|0o755,b"",0,0) for p in sorted(dirs,key=lambda p:(p.count("/"),p))]
    entries += [("dev/console",stat.S_IFCHR|0o600,b"",5,1),("dev/null",stat.S_IFCHR|0o666,b"",1,3),("init",stat.S_IFREG|0o755,b,0,0),
                ("module-order",stat.S_IFREG|0o444,("\n".join("/mods/"+p for p in order)+"\n").encode(),0,0)]
    entries += [("mods/"+p,stat.S_IFREG|0o444,modules[p],0,0) for p in order]
    entries += [("TRAILER!!!",0,b"",0,0)]
    result=bytearray()
    for i,(p,m,v,rm,rn) in enumerate(entries,1):
        n=p.encode()+b"\0"
        result+=("070701"+"".join(f"{k:08x}" for k in (i,m,0,0,1,0,len(v),0,0,rm,rn,len(n),0))).encode()+n
        result+=b"\0"*(-len(result)%4)+v
        result+=b"\0"*(-len(result)%4)
    return gzip.compress(result,mtime=0)
def vm(image,rd,out,order):
    cmd=["qemu-system-aarch64","-machine","virt,gic-version=3","-cpu","max","-accel","tcg","-smp","4","-m","2048","-nodefaults","-display","none","-serial","stdio","-monitor","none","-nic","none","-no-reboot","-kernel",str(image),"-initrd",str(rd),"-append","console=ttyAMA0 earlycon=pl011,0x09000000 rdinit=/init loglevel=6 module.sig_enforce=1"]
    p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
    sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ);buf=bytearray();deadline=time.monotonic()+180
    try:
        with (out/"qemu-module.log").open("wb") as log:
            while time.monotonic()<deadline:
                if not sel.select(timeout=1):
                    if p.poll() is not None:break
                    continue
                part=os.read(p.stdout.fileno(),65536)
                if not part:break
                log.write(part);log.flush();print(part.decode("utf8","replace"),end="",flush=True);buf.extend(part)
                if re.search(rb"IronA15: RESULT=(?:PASS|FAIL)\r?\n",buf) or b"Kernel panic - not syncing" in buf or len(buf)>8*1024*1024:break
    finally:
        sel.close();p.terminate()
        try:p.wait(timeout=5)
        except subprocess.TimeoutExpired:p.kill();p.wait()
    log=buf.decode("utf8","replace")
    passes=re.findall(r"IronA15: MODULE PASS /mods/([^\r\n]+)",log)
    summary=re.search(r"IronA15: MODULE_SUMMARY count=(\d+) failures=(\d+)",log)
    ok=(summary is not None and tuple(map(int,summary.groups()))==(len(order),0) and passes==order and "IronA15: kernelrelease="+RELEASE in log and "IronA15: RESULT=PASS" in log and "IronA15: signature_enforcement=PASS" in log and "IronA15: binderfs=PASS" in log and "IronA15: memfd=PASS" in log and "Kernel panic - not syncing" not in log)
    return {"status":"VM_MODULE_AND_BINDER_PASS" if ok else "VM_MODULE_OR_BINDER_UNVERIFIED","modules_expected":len(order),"modules_loaded":len(passes),"module_failures":int(summary.group(2)) if summary else None,"signature_enforced":"IronA15: signature_enforcement=PASS" in log,"binderfs_protocol_probe_passed":"IronA15: binderfs=PASS" in log,"memfd_probe_passed":"IronA15: memfd=PASS" in log,"panic_observed":"Kernel panic - not syncing" in log,"physical_hardware_emulated":False,"android_boot_tested":False,"device_boot_tested":False,"flashable":False,"passed":ok}
def main():
    p=argparse.ArgumentParser();p.add_argument("--a9",type=Path,required=True);p.add_argument("--init",type=Path);p.add_argument("--out",type=Path,required=True);p.add_argument("--host-only",action="store_true");args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    image,order,verified,cfg=build(args.a9)
    (args.out/"module-order.txt").write_text("\n".join(order)+"\n")
    print(json.dumps({"verified_matching_modules":len(order),"required_android_config":cfg},indent=2),flush=True)
    if args.host_only:return
    require(args.init is not None,"missing init")
    with tempfile.TemporaryDirectory(prefix="a15-vm-") as tmp:
        rd=Path(tmp)/"vm-only.cpio.gz";rd.write_bytes(ramdisk(args.init,order,verified))
        report=vm(image,rd,args.out,order)
    (args.out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
    require(report["passed"],"VM test did not pass; inspect report, never relax signatures or module version checks")
if __name__=="__main__":main()
