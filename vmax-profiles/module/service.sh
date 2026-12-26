#!/system/bin/sh
MODDIR=${0%/*}
# Late-start service: wait for Android boot in the daemon, not in the module manager.
sh "$MODDIR/daemon.sh" >/dev/null 2>&1 &
