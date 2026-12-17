#!/bin/bash
# Stop the web remote and the broker (the robot keeps running; see robot-shutdown.sh).
source "$(dirname "$0")/lib.sh"

if [ -f "$RUN_DIR/web.pid" ] && kill "$(cat "$RUN_DIR/web.pid")" 2>/dev/null; then
  echo "Web remote stopped."
else
  echo "Web remote was not running."
fi
rm -f "$RUN_DIR/web.pid"
"$ROOT/broker/broker.sh" stop
