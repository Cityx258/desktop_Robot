"""The robot's face, drawn for the 128x64 OLED: a friendly little robot.

Two big rounded-square eyes with a pixel shine and a smile made of LED segments, on a
black screen. Blinks are flat bars, happy eyes are chevrons: a robot's face, kept soft.
Only the eyes and mouth change between expressions. Pure Pillow, no hardware: render()
returns an image, hw/display.py sends it.

transition() draws the frames between two expressions: the old face squeezes shut, the
new one pops open with a little bounce. hw/display.py plays it into and out of "uwu".

Preview every expression on a computer:
    python -m robot.face            # writes face_preview.png and face_transition.png
"""

from PIL import Image, ImageDraw

W, H = 128, 64
EYE_Y = 26                         # centre of the eyes
EYE_X = (43, 85)
EYE_W, EYE_H = 22, 24              # an open eye
EYE_R = 6                          # corner radius of the eyes
MOUTH_Y = 50
LOOK_SHIFT = 5                     # pixels the eyes move when looking left/right

EXPRESSIONS = ("normal", "happy", "listening", "thinking", "confused", "sleepy", "scared",
               "surprised", "curious", "singing", "singing2",   # singing/singing2: two beats
               "uwu")


def _box(d, box, r, fill=None, outline=None, width=1):
    """A rounded rectangle, built from rectangles and corner ellipses.
    Not rounded_rectangle(): the Pi's Pillow (9.4, Debian) leaves a dark line down the
    middle of it."""
    x0, y0, x1, y1 = box
    r = max(0, min(r, (x1 - x0) // 2, (y1 - y0) // 2))
    corners = [(x0, y0), (x1 - 2 * r, y0), (x0, y1 - 2 * r), (x1 - 2 * r, y1 - 2 * r)]
    if fill is not None:
        d.rectangle((x0 + r, y0, x1 - r, y1), fill=fill)
        d.rectangle((x0, y0 + r, x1, y1 - r), fill=fill)
        for x, y in corners:
            d.ellipse((x, y, x + 2 * r, y + 2 * r), fill=fill)
    if outline is not None:
        w = width - 1
        d.rectangle((x0 + r, y0, x1 - r, y0 + w), fill=outline)               # top
        d.rectangle((x0 + r, y1 - w, x1 - r, y1), fill=outline)               # bottom
        d.rectangle((x0, y0 + r, x0 + w, y1 - r), fill=outline)               # left
        d.rectangle((x1 - w, y0 + r, x1, y1 - r), fill=outline)               # right
        for (x, y), start in zip(corners, (180, 270, 90, 0)):
            d.arc((x, y, x + 2 * r, y + 2 * r), start=start, end=start + 90,
                  fill=outline, width=width)


def _eye(d, cx, cy, scale=1.0, lid=0.0):
    """A filled rounded-square eye with a pixel shine. lid: 0 open .. 1 closed, from the top."""
    w, h = round(EYE_W * scale), round(EYE_H * scale)
    box = (cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2)
    _box(d, box, EYE_R, fill=1)
    if lid > 0:                                                    # a flat eyelid
        d.rectangle((box[0] - 1, box[1] - 1, box[2] + 1, box[1] + round(h * lid)), fill=0)
    else:                                                          # shine: two pixel squares
        x, y = box[0] + 4, box[1] + 4
        d.rectangle((x, y, x + 3, y + 3), fill=0)
        d.rectangle((x + 5, y + 5, x + 6, y + 6), fill=0)


def _bar(d, cx, cy, half_w=10, h=3):
    """A closed eye: a flat bar, like a robot's shutter."""
    _box(d, (cx - half_w, cy - h // 2, cx + half_w, cy + h - h // 2), 1, fill=1)


def _chevron(d, cx, cy):
    """A happy closed eye: ^"""
    d.line((cx - 9, cy + 4, cx, cy - 4, cx + 9, cy + 4), fill=1, width=3)


def _smile(d, m, segments=5):
    """A smile made of LED segments, the ends higher than the middle."""
    lift = {3: (-1, 1, -1), 5: (-2, 0, 1, 0, -2)}[segments]
    start = m - 2 * (segments - 1) - 1
    for i, dy in enumerate(lift):
        x = start + 4 * i
        d.rectangle((x, MOUTH_Y + dy, x + 2, MOUTH_Y + dy + 1), fill=1)


def _flat(d, m, half_w=4):
    d.rectangle((m - half_w, MOUTH_Y, m + half_w, MOUTH_Y + 1), fill=1)


def _zigzag(d, m, half_w=8):
    pts = [(m - half_w + 4 * i, MOUTH_Y + (1 if i % 2 else -1)) for i in range(half_w // 2 + 1)]
    d.line(pts, fill=1, width=2)


def _open(d, m, half_w, h):
    """An open mouth: a box, flat on top, rounded below."""
    _box(d, (m - half_w, MOUTH_Y - 2, m + half_w, MOUTH_Y - 2 + h), 2, fill=1)
    d.rectangle((m - half_w, MOUTH_Y - 2, m + half_w, MOUTH_Y - 1), fill=1)


def _u(d, cx, cy):
    """A UwU eye: a thick U."""
    d.line((cx - 8, cy - 7, cx - 8, cy), fill=1, width=3)
    d.line((cx + 7, cy - 7, cx + 7, cy), fill=1, width=3)
    d.arc((cx - 9, cy - 8, cx + 9, cy + 8), start=0, end=180, fill=1, width=3)


def _note(d, x, y, double=False):
    """A music note with its head at (x, y): an eighth note, or two beamed ones."""
    d.ellipse((x, y, x + 3, y + 2), fill=1)
    d.line((x + 3, y + 1, x + 3, y - 6), fill=1)
    if double:
        d.ellipse((x + 6, y - 1, x + 9, y + 1), fill=1)
        d.line((x + 9, y, x + 9, y - 7), fill=1)
        d.line((x + 3, y - 6, x + 9, y - 7), fill=1, width=2)
    else:
        d.line((x + 3, y - 6, x + 6, y - 3), fill=1)


def render(expression="normal", look=0, blink=False):
    """look: -1 left, 0 ahead, 1 right. blink: eyes closed for this frame."""
    img = Image.new("1", (W, H), 0)
    d = ImageDraw.Draw(img)
    dx = int(look * LOOK_SHIFT)
    m = 64 + dx                                       # mouth centre
    ex = [x + dx for x in EYE_X]

    if expression == "happy":                   # ^ ^ eyes, open smile
        for x in ex:
            _chevron(d, x, EYE_Y)
        _open(d, m, 7, 8)
        return img

    if expression in ("singing", "singing2"):   # ^ ^ eyes, mouth open to the beat, notes
        beat = expression == "singing2"
        for x in ex:
            _chevron(d, x, EYE_Y)
        _open(d, m, 4, 8 if beat else 5)
        _note(d, 6, 14 if beat else 18, double=not beat)       # notes bob up and down
        _note(d, W - 16, 18 if beat else 14, double=beat)
        return img

    if expression == "uwu":                     # U U eyes, a little w mouth, blushing cheeks
        for x in ex:
            _u(d, x, EYE_Y)
        d.line((m - 8, MOUTH_Y - 3, m - 4, MOUTH_Y + 2, m, MOUTH_Y - 2, m + 4, MOUTH_Y + 2,
                m + 8, MOUTH_Y - 3), fill=1, width=2)
        for x in (ex[0] - 14, ex[1] + 6):       # /// blush, outside the eyes
            for i in range(3):
                d.line((x + 3 * i, EYE_Y + 16, x + 3 * i + 3, EYE_Y + 12), fill=1)
        return img

    if blink:                                   # shutters down
        for x in ex:
            _bar(d, x, EYE_Y + 2)
        _smile(d, m)
        return img

    if expression == "listening":               # tall attentive eyes, little square "o"
        for x in ex:
            _eye(d, x, EYE_Y, 1.1)
        _box(d, (m - 3, MOUTH_Y - 3, m + 3, MOUTH_Y + 3), 1, outline=1, width=2)
    elif expression == "thinking":              # eyes glance up and to the side, loading dots
        for x in EYE_X:
            _eye(d, x + 4, EYE_Y - 3, 0.85, lid=0.25)
        _flat(d, m)
        for i in range(3):
            d.rectangle((108 + 6 * i, 5, 110 + 6 * i, 7), fill=1)
    elif expression == "confused":              # one eye squinting, crooked mouth
        _eye(d, ex[0], EYE_Y)
        _bar(d, ex[1], EYE_Y + 2, half_w=9, h=4)
        _zigzag(d, m, 6)
    elif expression == "scared":                # empty eyes with tiny pupils, wobbly mouth
        for x in ex:
            _box(d, (x - 11, EYE_Y - 12, x + 11, EYE_Y + 12), EYE_R, outline=1, width=2)
            d.rectangle((x - 2, EYE_Y - 2, x + 2, EYE_Y + 2), fill=1)
        _zigzag(d, m)
    elif expression == "surprised":             # big eyes, open mouth
        for x in ex:
            _eye(d, x, EYE_Y, 1.15)
        _box(d, (m - 4, MOUTH_Y - 4, m + 4, MOUTH_Y + 5), 3, fill=1)
    elif expression == "curious":               # big shiny eyes, tiny smile
        for x in ex:
            _eye(d, x, EYE_Y, 1.15)
        _smile(d, m, 3)
    elif expression == "sleepy":                # half-closed eyes, flat little mouth, z
        for x in ex:
            _eye(d, x, EYE_Y + 2, 0.9, lid=0.55)
        _flat(d, m, 3)
        d.line((112, 6, 118, 6, 112, 12, 118, 12), fill=1)
    else:                                       # normal: big shiny eyes, LED smile
        for x in ex:
            _eye(d, x, EYE_Y)
        _smile(d, m)
    return img


EYE_BAND = (0, 45)                 # rows squeezed around EYE_Y in a transition
MOUTH_BAND = (45, H)               # rows squeezed around MOUTH_Y
CLOSE_PART = 0.4                   # share of a transition spent closing the old face


def _squeeze(img, band, cy, s):
    """Scale the rows of band vertically by s around row cy, in place. Done in greyscale and
    thresholded low, so a face squeezed thin stays a bar instead of vanishing."""
    y0, y1 = band
    h = max(1, round((y1 - y0) * s))
    part = img.crop((0, y0, W, y1)).convert("L").resize((W, h), Image.BOX)
    part = part.point(lambda v: 255 if v > 40 else 0).convert("1")
    out = Image.new("1", (W, y1 - y0), 0)
    out.paste(part, (0, round(cy - (cy - y0) * s) - y0))
    img.paste(out, (0, y0))


def transition(old, new, t, look=0):
    """A frame between expression old and expression new, t 0..1."""
    if t < CLOSE_PART:                                 # old face squeezes shut, easing in
        u = t / CLOSE_PART
        img, s = render(old, look), 1 - u * u
    else:                                              # new face pops open, overshooting
        u = (t - CLOSE_PART) / (1 - CLOSE_PART) - 1
        img, s = render(new, look), 1 + 2.7 * u ** 3 + 1.7 * u ** 2   # ease-out-back
    s = max(s, 0.06)
    _squeeze(img, EYE_BAND, EYE_Y, s)
    _squeeze(img, MOUTH_BAND, MOUTH_Y, s)
    return img


if __name__ == "__main__":
    frames = [(e, 0, False) for e in EXPRESSIONS] + [("normal", -1, False), ("normal", 1, False),
                                                     ("normal", 0, True)]
    sheet = Image.new("1", ((W + 4) * 3, (H + 4) * 5), 1)
    for i, (e, look, blink) in enumerate(frames):
        sheet.paste(render(e, look, blink), ((i % 3) * (W + 4) + 2, (i // 3) * (H + 4) + 2))
    sheet.save("face_preview.png")
    print("Wrote face_preview.png:", ", ".join(EXPRESSIONS), "+ look left/right + blink")

    steps = [i / 9 for i in range(10)]
    strip = Image.new("1", ((W + 4) * len(steps), (H + 4) * 2), 1)
    for row, (a, b) in enumerate((("normal", "uwu"), ("uwu", "normal"))):
        for i, t in enumerate(steps):
            strip.paste(transition(a, b, t), (i * (W + 4) + 2, row * (H + 4) + 2))
    strip.save("face_transition.png")
    print("Wrote face_transition.png: normal -> uwu, uwu -> normal")
