from pathlib import Path
import hashlib, struct, json
ROOT=Path('audit-inputs')
def only(directory, name):
    paths=list(directory.rglob(name))
    assert len(paths)==1,(directory,name,paths)
    return paths[0]
def inspect(label, expected_release, expected_sha):
    d=ROOT/label
    release=only(d,'kernel-release.txt').read_text().strip()
    assert release==expected_release,release
    image=only(d,'Image')
    with image.open('rb') as f:
        header=f.read(64)
    assert struct.unpack_from('<I',header,0x38)[0]==0x644d5241
    sha=hashlib.sha256(image.read_bytes()).hexdigest()
    assert sha==expected_sha,sha
    assert sha==only(d,'sha256.txt').read_text().split()[0]
    cfg={}
    for line in only(d,'.config').read_text().splitlines():
        if line.startswith('CONFIG_') and '=' in line:
            key,val=line.split('=',1); cfg[key]=val
        elif line.startswith('# CONFIG_') and line.endswith(' is not set'):
            cfg[line.split()[1]]='n'
    assert cfg['CONFIG_CMDLINE']=='"ramoops_memreserve=4M"'
    for key in ('SECURITY_SELINUX','THERMAL','CPU_THERMAL','DEVFREQ_THERMAL','QPNP_FG_GEN4_NABU','QPNP_SMB5_NABU','CHARGER_LN8000','QCOM_KGSL','TOUCHSCREEN_NT36523_HOSTDL_SPI','TOUCHSCREEN_XIAOMI_TOUCHFEATURE'):
        assert cfg['CONFIG_'+key]=='y',key
    return cfg,{'release':release,'sha256':sha,'image_bytes':image.stat().st_size}
a,ma=inspect('a1','4.14.180-Iron-VMAX-V4-A1','d8f73c39e745b88234a92581fba20658d00056a38f5f9709bd4459934c87fa85')
b,mb=inspect('a2','4.14.180-Iron-VMAX-V4-A2','ee32f025ded301498fd23d04fee2048b089376bb8272580d6bc85851ae9ad313')
assert ma['sha256']!=mb['sha256']
delta={k:[a.get(k),b.get(k)] for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)}
allowed={'CONFIG_LOCALVERSION','CONFIG_KALLSYMS','CONFIG_KALLSYMS_ALL'}
unexpected={k:v for k,v in delta.items() if k not in allowed and not k.startswith('CONFIG_KSU')}
report={'baseline':ma,'root_candidate':mb,'config_delta':delta,'unexpected_config_delta':unexpected,'note':'Offline diagnostic only; no runtime, boot, battery or thermal validation.'}
Path('vmax-artifact-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
assert not unexpected,unexpected
assert a.get('CONFIG_KSU','n')=='n'
for opt in ('KSU','KSU_MANUAL_HOOK','KSU_MANUAL_HOOK_AUTO_SETUID_HOOK','KSU_MANUAL_HOOK_AUTO_INITRC_HOOK','KSU_MANUAL_HOOK_AUTO_INPUT_HOOK'):
    assert b.get('CONFIG_'+opt)=='y',opt
for opt in ('KSU_SUSFS','KSU_TRACEPOINT_HOOK','KSU_DISABLE_MANAGER','KSU_DISABLE_POLICY','KSU_DEBUG'):
    assert b.get('CONFIG_'+opt,'n')=='n',opt
assert only(ROOT/'a2','bakasu-commit.txt').read_text().strip()=='4ccbfff022d30158990098e915066f10dc273534'
symbols=only(ROOT/'a2','bakasu-symbols.txt').read_text().splitlines()
for sym in ('ksu_handle_execveat','ksu_handle_post_execveat','ksu_handle_sys_reboot'):
    assert any(line.split()[-1]==sym for line in symbols if line.split()),sym
print('PASS: exact image digests, expected config delta, BakaSU pin and linked symbols')
