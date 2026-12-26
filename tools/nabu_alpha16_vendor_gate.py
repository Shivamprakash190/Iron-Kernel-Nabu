#!/usr/bin/env python3
"""Read-only compatibility audit; never creates a boot image or changes the DT."""
import argparse,csv,hashlib,json,struct
from pathlib import Path
from nabu_alpha7_dt_probe import parse_dtb
KERNEL_SHA="1f98f87b155f190c6431d88ab9104ac97b10e556b2f6041b9381d3497794720c"
DT_SHA="c88ce82e404667760b96f7ceb0c804004aca264ede5c0532562b33c5933a0368"
BASELINE_GPU_HZ=[257000000,345000000,427000000,499200000,585000000,675000000]
CHARGER_FLAGS=["tdie-prot-disable","tbus-mon-disable","tbat-mon-disable","iin-ocp-disable","tdie-reg-disable","vbat-reg-disable"]
def sha(data):return hashlib.sha256(data).hexdigest()
def req(ok,why):
    if not ok: raise ValueError(why)
def main():
    p=argparse.ArgumentParser();p.add_argument("--a9",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    x=a.a9;dt=(x/"out/arch/arm64/boot/dts/qcom/sm8150-xiaomi-nabu.dtb").read_bytes()
    req(sha(dt)==DT_SHA and sha((x/"out/arch/arm64/boot/Image").read_bytes())==KERNEL_SHA,"wrong kernel or DT")
    nodes=parse_dtb(dt)
    cfg=dict(l.split("=",1) for l in (x/"out/.config").read_text().splitlines() if l.startswith("CONFIG_") and "=" in l)
    with (x/"validation/module-manifest.tsv").open() as f:mods=list(csv.DictReader(f,delimiter="\t"))
    req(len(mods)==198,"wrong module manifest count")
    syms={l.split()[2] for l in (x/"out/System.map").read_text().splitlines() if len(l.split())>=3}
    def one(compat):
        found=[(n,d) for n,d in nodes.items() if compat.encode() in d.get("compatible",b"").split(b"\0")]
        req(len(found)==1,"expected one node: "+compat);return found[0]
    g,gpu=one("qcom,adreno-640.1")
    opps=[]
    for n,d in nodes.items():
        if n.startswith(g+"/opp-table/") and "opp-hz" in d:
            req(len(d["opp-hz"])==8,"invalid OPP")
            opps.append(struct.unpack(">Q",d["opp-hz"])[0])
    gpu_match=sorted(opps)==BASELINE_GPU_HZ
    req(gpu_match,"GPU OPP table differs from device baseline")
    _,touch=one("novatek,NVT-ts-spi")
    _,chg=one("lionsemi,ln8000")
    _,panel=one("xiaomi,nabu-csot-nt36523")
    _,primary=one("qcom,pm8150b-charger")
    _,fuel=one("qcom,pm8150b-fg")
    flags=[f for f in CHARGER_FLAGS if "ln8000_charger,"+f in chg]
    kgsl_cfg=[k for k,v in cfg.items() if "KGSL" in k and v in ("y","m")]
    kgsl_symbols=sorted(s for s in syms if s.startswith("kgsl_"))
    kgsl_modules=[m["path"] for m in mods if "kgsl" in m["path"].lower()]
    drm=cfg.get("CONFIG_DRM_MSM")=="y" and "msm_gpu_submit" in syms
    qsee=cfg.get("CONFIG_QCOM_QSEECOM","n")
    sty="novatek,pen-support" in touch and "novatek,wgp-stylus" in touch
    req(sty and drm and flags==CHARGER_FLAGS,"unexpected A9 feature baseline; re-audit before changing")
    req(not(kgsl_cfg or kgsl_symbols or kgsl_modules),"KGSL evidence changed; re-audit")
    result={"status":"PHYSICAL_ANDROID_RELEASE_BLOCKED","kernel_sha256":KERNEL_SHA,"dtb_sha256":DT_SHA,
        "device_baseline":{"android_release":13,"vndk":30,"gpu_interface":"/dev/kgsl-3d0","drm_nodes_present":True,
            "gpu_frequencies_hz":BASELINE_GPU_HZ,"touch_input_names":["NVTCapacitiveTouchScreen","NVTCapacitivePen"]},
        "gpu":{"opp_hz":sorted(opps),"opp_table_exact_match":gpu_match,"mainline_drm_msm":drm,"kgsl_enabled_configs":kgsl_cfg,"kgsl_symbols":kgsl_symbols,"kgsl_modules":kgsl_modules,"panel_driver_config":cfg.get("CONFIG_DRM_PANEL_NOVATEK_NT36523"),"legacy_vendor_gpu_abi_verified":False},
        "input":{"driver_config":cfg.get("CONFIG_TOUCHSCREEN_NT36523_SPI"),"pen_support_dt":sty,"firmware_name":touch["firmware-name"].rstrip(b"\0").decode(),"xiaomi_touchfeature_hal_verified":False,"game_mode_verified":False,"hardware_events_verified":False},
        "power":{"primary_charger_dt":primary.get("status",b"okay").rstrip(b"\0").decode(),"fuel_gauge_dt":fuel.get("status",b"okay").rstrip(b"\0").decode(),"secondary_charger_dt":chg.get("status",b"okay").rstrip(b"\0").decode(),"inherited_disable_flags":flags,"suspend_config":cfg.get("CONFIG_SUSPEND"),"thermal_config":cfg.get("CONFIG_THERMAL"),"charging_safety_verified":False},
        "secure_services":{"qseecom_config":qsee,"legacy_tee_abi_verified":False,"userdata_decryption_verified":False},
        "blockers":["LEGACY_KGSL_ABI_UNVERIFIED","LN8000_PROTECTION_SETTINGS_UNVERIFIED","LEGACY_HAL_AND_TEE_ABI_UNVERIFIED","INDEPENDENT_RECOVERY_AND_PHYSICAL_BOOT_UNVERIFIED"],
        "physical_tested":False,"boot_image_created":False,"flashable":False}
    a.out.mkdir(parents=True,exist_ok=True);(a.out/"report.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
    print("PASS: audit reproduced; PHYSICAL_ANDROID_RELEASE_BLOCKED")
if __name__=="__main__":main()
