"""The robot's face, drawn for the 128x64 OLED: a chibi pixel-art Miku head.

Big twin tails flaring out from hair ties, a hair dome with pointed bangs (a long lock
between the eyes) and side locks framing a round face. Only the eyes and mouth change
between expressions. Pure Pillow, no hardware: render() returns an image, hw/display.py
sends it.

Preview every expression on a computer:
    python -m robot.face            # writes face_preview.png
"""

from PIL import Image, ImageDraw

W, H = 128, 64
EYE_Y = 38
EYE_X = (54, 74)
MOUTH_Y = 53
LOOK_SHIFT = 3                     # pixels the eyes move when looking left/right

EXPRESSIONS = ("normal", "happy", "listening", "thinking", "confused", "sleepy", "scared",
               "surprised", "curious", "singing", "singing2")   # singing/singing2: two beats

_HAIR = None                       # the hair, drawn once


def _mirror(points):
    return [(W - 1 - x, y) for x, y in points]


def _hair():
    """Tails, hair, bangs and hair ties: everything that never changes."""
    img = Image.new("1", (W, H), 0)
    d = ImageDraw.Draw(img)

    # Twin tails: filled, flaring out and down from the hair ties, a strand line in each.
    tail = [(38, 9), (29, 6), (21, 10), (15, 20), (11, 34), (10, 48), (13, 63), (24, 63),
            (25, 52), (27, 38), (31, 25), (36, 17)]
    for t in (tail, _mirror(tail)):
        d.polygon(t, fill=1)
    strand = [(27, 12), (20, 28), (17, 44), (18, 63)]
    d.line(strand, fill=0)
    d.line(_mirror(strand), fill=0)

    # Hair: a filled dome with a dark edge (so it stands apart from the tails).
    d.ellipse((34, 1, 94, 66), fill=1, outline=0)
    d.ellipse((35, 2, 93, 65), outline=0)

    # Face: a big round dark area, with the bangs' pointed edge high on the forehead
    # (a longer lock in the middle) and thin side locks down the cheeks.
    face = Image.new("1", (W, H), 0)
    fd = ImageDraw.Draw(face)
    fd.ellipse((40, 12, 88, 76), fill=1)
    edge = [(40, 34), (43, 20), (47, 25), (51, 16), (55, 23), (59, 15), (62, 22), (64, 28),
            (66, 22), (69, 15), (73, 23), (77, 16), (81, 25), (85, 20), (88, 34)]
    fd.polygon([(40, 0)] + edge + [(88, 0)], fill=0)               # keep the bangs lit
    for x in (41, 84):                                               # side locks stay lit
        fd.rectangle((x, 20, x + 2, 52), fill=0)
    img.paste(0, mask=face)
    d.line((60, 4, 59, 15), fill=0)                                  # strands in the bangs
    d.line((68, 4, 69, 15), fill=0)
    d.line((50, 7, 51, 16), fill=0)
    d.line((78, 7, 77, 16), fill=0)

    # Hair ties at the roots of the tails.
    for tie in ([(33, 6), (38, 3), (41, 10), (36, 13)],):
        d.polygon(tie, fill=0, outline=1)
        d.polygon(_mirror(tie), fill=0, outline=1)
    return img


def _eye(d, cx, cy, open_=1.0):
    """Big round chibi eye: dark inside, a thick lash on top, a lit lower half and a sparkle."""
    h = max(2, round(7 * open_))
    d.ellipse((cx - 5, cy - h, cx + 5, cy + 6), outline=1)
    d.arc((cx - 5, cy - h, cx + 5, cy + 6), start=200, end=340, fill=1, width=2)   # lash
    d.line((cx + 4, cy - h + 1, cx + 7, cy - h - 1), fill=1)                       # flick
    d.chord((cx - 5, cy - 1, cx + 5, cy + 6), start=0, end=180, fill=1)            # lower half
    if h >= 5:
        d.rectangle((cx - 3, cy - h + 3, cx - 2, cy - h + 4), fill=1)              # sparkle


def _blush(d, dx):
    for cx in (EYE_X[0] - 1 + dx, EYE_X[1] + 1 + dx):
        for i in range(3):
            d.point((cx - 3 + 3 * i, 50), fill=1)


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


def _cat_mouth(d, cx, cy):
    """A little "w" mouth."""
    d.line((cx - 3, cy - 1, cx - 1, cy + 1, cx, cy, cx + 1, cy + 1, cx + 3, cy - 1), fill=1)


def render(expression="normal", look=0, blink=False):
    """look: -1 left, 0 ahead, 1 right. blink: eyes closed for this frame."""
    global _HAIR
    if _HAIR is None:
        _HAIR = _hair()
    img = _HAIR.copy()
    d = ImageDraw.Draw(img)
    dx = int(look * LOOK_SHIFT)
    m = 64 + dx                                       # mouth centre
    ex = [x + dx for x in EYE_X]

    if expression == "happy":                   # ^ ^ eyes, blush, open smile
        for x in ex:
            d.line((x - 4, EYE_Y + 2, x, EYE_Y - 2, x + 4, EYE_Y + 2), fill=1, width=2)
        _blush(d, dx)
        d.chord((m - 4, MOUTH_Y - 3, m + 4, MOUTH_Y + 4), start=0, end=180, fill=1)
        return img

    if expression in ("singing", "singing2"):   # eyes closed, mouth open to the beat, notes
        beat = expression == "singing2"
        for x in ex:
            d.arc((x - 5, EYE_Y - 2, x + 5, EYE_Y + 6), start=200, end=340, fill=1, width=2)
        _blush(d, dx)
        if beat:
            d.ellipse((m - 3, MOUTH_Y - 3, m + 3, MOUTH_Y + 4), fill=1)
        else:
            d.chord((m - 3, MOUTH_Y - 2, m + 3, MOUTH_Y + 3), start=0, end=180, fill=1)
        _note(d, 1, 10 if beat else 13, double=not beat)       # notes bob up and down
        _note(d, W - 11, 13 if beat else 10, double=beat)
        return img

    if blink:                                   # closed eyes: little smiling curves
        for x in ex:
            d.arc((x - 5, EYE_Y - 3, x + 5, EYE_Y + 3), start=20, end=160, fill=1, width=2)
        _blush(d, dx)
        _cat_mouth(d, m, MOUTH_Y)
        return img

    if expression == "listening":               # wide eyes, little "o" mouth
        for x in ex:
            _eye(d, x, EYE_Y, 1.2)
        d.ellipse((m - 2, MOUTH_Y - 2, m + 2, MOUTH_Y + 3), outline=1)
    elif expression == "thinking":              # eyes glance up and to the side, flat mouth
        for x in EYE_X:
            _eye(d, x + 2, EYE_Y - 1, 0.8)
        d.line((m - 3, MOUTH_Y, m + 3, MOUTH_Y), fill=1)
    elif expression == "confused":              # one eye squinting, crooked mouth
        _eye(d, ex[0], EYE_Y)
        d.line((ex[1] - 5, EYE_Y - 1, ex[1] + 5, EYE_Y + 2), fill=1, width=2)
        d.line((m - 4, MOUTH_Y + 1, m, MOUTH_Y - 1, m + 4, MOUTH_Y + 1), fill=1)
    elif expression == "scared":                # wide empty eyes with tiny pupils, wobbly mouth
        for x in ex:
            d.ellipse((x - 5, EYE_Y - 7, x + 5, EYE_Y + 6), outline=1)
            d.rectangle((x - 1, EYE_Y - 1, x + 1, EYE_Y + 1), fill=1)
        d.line([(m - 5 + 2 * i, MOUTH_Y + (1 if i % 2 else -1)) for i in range(6)], fill=1)
    elif expression == "surprised":             # wide eyes, "O" mouth
        for x in ex:
            _eye(d, x, EYE_Y, 1.3)
        d.ellipse((m - 3, MOUTH_Y - 3, m + 3, MOUTH_Y + 4), fill=1)
    elif expression == "curious":               # wide sparkly eyes, blush, tiny smile
        for x in ex:
            _eye(d, x, EYE_Y, 1.25)
        _blush(d, dx)
        d.arc((m - 3, MOUTH_Y - 3, m + 3, MOUTH_Y + 1), start=20, end=160, fill=1)
    elif expression == "sleepy":                # half-closed eyes, flat little mouth
        for x in ex:
            _eye(d, x, EYE_Y + 2, 0.35)
        d.line((m - 2, MOUTH_Y, m + 2, MOUTH_Y), fill=1)
    else:                                       # normal: big eyes, blush, cat mouth
        for x in ex:
            _eye(d, x, EYE_Y)
        _blush(d, dx)
        _cat_mouth(d, m, MOUTH_Y)
    return img


if __name__ == "__main__":
    frames = [(e, 0, False) for e in EXPRESSIONS] + [("normal", -1, False), ("normal", 1, False),
                                                     ("normal", 0, True)]
    sheet = Image.new("1", ((W + 4) * 3, (H + 4) * 3), 1)
    for i, (e, look, blink) in enumerate(frames):
        sheet.paste(render(e, look, blink), ((i % 3) * (W + 4) + 2, (i // 3) * (H + 4) + 2))
    sheet.save("face_preview.png")
    print("Wrote face_preview.png:", ", ".join(EXPRESSIONS), "+ look left/right + blink")
