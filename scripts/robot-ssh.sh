#!/bin/bash
# Open a shell on the robot (asks for its password).
source "$(dirname "$0")/lib.sh"
need_robot_ip
echo "Robot at $IP"
ssh "$ROBOT_USER@$IP"
