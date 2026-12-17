"""The robot program: roaming, voice commands, MQTT, battery, screen.

Run from the project folder:
    .venv/bin/python -m robot.main          # -v for debug logs

Controls:
    tap the ReSpeaker button         start / stop roaming
    hold the button and talk         voice command, released when done (LEDs blue = listening)
                                     or a question ("what is a comet"), answered on the screen
    hand in front of the robot 1 s   hands-free voice command: talk, then hand in front
                                     again for 1 s to finish (ultrasonic sensor)
    MQTT robot/NAME/cmd              roam | stop | spin | dance | forward | back | left | right
                                     | forward-left | forward-right | back-left | back-right
                                     | sing [song title] | sing-done (the remote's song ended)
    MQTT robot/NAME/say              a typed phrase, handled as if spoken (web/ remote)

Table edge: the TCRT5000 sits well behind the front, so the moment it sees no
table it starts reversing (in its own thread, through the motor guard), then the
main loop keeps backing up for EDGE_BACKUP_TIME and turns away. If it still sees
no table after that (or is lifted, or put down over an edge), it shivers with a
scared face (motors rumbling back and forth in place) until it sees the table again.

Obstacles: the HC-SR04 also blocks forward motion while something is closer than
NEAR_CM. If the distance shrank gradually (driving toward a wall) the robot backs
up and turns away; if it dropped all at once (a hand put in front) it waits, and
listens once the hand has stayed there NEAR_HOLD_TIME.

Threads: the main loop below owns the motors and runs at 10 Hz. The button, the
speech worker and MQTT only put commands in a queue, which the main loop handles,
so nothing else ever touches the motors.
"""

import argparse
import collections
import json
import logging
import queue
import random
import signal
import subprocess
import threading
import time

from robot import ask, config, songs, voice
from robot.behaviors.roam import Roamer
from robot.hw.distance import DistanceSensor
from robot.hw.edge import EdgeSensor
from robot.hw.motors import Drive
from robot.net import Link

log = logging.getLogger("robot")

TICK = 0.1

# Remote driving (web/): each command is one short move; the page repeats it while held.
DRIVE_MOVES = {
    "forward": (config.ROAM_SPEED, config.ROAM_SPEED),
    "back": (-config.ROAM_SPEED, -config.ROAM_SPEED),
    "left": (-config.TURN_SPEED, config.TURN_SPEED),
    "right": (config.TURN_SPEED, -config.TURN_SPEED),
    # Two arrows at once: drive and curve (the inner wheel slower).
    "forward-left": (config.ROAM_SPEED * config.CURVE_INNER, config.ROAM_SPEED),
    "forward-right": (config.ROAM_SPEED, config.ROAM_SPEED * config.CURVE_INNER),
    "back-left": (-config.ROAM_SPEED * config.CURVE_INNER, -config.ROAM_SPEED),
    "back-right": (-config.ROAM_SPEED, -config.ROAM_SPEED * config.CURVE_INNER),
}


def _optional(name, factory):
    """Start a piece of hardware, or log why not and carry on without it."""
    try:
        return factory()
    except Exception as e:
        log.warning("%s unavailable: %s", name, e)
        return None


def _wifi_rssi():
    try:
        with open("/proc/net/wireless") as f:
            for line in f.readlines()[2:]:
                return int(float(line.split()[3]))
    except (OSError, IndexError, ValueError):
        pass
    return None


class Robot:
    def __init__(self):
        from robot.hw.battery import Battery
        from robot.hw.display import Display
        from robot.hw.leds import Leds
        from robot.hw.speaker import Speaker

        self.commands = queue.Queue()
        self.mode = "idle"            # idle | roam
        self.busy = None              # None | listening | thinking  (motors paused)
        self.heard = ""
        self.battery_low = False
        self._low_count = 0
        self._show = []               # spin / dance moves: (left, right, end_time)
        self._next_dance = float("inf")   # when it next dances by itself (set when roaming starts)
        self._show_kind = None        # spin | dance | drive | wiggle | sing (what _show is doing)
        self._song = None             # the song being sung (robot/songs.py), until _song_end
        self._song_end = 0.0
        self._escape_kind = None      # edge | obstacle (what _escape is running from)
        self._last_activity = time.monotonic()   # for falling asleep when ignored
        self._asleep = False
        self._flash = (None, 0.0)     # (led color, until)

        self.drive = Drive()          # required: no motors, no robot
        self._escape = []             # edge escape moves: (left, right, end_time)
        self._edge_seen = False
        self.edge = _optional("Edge sensor", lambda: EdgeSensor(on_edge=self._edge_now))
        if not self.edge:
            log.warning("No edge sensor: keep the robot away from table edges")
        self.distance = _optional("Ultrasonic sensor", DistanceSensor)
        if not self.distance:
            log.warning("No ultrasonic sensor: no obstacle stop, no hands-free talking")
        self.drive.block_forward = self._block_forward
        self._near = False            # something closer than NEAR_CM (as of the last tick)
        self._near_since = 0.0
        self._hand = False            # that something appeared suddenly: a hand, wait for it
        self._gesture_armed = False   # the space in front was clear since the last gesture
        self._distances = collections.deque()   # (time, cm, turning) for the last second
        self._listen_source = None    # button | sensor
        self.roamer = Roamer(self.drive)
        self.battery = _optional("Battery gauge", Battery)
        self.display = _optional("OLED", Display)
        self.leds = _optional("LEDs", Leds)
        self.recorder = _optional("Microphone", voice.Recorder)
        self.speaker = _optional("Speaker", Speaker)
        self.button = _optional("Button", self._setup_button)
        self.link = Link(on_command=lambda c: self.commands.put(("robot", c)),
                         on_say=self._typed)
        if self.display:                               # mirror the screen on the web remote
            self.display.on_frame = self._send_screen

        self._battery_reading = (None, None, None)
        if self.recorder:
            threading.Thread(target=self._preload_speech, daemon=True).start()

    def _shivering(self):
        """Over the edge with no escape move left to make (and not busy listening)."""
        return bool(self.edge and self.edge.active and not self._escape
                    and not self.busy and not self._hand)

    def _edge_now(self):
        """Edge sensor thread, the moment the table disappears: reverse right away.

        The sensor sits well behind the front of the robot, so there's no time to
        wait for the main loop. It then keeps backing up and turns away (_check_edge).
        """
        if self.busy or self._hand:
            self.drive.stop_forward()                  # standing still on purpose: just block
        elif self.drive.reverse_now(config.EDGE_BACKUP_SPEED):
            log.warning("Table edge: reversing")
        else:
            self.drive.stop_forward()

    def _block_forward(self):
        """Called by the motors on every speed change: no forward wheel while this is True."""
        if self.edge and self.edge.active:
            return True
        try:
            return bool(self.distance) and self.distance.near
        except Exception:
            return False

    # -- button / voice (gpiozero and worker threads) -----------------------
    def _setup_button(self):
        from gpiozero import Button

        b = Button(config.BUTTON_PIN, pull_up=True, bounce_time=0.05)
        b.when_pressed = self._pressed
        b.when_released = self._released
        return b

    def _pressed(self):
        if self.busy:
            return
        self._press_time = time.monotonic()
        self._start_listening("button")

    def _released(self):
        if self.busy != "listening" or self._listen_source != "button":
            return
        held = time.monotonic() - self._press_time
        wav = self.recorder.stop() if self.recorder else None
        if held < config.TAP_TIME or wav is None:
            self.busy = None
            self.commands.put(("toggle",))
            return
        self._think(wav)

    def _start_listening(self, source, max_time=config.MAX_RECORD_TIME):
        self._listen_source = source
        self.busy = "listening"
        if self.display:
            self.display.clear_answer()   # show the listening face, not an old answer
        if self.speaker:
            self.speaker.stop()           # don't record the robot's own voice
        if self.recorder:
            self.recorder.start(max_time)

    def _think(self, wav):
        self.busy = "thinking"
        threading.Thread(target=self._understand, args=(wav,), daemon=True).start()

    def _send_screen(self, frame):
        """Display thread: publish the screen picture (retained, so the remote shows it at once)."""
        if self.link.connected:
            self.link.publish(f"{config.TOPIC}/screen", frame, qos=0, retain=True)

    def _typed(self, text):
        """A phrase typed on the remote (paho thread): handle it like a spoken one."""
        if self.busy:
            log.info("Busy (%s), ignoring typed %r", self.busy, text)
            return
        self.busy = "thinking"
        threading.Thread(target=self._understand, args=(None, text), daemon=True).start()

    def _understand(self, wav, text=None):
        try:
            if text is None:
                text = voice.transcribe(wav)
            if not text:
                log.info("Heard nothing understandable")
                self.commands.put(("unknown", ""))
                return
            log.info("Heard         %r", text)
            self.heard = text
            self.link.publish(f"{config.TOPIC}/heard", text)
            cmd = voice.parse(text) or ("unknown", text)
            if cmd[0] == "ask":
                # Look it up here, still "thinking" (motors paused, thinking face).
                _, kind, query = cmd
                try:
                    cmd = ("answer", ask.answer(kind, query), True)
                except ConnectionError as e:
                    log.error("%s", e)
                    cmd = ("answer", "I can't reach the internet right now.", False)
            self.commands.put(cmd)
        except ConnectionError as e:
            log.error("%s", e)
            self.commands.put(("unknown", ""))
        except Exception:
            log.exception("Voice command failed")
            self.commands.put(("unknown", ""))
        finally:
            self.busy = None

    def _preload_speech(self):
        try:
            voice.preload()
            log.info("Speech recognition ready")
        except ImportError as e:
            log.error("SpeechRecognition isn't installed (%s): run ./setup_pi.sh", e)

    # -- main loop (main thread only) ----------------------------------------
    def run(self):
        self.link.start()
        log.info("Ready. Tap the button to roam, hold it (or a hand in front for 1 s) to talk.")
        if config.ROAM_ON_START:
            self._check_battery()                  # don't start roaming on a low battery
            self.commands.put(("robot", "roam"))
        next_state = next_battery = 0.0
        while True:
            now = time.monotonic()
            self._handle_commands(now)
            if self._song and now >= self._song_end:
                self._end_song("the song ended")

            self._check_edge(now)
            self._check_distance(now)
            shiver = self._shivering()
            self.drive.shiver(config.SHIVER_SPEED if shiver else 0)
            if shiver:
                pass                                       # the motor thread rumbles
            elif self.busy or self._hand:                    # listening, or a hand in front
                self.drive.set(0, 0)
            elif self._escape:
                left, right, _ = self._escape[0]
                self.drive.set(left, right)
            elif self._next_show_move(now):
                left, right, _ = self._show[0]
                self.drive.set(left, right)
            elif self.mode == "roam":
                if now >= self._next_dance:
                    log.info("Feels like dancing")
                    self.commands.put(("robot", "dance"))
                    self._schedule_dance(now)
                self.roamer.tick()
            else:
                self.drive.set(0, 0)

            self._check_sleep(now)
            if now >= next_battery:
                next_battery = now + config.BATTERY_CHECK_EVERY
                self._check_battery()
            if now >= next_state:
                next_state = now + config.STATE_EVERY
                self.link.publish(f"{config.TOPIC}/state", self.state(), qos=0, retain=True)
            self._update_leds(now)
            self._update_face(now)

            time.sleep(TICK)

    def _check_edge(self, now):
        """Back away from the table edge. The motor guard already stopped forward motion."""
        while self._escape and now >= self._escape[0][2]:
            self._escape.pop(0)
            if not self._escape:
                self.roamer.reset()                    # carry on with a fresh plan
        edge = bool(self.edge and self.edge.active)
        if edge and not self._edge_seen:
            log.warning("Table edge")
            self.link.publish(f"{config.TOPIC}/edge", "edge")
            self._flash = ("error", now + 1.5)
            if (self.mode == "roam" or self._show) and not self.busy:
                self._show = []
                b, t = config.EDGE_BACKUP_SPEED, config.TURN_SPEED
                turn = random.uniform(*config.EDGE_TURN_TIME)
                sign = random.choice((1, -1))
                end_back = now + config.EDGE_BACKUP_TIME
                self._escape = [(-b, -b, end_back), (sign * t, -sign * t, end_back + turn)]
                self._escape_kind = "edge"
        elif not edge and self._edge_seen:
            log.info("Table again")
        self._edge_seen = edge
        if edge and self._escape and len(self._escape) == 1:
            # Backed up and still no table (lifted, or stuck on the edge): wait, don't turn.
            self._escape = []
            log.warning("Still no table after backing up: waiting")

    def _check_distance(self, now):
        """Obstacles and the hands-free talk gesture, from the ultrasonic sensor."""
        if not self.distance:
            return
        try:
            cm = self.distance.cm
        except Exception as e:
            log.debug("distance read failed: %s", e)
            return
        near = cm < config.NEAR_CM
        if cm < config.CURIOUS_CM:
            self._last_activity = now                  # someone's around: stay awake

        # What the sensor saw just before now, to tell a hand from a wall.
        while self._distances and now - self._distances[0][0] > 1.0:
            self._distances.popleft()
        recent = [(d, turning) for t, d, turning in self._distances
                  if now - t <= config.SUDDEN_WINDOW]
        self._distances.append((now, cm, self.drive.turning))

        if near and not self._near:
            self.drive.stop_forward()                  # no crash, whatever it turns out to be
            self._near_since = now
            sudden = (any(d >= config.NEAR_CM + config.SUDDEN_JUMP_CM for d, _ in recent)
                      and not any(turning for _, turning in recent))
            moving_on = self.mode == "roam" or self._escape or self._show
            if self.busy:
                pass                                   # already listening or thinking
            elif sudden or not moving_on:
                log.info("Something in front (%.0f cm): waiting for a hand", cm)
                self._hand = True
            else:
                log.warning("Obstacle at %.0f cm: turning away", cm)
                self.link.publish(f"{config.TOPIC}/obstacle", f"{cm:.0f}")
                self._flash = ("error", now + 1.5)
                self._show = []
                b, t = config.EDGE_BACKUP_SPEED, config.TURN_SPEED
                sign = random.choice((1, -1))
                end_surprise = now + config.OBSTACLE_SURPRISE_TIME
                end_back = end_surprise + config.OBSTACLE_BACKUP_TIME
                self._escape = [(0, 0, end_surprise), (-b, -b, end_back),
                                (sign * t, -sign * t, end_back + random.uniform(*config.EDGE_TURN_TIME))]
                self._escape_kind = "obstacle"
        elif not near:
            self._gesture_armed = True                 # cleared: the next gesture counts
            if self._hand:
                log.info("Gone")
                self._hand = False
        self._near = near

        held = near and now - self._near_since >= config.NEAR_HOLD_TIME
        if self._hand and held and not self.recorder:
            self._hand = False                         # can't listen: don't stay frozen
        if self._hand and held and self._gesture_armed and not self.busy and self.recorder:
            log.info("Hand held in front: listening")
            self._hand = False
            self._gesture_armed = False
            self._start_listening("sensor", config.SENSOR_MAX_RECORD_TIME)
        elif self.busy == "listening" and self._listen_source == "sensor":
            if held and self._gesture_armed:
                log.info("Hand held in front again: done listening")
            elif not self.recorder.recording:
                log.info("Listened %d s without the closing gesture: done listening",
                         config.SENSOR_MAX_RECORD_TIME)
            else:
                return
            self._gesture_armed = False
            wav = self.recorder.stop(tail=0)
            if wav is None:
                self.busy = None
            else:
                self._think(wav)

    def _wiggle(self, now):
        """Happy little left-right twitch (only if nothing else is moving it)."""
        if self._show or self._escape or self.busy:
            return
        w, end = config.WIGGLE_SPEED, now
        self._show = []
        for i in range(config.WIGGLE_COUNT):
            sign = 1 if i % 2 == 0 else -1
            end += config.WIGGLE_TIME
            self._show.append((sign * w, -sign * w, end))
        self._show_kind = "wiggle"

    def _check_sleep(self, now):
        """Fall asleep after SLEEP_AFTER s stopped and ignored; wake up happy."""
        if self.mode != "idle" or self.busy or self._show or self._escape or self._hand:
            self._last_activity = now
        asleep = now - self._last_activity > config.SLEEP_AFTER
        if asleep and not self._asleep:
            log.info("Nobody around: falling asleep")
        elif self._asleep and not asleep:
            log.info("Waking up")
            self._flash = ("ok", now + 1.5)            # happy face to say hi
        self._asleep = asleep

    def _distance_cm(self):
        return self._distances[-1][1] if self._distances else None

    def _schedule_dance(self, now):
        every = config.RANDOM_DANCE_EVERY
        self._next_dance = now + random.uniform(*every) if every else float("inf")

    def _sing(self, now, song):
        """Dance for the length of the song; the web remote plays it (robot/NAME/song)."""
        log.info("Singing       %s by %s", song["title"], song["by"])
        self._song, self._song_end = song, now + song["seconds"]
        w, t, end = config.WIGGLE_SPEED, config.TURN_SPEED, now
        self._show = []
        while end < self._song_end:
            for i in range(config.SING_SWAYS):                  # gentle sways...
                sign = 1 if i % 2 == 0 else -1
                end += config.SING_SWAY_TIME
                self._show.append((sign * w, -sign * w, end))
            for sign in (1, -1):                                 # ...then a twirl each way
                end += config.SING_TWIRL_TIME
                self._show.append((sign * t, -sign * t, end))
        self._show_kind = "sing"
        self.roamer.reset()
        self.link.publish(f"{config.TOPIC}/song", json.dumps(
            {**song, "started": time.time()}), retain=True)

    def _end_song(self, why):
        """Stop singing: the remote stops the video when the song topic is cleared."""
        if not self._song:
            return
        log.info("Song over (%s)", why)
        self._song = None
        if self._show_kind == "sing":
            self._show = []
            self.drive.set(0, 0)
            self.roamer.reset()
        self.link.publish(f"{config.TOPIC}/song", "", retain=True)

    def _next_show_move(self, now):
        """Drop finished spin/dance moves. True while one is still going."""
        while self._show and now >= self._show[0][2]:
            self._show.pop(0)
            if not self._show:
                self.roamer.reset()                    # carry on roaming with a fresh plan
        return bool(self._show)

    def _handle_commands(self, now):
        while True:
            try:
                cmd = self.commands.get_nowait()
            except queue.Empty:
                return
            kind = cmd[0]
            self._last_activity = now
            if kind == "toggle":
                cmd = ("robot", "stop" if self.mode == "roam" else "roam")
                kind = "robot"

            if kind == "robot":
                action = cmd[1]
                if action == "sing-done":                  # the remote's video ended
                    self._end_song("the song ended")
                    continue
                if self._song:                             # anything else ends the song
                    self._end_song(action)
                if action == "sing" or action.startswith("sing "):
                    self._sing(now, songs.pick(action[5:]))
                elif action == "roam":
                    if self.battery_low:
                        log.warning("Battery low: not roaming")
                        self._flash = ("error", now + 1)
                        continue
                    log.info("Roaming")
                    self.mode = "roam"
                    self.roamer.reset()
                    self._schedule_dance(now)
                elif action == "stop":
                    log.info("Stopping")
                    self.mode = "idle"
                    self._show = []
                    self._escape = []
                    self.drive.stop()
                elif action == "spin":
                    log.info("Spinning")
                    t = config.TURN_SPEED
                    self._show = [(t, -t, now + config.SPIN_TIME)]
                    self._show_kind = "spin"
                    self.roamer.reset()
                elif action in DRIVE_MOVES:
                    left, right = DRIVE_MOVES[action]
                    self._show = [(left, right, now + config.REMOTE_MOVE_TIME)]
                    self._show_kind = "drive"
                    continue                           # no LED flash: it repeats while held
                elif action == "dance":
                    log.info("Dancing")
                    t, end = config.TURN_SPEED, now
                    self._show = []
                    for _ in range(config.DANCE_REPEATS):      # one way, then the other
                        for sign in (1, -1):
                            end += config.DANCE_MOVE_TIME
                            self._show.append((sign * t, -sign * t, end))
                    self._show_kind = "dance"
                    self.roamer.reset()
                else:
                    log.warning("Unknown robot command %r", action)
                    self._flash = ("error", now + 1)
                    continue
                self._flash = ("ok", now + 0.6)
            elif kind == "device":
                _, prefix, payload = cmd
                sent = self.link.publish(f"{prefix}/set", payload)
                if sent:
                    log.info("Sent          %s/set = %s", prefix, payload)
                self._flash = ("ok" if sent else "offline", now + 1)
                if sent:
                    self._wiggle(now)
            elif kind == "answer":
                _, text, ok = cmd
                log.info("Answer        %s", text)
                self.link.publish(f"{config.TOPIC}/answer", text)
                if self.display:
                    self.display.show_answer(text)
                if self.speaker:
                    self.speaker.say(text)
                self._flash = ("ok" if ok else "error", now + 1)
                if ok:
                    self._wiggle(now)
            elif kind == "unknown":
                if cmd[1]:
                    log.info("Didn't understand %r. Try: roam, stop, spin, dance, sing, turn on the %s",
                             cmd[1], next(iter(config.DEVICES)))
                if self.display:                       # show what it heard, so you can tell
                    self.display.show_answer(f'Heard "{cmd[1]}": not a command' if cmd[1]
                                             else "Didn't catch that")
                self._flash = ("error", now + 1)

    def _check_battery(self):
        if not self.battery:
            return
        try:
            v, pct, chg = self.battery.volts, self.battery.percent, self.battery.charging
        except OSError as e:
            log.warning("Battery read failed: %s", e)
            return
        if v < 2.5:  # no cell reads this low: a bad I2C read, don't shut down over it
            log.warning("Ignoring implausible battery reading %.2f V", v)
            return
        self._battery_reading = (v, pct, chg)
        if chg:
            self._low_count = 0
            self.battery_low = False
            return

        if pct < config.BATTERY_SHUTDOWN_PERCENT or v < config.BATTERY_SHUTDOWN_VOLTS:
            self._low_count += 1
            if self._low_count >= config.BATTERY_LOW_READINGS:
                self._shutdown(v, pct)
        else:
            self._low_count = 0

        low = pct < config.BATTERY_LOW_PERCENT
        if low and not self.battery_low:
            log.warning("Battery low (%.0f%%): roaming off", pct)
            self.mode = "idle"
        self.battery_low = low

    def _shutdown(self, v, pct):
        log.critical("Battery empty (%.2f V, %.0f%%): shutting down", v, pct)
        self.drive.stop()
        self._end_song("battery empty")
        if self.display:
            self.display.show_text(["BATTERY EMPTY", "Shutting down...", "", "Charge me, then", "switch on again"])
        self.link.stop()
        subprocess.run(["sudo", "-n", "/usr/sbin/shutdown", "-h", "now"])
        raise SystemExit(0)

    def state(self):
        v, pct, chg = self._battery_reading
        return {
            "mode": self.mode,
            "busy": self.busy,
            "moving": self.drive.moving,
            "battery_v": round(v, 2) if v else None,
            "battery_pct": round(pct) if pct is not None else None,
            "charging": chg,
            "rssi": _wifi_rssi(),
            "heard": self.heard,
            "edge": bool(self.edge and self.edge.active),
            "song": self._song["title"] if self._song else None,
            "distance_cm": round(self._distances[-1][1]) if self._distances else None,
        }

    def _update_leds(self, now):
        if not self.leds:
            return
        color, until = self._flash
        closing = (self.busy == "listening" and self._listen_source == "sensor"
                   and self._near and self._gesture_armed)
        if self._hand or closing:
            color = "hand"                               # a hand is seen: hold it there
        elif self.busy:
            color = self.busy
        elif self._show and self._show_kind in ("dance", "sing"):
            color = "miku" if int(now * 4) % 2 else "pink"   # party lights
        elif now >= until:
            if self._asleep:
                color = "sleep"
            else:
                color = "roam" if self.mode == "roam" else "idle" if self.link.connected else "offline"
        if color != getattr(self, "_led_color", None):
            self._led_color = color
            self.leds.color(color)

    def _update_face(self, now):
        if not self.display:
            return
        flash, until = self._flash
        look = 0
        if self.busy:
            expression = self.busy                       # listening / thinking
        elif self._escape:
            expression = "surprised" if self._escape_kind == "obstacle" else "confused"
        elif self._shivering():
            expression = "scared"
            look = 0.2 if int(now * 10) % 2 else -0.2   # eyes tremble (2 px each way)
        elif now < until and flash in ("ok", "error", "offline"):
            expression = "happy" if flash == "ok" else "confused"
        elif self._show and self._show_kind == "sing":
            expression = "singing2" if int(now * 2.5) % 2 else "singing"   # to the beat
        elif self._show and self._show_kind != "drive":
            expression = "happy"
        elif self._hand or (self.mode == "idle" and (self._distance_cm() or 999) < config.CURIOUS_CM):
            expression = "curious"                       # something close: big curious eyes
        elif self._asleep or self.battery_low:
            expression = "sleepy"
        else:
            expression = "normal"
            if self.mode == "roam":
                look = self.roamer.look                  # eyes follow the turns
        self.display.set_face(expression, look)

    # -- shutdown -----------------------------------------------------------
    def close(self):
        self.drive.close()
        for part in (self.recorder, self.speaker, self.button, self.leds, self.display, self.battery,
                     self.edge, self.distance):
            if part is None:
                continue
            try:
                part.stop() if part is self.recorder else part.close()
            except Exception as e:
                log.debug("close %s: %s", part, e)
        if self._song:                                  # so the remote stops the video
            self.link.publish(f"{config.TOPIC}/song", "", retain=True)
        self.link.stop()


def main():
    parser = argparse.ArgumentParser(description="Desktop robot")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")

    # SIGTERM (systemctl stop) unwinds like Ctrl+C, so the finally below stops the motors.
    def _terminate(signum, frame):
        raise SystemExit(0)
    signal.signal(signal.SIGTERM, _terminate)

    robot = Robot()
    try:
        robot.run()
    except KeyboardInterrupt:
        pass
    finally:
        robot.close()
        log.info("Stopped, motors off")


if __name__ == "__main__":
    main()
