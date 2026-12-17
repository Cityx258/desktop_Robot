#!/bin/bash
# Shut the robot down cleanly. Wait for its green LED to stop blinking before cutting the power.
source "$(dirname "$0")/lib.sh"
on_robot "sudo shutdown now"
echo "Shutting down: cut the power once the green LED has stopped blinking."
