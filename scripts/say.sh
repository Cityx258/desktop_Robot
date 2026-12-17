#!/bin/bash
# Make the robot handle a phrase as if it had heard it:  ./say.sh "what time is it"
source "$(dirname "$0")/lib.sh"
[ -n "$1" ] || { echo "Usage: $0 \"what is a comet\""; exit 1; }
mosquitto_pub -h localhost -t "robot/$ROBOT_NAME/say" -m "$*" && echo "Said: $*"
