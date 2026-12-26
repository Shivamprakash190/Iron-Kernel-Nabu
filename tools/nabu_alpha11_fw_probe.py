#!/usr/bin/env python3
"""Read-only firmware analysis against the pinned NT36523 parser. No blobs emitted."""
import argparse,csv,hashlib,json,re,struct,subprocess,tarfile,tempfile
from pathlib import Path

FIRMWARE_REF='60bcc8485fe3b36861a4b18bfd87d4784f285716'
KERNEL_REF='df0e162191c7e4d483f91b0f823210dd5960b9a1'
ARCHIVE_SHA='0ebc6f597f892472cbe458078ecbceb92c5150cd8bb2d2d740d98d0c97e57a2e'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(v,msg):
    if not v:raise RuntimeError(msg)
def git_head(p):return subprocess.check_output(['git','-C',str(p),'rev-parse','HEAD'],text=True).strip()
def nvt_parse(data):
    # Match pinned driver's request_firmware check and header traversal, adding bounds checks.
    require(4096<=len(data)<=16*1024**2,'invalid firmware size')
    def words(pos,n=1):
        require(0<=pos and pos+4*n<=len(data),'truncated partition record')
        return struct.unpack_from('<'+'I'*n,data,pos)
    end=words(0)[0];require(0x30<=end<=len(data) and end%16==0,'invalid header end')
    cascade=bool(data[0x20]&2);info=len(range(0x30,end//2 if cascade else end,16))+int(cascade)
    overlay=(data[0x28]&15) if data[0x28]&16 else 0
    require(info+overlay+2<=256,'excessive partition count')
    found=False;records=[]
    for i in range(2+info+overlay):
        if i<2:
            offset,sram,size=words(12*i,3);crc=words(0x18+4*i)[0];name=('ILM','DLM')[i]
        elif i<2+info:
            pos=end-16 if cascade and found else 0x30+16*(i-2)
            sram,size,offset,crc=words(pos,4);name='Header' if offset<end and size else 'Info-'+str(i-2);found=found or name=='Header'
        else:
            pos=records[1]['bin_offset']+16*(i-2-info);sram,size,offset,crc=words(pos,4);name='Overlay-'+str(i-2-info)
        # Driver writes size+1 bytes for non-reserved partitions. Reject OOB even if parser is less strict.
        require(offset+size<=len(data) and (not size or offset+size<len(data)),f'{name}: segment outside file')
        records.append({'name':name,'bin_offset':offset,'sram':sram,'size_field':size,'hardware_crc_field':f'{crc:08x}'})
    ver,bar=data[-4096:-4094];require(ver+bar==255,'firmware version complement mismatch')
    return {'bytes':len(data),'sha256':sha(data),'version_hex':f'0x{ver:02x}','version_complement_hex':f'0x{bar:02x}','version_pair_valid':True,'last_three_bytes_marker':data[-3:].hex(),'header_end':end,'cascade_second_header':cascade,'partition_count':len(records),'info_sections':info,'overlay_sections':overlay,'partitions':records,'static_check_passed':True,'hardware_crc_verified':False,'pen_function_verified':False,'game_mode_verified':False}

def elf_summary(data):
    if data[:6]!=b'\x7fELF\x01\x01' or len(data)<52:return {'format':'NOT_ELF32_LITTLE_ENDIAN','sha256':sha(data),'bytes':len(data)}
    machine=struct.unpack_from('<H',data,18)[0];off=struct.unpack_from('<I',data,28)[0];ent,n=struct.unpack_from('<HH',data,42)
    require(ent>=32 and off+ent*n<=len(data),'invalid ELF program header bounds')
    seg=[struct.unpack_from('<8I',data,off+i*ent) for i in range(n)]
    missing=[i for i,s in enumerate(seg) if s[4] and s[1]+s[4]>len(data)]
    return {'format':'ELF32_LITTLE_ENDIAN','sha256':sha(data),'bytes':len(data),'machine':machine,'program_headers':n,'segments_requiring_external_data':missing,'compatible_with_requested_slpi_name':False,'note':'Alternate SLPI file; no automatic alias, rename, or use. Secure PAS authentication and DSP compatibility not tested.'}

def regdb_probe(kernel):
    certs=sorted((kernel/'net/wireless/certs').glob('*.hex'))
    with tempfile.TemporaryDirectory() as t:
        pem=Path(t)/'pinned-regdb.pem';parts=[];fingerprints=[]
        for f in certs:
            body=re.sub(r'/\*.*?\*/','',f.read_text(),flags=re.S);der=bytes(int(x,16) for x in re.findall(r'0x([0-9A-Fa-f]{2})',body));require(der,'empty certificate')
            p=subprocess.run(['openssl','x509','-inform','DER','-outform','PEM'],input=der,capture_output=True,check=True);parts.append(p.stdout);fingerprints.append({'file':f.name,'sha256':sha(der)})
        require(parts,'no pinned regdb certs');pem.write_bytes(b''.join(parts))
        for directory in [Path('/lib/firmware'),Path('/usr/lib/firmware')]:
            db=directory/'regulatory.db';sig=directory/'regulatory.db.p7s'
            if not (db.is_file() and sig.is_file()):continue
            result=subprocess.run(['openssl','cms','-verify','-binary','-inform','DER','-in',str(sig),'-content',str(db),'-nointern','-certfile',str(pem),'-CAfile',str(pem),'-purpose','any','-partial_chain','-out','/dev/null'],capture_output=True,text=True)
            return {'status':'SIGNATURE_VERIFIED_AGAINST_PINNED_KERNEL_CERTIFICATES' if result.returncode==0 else 'SIGNATURE_NOT_VERIFIED_KEEP_PENDING','db_sha256':sha(db.read_bytes()),'p7s_sha256':sha(sig.read_bytes()),'certificates':fingerprints,'openssl_result':result.stderr.strip(),'kernel_signature_requirement_unchanged':True}
        return {'status':'DISTRO_FILES_UNAVAILABLE','certificates':fingerprints,'kernel_signature_requirement_unchanged':True}

def main():
    p=argparse.ArgumentParser();p.add_argument('--fw',type=Path,required=True);p.add_argument('--archive',type=Path,required=True);p.add_argument('--kernel',type=Path,required=True);p.add_argument('--a10',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    require(git_head(a.fw)==FIRMWARE_REF,'wrong firmware source');require(git_head(a.kernel)==KERNEL_REF,'wrong driver source');require(sha(a.archive.read_bytes())==ARCHIVE_SHA,'archive digest mismatch')
    probe=a.kernel/'drivers/input/touchscreen/nt36523/nt36xxx_fw_update.c';driver=probe.read_text();require('fw_need_write_size = fw_entry->size;' in driver and 'FW_BIN_VER_OFFSET (fw_need_write_size - SIZE_4KB)' in driver and 'nvt_bin_header_parser' in driver,'unexpected driver parser')
    with (a.a10/'source-firmware-inventory.tsv').open() as f: previous={(r['source'],r['source_path']):r['sha256'] for r in csv.DictReader(f,delimiter='\t')}
    def source_read(root,name):
        matches=[x for x in root.rglob(name) if x.is_file() and not x.is_symlink() and '.git' not in x.relative_to(root).parts];require(len(matches)==1,'ambiguous source file '+name);f=matches[0];b=f.read_bytes();require(sha(b)==previous[('map220v/nabu-firmware',f.relative_to(root).as_posix())],'changed firmware source');return b
    left=source_read(a.fw,'novatek_nt36523_fw.bin')
    with tarfile.open(a.archive,'r:gz') as t:
        def archive_read(name):
            matches=[m for m in t.getmembers() if m.isfile() and Path(m.name).name==name];require(len(matches)==1,'ambiguous archive file '+name);m=matches[0];require(m.size<=64*1024**2,'oversized firmware');b=t.extractfile(m).read();require(sha(b)==previous[('postmarketOS/d15fc36a',m.name)],'changed archived firmware');return b
        right=archive_read('novatek_nt36523_fw.bin');slpi_right=archive_read('slpi_nb.mbn')
    variants=[]
    for src,b in [('map220v',left),('postmarketOS',right)]:
        try: parsed=nvt_parse(b)
        except RuntimeError as e:parsed={'bytes':len(b),'sha256':sha(b),'static_check_passed':False,'error':str(e)}
        variants.append({'source':src,**parsed});print(src, json.dumps({k:v for k,v in parsed.items() if k!='partitions'}))
    require(sha(left)!=sha(right),'expected two distinct touch variants')
    nvt_main=(a.kernel/'drivers/input/touchscreen/nt36523/nt36xxx.c').read_text();report={'status':'HOST_TOUCH_FORMAT_AND_FIRMWARE_AUDIT_ONLY','touch_variants':variants,'differing_bytes_in_shared_prefix':sum(x!=y for x,y in zip(left,right)),'size_delta_bytes':len(right)-len(left),'legacy_game_mode_switch_present_in_driver':bool(re.search(r'nvt_game_mode_switch|game_mode_switch',nvt_main)),'slpi_candidates':[elf_summary(slpi_right)],'regdb':regdb_probe(a.kernel),'safe_to_select_touch_firmware':False,'rom_compatibility_verified':False,'flashable':False}
    (a.out/'firmware-comparison.json').write_text(json.dumps(report,indent=2)+'\n');print('REGDB',json.dumps(report['regdb']));print('SLPI',json.dumps(report['slpi_candidates']));print('PASS: firmware source hashes and two distinct touch variants checked; runtime selection remains blocked')

if __name__=='__main__': main()
