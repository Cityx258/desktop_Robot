#!/bin/bash
# Follow the robot program's log live (Ctrl+C to stop).
source "$(dirname "$0")/lib.sh"
on_robot "sudo journalctl -u robot -f -n 30 -o cat"
