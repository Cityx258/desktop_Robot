# Shared settings for the scripts in this folder (sourced, not run).

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ROBOT_NAME="${ROBOT_NAME:-mikubot}"           # robot name in robot.conf (MQTT topics)
ROBOT_HOST="${ROBOT_HOST:-mikuBot.local}"     # the Pi's network name
ROBOT_USER="${ROBOT_USER:-mikubot}"
WEB_PORT="${WEB_PORT:-8080}"
RUN_DIR="$ROOT/scripts/.run"                  # pid and log files of the web server

# The Pi's IP. Its name (mikuBot.local) needs avahi; ssh on this laptop can't use
# .local names by itself, so look it up here. Override with ROBOT_IP=1.2.3.4.
robot_ip() {
  if [ -n "$ROBOT_IP" ]; then echo "$ROBOT_IP"; return; fi
  avahi-resolve -4 -n "$ROBOT_HOST" 2>/dev/null | awk '{print $2}'
}

# This laptop's IP on the current network (for the phone URL).
laptop_ip() {
  ip -4 route get 1.1.1.1 2>/dev/null | sed -nE 's/.* src ([0-9.]+).*/\1/p'
}

need_robot_ip() {
  IP=$(robot_ip)
  if [ -z "$IP" ]; then
    echo "Can't find the robot ($ROBOT_HOST). Is it on and on the same Wi-Fi as this laptop?"
    echo "If you know its IP: ROBOT_IP=10.x.x.x $0 $*"
    exit 1
  fi
}

# Run a command on the robot (asks for the robot's password).
on_robot() {
  need_robot_ip
  ssh -t "$ROBOT_USER@$IP" "$@"
}
