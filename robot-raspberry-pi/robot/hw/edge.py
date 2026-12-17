"""Table-edge sensor: one TCRT5000 module (digital D0 output) at the front, pointing down.

The module's output changes level when the floor disappears. Which level means
"edge" is config.EDGE_LEVEL (1 = HIGH over the edge, the usual LM393 module).

The pin uses the Pi's pull-up, so a loose or unplugged D0 wire reads HIGH: with
EDGE_LEVEL = 1 that counts as an edge, and the robot refuses to drive forward
instead of driving off the table blind.

Test on its own (move the sensor between the table and the air):
    python -m robot.hw.edge
"""

import logging

from robot import config

log = logging.getLogger(__name__)


class EdgeSensor:
    def __init__(self, on_edge=None):
        from gpiozero import DigitalInputDevice

        self._on_edge = on_edge
        self._dev = DigitalInputDevice(config.EDGE_PIN, pull_up=True)
        # Raw level changes in both directions; decide in _changed which one is the edge.
        self._dev.when_activated = self._changed
        self._dev.when_deactivated = self._changed

    @property
    def active(self):
        """True while the sensor sees no table under it."""
        return self._dev.pin.state == config.EDGE_LEVEL

    def _changed(self):
        if self.active and self._on_edge:
            self._on_edge()          # runs in gpiozero's thread, within milliseconds

    def close(self):
        self._dev.close()


if __name__ == "__main__":
    import time

    sensor = EdgeSensor(on_edge=lambda: print("  -> edge!"))
    print(f"GPIO{config.EDGE_PIN}, edge = level {config.EDGE_LEVEL}. Ctrl+C to stop.")
    last = None
    try:
        while True:
            state = "EDGE (no table)" if sensor.active else "table"
            if state != last:
                print(time.strftime("%H:%M:%S"), state)
                last = state
            time.sleep(0.05)
    except KeyboardInterrupt:
        pass
    finally:
        sensor.close()
