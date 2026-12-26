#!/usr/bin/env python3
"""Build transient boot-v3 envelopes for round-trip checks; publish only metadata."""
import argparse,gzip,hashlib,json,struct,subprocess,sys,tempfile
from pathlib import Path
from nabu_alpha7_dt_probe import parse_dtb

MKREF='808ecd09666ffe0ff5800f02af693abce56eb395'
IMAGE='1f98f87b155f190c6431d88ab9104ac97b10e556b2f6041b9381d3497794720c'
RAMDISK='e00535f63bbb82d612bb34cea55746775a862c67b85a2b083df58490d5bbcfec'
BASE='c89bd14fad47f01a40552f97cd45c75669f7f09b96708939d8d8d12c71e54668'
OVERLAY='6a9962bfab792c25c43a91eae39ad5a2c230a0e07f1fdb3cd249d4d274853a94'
TABLE='36babb0bf6fd10f15c19a0876151c8a63b4762d66bd99bfa734f24fec96c37d6'
FWREPORT='9fc2f32b0ba29d93fb4a9d2bce38cf091793dc8f0f98aff418ceaf976b88fc6b'
TOUCH='72364eca0a91855d59e043371aca774354e5ad0885df5024edcec8f976543ad2'
SLPI='33d81916047019b1a5177031d77b72cc7cb70fe130b7351d4affb6b4cab753b0'
SLPI_NODE='/soc@0/remoteproc@2400000'

def sha(b):return hashlib.sha256(b).hexdigest()
def require(x,msg):
    if not x:raise RuntimeError(msg)
def read(p,expected):
    b=p.read_bytes();require(sha(b)==expected,'hash mismatch: '+p.name);return b
def page(n):return (n+4095)//4096*4096
def run(args):subprocess.run([str(x) for x in args],check=True)
def trailer_ramdisk():
    name=b'TRAILER!!!\0';body=('070701'+''.join(f'{x:08x}' for x in (1,0,0,0,1,0,0,0,0,0,0,len(name),0))).encode()+name
    body+=b'\0'*(-len(body)%4);return gzip.compress(body,mtime=0)
def diff_nodes(a,b):
    require(a.keys()==b.keys(),'node set changed');return [(path,k) for path in a for k in a[path].keys()|b[path].keys() if a[path].get(k)!=b[path].get(k)]

def main():
    p=argparse.ArgumentParser();p.add_argument('--a9',type=Path,required=True);p.add_argument('--a7',type=Path,required=True);p.add_argument('--a11',type=Path,required=True);p.add_argument('--mkbootimg',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    image=read(a.a9/'out/arch/arm64/boot/Image',IMAGE);require(image[56:60]==b'ARMd','wrong kernel arch')
    rd=read(a.a11/'nabu-diagnostic-ramdisk.cpio.gz.NOT-FLASHABLE',RAMDISK)
    r=json.loads(read(a.a11/'firmware-comparison.json',FWREPORT));require(any(x['sha256']==TOUCH and x['version_hex']=='0x12' and x['static_check_passed'] for x in r['touch_variants']),'missing V1 matched touch candidate');require(any(x['sha256']==SLPI and not x['segments_requiring_external_data'] for x in r['slpi_candidates']),'missing SLPI candidate');require(r['regdb']['status']=='SIGNATURE_VERIFIED_AGAINST_PINNED_KERNEL_CERTIFICATES','regdb check not satisfied')
    base=read(a.a7/'nabu-base.dtb.NOT-FLASHABLE',BASE);overlay=read(a.a7/'nabu-select.dtbo.NOT-FLASHABLE',OVERLAY);table=read(a.a7/'nabu-selector-table.img.NOT-FLASHABLE',TABLE)
    magic,total,hs,es,count,offset,pagesize,ver=struct.unpack_from('>8I',table);require(magic==0xd7b7ab1e and total==len(table) and count==1 and hs==es==32,'unexpected selector table')
    size,start,*_=struct.unpack_from('>8I',table,offset);require(table[start:start+size]==overlay,'DTBO selector content changed')
    require(subprocess.check_output(['git','-C',str(a.mkbootimg),'rev-parse','HEAD'],text=True).strip()==MKREF,'wrong mkbootimg version')
    mk=a.mkbootimg.resolve();nodes=parse_dtb(base);require(nodes[SLPI_NODE]['firmware-name']==b'qcom/sm8150/xiaomi/nabu/slpi.mbn\0','unexpected SLPI default')
    with tempfile.TemporaryDirectory(prefix='a12-transient-') as t:
        w=Path(t);(w/'Image.gz').write_bytes(gzip.compress(image,compresslevel=9,mtime=0));(w/'ramdisk.gz').write_bytes(rd);(w/'vendor.cpio.gz').write_bytes(trailer_ramdisk());(w/'base.dtb').write_bytes(base);(w/'selector.dtbo').write_bytes(overlay)
        # Offline candidate only: retain the actual source filename rather than rename the MBN.
        candidate=w/'slpi-candidate.dtb';candidate.write_bytes(base)
        run(['fdtput','-t','s',candidate,SLPI_NODE,'firmware-name','qcom/sm8150/xiaomi/nabu/slpi_nb.mbn'])
        candidate_nodes=parse_dtb(candidate.read_bytes());require(diff_nodes(nodes,candidate_nodes)==[(SLPI_NODE,'firmware-name')],'SLPI candidate altered unrelated properties')
        run(['fdtoverlay','-i',candidate,'-o',w/'slpi-candidate-merged.dtb',w/'selector.dtbo']);require(parse_dtb((w/'slpi-candidate-merged.dtb').read_bytes())==candidate_nodes,'candidate selector did not preserve tree')
        # Pack with original Alpha 7 base, not the experimental SLPI path; no actual firmware is included.
        boot=w/'diagnostic-boot.img';vendor=w/'diagnostic-vendor-boot.img'
        run([sys.executable,mk/'mkbootimg.py','--header_version','3','--pagesize','4096','--base','0','--kernel_offset','0x8000','--ramdisk_offset','0x01000000','--tags_offset','0x100','--dtb_offset','0x01f00000','--kernel',w/'Image.gz','--ramdisk',w/'ramdisk.gz','--vendor_ramdisk',w/'vendor.cpio.gz','--dtb',w/'base.dtb','--cmdline','rdinit=/init','--output',boot,'--vendor_boot',vendor])
        for img,folder in [(boot,'boot-out'),(vendor,'vendor-out')]:run([sys.executable,mk/'unpack_bootimg.py','--boot_img',img,'--out',w/folder])
        b=boot.read_bytes();v=vendor.read_bytes();require(b[:8]==b'ANDROID!' and struct.unpack_from('<I',b,40)[0]==3 and struct.unpack_from('<I',b,20)[0]==1580,'boot v3 header incorrect');require(v[:8]==b'VNDRBOOT' and struct.unpack_from('<II',v,8)==(3,4096) and struct.unpack_from('<I',v,2096)[0]==2112,'vendor v3 header incorrect')
        ks,rs=struct.unpack_from('<II',b,8);require(ks==(w/'Image.gz').stat().st_size and rs==len(rd) and len(b)==4096+page(ks)+page(rs),'boot envelope length incorrect')
        require(gzip.decompress((w/'boot-out/kernel').read_bytes())==image and (w/'boot-out/ramdisk').read_bytes()==rd,'boot round trip mismatch')
        require((w/'vendor-out/dtb').read_bytes()==base and (w/'vendor-out/vendor_ramdisk').read_bytes()==(w/'vendor.cpio.gz').read_bytes(),'vendor round trip mismatch')
        require(len(b)<=34*1024**2 and len(b)<=128*1024**2 and len(v)<=96*1024**2,'reference size constraint exceeded')
        require(not b.endswith(b'AVBf') and b[-64:-60]!=b'AVBf' and v[-64:-60]!=b'AVBf','unexpected AVB footer')
        report={'status':'HOST_BOOT_V3_ROUND_TRIP_ONLY','boot_envelope_bytes':len(b),'vendor_boot_envelope_bytes':len(v),'dtbo_selector_bytes':len(table),'boot_header_version':3,'vendor_header_version':3,'page_size':4096,'reference_limit_bytes':34*1024**2,'reference_limit_verified_on_hardware':False,'kernel_gzip_bytes':ks,'diagnostic_ramdisk_bytes':rs,'boot_round_trip_passed':True,'vendor_boot_round_trip_passed':True,'slpi_candidate_single_property_diff':True,'slpi_candidate_sha256':sha(candidate.read_bytes()),'slpi_candidate_used_in_envelope':False,'preferred_touch_baseline_version':'0x12','preferred_touch_source_sha256':TOUCH,'firmware_included':False,'avb_signed':False,'bootloader_verified':False,'device_boot_tested':False,'flashable':False}
        (a.out/'envelope-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    print('PASS: boot v3 + vendor_boot v3 round trip; SLPI candidate changes exactly one property; transient envelopes removed')
if __name__=='__main__':main()
