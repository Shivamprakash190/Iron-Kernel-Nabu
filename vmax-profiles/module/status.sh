#!/system/bin/sh
# On-demand VMAX health report. Read only: no hardware, policy, app or file writes.
set -u
if [ "${1:-}" = "--test-mode" ]; then
    [ -n "${IRON_TEST_ROOT:-}" ] || exit 90
    STATE="$IRON_TEST_ROOT/state"
else
    [ "$(id -u)" = 0 ] || { printf '%s\n' 'Root required to read private VMAX status.'; exit 1; }
    [ "$(uname -r)" = "4.14.180-Iron-VMAX-V4-A2" ] || { printf '%s\n' 'Unsupported kernel.'; exit 1; }
    if [ "$(getprop ro.product.device)" != nabu ] && [ "$(getprop ro.product.vendor.device)" != nabu ]; then
        printf '%s\n' 'Unsupported device.'; exit 1
    fi
    STATE=/dev/.iron-v4-profiles
fi
printf '%s\n' '=== IRON VMAX HEALTH ==='
mode=$(cat "$STATE/mode" 2>/dev/null) || mode=unknown
case "$mode" in gaming|saver|normal|passthrough|inactive) ;; *) mode=unknown;; esac
printf 'Profile: %s\n' "$mode"
power=$(settings get global low_power 2>/dev/null) || power=unknown
case "$power" in 1) power=on;; 0) power=off;; *) power=unknown;; esac
printf 'Android Battery Saver: %s\n' "$power"
battery=$(dumpsys battery 2>/dev/null) || battery=
printf '%s\n' "$battery" | awk -F: '
function trim(s) {gsub(/^[[:space:]]+|[[:space:]]+$/, "", s);return s}
{
 k=trim($1); v=trim($2)
 if(k=="level" && v~/^[0-9]+$/) level=v
 if(k=="scale" && v~/^[0-9]+$/) scale=v
 if(k=="temperature" && v~/^-?[0-9]+$/) temp=v
 if(k=="status" && v~/^[0-9]+$/) status=v
 if(k=="AC powered" || k=="USB powered" || k=="Wireless powered" || k=="Dock powered"){
   if(v=="true") connected=1
   if(v=="true" || v=="false") known=1
 }
}
END{
 if(scale+0>0 && level!="" && level+0<=scale+0) printf "Battery: %.0f%%\n",100*level/scale; else print "Battery: unknown"
 if(temp!="" && temp+0>=-500 && temp+0<=1500) printf "Battery temperature: %.1f C\n",temp/10; else print "Battery temperature: unknown"
 print "External power: " (connected?"connected":(known?"not connected":"unknown"))
 s=(status==2?"charging":status==3?"discharging":status==4?"not charging":status==5?"full":"unknown")
 print "Reported battery status: " s
}'
thermal=$(dumpsys thermalservice 2>/dev/null) || thermal=
printf '%s\n' "$thermal" | awk '
/^[[:space:]]*Thermal Status:[[:space:]]*[0-6][[:space:]]*$/ {value=$NF;found=1}
END{
 if(!found){print "Android thermal status: unknown";exit}
 split("none light moderate severe critical emergency shutdown",names," ")
 printf "Android thermal status: %s (%d)\n", names[value+1],value
}'
printf '%s\n' 'Recent cleanup summaries:'
if [ -r "$STATE/status.log" ]; then
    summary=$(grep -E '^[0-9]{2}:[0-9]{2}:[0-9]{2} (mode=(gaming|saver|normal|passthrough)|profile cleanup: scope=[a-z]+ candidates=[0-9]+ protected=[0-9]+ force_stop_ok=[0-9]+ verified_stopped=[0-9]+ failed=[0-9]+ aborted=[0-9]+)$' "$STATE/status.log" | tail -n 5)
    if [ -n "$summary" ]; then printf '%s\n' "$summary"; else printf '%s\n' 'No cleanup summary available.'; fi
else
    printf '%s\n' 'No cleanup summary available.'
fi
printf '%s\n' 'Read-only snapshot; no settings changed. No FPS or battery-health estimate.'
