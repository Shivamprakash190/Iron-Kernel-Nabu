#!/usr/bin/env python3
"""Build isolated non-flashable gzip newc ramdisk containing one static PID1."""
import gzip,hashlib,json,stat,struct,sys
from pathlib import Path
init,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
b=init.read_bytes();assert b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<H',b,18)[0]==183
entries=[('dev',stat.S_IFDIR|0o755,b'',0,0),('proc',stat.S_IFDIR|0o755,b'',0,0),('sys',stat.S_IFDIR|0o755,b'',0,0),('dev/console',stat.S_IFCHR|0o600,b'',5,1),('dev/null',stat.S_IFCHR|0o666,b'',1,3),('init',stat.S_IFREG|0o755,b,0,0),('TRAILER!!!',0,b'',0,0)]
cpio=bytearray()
for i,(name,mode,data,rmaj,rmin) in enumerate(entries,1):
    n=name.encode()+b'\0';header='070701'+''.join(f'{v:08x}' for v in (i,mode,0,0,2 if stat.S_ISDIR(mode) else 1,0,len(data),0,0,rmaj,rmin,len(n),0));assert len(header)==110
    cpio.extend(header.encode()+n);cpio.extend(b'\0'*(-len(cpio)%4));cpio.extend(data);cpio.extend(b'\0'*(-len(cpio)%4))
blob=gzip.compress(cpio,compresslevel=9,mtime=0);assert gzip.decompress(blob)==cpio
assert len(blob)<2*1024*1024
(out/'nabu-diagnostic-ramdisk.cpio.gz.NOT-FLASHABLE').write_bytes(blob)
r={'status':'HOST_PREPARED_ISOLATED_TEST_RAMDISK_ONLY','bytes':len(blob),'sha256':hashlib.sha256(blob).hexdigest(),'entries':[v[0] for v in entries[:-1]],'android_ramdisk':False,'firmware_included':False,'persistent_mounts':False,'device_boot_tested':False,'flashable':False}
(out/'ramdisk-report.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
