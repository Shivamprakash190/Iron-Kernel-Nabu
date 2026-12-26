#!/usr/bin/env python3
"""Validate generic DMA-buffer and input APIs in a diskless VM; never produce a boot image."""
import argparse,hashlib,json,os,re,selectors,subprocess,tempfile,time
from pathlib import Path
from nabu_alpha15_module_vm import ramdisk,RELEASE,IMAGE_SHA
from nabu_alpha7_dt_probe import parse_dtb
DT_SHA="c88ce82e404667760b96f7ceb0c804004aca264ede5c0532562b33c5933a0368"
CHARGER="/soc@0/geniqup@8c0000/i2c@890000/ln8000_charger@51"
def check(x,msg):
    if not x:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def isolated_tree(a,td):
    source=a/"out/arch/arm64/boot/dts/qcom/sm8150-xiaomi-nabu.dtb"
    original=source.read_bytes();check(sha(original)==DT_SHA,"DT digest mismatch")
    nodes=parse_dtb(original)
    check(nodes[CHARGER]["status"]==b"okay\0","unexpected secondary charger status")
    c=td/"diagnostic-only.dtb";c.write_bytes(original)
    # No protection disabling properties are introduced, and no existing one is edited.
    # The diagnostic candidate only removes this unverified node from normal driver matching.
    subprocess.run(["fdtput","-t","s",str(c),CHARGER,"status","disabled"],check=True)
    changed=parse_dtb(c.read_bytes())
    check(nodes.keys()==changed.keys(),"node inventory changed")
    diff=[(p,k) for p in nodes for k in nodes[p].keys()|changed[p].keys() if nodes[p].get(k)!=changed[p].get(k)]
    check(diff==[(CHARGER,"status")] and changed[CHARGER]["status"]==b"disabled\0","unexpected DT change")
    # No use of this candidate in QEMU or on a device.
    return {"status":"TRANSIENT_SECONDARY_CHARGER_ISOLATION_ONLY","changed_node_count":1,"changed_property":"status","secondary_charger_node_disabled_in_candidate":True,"primary_charger_and_all_other_dt_properties_unchanged":True,"protection_settings_changed":False,"candidate_booted":False,"charging_safety_verified":False,"dtb_published":False}
def run_vm(image,rd,out):
    cmd=["qemu-system-aarch64","-machine","virt,gic-version=3","-cpu","max","-accel","tcg","-smp","4","-m","2048","-nodefaults","-display","none","-serial","stdio","-monitor","none","-nic","none","-no-reboot","-kernel",str(image),"-initrd",str(rd),"-append","console=ttyAMA0 earlycon=pl011,0x09000000 rdinit=/init loglevel=6"]
    p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
    sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ);buf=bytearray();end=time.monotonic()+120
    try:
        with (out/"qemu-a17.log").open("wb") as f:
            while time.monotonic()<end:
                if not sel.select(timeout=1):
                    if p.poll() is not None:break
                    continue
                part=os.read(p.stdout.fileno(),65536)
                if not part:break
                f.write(part);f.flush();print(part.decode("utf8","replace"),end="",flush=True);buf+=part
                if re.search(rb"IronA17: RESULT=(?:PASS|FAIL)\r?\n",buf) or b"Kernel panic - not syncing" in buf or len(buf)>8*1024*1024:break
    finally:
        sel.close();p.terminate()
        try:p.wait(timeout=5)
        except subprocess.TimeoutExpired:p.kill();p.wait()
    log=buf.decode("utf8","replace")
    report={x:("IronA17: "+x+"=PASS") in log for x in ("dmabuf_heap","virtual_multitouch","virtual_pen_pressure")}
    report.update({"kernelrelease_match":("IronA17: kernelrelease="+RELEASE) in log,"panic_observed":"Kernel panic - not syncing" in log,"result_marker":"IronA17: RESULT=PASS" in log})
    ok=all(v for k,v in report.items() if k!="panic_observed") and not report["panic_observed"]
    report.update({"status":"VM_PRIMITIVES_PASS" if ok else "VM_PRIMITIVES_UNVERIFIED","physical_gpu_emulated":False,"hardware_touch_or_pen_tested":False,"android_graphics_hal_tested":False,"flashable":False,"passed":ok})
    return report
def main():
    p=argparse.ArgumentParser();p.add_argument("--a9",type=Path,required=True);p.add_argument("--init",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);image=a.a9/"out/arch/arm64/boot/Image";check(sha(image.read_bytes())==IMAGE_SHA,"kernel digest differs")
    with tempfile.TemporaryDirectory(prefix="alpha17-") as t:
        td=Path(t)
        d=isolated_tree(a.a9,td);(a.out/"diagnostic-dt-report.json").write_text(json.dumps(d,indent=2)+"\n");print(json.dumps(d,indent=2),flush=True)
        rd=td/"vm.cpio.gz";rd.write_bytes(ramdisk(a.init,[],{}))
        report=run_vm(image,rd,a.out)
    (a.out/"report.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report,indent=2))
    check(report["passed"],"VM primitive test failed")
if __name__=="__main__":main()
