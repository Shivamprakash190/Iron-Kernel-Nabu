#!/system/bin/sh
# VMAX app-only profiles. No hardware controls or game input modifications.
umask 077
MODDIR=${0%/*}
if [ "${1:-}" = "--test-mode" ]; then
    [ -n "${IRON_TEST_ROOT:-}" ] || exit 90
    STATE="$IRON_TEST_ROOT/state"
    TEST=1
else
    STATE=/dev/.iron-v4-profiles
    TEST=0
fi
mkdir -p "$STATE" || exit 1
LOG="$STATE/status.log"
# Bounded root-only diagnostic log with force-stop outcomes.
log() {
    if [ -f "$LOG" ] && [ "$(wc -c < "$LOG")" -ge 32768 ]; then : > "$LOG"; fi
    printf '%s %s\n' "$(date '+%H:%M:%S')" "$*" >> "$LOG"
}
number() { case "$1" in ''|*[!0-9]*) return 1;; esac; return 0; }
readval() { cat "$1" 2>/dev/null; }
# No hardware writes: only mode state and eligible third-party app cleanup.
apply_mode() {
    requested="$1"
    case "$requested" in
        gaming) stop_background_apps game || return 1;;
        saver) stop_background_apps entry || return 1;;
        normal|passthrough) ;;
        *) return 1;;
    esac
    printf '%s\n' "$requested" > "$STATE/mode"
    log "mode=$requested"
}
front_pkg() {
    dumpsys activity activities 2>/dev/null | awk '
      /topResumedActivity/ && !top {for(i=1;i<=NF;i++) if($i ~ /^u[0-9]+$/ && $(i+1) ~ /^[A-Za-z0-9_.]+\//){split($(i+1),a,"/");top=a[1];break}}
      /mResumedActivity/ && !res {for(i=1;i<=NF;i++) if($i ~ /^u[0-9]+$/ && $(i+1) ~ /^[A-Za-z0-9_.]+\//){split($(i+1),a,"/");res=a[1];break}}
      END{if(top)print top;else if(res)print res}'
}
# Extract the user's important role holders and service packages.
role_protected() {
    ruser="$1"
    {
        settings --user "$ruser" get secure default_input_method
        settings --user "$ruser" get secure enabled_input_methods
        settings --user "$ruser" get secure enabled_accessibility_services
        settings --user "$ruser" get secure enabled_notification_listeners
        settings --user "$ruser" get secure always_on_vpn_app
        settings --user "$ruser" get secure assistant
        cmd package resolve-activity --brief --user "$ruser" -a android.intent.action.MAIN -c android.intent.category.HOME
        cmd role holders --user "$ruser" android.app.role.DIALER
        cmd role holders --user "$ruser" android.app.role.SMS
    } 2>/dev/null | tr ':; ' '\n\n\n' | sed -nE 's@^([A-Za-z0-9_.]+)(/[^[:space:]]*)?$@\1@p'
}
visible_packages() {
    dumpsys activity activities 2>/dev/null | awk '
      /(topResumedActivity|mResumedActivity|ResumedActivity)/ {
        for(i=1;i<=NF;i++) if($i ~ /^u[0-9]+$/ && $(i+1) ~ /^[A-Za-z0-9_.]+\//){split($(i+1),a,"/");print a[1];break}}
      /ActivityRecord\{/ {last="";for(i=1;i<=NF;i++) if($i ~ /^u[0-9]+$/ && $(i+1) ~ /^[A-Za-z0-9_.]+\//){split($(i+1),a,"/");last=a[1];break}}
      /mVisibleRequested=true|mVisible=true/ && last {print last}'
}
# Fail closed if the framework state is unknown or the active profile changed.
cleanup_allowed() {
    case "$1" in
        entry|follow) [ "$(settings get global low_power 2>/dev/null)" = 1 ];;
        game) [ "$(settings get global low_power 2>/dev/null)" = 0 ] &&
            [ "$(mode_for_candidates "$(dumpsys activity activities 2>/dev/null | game_candidates)")" = gaming ];;
        *) return 1;;
    esac
}
stop_background_apps() {
    scope=${1:-entry}
    former=${2:-}
    case "$scope" in entry|follow|game) ;; *) return 1;; esac
    cur_user=$(am get-current-user 2>/dev/null)
    number "$cur_user" || { log "cleanup skipped: user unknown"; return 1; }
    cleanup_allowed "$scope" || { log "cleanup skipped: profile inactive"; return 1; }
    front=$(front_pkg)
    [ -n "$front" ] || { log "cleanup skipped: foreground unknown"; return 1; }
    listed=$(pm list packages -3 --user "$cur_user" 2>/dev/null) || { log "cleanup skipped: package query failed"; return 1; }
    printf '%s\n' "$listed" | sed -n 's/^package://p' | sort -u > "$STATE/third_party"
    { printf '%s\n' "$front"; dumpsys activity activities 2>/dev/null | game_candidates; visible_packages; role_protected "$cur_user"; cat "$MODDIR/protect.list"; } > "$STATE/protected"
    # If role settings cannot be read, conservatively retain all declared accessibility
    # and notification-listener services rather than interrupt an essential enabled role.
    roles_known=1
    for setting in enabled_accessibility_services enabled_notification_listeners; do
        role_value=$(settings --user "$cur_user" get secure "$setting" 2>/dev/null) || roles_known=0
        [ -n "$role_value" ] || roles_known=0
    done
    if [ "$scope" = follow ] || [ "$scope" = game ]; then
        # Only recheck apps that are running now, or were in the previous visible set.
        # This avoids a repeated full package sweep and never repeatedly stops a dormant app.
        { printf '%s\n' "$former"; ps -A -o USER,NAME 2>/dev/null | awk -v u="$cur_user" '$1 ~ ("^u"u"_a[0-9]+$"){split($2,a,":");print a[1]}'; } | sort -u > "$STATE/follow_targets"
    fi
    count=0; protected_count=0; verified=0; failed=0; total=0; aborted=0
    while IFS= read -r bg; do
        case "$bg" in ''|*[!A-Za-z0-9_.]*) continue;; esac
        if [ "$scope" != entry ] && ! grep -Fxq "$bg" "$STATE/follow_targets"; then continue; fi
        total=$((total+1))
        if grep -Fxq "$bg" "$STATE/protected"; then
            protected_count=$((protected_count+1)); log "profile kept: $bg (visible, active role or allowlist)"; continue
        fi
        case "$bg" in
            *kernelsu*|*KernelSU*|*sukisu*|*SukiSU*|*bakasu*|*BakaSU*|*magisk*|*launcher*|com.ironfist.pen|moe.shizuku.privileged.api|com.google.android.verifier|com.google.android.contactkeys|android.autoinstalls.config.*)
                protected_count=$((protected_count+1)); log "profile kept: $bg (navigation, root, pen or security)"; continue;;
        esac
        # A declared VPN/admin/telecom/input service remains protected even if the
        # framework does not expose its active-role state. Inactive accessibility
        # and notification-listener capability alone is not an exemption.
        info=$(dumpsys package "$bg" 2>/dev/null) || { protected_count=$((protected_count+1)); log "profile kept: $bg (package state unknown)"; continue; }
        [ -n "$info" ] || { protected_count=$((protected_count+1)); log "profile kept: $bg (package state unknown)"; continue; }
        if printf '%s\n' "$info" | grep -Eq 'BIND_(VPN_SERVICE|INPUT_METHOD|DEVICE_ADMIN|IN_CALL_SERVICE|TELECOM_CONNECTION_SERVICE)|android.permission.MANAGE_DEVICE_ADMINS'; then
            protected_count=$((protected_count+1)); log "profile kept: $bg (critical service)"; continue
        fi
        if [ "$roles_known" = 0 ] && printf '%s\n' "$info" | grep -Eq 'BIND_(ACCESSIBILITY_SERVICE|NOTIFICATION_LISTENER_SERVICE)'; then
            protected_count=$((protected_count+1)); log "profile kept: $bg (role state unknown)"; continue
        fi
        # Revalidate Saver, the active Android user, and the actual visible set
        # immediately before each force-stop. Never touch another user or system packages.
        cleanup_allowed "$scope" || { log "cleanup aborted: mode changed"; aborted=1; break; }
        [ "$(am get-current-user 2>/dev/null)" = "$cur_user" ] || { log "cleanup aborted: user changed"; aborted=1; break; }
        live=$(front_pkg)
        [ -n "$live" ] || { log "cleanup aborted: foreground unknown"; aborted=1; break; }
        if [ "$bg" = "$live" ] || visible_packages | grep -Fxq "$bg"; then
            protected_count=$((protected_count+1)); log "profile kept: $bg (currently visible)"; continue
        fi
        if role_protected "$cur_user" | grep -Fxq "$bg"; then
            protected_count=$((protected_count+1)); continue
        fi
        if am force-stop --user "$cur_user" "$bg" >/dev/null 2>&1; then
            count=$((count+1))
            if dumpsys package "$bg" 2>/dev/null | awk -v user="$cur_user" '$1=="User" && $2==user":" && /stopped=true/ {found=1} END {exit !found}'; then
                verified=$((verified+1))
            fi
        else
            failed=$((failed+1)); log "force-stop failed: $bg"
        fi
    done < "$STATE/third_party"
    rm -f "$STATE/third_party" "$STATE/protected" "$STATE/follow_targets"
    log "profile cleanup: scope=$scope candidates=$total protected=$protected_count force_stop_ok=$count verified_stopped=$verified failed=$failed aborted=$aborted"
    [ "$aborted" = 0 ]
}

is_game() {
    pkg="$1"
    case "$pkg" in ''|*[!A-Za-z0-9_.]*) return 1;; esac
    # Explicit BGMI and popular-game names first; Android-declared game category when available.
    grep -Fxq "$pkg" "$MODDIR/games.list" 2>/dev/null && return 0
    dumpsys package "$pkg" 2>/dev/null | grep -Eq '^[[:space:]]*(category|appCategory)=(0|GAME)([[:space:]]|$)|(^|[[:space:]])IS_GAME([[:space:]]|$)'
}
# One ActivityTaskManager snapshot per poll. Multi-window may have a top-resumed
# Termux activity and a second resumed/actually visible game activity.
game_candidates() {
    awk '
      function activity_key( i, a) {
        for(i=1;i<NF;i++) {
          if($i ~ /^u[0-9]+$/ && $(i+1) ~ /^[A-Za-z0-9_.]+\//) {
            split($(i+1),a,"/"); return $i "|" a[1]
          }
        }
        return ""
      }
      /topResumedActivity/ {
        k=activity_key(); if(k!=""){top=k; visible[k]=1}; last=""; next
      }
      /(mResumedActivity|ResumedActivity)[=:]/ {
        k=activity_key(); if(k!=""){if(res=="")res=k; visible[k]=1}; last=""; next
      }
      /^[[:space:]]*\*.*Task(Fragment)?\{/ {last=""}
      /^[[:space:]]*(\* Hist #[0-9]+:[[:space:]]*)?ActivityRecord\{/ {
        last=activity_key()
      }
      /mVisibleRequested=true|mVisible=true/ && last!="" {visible[last]=1}
      END {
        focus=(top!=""?top:res)
        if(focus=="") exit
        split(focus,parts,"|"); user=parts[1]; print parts[2]
        for(k in visible) {
          split(k,parts,"|")
          if(k!=focus && parts[1]==user) print parts[2]
        }
      }' | sort -u
}
mode_for_candidates() {
    [ -n "$1" ] || { printf '%s\n' passthrough; return; }
    for candidate in $1; do
        if is_game "$candidate"; then printf '%s\n' gaming; return; fi
    done
    printf '%s\n' normal
}
# Stable visible-set transitions rather than a repeated aggressive kill loop.
saver_reset_tracking() { saver_committed=; saver_observed=; saver_streak=0; }
saver_tick() {
    now_visible="$1"
    [ -n "$now_visible" ] || { saver_observed=; saver_streak=0; return 0; }
    if [ "$now_visible" = "$saver_committed" ]; then saver_observed=; saver_streak=0; return 0; fi
    if [ "$now_visible" != "$saver_observed" ]; then saver_observed="$now_visible"; saver_streak=1; return 0; fi
    saver_streak=$((saver_streak+1))
    [ "$saver_streak" -ge 2 ] || return 0
    # Revalidate a fresh snapshot before stopping anything. A quick app switch is not a stable transition.
    fresh=$(dumpsys activity activities 2>/dev/null | game_candidates)
    [ "$fresh" = "$now_visible" ] || { saver_observed=; saver_streak=0; return 0; }
    if [ -z "$saver_committed" ]; then
        stop_background_apps entry || return 0
    else
        stop_background_apps follow "$saver_committed" || return 0
    fi
    saver_committed="$now_visible"
    saver_observed=; saver_streak=0
}
if [ "$TEST" -eq 1 ]; then
    case "$2" in game-cleanup) stop_background_apps game;; cleanup) stop_background_apps entry;; follow) stop_background_apps follow "${3:-}";; detect) mode_for_candidates "$(game_candidates)";; track)
        saver_reset_tracking
        saver_committed=${3:-}
        while IFS= read -r simulated; do saver_tick "$simulated"; done
        ;; *) apply_mode "$2";; esac
    exit $?
fi
# Exact release and Nabu runtime gate; V1/V2.1 remain untouched.
[ "$(id -u)" = 0 ] || exit 1
[ "$(uname -r)" = "4.14.180-Iron-VMAX-V4-A2" ] || { log "unsupported kernel; inactive"; exit 1; }
device=$(getprop ro.product.device)
vendor_device=$(getprop ro.product.vendor.device)
[ "$device" = nabu ] || [ "$vendor_device" = nabu ] || { log "unsupported device; inactive"; exit 1; }
# Single controller process. Prevent duplicate polling and conflicting writes.
if [ -r "$STATE/pid" ]; then
    other=$(readval "$STATE/pid")
    if number "$other" && kill -0 "$other" 2>/dev/null && tr '\000' ' ' < "/proc/$other/cmdline" | grep -Fq "$MODDIR/daemon.sh"; then exit 0; fi
fi
printf '%s\n' "$$" > "$STATE/pid"
cleanup() { printf 'inactive\n' > "$STATE/mode"; rm -f "$STATE/pid"; }
trap 'exit 0' TERM INT HUP
trap cleanup EXIT
while [ "$(getprop sys.boot_completed)" != 1 ]; do sleep 5; done
mode=unknown
last_candidates=
last_detected=passthrough
saver_reset_tracking
fails=0
while [ ! -e "$MODDIR/disable" ] && [ ! -e "$MODDIR/remove" ]; do
    low_power=$(settings get global low_power 2>/dev/null)
    case "$low_power" in
        1) requested=saver; fails=0; last_candidates=; last_detected=passthrough;;
        0)
            fails=0
            candidates=$(dumpsys activity activities 2>/dev/null | game_candidates)
            if [ "$candidates" != "$last_candidates" ]; then
                last_candidates="$candidates"
                last_detected=$(mode_for_candidates "$candidates")
            fi
            requested="$last_detected"
            ;;
        *)
            fails=$((fails+1))
            if [ "$fails" -ge 3 ]; then requested=passthrough; else sleep 10; continue; fi
            ;;
    esac
    if [ "$mode" != "$requested" ]; then
        entry_visible=
        if [ "$requested" = saver ]; then entry_visible=$(dumpsys activity activities 2>/dev/null | game_candidates); fi
        if apply_mode "$requested"; then
            mode="$requested"
            saver_reset_tracking
            if [ "$mode" = saver ]; then saver_committed="$entry_visible"; fi
        fi
    elif [ "$mode" = saver ] && [ "$low_power" = 1 ]; then
        saver_tick "$(dumpsys activity activities 2>/dev/null | game_candidates)"
    fi
    # No wake locks or alarms. Saver follow-up is debounced and never a blind kill loop.
    case "$mode" in gaming|saver) sleep 15;; *) sleep 10;; esac
done
