"""Local-only Android virtual display launcher. No remote shell endpoint."""
import ipaddress
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PKG = re.compile(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+")
SERIAL = re.compile(r"[A-Za-z0-9_.:-]{1,100}")

def private_address(value):
    host, _, port = str(value).rpartition(":")
    try:
        ip = ipaddress.IPv4Address(host)
        private = any(ip in ipaddress.ip_network(n) for n in ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))
        if not private or not 1024 <= int(port) <= 65535: raise ValueError()
        return str(ip)+":"+str(int(port))
    except (ValueError,TypeError): raise ValueError("Enter the private IPv4 address and port shown in Wireless debugging.")

def binaries():
    base = Path(sys.executable if getattr(sys,"frozen",False) else __file__).resolve().parent
    roots = [base/"scrcpy",base, *sorted(base.glob("scrcpy-win64-*"))]
    for root in roots:
        if (root/"scrcpy.exe").is_file() and (root/"adb.exe").is_file():
            return str(root/"adb.exe"),str(root/"scrcpy.exe")
    adb,scrcpy=shutil.which("adb"),shutil.which("scrcpy")
    if adb and scrcpy:return adb,scrcpy
    raise ValueError("scrcpy 3.3.4 and ADB missing. Extract the bundled Windows ZIP beside Iron Connect.")

def adb_command(args):
    adb,_=binaries()
    try:
        result=subprocess.run([adb,*args],capture_output=True,text=True,timeout=20,encoding="utf-8",errors="replace",creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except (OSError,subprocess.TimeoutExpired) as e:raise ValueError("ADB did not respond.") from e
    if result.returncode:raise ValueError((result.stderr or result.stdout or "ADB failed")[:400])
    return result.stdout.strip()

def list_devices():
    result=[]
    for line in adb_command(["devices","-l"]).splitlines():
        fields=line.split()
        if len(fields)>=2 and fields[1] in ("device","offline","unauthorized"):
            result.append({"serial":fields[0],"state":fields[1],"info":" ".join(fields[2:])})
    return result

def authorized(serial):
    if not isinstance(serial,str) or not SERIAL.fullmatch(serial) or not any(d["serial"]==serial and d["state"]=="device" for d in list_devices()):
        raise ValueError("Select an authorized ADB device first.")
    return serial

def apps(serial):
    serial=authorized(serial)
    output=adb_command(["-s",serial,"shell","cmd","package","query-activities","--brief","-a","android.intent.action.MAIN","-c","android.intent.category.LAUNCHER"])
    packages=set()
    for line in output.splitlines():
        match=re.match(r"^\s*([A-Za-z0-9_.]+)/(?:\.?[A-Za-z0-9_.$]+)\s*$",line)
        if match and PKG.fullmatch(match.group(1)):packages.add(match.group(1))
    if not packages:
        for line in adb_command(["-s",serial,"shell","pm","list","packages","-3"]).splitlines():
            pkg=line.removeprefix("package:").strip()
            if PKG.fullmatch(pkg):packages.add(pkg)
    return sorted(packages)

def command(exe,serial,pkg,resolution="1600x900/240",audio=False,fullscreen=True,mirror=False):
    if not SERIAL.fullmatch(serial):raise ValueError("Invalid device.")
    if not mirror and (not isinstance(pkg,str) or not PKG.fullmatch(pkg)):raise ValueError("Select an application package.")
    if resolution not in ("1280x720/200","1600x900/240","1920x1080/240"):raise ValueError("Invalid display resolution.")
    opts=[exe,"-s",serial,"--max-fps=30","--video-bit-rate=6M","--window-title=Iron Connect Android"]
    if not mirror:
        opts += ["--new-display="+resolution,"--start-app="+pkg,"--display-ime-policy=local"]
    opts += ["--audio-dup" if audio else "--no-audio"]
    if fullscreen:opts.append("--fullscreen")
    return opts

def launch(data):
    serial=authorized(data.get("serial"))
    _,exe=binaries()
    cmd=command(exe,serial,data.get("package"),data.get("resolution","1600x900/240"),data.get("audio") is True,data.get("fullscreen") is not False,data.get("mirror") is True)
    proc=subprocess.Popen(cmd,cwd=str(Path(exe).parent),stdin=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NEW_CONSOLE",0))
    try:
        result=proc.wait(timeout=.7)
        raise ValueError(f"scrcpy exited immediately ({result}). Check its console.")
    except subprocess.TimeoutExpired:pass
    return {"ok":True,"pid":proc.pid}

def action(data):
    op=data.get("op")
    if op=="devices":return {"devices":list_devices()}
    if op=="apps":return {"apps":apps(data.get("serial"))}
    if op=="pair":
        address=private_address(data.get("address"))
        code=str(data.get("code",""))
        if not re.fullmatch(r"[0-9]{6}",code):raise ValueError("Enter the six-digit wireless ADB pairing code.")
        # adb accepts code via stdin; do not disclose it on the command line.
        adb,_=binaries()
        result=subprocess.run([adb,"pair",address],input=code+"\n",capture_output=True,text=True,timeout=25,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        if result.returncode or "Successfully paired" not in result.stdout:raise ValueError("ADB pairing failed. Check the pairing port and code.")
        return {"message":"Paired. Connect using the separate address on the main Wireless debugging page."}
    if op=="connect":
        result=adb_command(["connect",private_address(data.get("address"))])
        if "connected to" not in result:raise ValueError(result[:160] or "Connection failed.")
        return {"message":result[:160]}
    if op=="disconnect":
        return {"message":adb_command(["disconnect",private_address(data.get("address"))])[:160]}
    if op=="launch":return launch(data)
    raise ValueError("Unknown desktop action.")
