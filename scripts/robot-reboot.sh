#!/bin/bash
# Reboot the robot cleanly. At boot it pulls the latest code from GitHub (about 1 minute).
source "$(dirname "$0")/lib.sh"
on_robot "sudo systemctl reboot"
echo "Rebooting: it's back in about a minute."
