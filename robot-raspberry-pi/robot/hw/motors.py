"""Two DC motors on the DRV8833.

- Speeds are -1.0..1.0 and get scaled by config.MAX_DUTY here, so calling code
  can never over-drive the 3.3V motors.
- Speed-ups are ramped over config.RAMP_TIME so motor inrush can't brown out the Pi.
  Slowing down and stopping happen immediately.
- While `block_forward()` returns True (the edge sensor sees no table, or something
  is right in front), no wheel may turn forward: those wheels are held at 0 and only
  reversing is allowed.

Test on its own:
    python -m robot.hw.motors          # each motor forward then backward, slowly
"""

import threading
import time

from robot import config


def _clamp(v):
    return max(-1.0, min(1.0, float(v)))


class Drive:
    def __init__(self):
        from gpiozero import Motor

        left_pins, right_pins = config.LEFT_MOTOR_PINS, config.RIGHT_MOTOR_PINS
        if config.SWAP_LEFT_RIGHT:
            left_pins, right_pins = right_pins, left_pins
        self._motors = (Motor(*left_pins, pwm=True), Motor(*right_pins, pwm=True))
        for m in self._motors:
            m.forward_device.frequency = config.PWM_FREQUENCY
            m.backward_device.frequency = config.PWM_FREQUENCY
        self._signs = (-1 if config.INVERT_LEFT else 1, -1 if config.INVERT_RIGHT else 1)
        self.block_forward = lambda: False      # set by main.py to the edge/distance sensors

        self._lock = threading.Lock()
        self._target = [0.0, 0.0]
        self._current = [0.0, 0.0]
        self._shiver = 0.0                      # > 0: rumbling at this speed (see shiver())
        self._shiver_sign = 1
        self._shiver_ticks = 0
        self._running = True
        self._thread = threading.Thread(target=self._loop, name="motors", daemon=True)
        self._thread.start()

    def set(self, left, right):
        """Ask for wheel speeds (-1..1). Speed-ups are ramped."""
        left, right = _clamp(left), _clamp(right)
        if self.block_forward():
            left, right = min(left, 0.0), min(right, 0.0)
        with self._lock:
            self._target = [left, right]

    def stop_forward(self):
        """Cut any forward wheel now, keep reversing ones (called by the edge sensor)."""
        with self._lock:
            self._target = [min(v, 0.0) for v in self._target]
            self._current = [min(v, 0.0) for v in self._current]
            self._apply()

    def reverse_now(self, speed):
        """Edge emergency: cut forward wheels now and start reversing both at once.

        Called from the edge sensor's thread. Only acts if a wheel was going forward
        (a robot standing still or already reversing is left alone). The reverse
        still ramps from zero, so it can't brown out the Pi, but it starts on the
        very next motor tick instead of waiting for the main loop.
        """
        with self._lock:
            if self._shiver > 0 or not any(v > 0.01 for v in self._current):
                return False
            self._current = [min(v, 0.0) for v in self._current]
            self._target = [-abs(speed), -abs(speed)]
            self._apply()
            return True

    def shiver(self, speed):
        """Rumble in place: both wheels flip between back and forward every motor tick.

        speed 0 stops it. Pulses are SHIVER_PULSE long, too short to move the robot,
        and the forward ones are weaker, so it can only drift backward. While shivering,
        set() targets wait, and the rumble ignores block_forward on purpose (it's what
        the robot does at the edge).
        """
        with self._lock:
            if speed <= 0 and self._shiver > 0:
                self._current = [0.0, 0.0]
                self._apply()
            self._shiver = max(0.0, float(speed))

    def stop(self):
        """Stop both motors now (no ramp)."""
        with self._lock:
            self._shiver = 0.0
            self._target = [0.0, 0.0]
            self._current = [0.0, 0.0]
            self._apply()

    @property
    def turning(self):
        """True while the wheels are asked to turn at different speeds."""
        with self._lock:
            return abs(self._target[0] - self._target[1]) > 0.1

    @property
    def moving(self):
        """Driving somewhere (a shiver doesn't count)."""
        return self._shiver == 0 and any(abs(v) > 0.01 for v in self._current)

    def close(self):
        self._running = False
        self._thread.join(timeout=1)
        self.stop()
        for m in self._motors:
            m.close()

    def _loop(self):
        step = config.MOTOR_TICK / config.RAMP_TIME
        while self._running:
            time.sleep(config.MOTOR_TICK)
            with self._lock:
                if self._shiver > 0:
                    self._shiver_ticks -= 1
                    if self._shiver_ticks <= 0:                 # flip direction every SHIVER_PULSE
                        self._shiver_ticks = max(1, round(config.SHIVER_PULSE / config.MOTOR_TICK))
                        self._shiver_sign = -self._shiver_sign
                        v = self._shiver * (config.SHIVER_FORWARD_SHARE if self._shiver_sign > 0 else -1)
                        self._current = [v, v]
                        self._apply()
                    continue
                changed = False
                for i in (0, 1):
                    cur, tgt = self._current[i], self._target[i]
                    if cur == tgt:
                        continue
                    if cur * tgt < 0:
                        cur = 0.0                       # reversing: drop to zero first
                    if abs(tgt) <= abs(cur):
                        cur = tgt                       # slowing down: immediate
                    else:
                        cur += step if tgt > cur else -step
                        if abs(cur) > abs(tgt):
                            cur = tgt
                    self._current[i] = cur
                    changed = True
                if changed:
                    self._apply()

    def _apply(self):
        for motor, sign, speed in zip(self._motors, self._signs, self._current):
            motor.value = sign * speed * config.MAX_DUTY


if __name__ == "__main__":
    print(f"Duty cap {config.MAX_DUTY}.")
    drive = Drive()
    try:
        for name, (l, r) in [("left forward", (0.6, 0)), ("left backward", (-0.6, 0)),
                             ("right forward", (0, 0.6)), ("right backward", (0, -0.6)),
                             ("both forward", (0.6, 0.6))]:
            print(name)
            drive.set(l, r)
            time.sleep(1.0)
            drive.stop()
            time.sleep(0.5)
        print("Done. Wrong direction or side? Fix SWAP_LEFT_RIGHT / INVERT_* in config.py.")
    finally:
        drive.close()
