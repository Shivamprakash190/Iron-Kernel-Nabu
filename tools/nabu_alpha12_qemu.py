#!/usr/bin/env python3
"""Boot Alpha 9 and Alpha 11 PID1 in a diskless ARM64 virt VM, not a Nabu emulator."""
import argparse,hashlib,json,os,selectors,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--a9',type=Path,required=True);p.add_argument('--a11',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args();args.out.mkdir(parents=True,exist_ok=True)
image=args.a9/'out/arch/arm64/boot/Image';rd=args.a11/'nabu-diagnostic-ramdisk.cpio.gz.NOT-FLASHABLE'
assert hashlib.sha256(image.read_bytes()).hexdigest()=='1f98f87b155f190c6431d88ab9104ac97b10e556b2f6041b9381d3497794720c'
assert hashlib.sha256(rd.read_bytes()).hexdigest()=='e00535f63bbb82d612bb34cea55746775a862c67b85a2b083df58490d5bbcfec'
cmd=['qemu-system-aarch64','-machine','virt,gic-version=3','-cpu','max','-accel','tcg','-smp','4','-m','2048','-nodefaults','-display','none','-serial','stdio','-monitor','none','-nic','none','-no-reboot','-kernel',str(image),'-initrd',str(rd),'-append','console=ttyAMA0 earlycon=pl011,0x09000000 rdinit=/init loglevel=7']
print('Diskless VM command:', ' '.join(cmd),flush=True)
proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True);sel=selectors.DefaultSelector();sel.register(proc.stdout,selectors.EVENT_READ);deadline=time.monotonic()+120;buf=bytearray();reached=False;panic=False
try:
    with (args.out/'qemu-boot.log').open('wb') as log:
        while time.monotonic()<deadline:
            if not sel.select(timeout=1):
                if proc.poll() is not None:break
                continue
            part=os.read(proc.stdout.fileno(),65536)
            if not part:break
            log.write(part);log.flush();print(part.decode('utf8','replace'),end='',flush=True)
            buf.extend(part)
            if b'Kernel panic - not syncing' in buf:panic=True;break
            if b'IronA11: Standalone diagnostic init started' in buf:reached=True;break
            if len(buf)>4*1024*1024:break
finally:
    sel.close();proc.terminate()
    try:proc.wait(timeout=5)
    except subprocess.TimeoutExpired:proc.kill();proc.wait()
report={'status':'VIRTUAL_PID1_REACHED' if reached and not panic else 'VIRTUAL_BOOT_UNVERIFIED','pid1_reached':reached,'panic_observed':panic,'bakasu_init_log_observed':b'Initialized with driver version:' in buf,'diskless_vm':True,'nabu_hardware_emulated':False,'android_boot_tested':False,'root_runtime_verified':False,'device_boot_tested':False,'flashable':False}
(args.out/'qemu-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if not reached or panic:raise SystemExit('Virtual boot gate did not pass; inspect qemu-boot.log. Do not change hardware configuration to force this test.')
print('PASS: actual Alpha 9 ARM64 kernel reached diagnostic PID1 in diskless VM')
