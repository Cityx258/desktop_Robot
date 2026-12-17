#!/bin/bash
# Start everything for the demo: the MQTT broker and the web remote, then check the robot.
source "$(dirname "$0")/lib.sh"

echo "== Broker"
"$ROOT/broker/broker.sh" start || exit 1

echo "== Web remote"
mkdir -p "$RUN_DIR"
if [ -f "$RUN_DIR/web.pid" ] && kill -0 "$(cat "$RUN_DIR/web.pid")" 2>/dev/null; then
  echo "Already running."
else
  nohup python3 -m http.server "$WEB_PORT" -d "$ROOT/web" >"$RUN_DIR/web.log" 2>&1 &
  echo $! >"$RUN_DIR/web.pid"
  sleep 1
  kill -0 "$(cat "$RUN_DIR/web.pid")" 2>/dev/null || { echo "Web server failed:"; tail -3 "$RUN_DIR/web.log"; exit 1; }
  echo "Started."
fi

echo "== Robot"
# A freshly started broker knows nothing yet: wait for the robot to (re)connect and say
# it's online. It retries every few seconds; after switching it on it takes about a minute.
WAIT=60
printf "Waiting for the robot (up to %ss)" "$WAIT"
STATUS=""
for ((t = 0; t < WAIT; t += 3)); do
  STATUS=$(mosquitto_sub -h localhost -t "robot/$ROBOT_NAME/status" -C 1 -W 3 2>/dev/null)
  [ "$STATUS" = online ] && break
  printf "."
done
echo
if [ "$STATUS" = online ]; then
  echo "Online and connected to the broker."
else
  echo "Not connected yet. Is it switched on, on the hotspot? Run this script again in a minute"
  echo "(it only starts what isn't running), or watch the remote: it shows 'robot: online'."
fi

echo
echo "Remote on this laptop:  http://localhost:$WEB_PORT"
echo "Remote on a phone:      http://$(laptop_ip):$WEB_PORT   (same Wi-Fi)"
xdg-open "http://localhost:$WEB_PORT" >/dev/null 2>&1 &
