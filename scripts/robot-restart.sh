#!/bin/bash
# Restart only the robot program (quick, no reboot, doesn't pull new code).
source "$(dirname "$0")/lib.sh"
on_robot "sudo systemctl restart robot && echo 'Robot program restarted.'"
