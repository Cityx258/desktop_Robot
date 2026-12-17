# Hand-off: where the robot stands (Dec 17, 2026)

Notes for picking the work up on another computer. The setup guide is `README.md`; pins and
hardware limits are in `docs/RobotProjectInfo.md` and `pi/robot/config.py`.

## Robot state

The Pi is now mounted in the chassis and sealed up. Everything below was checked on the robot
after mounting, unless marked otherwise.

| Part | State |
|---|---|
| Pi Zero 2 W | Works. No low-voltage warnings. On the home Wi-Fi at `192.168.2.60` (`mikuBot.local`), user `mikubot` |
| Code on the Pi | `~/desktop_Robot` is a clone of this repo. `robot-update.service` runs `git pull` at every boot, before `robot.service` starts the robot |
| Motors (DRV8833) | Re-soldered. Both drive forward with `INVERT_RIGHT = True`. Left/right sides not checked yet |
| OLED (SH1106 driver, `0x3c`) | Works, face shows, no write errors after re-soldering |
| ReSpeaker HAT (mic, button, LEDs) | Detected (`wm8960-soundcard`, `UU` at `0x1a`) |
| TCRT5000 edge sensor | GPIO22 (pin 15), 3.3 V (pin 17), GND (pin 25). Works. HIGH = no table (`EDGE_LEVEL = 1`) |
| HC-SR04 ultrasonic | 5 V (pin 2), GND (pin 30), TRIG GPIO23 (pin 16), ECHO GPIO24 (pin 18) through a 1 kΩ / 2 kΩ divider. Measures 3–150 cm correctly. **Not used by the code yet** |
| UPS-Lite battery gauge (`0x36`) | Not detected: its I²C spring contacts under pins 3 and 5 don't touch. Without it there is no low-battery stop or clean shutdown |
| Speaker | `espeak-ng` isn't installed on the Pi: run `./setup_pi.sh` again for spoken answers |
| MQTT broker | Runs on the desktop PC (`192.168.2.202`), not started tonight. From a laptop, run `broker/broker.sh start` there and set `host` in `pi/robot.conf` on the Pi |

## Done in this session

- `f931175`: right motor inverted, so both wheels drive forward.
- `f054864`: table-edge detection with the TCRT5000 (`pi/robot/hw/edge.py`). Forward motion is cut
  from the sensor's callback within milliseconds and the motors refuse forward commands while the
  edge is seen. When roaming the robot backs up 0.6 s and turns away; lifted or still over the
  edge, it waits. A loose D0 wire reads as an edge (pull-up), so it won't drive blind.
  Tested with simulated pins and by lifting the real robot; not yet driven to a real table edge.
- `f664d53`: roams farther: 3–7 s forward runs at full speed within the 0.65 duty cap, shorter
  pauses, fewer reverses. Was about to be tested on the robot after a reboot.

## Next steps

1. Check the longer roaming on the robot. If the Pi reboots when the motors start, full speed is
   browning out the battery: lower `ROAM_SPEED` or raise `RAMP_TIME`.
2. Obstacle avoidance with the HC-SR04: slow down and turn away under about 15 cm, acting only on
   several close readings in a row (open space often gives no echo at all).
3. Drive it to a low edge (a book on the floor) to check it stops in time at full speed.
4. Check left/right: if the eyes look one way and the robot turns the other, set `SWAP_LEFT_RIGHT`.
5. Fix the UPS-Lite contacts so the battery gauge shows up at `0x36`.

## Gotchas

- **Always shut down cleanly** (`sudo shutdown now`, wait for the green LED to stop) before cutting
  power, and give the Pi a minute after a boot that pulled new code. A power cut right after an
  update left `config.py` and git objects empty once; it was repaired by deleting the empty objects,
  fetching and `git reset --hard origin/main` on the Pi.
- The robot starts roaming at boot (`ROAM_ON_START`). Keep it off the desk edge when testing until
  the edge stop has been tried at speed.
- To test hardware by hand, stop the robot first (`sudo systemctl stop robot`); it comes back at
  the next boot.
- The project journal (`Projet_TANDEM__Journal_de_bord.md`) exists only on the desktop PC and is
  not committed. It doesn't yet include tonight's work (sensors, motor fix, chassis mounting).
- The wiring diagram with the checklist is a private claude.ai artifact:
  https://claude.ai/artifact/19ZKXtZTqCHgFPqRcWN4pF
  It shows one TCRT5000 and the HC-SR04 with its divider, as wired on the robot.
