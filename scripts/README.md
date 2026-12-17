# Scripts: what to run during the demo

Run them from anywhere on the laptop, e.g. `scripts/demo-start.sh`.

## Demo day, in order

1. Turn on the phone hotspot (**Pixel 9 F.G.**) and connect the laptop to it.
2. Switch the robot on. It joins the hotspot and pulls the latest code (about 1 minute).
3. `scripts/demo-start.sh`: starts the broker and the web remote, checks the robot is
   connected, and opens the remote in the browser. It also prints the address for a phone.
4. After the demo: `scripts/robot-shutdown.sh`, wait for the green LED to stop, then cut
   the power. `scripts/demo-stop.sh` stops the broker and the web remote.

## All scripts

| Script | What it does |
|---|---|
| `demo-start.sh` | Start the broker and the web remote (http://localhost:8080), check the robot |
| `demo-stop.sh` | Stop the web remote and the broker |
| `watch.sh` | Watch everything the robot says on MQTT: state, what it heard, answers |
| `send.sh dance` | Send a command: `roam`, `stop`, `spin`, `dance`, `uwu`, `forward`, `back`, `left`, `right` |
| `say.sh "what time is it"` | Make the robot handle a phrase as if it had heard it |
| `robot-logs.sh` | Follow the robot program's log live |
| `robot-ssh.sh` | Open a shell on the robot |
| `robot-restart.sh` | Restart the robot program (quick, no reboot) |
| `robot-reboot.sh` | Reboot the robot cleanly (pulls the latest code from GitHub at boot) |
| `robot-shutdown.sh` | Shut the robot down cleanly, before cutting its power |

The `robot-*` scripts log into the robot over SSH and ask for its password. They find the
robot by its name (`mikuBot.local`); if that fails, give its IP: `ROBOT_IP=10.27.119.180 scripts/robot-logs.sh`.

## If something goes wrong

| Problem | Try |
|---|---|
| Robot says "not connected" | Wait a minute after switching it on. Still not? `scripts/robot-reboot.sh` |
| Robot doesn't react to the remote | `scripts/watch.sh`: if nothing comes from the robot, `scripts/robot-restart.sh` |
| Remote shows "broker: disconnected" | `scripts/demo-start.sh` again (it only starts what isn't running) |
| Robot doesn't understand you | Type it in the remote's "Say something" box instead |
| Something odd | `scripts/robot-logs.sh` shows what the robot is doing and why |
