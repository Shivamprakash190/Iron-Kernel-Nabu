VMAX Alpha 2 app-only profile companion (DIAGNOSTIC; not approved for installation).
Based on V1.3-beta. Requires a separately validated BakaSU/root setup on exact
4.14.180-Iron-VMAX-V4-A2, nabu. No kernel image, CPU/GPU/governor/thermal/charger
or display control.
Normal: no app cleanup.
Gaming: when Android Battery Saver is off and a recognized game is visible,
stop eligible RUNNING background third-party apps once on mode entry.
Saver: takes priority; stop eligible installed third-party apps once on entry;
follow up only on a stable visible-app change (two 15-second observations).
Keep all foreground/visible apps, system packages, active important roles,
root/pen/security/launcher, protected list, input/phone/admin/VPN services.
No app deletion. Force-stop can interrupt downloads, alerts, sync, alarms,
and unsaved work. Reopening a stopped app may be required after normal mode.
Unknown user/foreground/power status makes cleanup fail closed.
No wake locks or repeated gaming cleanup. Off-device tests only.

New: status.sh generates a one-shot read-only health report of profile mode,
Android Battery Saver, reported battery percentage/temperature/status, external
power, Android thermal severity and cleanup counters. It creates no files and
runs no background sampler. Unknown fields remain unknown. After a separately
validated install, root can run sh <module-directory>/status.sh. No FPS or
battery-health prediction. Off-device tests only.
