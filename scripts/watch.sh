#!/bin/bash
# Watch everything the robot and the lamp say on MQTT (Ctrl+C to stop).
source "$(dirname "$0")/lib.sh"
mosquitto_sub -h localhost -v -t "robot/$ROBOT_NAME/#" -t "home/#"
