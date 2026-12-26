from pathlib import Path
import os, tempfile, subprocess
module=Path(__file__).resolve().parent/'module'
daemon=module/'daemon.sh'
with tempfile.TemporaryDirectory(prefix='vmax-test-') as root:
    r=Path(root); b=r/'bin'; b.mkdir()
    def mock(name,body):
        f=b/name; f.write_text('#!/bin/sh\n'+body+'\n'); f.chmod(0o755)
    def setval(name,value): (r/name).write_text(value+'\n')
    mock('settings', '''case "$*" in
      'get global low_power') cat "$IRON_TEST_ROOT/power";;
      *default_input_method*|*enabled_input_methods*) echo com.keyboard.keep/.Ime;;
      *enabled_accessibility_services*) echo com.access.keep/.Service;;
      *enabled_notification_listeners*) echo null;;
      *) echo null;;
    esac''')
    mock('am', '''case "$1" in
      get-current-user) cat "$IRON_TEST_ROOT/user";;
      force-stop) [ "$2" = --user ] && [ "$3" = 0 ] || exit 7
        printf '%s\\n' "$4" >> "$IRON_TEST_ROOT/stopped";;
      *) exit 8;;
    esac''')
    mock('cmd','exit 1')
    mock('pm', '''printf '%s\\n' package:com.pubg.imobile package:com.social.background package:com.dormant.app package:com.keyboard.keep package:com.vpn.keep package:com.access.keep package:com.multiwindow.keep package:com.android.systemui package:com.ironfist.pen package:com.notes.active''')
    mock('ps', '''printf 'USER NAME\\nu0_a123 com.pubg.imobile\\nu0_a124 com.social.background\\nu0_a125 com.vpn.keep\\nu0_a126 com.keyboard.keep\\nu0_a127 com.multiwindow.keep\\nu0_a129 com.access.keep\\nu0_a130 com.android.systemui\\nu0_a131 com.ironfist.pen\\nu0_a132 com.notes.active\\nu10_a123 com.other.user\\n' ''')
    mock('dumpsys', '''case "$1:$2" in
      activity:activities) cat "$IRON_TEST_ROOT/activities";;
      package:com.vpn.keep) echo android.permission.BIND_VPN_SERVICE;;
      package:com.access.keep) echo android.permission.BIND_ACCESSIBILITY_SERVICE;;
      package:*) printf 'Package [%s]\\n' "$2";;
      *) exit 9;;
    esac''')
    env={**os.environ,'IRON_TEST_ROOT':root,'PATH':str(b)+':'+os.environ['PATH']}
    def run(*args,ok=True,input=None):
        c=subprocess.run(['sh',str(daemon),'--test-mode',*args],env=env,text=True,input=input,capture_output=True)
        assert (c.returncode==0)==ok,(args,c.returncode,c.stdout,c.stderr)
        return c.stdout.strip()
    def stops():
        f=r/'stopped'; data=f.read_text().splitlines() if f.exists() else []
        if f.exists(): f.unlink()
        return set(data)
    game='topResumedActivity=ActivityRecord{abc u0 com.pubg.imobile/.Main t1}\n mResumedActivity: ActivityRecord{def u0 com.multiwindow.keep/.Main t2}'
    notes='topResumedActivity=ActivityRecord{abc u0 com.notes.active/.Main t1}\n mResumedActivity: ActivityRecord{def u0 com.multiwindow.keep/.Main t2}'
    setval('user','0');setval('power','0');setval('activities',game)
    assert run('detect',input=game+'\n')=='gaming'
    run('gaming')
    assert stops()=={'com.social.background','com.notes.active'},'gaming must stop running eligible apps only'
    run('normal')
    assert not stops()
    setval('power','1')
    run('saver')
    assert stops()=={'com.social.background','com.dormant.app','com.notes.active'},'saver entry includes dormant eligible apps'
    setval('activities',notes)
    run('follow','com.pubg.imobile')
    assert stops()=={'com.pubg.imobile','com.social.background'},'follow stops former and running apps only'
    # Stable visible set: first observation cannot stop apps; second can.
    setval('activities','topResumedActivity=ActivityRecord{abc u0 com.notes.active/.Main t1}')
    run('track','com.pubg.imobile',input='com.notes.active\n')
    assert not stops()
    run('track','com.pubg.imobile',input='com.notes.active\ncom.notes.active\n')
    assert stops()=={'com.pubg.imobile','com.social.background','com.multiwindow.keep'}
    setval('power','0');run('game-cleanup',ok=False);assert not stops()
    setval('power','1');setval('activities','');run('cleanup',ok=False);assert not stops()
    setval('activities',game);setval('user','unknown');run('cleanup',ok=False);assert not stops()
    forbidden=['/sys/','scaling_governor','scaling_min_freq','scaling_max_freq','devfreq','thermal_zone','setprop','pm uninstall','pm clear']
    text=daemon.read_text()
    assert not any(word in text for word in forbidden)
    print('PASS: gaming cleanup, normal passthrough, saver entry/follow, visible apps, active roles, third-party scope, unknown-state refusal, zero hardware writes')

# Exact candidate binding: no stale A1 target or wildcard kernel acceptance.
release='4.14.180-VMAX-V4-A3'
for filename in ('daemon.sh','customize.sh','status.sh'):
    content=(module/filename).read_text()
    assert '[ "$(uname -r)" = "'+release+'" ]' in content, filename
    assert '4.14.180-Iron-VMAX-V4-A1' not in content, filename
    assert '4.14.180-Iron-VMAX-V4-A2' not in content, filename
print('PASS: install, runtime and status gates target exact Alpha 3 release')

# Run the independently mocked, read-only status feature checks.
import sys
subprocess.run([sys.executable,str(Path(__file__).resolve().parent/'test_status.py')],check=True)
