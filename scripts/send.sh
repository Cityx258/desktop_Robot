#!/bin/bash
# Send the robot a command:  ./send.sh roam | stop | spin | dance | uwu | forward | back | left | right
source "$(dirname "$0")/lib.sh"
[ -n "$1" ] || { echo "Usage: $0 roam|stop|spin|dance|uwu|forward|back|left|right"; exit 1; }
mosquitto_pub -h localhost -t "robot/$ROBOT_NAME/cmd" -m "$1" && echo "Sent: $1"
