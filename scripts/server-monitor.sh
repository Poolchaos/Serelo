#!/usr/bin/env bash
# =============================================================================
# Serelo Production Server Resource Monitor
# =============================================================================
# Monitors memory and disk usage on the production server and sends email
# alerts when thresholds are exceeded.
#
# INSTALLATION:
#   sudo cp scripts/server-monitor.sh /usr/local/bin/serelo-monitor.sh
#   sudo chmod +x /usr/local/bin/serelo-monitor.sh
#
# ADD TO CRON (runs every 15 minutes):
#   (crontab -l 2>/dev/null; echo "*/15 * * * * /usr/local/bin/serelo-monitor.sh") | crontab -
#
# REQUIRES: mailutils (sudo apt-get install -y mailutils) or msmtp for SMTP relay
# =============================================================================

set -euo pipefail

# --------------- Configuration -----------------------------------------------
ALERT_EMAIL="admin@serelo.co.za"          # Email address to receive alerts
MEMORY_THRESHOLD=80                        # Alert if memory usage % exceeds this
DISK_THRESHOLD=85                          # Alert if disk usage % exceeds this
COOLDOWN_DIR="/tmp/serelo-monitor-locks"   # Directory for cooldown state files
COOLDOWN_SECONDS=3600                      # Minimum seconds between repeat alerts (1 hour)
HOSTNAME_LABEL="serelo-prod (165.73.87.59)"
# --------------- End Configuration -------------------------------------------

mkdir -p "$COOLDOWN_DIR"

# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------

cooldown_active() {
    local key="$1"
    local lock_file="$COOLDOWN_DIR/${key}.lock"
    if [[ -f "$lock_file" ]]; then
        local last_alert
        last_alert=$(cat "$lock_file")
        local now
        now=$(date +%s)
        if (( now - last_alert < COOLDOWN_SECONDS )); then
            return 0  # cooldown IS active → don't alert again
        fi
    fi
    return 1  # cooldown not active → OK to alert
}

set_cooldown() {
    local key="$1"
    date +%s > "$COOLDOWN_DIR/${key}.lock"
}

send_alert() {
    local subject="$1"
    local body="$2"
    echo "$body" | mail -s "$subject" "$ALERT_EMAIL" 2>/dev/null \
        || echo "[serelo-monitor] WARN: mail command failed. Install mailutils." >&2
}

# -----------------------------------------------------------------------------
# Memory Check
# -----------------------------------------------------------------------------

check_memory() {
    # free -m outputs: total, used, free, shared, buff/cache, available
    local total used available pct

    total=$(free -m | awk '/^Mem:/ {print $2}')
    available=$(free -m | awk '/^Mem:/ {print $7}')
    used=$(( total - available ))
    pct=$(( used * 100 / total ))

    echo "[serelo-monitor] Memory: ${used}MB / ${total}MB (${pct}%)"

    if (( pct >= MEMORY_THRESHOLD )); then
        if ! cooldown_active "memory"; then
            local subject="⚠️ HIGH MEMORY ALERT — ${HOSTNAME_LABEL} (${pct}% used)"
            local body
            body=$(cat <<EOF
[Serelo Production Server — Resource Alert]

Host       : ${HOSTNAME_LABEL}
Alert Type : HIGH MEMORY USAGE
Threshold  : ${MEMORY_THRESHOLD}%
Current    : ${pct}% (${used}MB used / ${total}MB total, ${available}MB available)
Time       : $(date)

--- Memory Detail ---
$(free -h)

--- Top Memory-Consuming Processes ---
$(ps aux --sort=-%mem | head -15)

--- Docker Container Memory Usage ---
$(docker stats --no-stream --format "table {{.Name}}\t{{.MemUsage}}\t{{.MemPerc}}" 2>/dev/null || echo "docker stats unavailable")

ACTION REQUIRED: Consider running 'docker system prune -f' or restarting unused containers.
EOF
)
            send_alert "$subject" "$body"
            set_cooldown "memory"
            echo "[serelo-monitor] ALERT sent: memory at ${pct}%"
        else
            echo "[serelo-monitor] Memory alert suppressed (cooldown active)"
        fi
    fi
}

# -----------------------------------------------------------------------------
# Disk Check (checks all mounted filesystems)
# -----------------------------------------------------------------------------

check_disk() {
    local alerted=false

    while IFS= read -r line; do
        local pct_raw mount pct
        pct_raw=$(echo "$line" | awk '{print $5}')
        mount=$(echo "$line" | awk '{print $6}')
        pct="${pct_raw/\%/}"  # strip the % sign

        # Skip pseudo/overlay filesystems
        if [[ "$mount" == /proc* ]] || [[ "$mount" == /sys* ]] || [[ "$mount" == /dev* ]] || [[ "$mount" == /run* ]]; then
            continue
        fi

        echo "[serelo-monitor] Disk ${mount}: ${pct}%"

        if (( pct >= DISK_THRESHOLD )); then
            local cooldown_key="disk_${mount//\//_}"
            if ! cooldown_active "$cooldown_key"; then
                local subject="⚠️ HIGH DISK ALERT — ${HOSTNAME_LABEL} ${mount} (${pct}% full)"
                local body
                body=$(cat <<EOF
[Serelo Production Server — Resource Alert]

Host       : ${HOSTNAME_LABEL}
Alert Type : HIGH DISK USAGE
Mount      : ${mount}
Threshold  : ${DISK_THRESHOLD}%
Current    : ${pct}%
Time       : $(date)

--- Disk Detail ---
$(df -h)

--- Largest Directories (top 10) ---
$(du -sh ${mount}/* 2>/dev/null | sort -rh | head -10 || echo "du unavailable")

--- Docker Disk Usage ---
$(docker system df 2>/dev/null || echo "docker system df unavailable")

ACTION REQUIRED: Consider running 'docker system prune -a -f' to reclaim Docker space.
EOF
)
                send_alert "$subject" "$body"
                set_cooldown "$cooldown_key"
                echo "[serelo-monitor] ALERT sent: disk ${mount} at ${pct}%"
                alerted=true
            else
                echo "[serelo-monitor] Disk alert for ${mount} suppressed (cooldown active)"
            fi
        fi
    done < <(df --output=pcent,target 2>/dev/null | tail -n +2 || df | tail -n +2)
}

# -----------------------------------------------------------------------------
# Swap Check (bonus: alert if swap > 70% — indicates memory pressure before OOM)
# -----------------------------------------------------------------------------

check_swap() {
    local total used pct
    total=$(free -m | awk '/^Swap:/ {print $2}')
    used=$(free -m | awk '/^Swap:/ {print $3}')

    if (( total == 0 )); then
        echo "[serelo-monitor] Swap: not configured"
        return
    fi

    pct=$(( used * 100 / total ))
    echo "[serelo-monitor] Swap: ${used}MB / ${total}MB (${pct}%)"

    if (( pct >= 70 )); then
        if ! cooldown_active "swap"; then
            local subject="⚠️ HIGH SWAP ALERT — ${HOSTNAME_LABEL} (${pct}% swap used)"
            local body
            body=$(cat <<EOF
[Serelo Production Server — Resource Alert]

Host       : ${HOSTNAME_LABEL}
Alert Type : HIGH SWAP USAGE (memory pressure warning)
Threshold  : 70%
Current    : ${pct}% (${used}MB used / ${total}MB total)
Time       : $(date)

HIGH SWAP USAGE means the system is under memory pressure and may be approaching OOM.

--- Memory + Swap Detail ---
$(free -h)

--- Top Memory-Consuming Processes ---
$(ps aux --sort=-%mem | head -15)

--- Docker Container Memory Usage ---
$(docker stats --no-stream --format "table {{.Name}}\t{{.MemUsage}}\t{{.MemPerc}}" 2>/dev/null || echo "docker stats unavailable")

ACTION REQUIRED: Investigate memory usage immediately. Previous OOM crash was caused by Docker image accumulation.
Run: docker system prune -f
EOF
)
            send_alert "$subject" "$body"
            set_cooldown "swap"
            echo "[serelo-monitor] ALERT sent: swap at ${pct}%"
        else
            echo "[serelo-monitor] Swap alert suppressed (cooldown active)"
        fi
    fi
}

# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------

echo "[serelo-monitor] === Starting resource check at $(date) ==="
check_memory
check_swap
check_disk
echo "[serelo-monitor] === Check complete ==="
