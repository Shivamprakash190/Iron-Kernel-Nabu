#!/usr/bin/env python3
"""Host-only Alpha 10 integration checks. No boot images or firmware output."""
import argparse, csv, fnmatch, gzip, hashlib, json, re, struct, subprocess, sys, tarfile
from pathlib import Path, PurePosixPath
import nabu_alpha8_module_probe as modules

RELEASE = '6.18.39-4k-Iron-V2.1-A9-Baka-gdf0e162191c7-dirty'
KERNEL_SHA = '1f98f87b155f190c6431d88ab9104ac97b10e556b2f6041b9381d3497794720c'
MODULE_SHA = 'cb010e3207c86f49c4b51454cd4760b36c33c77ef126d51daa1f04a56a013f7e'
CONFIG_SHA = '328d6d9e4312b64d7baa5ba8ef6d280df8d3ffafbd0397dc7a9a43817a009317'
MANIFEST_SHA = 'd9d81c3ec9ed79873023d38ae847498ab5f26187c11e51c7d44aac2eaeee95b0'
ARCHIVE_SHA = '0ebc6f597f892472cbe458078ecbceb92c5150cd8bb2d2d740d98d0c97e57a2e'
DEVICE_REF = '7813b5f2beea8eb14baee83af329e1bdbb9cbcfd'
FW_REF = '60bcc8485fe3b36861a4b18bfd87d4784f285716'
LIMIT = 34 * 1024**2  # reference estimate, not an experimentally verified ABL constraint

def sha(data): return hashlib.sha256(data).hexdigest()
def require(ok, message):
    if not ok: raise RuntimeError(message)
def page(n): return (n+4095)//4096*4096

def head(path):
    return subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD'], text=True).strip()

def find_firmware(requirements, fw_tree, fw_archive, out):
    inventory=[]
    def relevant(name):
        basename=PurePosixPath(name).name
        return any(fnmatch.fnmatchcase(basename,PurePosixPath(k).name) for k in requirements) or basename in ('slpi_nb.mbn','wlanmdsp.mbn','board.bin')
    def record(src,name,blob):
        if not blob or blob.startswith(b'version https://git-lfs.github.com/spec/v1'):
            inventory.append((src,name,len(blob),'','UNAVAILABLE_OR_LFS_POINTER'))
        else: inventory.append((src,name,len(blob),sha(blob),'CANDIDATE_BYTES_ONLY'))
    sources={}
    if fw_tree and fw_tree.is_dir() and (fw_tree/'.git').exists():
        require(head(fw_tree)==FW_REF,'Wrong firmware source checkout')
        sources['github_map220v']='VERIFIED_COMMIT'
        for f in sorted(fw_tree.rglob('*')):
            rel=f.relative_to(fw_tree)
            if '.git' in rel.parts or not f.is_file() or f.is_symlink() or not relevant(rel.as_posix()): continue
            record('map220v/nabu-firmware',rel.as_posix(),f.read_bytes())
    else: sources['github_map220v']='UNAVAILABLE'
    if fw_archive and fw_archive.is_file():
        if sha(fw_archive.read_bytes())==ARCHIVE_SHA:
            sources['postmarketos_archive']='VERIFIED_ARCHIVE_DIGEST'
            with tarfile.open(fw_archive,'r:gz') as tar:
                for m in tar.getmembers():
                    if not m.isfile() or not relevant(m.name): continue
                    require(0 <= m.size <= 64*1024**2,'Unexpected firmware member size')
                    record('postmarketOS/d15fc36a',m.name,tar.extractfile(m).read())
        else: sources['postmarketos_archive']='DIGEST_MISMATCH_NOT_USED'
    else: sources['postmarketos_archive']='UNAVAILABLE'
    with (out/'source-firmware-inventory.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t'); w.writerow(['source','source_path','bytes','sha256','status']); w.writerows(inventory)
    results=[]
    for req in requirements:
        basename=PurePosixPath(req).name
        matches=[x for x in inventory if x[-1]=='CANDIDATE_BYTES_ONLY' and fnmatch.fnmatchcase(PurePosixPath(x[1]).name,basename)]
        distinct={x[3] for x in matches}
        status='CANDIDATE_FOUND_NOT_TARGET_VERIFIED' if len(distinct)==1 else 'MULTIPLE_CANDIDATES_REVIEW_REQUIRED' if distinct else 'MISSING_EXACT_NAME'
        if not distinct and basename=='slpi.mbn' and any(PurePosixPath(x[1]).name=='slpi_nb.mbn' for x in inventory): status='ALTERNATE_SLPI_NB_REQUIRES_DRIVER_AND_FORMAT_REVIEW'
        results.append((req,status,len(matches),len(distinct),'|'.join(sorted({x[0]+':'+x[1] for x in matches}))))
    with (out/'firmware-path-audit.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t'); w.writerow(['required_path_or_pattern','status','matches','distinct_hashes','candidate_sources']); w.writerows(results)
    return sources,results

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--a9',type=Path,required=True); p.add_argument('--a7',type=Path,required=True);p.add_argument('--device-tree',type=Path);p.add_argument('--fw-tree',type=Path);p.add_argument('--fw-archive',type=Path);p.add_argument('--out',type=Path,required=True); args=p.parse_args()
    a9,out=args.a9,args.out;out.mkdir(parents=True,exist_ok=True)
    image=a9/'out/arch/arm64/boot/Image'; raw=image.read_bytes();require(sha(raw)==KERNEL_SHA,'Alpha 9 image digest mismatch');require(raw[56:60]==b'ARMd','ARM64 magic mismatch')
    require(sha((a9/'out/.config').read_bytes())==CONFIG_SHA,'Config hash mismatch');require(sha((a9/'validation/module-manifest.tsv').read_bytes())==MANIFEST_SHA,'Module manifest hash mismatch')
    require((a9/'validation/bakasu-source.txt').read_text().strip()=='4ccbfff022d30158990098e915066f10dc273534','Unexpected BakaSU source')
    require('kernelsu_init' in (a9/'validation/bakasu-linked-symbols.txt').read_text(),'No linked BakaSU init')
    modules.RELEASE=RELEASE; modules.TAR_SHA256=MODULE_SHA
    saved=sys.argv;sys.argv=['module audit','--alpha6',str(a9),'--alpha7',str(args.a7),'--out',str(out/'module-audit')];modules.main();sys.argv=saved
    module_report=json.loads((out/'module-audit/report.json').read_text());require(module_report['candidate_subset_modules']==78,'Candidate module set changed')
    with (out/'module-audit/firmware-inventory.tsv').open() as f: requirements=sorted({r['name-or-pattern'] for r in csv.DictReader(f,delimiter='\t')})
    fw_sources,fw_results=find_firmware(requirements,args.fw_tree,args.fw_archive,out)
    compressed=gzip.compress(raw,compresslevel=9,mtime=0); require(gzip.decompress(compressed)==raw,'Kernel gzip round trip failed')
    ref_status='NOT_CHECKED';
    if args.device_tree and args.device_tree.is_dir():
        require(head(args.device_tree)==DEVICE_REF,'Wrong reference device tree revision')
        board=(args.device_tree/'BoardConfig.mk').read_text();readme=(args.device_tree/'README.md').read_text()
        require(re.search(r'^BOARD_BOOT_HEADER_VERSION\s*:=\s*3\s*$',board,re.M) and re.search(r'^BOARD_KERNEL_IMAGE_NAME\s*:=\s*Image\.gz\s*$',board,re.M),'Unexpected reference boot format')
        require('34 MiB' in readme and '6.14.11' in readme,'Unexpected reference target');ref_status='PINNED_LINUX_6_14_REFERENCE_NOT_ALPHA9_COMPATIBILITY'
    report={'status':'HOST_INTEGRATION_AUDIT_ONLY','kernelrelease':RELEASE,'root_compiled':'BakaSU v1.0.0-4ccbfff0','image_bytes':len(raw),'image_gzip_bytes':len(compressed),'image_gzip_sha256':sha(compressed),'reference_loader_budget_bytes':LIMIT,'reference_loader_budget_verified_on_target':False,'max_page_aligned_ramdisk_bytes_under_reference_budget':LIMIT-4096-page(len(compressed)),'reference_device_tree':ref_status,'verified_module_count':module_report['archive_modules_verified'],'candidate_subset_modules':module_report['candidate_subset_modules'],'firmware_source_status':fw_sources,'firmware_requirements':len(requirements),'firmware_candidate_matches':sum(r[2]>0 for r in fw_results),'firmware_verified_on_target':False,'rom_compatibility_verified':False,'flashable':False}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');(out/'NOT-FLASHABLE.txt').write_text('Host-only audit. No boot image, firmware blobs, raw user backups, install scripts or flash commands. Candidate filename and hash evidence is not hardware compatibility. Do not flash.\n')
    print(json.dumps(report,indent=2));print('PASS: Alpha 9 image gzip round trip; signed module candidate re-audit; firmware inventory generated')

if __name__=='__main__': main()
