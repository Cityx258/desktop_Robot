"""The robot's face, drawn for the 128x64 OLED: a friendly little robot.

Two big rounded eyes with a shine, a small mouth and rosy cheeks, on a black screen.
Only the eyes and mouth change between expressions. Pure Pillow, no hardware: render()
returns an image, hw/display.py sends it.

Preview every expression on a computer:
    python -m robot.face            # writes face_preview.png
"""

from PIL import Image, ImageDraw

W, H = 128, 64
EYE_Y = 26                         # centre of the eyes
EYE_X = (43, 85)
EYE_W, EYE_H = 20, 26              # an open eye
MOUTH_Y = 50
CHEEK_Y = 45
LOOK_SHIFT = 5                     # pixels the eyes move when looking left/right

EXPRESSIONS = ("normal", "happy", "listening", "thinking", "confused", "sleepy", "scared",
               "surprised", "curious", "singing", "singing2")   # singing/singing2: two beats


def _pill(d, box, fill=None, outline=None, width=1):
    """A rectangle with fully rounded ends (top and bottom), from ellipses and a rectangle.
    Not rounded_rectangle(): the Pi's Pillow (9.4, Debian) leaves a dark line down the
    middle of it."""
    x0, y0, x1, y1 = box
    r = (x1 - x0) // 2
    if fill is not None:
        d.ellipse((x0, y0, x1, y0 + 2 * r), fill=fill)
        d.ellipse((x0, y1 - 2 * r, x1, y1), fill=fill)
        d.rectangle((x0, y0 + r, x1, y1 - r), fill=fill)
    if outline is not None:
        d.arc((x0, y0, x1, y0 + 2 * r), start=180, end=360, fill=outline, width=width)
        d.arc((x0, y1 - 2 * r, x1, y1), start=0, end=180, fill=outline, width=width)
        for x in (x0, x1 - width + 1):
            d.rectangle((x, y0 + r, x + width - 1, y1 - r), fill=outline)


def _eye(d, cx, cy, scale=1.0, lid=0.0):
    """A filled rounded eye with a shine. lid: 0 open .. 1 closed, from the top."""
    w, h = round(EYE_W * scale), round(EYE_H * scale)
    box = (cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2)
    _pill(d, box, fill=1)
    if lid > 0:                                                    # a flat eyelid
        d.rectangle((box[0] - 1, box[1] - 1, box[2] + 1, box[1] + round(h * lid)), fill=0)
    else:                                                          # shine, top-left
        s = max(3, round(5 * scale))
        x, y = box[0] + 4, box[1] + 4
        d.ellipse((x, y, x + s, y + s), fill=0)
        d.point((x + s + 2, y + s + 2), fill=0)


def _closed(d, cx, cy, up=True):
    """A closed eye: a thick curve, smiling (^) when up, resting when not."""
    box = (cx - 9, cy - 5, cx + 9, cy + 7) if up else (cx - 9, cy - 7, cx + 9, cy + 5)
    d.arc(box, start=200, end=340, fill=1, width=3) if up else \
        d.arc(box, start=20, end=160, fill=1, width=3)


def _cheeks(d, dx):
    """Two rosy cheeks, dotted so they read lighter than the eyes."""
    for cx in (EYE_X[0] - 8 + dx, EYE_X[1] + 8 + dx):
        for x in range(cx - 4, cx + 5, 2):
            for y in (CHEEK_Y, CHEEK_Y + 2):
                d.point((x + (y - CHEEK_Y) // 2, y), fill=1)


def _smile(d, m, wide=6):
    d.arc((m - wide, MOUTH_Y - 5, m + wide, MOUTH_Y + 2), start=25, end=155, fill=1, width=2)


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

    if expression == "happy":                   # ^ ^ eyes, cheeks, open smile
        for x in ex:
            _closed(d, x, EYE_Y)
        _cheeks(d, dx)
        d.chord((m - 6, MOUTH_Y - 6, m + 6, MOUTH_Y + 5), start=0, end=180, fill=1)
        return img

    if expression in ("singing", "singing2"):   # eyes closed, mouth open to the beat, notes
        beat = expression == "singing2"
        for x in ex:
            _closed(d, x, EYE_Y)
        _cheeks(d, dx)
        if beat:
            d.ellipse((m - 4, MOUTH_Y - 4, m + 4, MOUTH_Y + 4), fill=1)
        else:
            d.chord((m - 4, MOUTH_Y - 3, m + 4, MOUTH_Y + 3), start=0, end=180, fill=1)
        _note(d, 6, 14 if beat else 18, double=not beat)       # notes bob up and down
        _note(d, W - 16, 18 if beat else 14, double=beat)
        return img

    if blink:                                   # closed eyes: resting curves
        for x in ex:
            _closed(d, x, EYE_Y + 2, up=False)
        _cheeks(d, dx)
        _smile(d, m)
        return img

    if expression == "listening":               # tall attentive eyes, little "o" mouth
        for x in ex:
            _eye(d, x, EYE_Y, 1.1)
        d.ellipse((m - 3, MOUTH_Y - 3, m + 3, MOUTH_Y + 3), outline=1, width=2)
    elif expression == "thinking":              # eyes glance up and to the side, three dots
        for x in EYE_X:
            _eye(d, x + 4, EYE_Y - 3, 0.85, lid=0.2)
        d.line((m - 4, MOUTH_Y, m + 4, MOUTH_Y), fill=1, width=2)
        for i in range(3):
            d.rectangle((110 + 5 * i, 5, 111 + 5 * i, 6), fill=1)
    elif expression == "confused":              # one eye squinting, crooked mouth
        _eye(d, ex[0], EYE_Y)
        _eye(d, ex[1], EYE_Y + 3, 0.85, lid=0.55)
        d.line((m - 6, MOUTH_Y + 1, m - 2, MOUTH_Y - 1, m + 2, MOUTH_Y + 1, m + 6, MOUTH_Y - 1),
               fill=1, width=2)
    elif expression == "scared":                # empty eyes with tiny pupils, wobbly mouth
        for x in ex:
            _pill(d, (x - 10, EYE_Y - 13, x + 10, EYE_Y + 13), outline=1, width=2)
            d.rectangle((x - 2, EYE_Y - 2, x + 2, EYE_Y + 2), fill=1)
        d.line([(m - 8 + 3 * i, MOUTH_Y + (1 if i % 2 else -1)) for i in range(6)],
               fill=1, width=2)
    elif expression == "surprised":             # big eyes, "O" mouth
        for x in ex:
            _eye(d, x, EYE_Y, 1.15)
        d.ellipse((m - 4, MOUTH_Y - 5, m + 4, MOUTH_Y + 5), fill=1)
    elif expression == "curious":               # big shiny eyes, cheeks, tiny smile
        for x in ex:
            _eye(d, x, EYE_Y, 1.15)
        _cheeks(d, dx)
        _smile(d, m, 4)
    elif expression == "sleepy":                # half-closed eyes, flat little mouth, z
        for x in ex:
            _eye(d, x, EYE_Y + 2, 0.9, lid=0.55)
        d.line((m - 3, MOUTH_Y, m + 3, MOUTH_Y), fill=1, width=2)
        d.line((112, 6, 118, 6, 112, 12, 118, 12), fill=1)
    else:                                       # normal: big shiny eyes, cheeks, smile
        for x in ex:
            _eye(d, x, EYE_Y)
        _cheeks(d, dx)
        _smile(d, m)
    return img


if __name__ == "__main__":
    frames = [(e, 0, False) for e in EXPRESSIONS] + [("normal", -1, False), ("normal", 1, False),
                                                     ("normal", 0, True)]
    sheet = Image.new("1", ((W + 4) * 3, (H + 4) * 5), 1)
    for i, (e, look, blink) in enumerate(frames):
        sheet.paste(render(e, look, blink), ((i % 3) * (W + 4) + 2, (i // 3) * (H + 4) + 2))
    sheet.save("face_preview.png")
    print("Wrote face_preview.png:", ", ".join(EXPRESSIONS), "+ look left/right + blink")
