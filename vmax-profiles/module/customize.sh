# KernelSU/BakaSU-style module install hooks, run by the manager.
ui_print "Iron V4 VMAX Auto Profiles — Alpha 2 only"
[ "$(uname -r)" = "4.14.180-Iron-VMAX-V4-A2" ] || abort "This module is only for the Iron V4 VMAX Alpha 2."
if [ "$(getprop ro.product.device)" != nabu ] && [ "$(getprop ro.product.vendor.device)" != nabu ]; then
    abort "This module is only for Xiaomi Pad 5 (nabu)."
fi
set_perm "$MODPATH/service.sh" 0 0 0755
set_perm "$MODPATH/daemon.sh" 0 0 0755
set_perm "$MODPATH/uninstall.sh" 0 0 0755
set_perm "$MODPATH/status.sh" 0 0 0755
set_perm "$MODPATH/games.list" 0 0 0644
set_perm "$MODPATH/protect.list" 0 0 0644
ui_print "No kernel flash, no boot image replacement. Reboot to enable automatic profiles."
