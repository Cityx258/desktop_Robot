"""128x64 SH1106 I2C OLED: shows the robot's face (robot/face.py).

Talks to the screen directly with smbus2 (no luma.oled: its dependencies can't be
installed on a Pi Zero). Pictures are Pillow images, mode "1", 128x64.

The Display class runs in its own thread so drawing never slows the main loop: call
set_face() whenever you like, the screen is only redrawn when the picture changes.

Test on its own:
    python -m robot.hw.display                   # cycles through every expression
    python -m robot.hw.display --text Hello Pi   # shows text and leaves it on screen
"""

import logging
import random
import threading
import time

from robot import config

log = logging.getLogger(__name__)

W, H = 128, 64
BLINK_EVERY = (2.5, 6.0)       # s between blinks
BLINK_LENGTH = 0.15            # s
TRANSITION_TIME = 0.8          # s: the animated change into and out of these expressions:
ANIMATED = ("uwu",)
FRAME_EVERY = 0.2                  # s: at most 5 screen pictures a second for the web remote
COLUMN_OFFSET = 2              # SH1106 RAM is 132 wide, the 128 visible columns start at 2


class SH1106:
    """Bare SH1106 driver over I2C."""

    def __init__(self):
        from smbus2 import SMBus

        self._bus = SMBus(config.I2C_BUS)
        try:
            self._command(
                0xAE,               # display off
                0xD5, 0x80,         # clock
                0xA8, 0x3F,         # multiplex: 64 rows
                0xD3, 0x00,         # no vertical offset
                0x40,               # start line 0
                0xAD, 0x8B,         # DC-DC on
                0xA1,               # mirror horizontally (screen the right way round)
                0xC8,               # scan rows top to bottom
                0xDA, 0x12,         # COM pins layout
                0x81, 0xCF,         # contrast
                0xD9, 0x22,         # pre-charge
                0xDB, 0x40,         # VCOM level
                0xA4,               # show RAM content
                0xA6,               # not inverted
            )
        except OSError as e:
            self._bus.close()
            raise RuntimeError(f"No OLED at 0x{config.OLED_ADDR:02X} on I2C bus {config.I2C_BUS} ({e})") from e
        self.show(None)
        self._command(0xAF)         # display on

    def _command(self, *cmds):
        for c in cmds:
            self._bus.write_byte_data(config.OLED_ADDR, 0x00, c)

    def show(self, image):
        """Send a 128x64 mode-"1" Pillow image (None = blank)."""
        px = image.load() if image is not None else None
        for page in range(H // 8):
            self._command(0xB0 + page, COLUMN_OFFSET & 0x0F, 0x10 | (COLUMN_OFFSET >> 4))
            row = bytearray(W)
            if px is not None:
                y0 = page * 8
                for x in range(W):
                    b = 0
                    for bit in range(8):
                        if px[x, y0 + bit]:
                            b |= 1 << bit
                    row[x] = b
            for i in range(0, W, 32):  # I2C block writes are limited to 32 bytes
                self._bus.write_i2c_block_data(config.OLED_ADDR, 0x40, list(row[i:i + 32]))

    def off(self):
        self._command(0xAE)

    def close(self):
        self._bus.close()


ANSWER_LINES = 4               # text lines on screen at once
ANSWER_FIRST_HOLD = 2.5        # s before the answer starts scrolling
ANSWER_SCROLL_EVERY = 1.5      # s per line scrolled
ANSWER_END_HOLD = 3.0          # s on the last lines before the face comes back
FONT_SIZE = 12                 # Aileron (built into Pillow): readable from a distance
LINE_STEP = 16                 # pixels between text lines (4 lines on 64 px)
TEXT_WIDTH = W - 1             # pixels a text line may use (drawn from x = 1)

_font = None


def font():
    """Pillow's built-in Aileron at FONT_SIZE, or its tiny bitmap font if FreeType is missing."""
    global _font
    if _font is None:
        from PIL import ImageFont
        try:
            _font = ImageFont.load_default(FONT_SIZE)
        except (TypeError, ImportError, OSError):     # old Pillow or no FreeType
            _font = ImageFont.load_default()
    return _font


def _width(text):
    """Drawn width in pixels. Measured by drawing it: in 1-bit mode the font's own
    measurement comes up a few pixels short, which cut letters off at the edge."""
    from PIL import Image, ImageDraw

    if not text:
        return 0
    img = Image.new("1", (8 * len(text) + 16, 24), 0)
    ImageDraw.Draw(img).text((0, 0), text, font=font(), fill=1)
    box = img.getbbox()
    return box[2] if box else 0


def wrap_answer(text):
    """Split text into lines that fit the screen's width (by pixels, not characters)."""
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if _width(candidate) <= TEXT_WIDTH or not line:
            line = candidate
        else:
            lines.append(line)
            line = word
        while _width(line) > TEXT_WIDTH and len(line) > 1:   # a single word too long: cut it
            cut = len(line) - 1
            while cut > 1 and _width(line[:cut]) > TEXT_WIDTH:
                cut -= 1
            lines.append(line[:cut])
            line = line[cut:]
    lines.append(line)
    return lines


def answer_window(lines, elapsed):
    """The lines to show `elapsed` s after an answer appeared, or None once it's done."""
    steps = max(0, len(lines) - ANSWER_LINES)
    if elapsed >= ANSWER_FIRST_HOLD + steps * ANSWER_SCROLL_EVERY + ANSWER_END_HOLD:
        return None
    i = 0 if elapsed < ANSWER_FIRST_HOLD else \
        min(steps, int((elapsed - ANSWER_FIRST_HOLD) / ANSWER_SCROLL_EVERY) + 1)
    return tuple(lines[i:i + ANSWER_LINES])


def text_image(lines):
    from PIL import Image, ImageDraw

    img = Image.new("1", (W, H), 0)
    d = ImageDraw.Draw(img)
    lines = [str(l) for l in lines][:5]
    step = LINE_STEP if len(lines) <= ANSWER_LINES else H // len(lines)
    for i, line in enumerate(lines):
        while line and _width(line) > TEXT_WIDTH:          # too wide: trim
            line = line[:-1]
        d.text((1, i * step), line, font=font(), fill=1)
    return img


class Display:
    def __init__(self):
        from robot import face

        self._face = face
        self._oled = SH1106()
        self._expression, self._look, self._text = "normal", 0, None
        self._shown = "normal"        # the expression the face is showing or heading to
        self._transition = None       # (from expression, to expression, start time)
        self._answer = None           # (wrapped lines, time shown)
        # on_frame(bytes): called with each new picture (1024 bytes, 1 bit per pixel, rows
        # of 16 bytes, high bit = leftmost pixel), at most every FRAME_EVERY s. main.py
        # publishes it so the web remote can show the screen.
        self.on_frame = None
        self._frame = None            # latest picture not sent yet
        self._frame_sent = 0.0
        self._running = True
        self._thread = threading.Thread(target=self._loop, name="display", daemon=True)
        self._thread.start()

    def set_face(self, expression, look=0):
        """expression: one of face.EXPRESSIONS. look: -1 left, 0 ahead, 1 right."""
        self._expression, self._look = expression, look

    def show_text(self, lines):
        """Replace the face with up to 5 lines of text (e.g. the low-battery message)."""
        self._text = tuple(str(l) for l in lines[:5])

    def show_answer(self, text):
        """Show an answer over the face, scrolling if it's long; the face comes back after."""
        self._answer = (wrap_answer(text), time.monotonic())

    def clear_answer(self):
        self._answer = None

    def _loop(self):
        next_blink = time.monotonic() + random.uniform(*BLINK_EVERY)
        last = None
        while self._running:
            now = time.monotonic()
            blink = now >= next_blink
            if now >= next_blink + BLINK_LENGTH:
                next_blink = now + random.uniform(*BLINK_EVERY)
            answer = self._answer
            window = answer and answer_window(answer[0], now - answer[1])
            if answer and window is None:
                self._answer = None
            lines = self._text or window
            t = self._transition_step(now)
            if lines:
                key = (lines,)
            elif t is not None:                       # no blinking mid-transition
                key = ("transition", self._transition[:2], t, self._look)
            else:
                key = (self._expression, self._look, blink)
            if key != last:
                last = key
                if lines:
                    img = text_image(lines)
                elif t is not None:
                    img = self._face.transition(*self._transition[:2], t, self._look)
                else:
                    img = self._face.render(self._expression, self._look, blink)
                self._frame = img
                try:
                    self._oled.show(img)
                except OSError as e:
                    log.warning("OLED write failed: %s", e)
            # every frame of a transition goes out, or the remote would show 1 or 2 of them
            due = now - self._frame_sent >= FRAME_EVERY or t is not None
            if self._frame is not None and self.on_frame and due:
                frame, self._frame, self._frame_sent = self._frame, None, now
                try:
                    self.on_frame(frame.convert("1").tobytes())
                except Exception as e:
                    log.debug("on_frame: %s", e)
            time.sleep(0.05)

    def _transition_step(self, now):
        """Start an animated transition when the expression changes into or out of an
        ANIMATED one; return how far along it is (0..1), or None when there is none."""
        new = self._expression
        if new != self._shown:
            old = self._shown
            if self._transition is not None:          # changed again mid-way: leave from
                old_from, _, start = self._transition  # whatever the screen shows now
                if (now - start) / TRANSITION_TIME < self._face.CLOSE_PART:
                    old = old_from
            self._shown = new
            self._transition = (old, new, now) if old in ANIMATED or new in ANIMATED else None
        if self._transition is None:
            return None
        t = (now - self._transition[2]) / TRANSITION_TIME
        if t >= 1:
            self._transition = None
            return None
        return t

    def close(self):
        self._running = False
        self._thread.join(timeout=1)
        if not self._text:          # keep a last message (e.g. "battery empty") on screen
            try:
                self._oled.off()
            except OSError:
                pass
        self._oled.close()


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 2 and sys.argv[1] == "--text":
        oled = SH1106()
        oled.show(text_image(sys.argv[2:]))
        oled.close()                # the screen keeps the picture after we exit
        sys.exit()

    from robot import face

    d = Display()
    try:
        for e in face.EXPRESSIONS:
            print(e)
            d.set_face(e)
            time.sleep(2)
        for look in (-1, 1, 0):
            d.set_face("normal", look)
            time.sleep(1)
    finally:
        d.close()
