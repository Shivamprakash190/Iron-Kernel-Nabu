from pathlib import Path
import os, subprocess, tempfile
script=Path(__file__).resolve().parent/'module/status.sh'
with tempfile.TemporaryDirectory() as d:
    root=Path(d); (root/'state').mkdir(); (root/'bin').mkdir()
    def mock(name,contents):
        p=root/'bin'/name;p.write_text('#!/bin/sh\n'+contents+'\n');p.chmod(0o755)
    mock('settings','echo 1')
    mock('dumpsys',"""case "$1" in
  battery) printf 'AC powered: false\\nUSB powered: true\\nWireless powered: false\\nlevel: 75\\nscale: 100\\ntemperature: 325\\nstatus: 2\\n';;
  thermalservice) printf 'Thermal Status: 2\\n';;
  *) exit 1;;
esac""")
    (root/'state/mode').write_text('gaming\n')
    (root/'state/status.log').write_text('10:00:00 mode=gaming\n10:00:01 profile cleanup: scope=game candidates=5 protected=3 force_stop_ok=2 verified_stopped=2 failed=0 aborted=0\n10:00:02 force-stop failed: com.private.app\n')
    env={**os.environ,'IRON_TEST_ROOT':d,'PATH':str(root/'bin')+':'+os.environ['PATH']}
    def snapshot(): return {str(p):p.read_bytes() for p in root.rglob('*') if p.is_file()}
    def execute():
        before=snapshot()
        output=subprocess.check_output(['sh',str(script),'--test-mode'],env=env,text=True)
        assert before==snapshot(),'status report must not modify files'
        return output
    out=execute()
    for expected in ('Profile: gaming','Android Battery Saver: on','Battery: 75%','Battery temperature: 32.5 C','External power: connected','Reported battery status: charging','Android thermal status: moderate (2)','force_stop_ok=2'):
        assert expected in out,(expected,out)
    assert 'com.private.app' not in out
    mock('dumpsys','exit 1');mock('settings','echo null')
    (root/'state/mode').unlink()
    out=execute()
    for expected in ('Profile: unknown','Android Battery Saver: unknown','Battery: unknown','Battery temperature: unknown','External power: unknown','Reported battery status: unknown','Android thermal status: unknown'):
        assert expected in out,(expected,out)
    print('PASS: read-only health snapshot, unknown handling, cleanup summary privacy, zero file changes')
