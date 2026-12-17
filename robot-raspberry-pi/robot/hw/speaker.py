"""Optional speaker: reads answers out loud with espeak-ng, through the ReSpeaker HAT.

Plug a small 8 ohm speaker into the HAT's JST speaker connector (or headphones into
its jack). Without a speaker nothing breaks: the sound just goes nowhere. Turn it
off with `speak = false` under [voice] in robot.conf.

Test:
    python -m robot.hw.speaker "Hello, I am the robot"
"""

import logging
import shutil
import subprocess

from robot import config
from robot.voice import find_audio_device

log = logging.getLogger(__name__)


class Speaker:
    def __init__(self):
        if not config.SPEAK:
            raise RuntimeError("turned off in robot.conf (speak = false)")
        if not shutil.which("espeak-ng"):
            raise RuntimeError("espeak-ng isn't installed: run ./setup_pi.sh")
        self.device = find_audio_device()
        self.voice = config.SPEECH_LANGUAGE.split("-")[0] or "en"
        self._procs = None

    def say(self, text):
        """Start speaking and return at once. Cuts off whatever was still being said."""
        self.stop()
        tts = subprocess.Popen(["espeak-ng", "-v", self.voice, "-s", "150", "--stdout", text],
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        play = subprocess.Popen(["aplay", "-q", "-D", self.device], stdin=tts.stdout,
                                stderr=subprocess.DEVNULL)
        tts.stdout.close()          # aplay owns the pipe now
        self._procs = (tts, play)

    def stop(self):
        """Stop talking (e.g. when the button is pressed, so the mic doesn't hear it)."""
        if self._procs:
            for p in self._procs:
                if p.poll() is None:
                    p.terminate()
            self._procs = None

    def close(self):
        self.stop()


if __name__ == "__main__":
    import sys
    import time

    s = Speaker()
    s.say(" ".join(sys.argv[1:]) or "Hello, I am the robot.")
    while s._procs and s._procs[1].poll() is None:
        time.sleep(0.1)
