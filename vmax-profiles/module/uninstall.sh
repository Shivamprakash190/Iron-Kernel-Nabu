#!/system/bin/sh
MODDIR=${0%/*}
STATE=/dev/.iron-v4-profiles
pid=$(cat "$STATE/pid" 2>/dev/null)
case "$pid" in ''|*[!0-9]*) ;; *)
    if [ -r "/proc/$pid/cmdline" ] && tr '\000' ' ' < "/proc/$pid/cmdline" | grep -Fq "$MODDIR/daemon.sh"; then
        kill -TERM "$pid" 2>/dev/null || true
        i=0
        while kill -0 "$pid" 2>/dev/null && [ "$i" -lt 20 ]; do sleep 1; i=$((i+1)); done
    fi
    ;;
esac
