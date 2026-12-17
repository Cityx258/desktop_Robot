"""Every pin, address, limit and timing constant lives here, and nowhere else.

Per-robot settings (robot name, broker address, passwords, speech language) are
not in this file: they come from robot.conf at the project root, so two robots
can run exactly the same code. Copy robot.conf.example to robot.conf to start.
"""

import configparser
from pathlib import Path

# ---------------------------------------------------------------------------
# Pins (BCM numbering). Physical pin numbers in comments.
# ---------------------------------------------------------------------------
# DRV8833. EEP (nSLEEP) is tied to 3.3V, so the driver is always enabled.
LEFT_MOTOR_PINS = (5, 6)      # IN1 (29), IN2 (31) -> OUT1/OUT2, motor A
RIGHT_MOTOR_PINS = (12, 13)   # IN3 (32), IN4 (33) -> OUT3/OUT4, motor B

# Directions checked on the robot (both wheels forward, and left/right from the web remote).
# Fix direction/side here, never in calling code. Motor A (LEFT_MOTOR_PINS) is on the
# robot's right side, so the sides are swapped; INVERT_* apply after the swap, so motor B
# (the one that runs backwards) is now the "left" one.
SWAP_LEFT_RIGHT = True
INVERT_LEFT = True
INVERT_RIGHT = False

BUTTON_PIN = 17               # ReSpeaker button (11), active low
CHARGER_PIN = 4               # UPS-Lite charger-present (7), HIGH = plugged in

# Taken by other hardware, listed so nobody reuses them:
#   2, 3   I2C bus (OLED, fuel gauge, WM8960 codec)
#   18-21  ReSpeaker I2S audio
#   10, 11 ReSpeaker APA102 LEDs (SPI0)
# Free: 16, 25, 26, 27 (+ 14, 15).

# TCRT5000 edge sensor, front centre, pointing down. D0 -> GPIO22 (15), VCC 3.3V (17), GND (25).
EDGE_PIN = 22
EDGE_LEVEL = 1                # pin level when the sensor is over the edge (1 = HIGH)

# HC-SR04 ultrasonic sensor, front. VCC 5V (2), GND (30), TRIG GPIO23 (16),
# ECHO GPIO24 (18) through a 1 kOhm / 2 kOhm divider (5 V echo -> 3.3 V).
ULTRASONIC_TRIG_PIN = 23
ULTRASONIC_ECHO_PIN = 24
ULTRASONIC_MAX_CM = 200       # farther, or no echo, reads as this
ULTRASONIC_SAMPLES = 3        # median of the last N readings (~16/s): small = reacts fast

# ---------------------------------------------------------------------------
# I2C / SPI
# ---------------------------------------------------------------------------
I2C_BUS = 1
FUEL_GAUGE_ADDR = 0x36        # MAX17040G on the UPS-Lite
OLED_ADDR = 0x3C              # SH1106 OLED; try 0x3D if the screen stays black
LED_SPI = (0, 0)              # bus, device
LED_COUNT = 3
LED_BRIGHTNESS = 10           # 0..31

# ---------------------------------------------------------------------------
# Motors
# ---------------------------------------------------------------------------
# Motors are rated 3.3V but VM is 5V: never go above 0.65 duty (except the edge escape).
# Enforced inside hw/motors.py, callers use speeds from -1.0 to 1.0.
MAX_DUTY = 0.35               # driving (roam, remote, obstacle/edge turns)
EFFECT_DUTY = 0.65            # spin, dance, wiggle, shiver (their timings were tuned at 0.65)
PWM_FREQUENCY = 100           # Hz, software PWM
RAMP_TIME = 0.5               # s from stop to full speed (gentle starts; brownout protection)
MOTOR_TICK = 0.02             # s between ramp steps

# ---------------------------------------------------------------------------
# Roaming (speeds are fractions of MAX_DUTY)
# ---------------------------------------------------------------------------
ROAM_ON_START = False             # True = start roaming as soon as the program starts
ROAM_SPEED = 1.0                  # full speed within MAX_DUTY
TURN_SPEED = 0.7
ROAM_FORWARD_TIME = (1.0, 2.0)    # s, random within range (short hops: stays close by)
ROAM_PAUSE_TIME = (0.2, 0.6)
ROAM_TURN_TIME = (1.5, 4.5)       # s of turning between hops (same speed, just turns further)
ROAM_REVERSE_CHANCE = 0.1
ROAM_REVERSE_TIME = (0.4, 0.8)
SPIN_TIME = 19.2                  # s for the "spin" command: a full turn (measured: 6.4 s fell short)
DANCE_MOVE_TIME = 1.6             # s each way in the "dance" command (about a quarter turn)
DANCE_REPEATS = 3                 # one way then the other, this many times
RANDOM_DANCE_EVERY = (60, 180)    # s: while roaming, it dances by itself now and then (None = never)
REMOTE_MOVE_TIME = 0.5            # s per forward/back/left/right command from the web remote
CURVE_INNER = 0.3                 # inner wheel speed (share of the outer) for forward-left etc.

# ---------------------------------------------------------------------------
# Personality
# ---------------------------------------------------------------------------
# Happy wiggle (after an answer or a light command): a gentle sway, left-right.
WIGGLE_TIME = 0.55                # s each way (longer than RAMP_TIME, so it sways, not twitches)
WIGGLE_SPEED = 0.45
WIGGLE_COUNT = 4                  # sways (about 2 s in all)
UWU_TIME = 5.0                    # s the "uwu" command shows the UwU face
OBSTACLE_SURPRISE_TIME = 0.3      # s frozen in surprise before backing away from an obstacle
CURIOUS_CM = 40                   # something closer than this: big curious eyes
SLEEP_AFTER = 180                 # s stopped with nobody around before it falls asleep

# Table edge: the moment the sensor sees no table, both wheels go straight to
# EDGE_REVERSE_DUTY in reverse (no ramp, above MAX_DUTY) and stay there until it sees
# the table again, then EDGE_BACKUP_AFTER more (the sensor is well behind the front),
# then it turns away. EDGE_MAX_REVERSE is a safety limit: a loose sensor wire reads as
# "no table" forever, and it would back off the other side of the table. Past it, it
# waits, scared. If the Pi reboots at the edge, the full-power jump is browning it
# out: lower EDGE_REVERSE_DUTY (e.g. 0.8).
EDGE_REVERSE_DUTY = 1.0           # real motor duty (1.0 = 100 %), not a share of MAX_DUTY
EDGE_BACKUP_AFTER = 0.4           # s of reversing after the table is seen again
EDGE_MAX_REVERSE = 5.0            # s, safety limit
# Past EDGE_MAX_REVERSE with still no table (lifted, or stuck), it shivers: both motors
# flip back and forth every SHIVER_PULSE, too short to drive anywhere. Forward pulses
# are weaker, so if it drifts at all it drifts away from the edge. If the Pi reboots
# when it shivers, lower SHIVER_SPEED.
SHIVER_SPEED = 1.0                # full power within MAX_DUTY
SHIVER_PULSE = 0.06               # s each way (3 motor ticks)
SHIVER_FORWARD_SHARE = 0.5        # forward pulse strength, as a share of the backward one
EDGE_TURN_TIME = (0.5, 1.0)       # s, random within range

# ---------------------------------------------------------------------------
# Battery
# ---------------------------------------------------------------------------
BATTERY_CHECK_EVERY = 10      # s
BATTERY_LOW_PERCENT = 15      # stop roaming below this
BATTERY_SHUTDOWN_PERCENT = 5  # clean shutdown below this (or below the voltage)
BATTERY_SHUTDOWN_VOLTS = 3.4
BATTERY_LOW_READINGS = 3      # consecutive low readings before acting

# ---------------------------------------------------------------------------
# Voice
# ---------------------------------------------------------------------------
TAP_TIME = 0.4                # s: shorter press = toggle roaming, longer = talk
MAX_RECORD_TIME = 6           # s
RECORD_TAIL = 0.6             # s, keep recording after the button is released
AUDIO_RATE = 16000
AUDIO_DEVICE = ""             # "" = find the ReSpeaker automatically

# Hands-free talking with the ultrasonic sensor: hold a hand in front of the robot
# to start listening, talk, then hold the hand in front again to stop.
NEAR_CM = 15                  # "right in front" is closer than this
NEAR_HOLD_TIME = 1.0          # s the hand must stay there, to start and to stop
SENSOR_MAX_RECORD_TIME = 20   # s, stops by itself if the second hand gesture never comes

# Hand or wall? Driving toward a wall, the distance shrinks gradually. A hand put in
# front makes it drop all at once. "All at once" = within SUDDEN_WINDOW the distance
# was at least NEAR_CM + SUDDEN_JUMP_CM, and the robot wasn't turning (a turn sweeps
# the sensor across things, which also looks sudden).
SUDDEN_WINDOW = 0.2           # s (a wall at 1 m/s closes only 20 cm in that time)
SUDDEN_JUMP_CM = 25
# Something close that isn't a hand: back up and turn away (like the table edge).
OBSTACLE_BACKUP_TIME = 0.7    # s (longer than RAMP_TIME, so it really backs off)
OBSTACLE_BACKUP_SPEED = 0.7       # within MAX_DUTY

# ---------------------------------------------------------------------------
# Status
# ---------------------------------------------------------------------------
STATE_EVERY = 5               # s between state messages on MQTT


# ---------------------------------------------------------------------------
# Per-robot settings from robot.conf
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
CONF_FILE = ROOT / "robot.conf"

_conf = configparser.ConfigParser()
_conf.read_dict({
    "robot": {"name": "mikubot"},
    "mqtt": {"host": "localhost", "port": "1883", "tls": "false",
             "user": "", "password": "", "ca_file": ""},
    "voice": {"language": "en-US", "speak": "true"},
    "weather": {"city": "Montreal"},
    "devices": {},
})
_conf.read(CONF_FILE)

ROBOT_NAME = _conf["robot"]["name"]
MQTT_HOST = _conf["mqtt"]["host"]
MQTT_PORT = _conf["mqtt"].getint("port")
MQTT_TLS = _conf["mqtt"].getboolean("tls")
MQTT_USER = _conf["mqtt"]["user"]
MQTT_PASSWORD = _conf["mqtt"]["password"]
MQTT_CA_FILE = _conf["mqtt"]["ca_file"]
SPEECH_LANGUAGE = _conf["voice"]["language"]
SPEAK = _conf["voice"].getboolean("speak")   # read answers out loud (if a speaker is plugged in)
WEATHER_CITY = _conf["weather"]["city"]    # for "what's the weather" without a city

# Spoken name -> MQTT topic prefix. "<prefix>/set" gets ON / OFF / TOGGLE.
DEVICES = dict(_conf["devices"]) or {"light": "home/robot/light"}

# This robot's own topics.
TOPIC = f"robot/{ROBOT_NAME}"
