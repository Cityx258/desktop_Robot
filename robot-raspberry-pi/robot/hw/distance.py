"""HC-SR04 ultrasonic distance sensor at the front, used as a hands-free talk button.

TRIG on GPIO23 (16), ECHO on GPIO24 (18) through a 1 kOhm / 2 kOhm divider (the
sensor answers in 5 V, the Pi takes 3.3 V). gpiozero measures in a background
thread and returns the median of the last few readings, so one stray echo
doesn't count. No echo at all (open space) reads as the maximum distance.

Test on its own (stop the robot first: sudo systemctl stop robot):
    python -m robot.hw.distance
"""

import logging
import warnings

from robot import config

log = logging.getLogger(__name__)


class DistanceSensor:
    def __init__(self):
        from gpiozero import DistanceSensor as _Sensor
        from gpiozero.exc import DistanceSensorNoEcho, PWMSoftwareFallback

        # Open space gives no echo all the time: that's normal, not worth a warning.
        # The software timing (no pigpio) was checked accurate enough: 3-150 cm correct.
        warnings.simplefilter("ignore", DistanceSensorNoEcho)
        warnings.simplefilter("ignore", PWMSoftwareFallback)
        self._dev = _Sensor(echo=config.ULTRASONIC_ECHO_PIN, trigger=config.ULTRASONIC_TRIG_PIN,
                            max_distance=config.ULTRASONIC_MAX_CM / 100,
                            queue_len=config.ULTRASONIC_SAMPLES)

    @property
    def cm(self):
        return self._dev.distance * 100

    @property
    def near(self):
        """True while something is right in front of the robot."""
        return self.cm < config.NEAR_CM

    def close(self):
        self._dev.close()


if __name__ == "__main__":
    import time

    sensor = DistanceSensor()
    print(f"TRIG GPIO{config.ULTRASONIC_TRIG_PIN}, ECHO GPIO{config.ULTRASONIC_ECHO_PIN}, "
          f"near < {config.NEAR_CM} cm. Ctrl+C to stop.")
    try:
        while True:
            print(f"{sensor.cm:6.1f} cm{'  NEAR' if sensor.near else ''}")
            time.sleep(0.3)
    except KeyboardInterrupt:
        pass
    finally:
        sensor.close()
