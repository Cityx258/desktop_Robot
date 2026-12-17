"""The robot's face, drawn for the 128x64 OLED: a kawaii face wearing a headset.

Every expression wears the same headset (headband over the top, ear cups on both
sides, a mic arm on the left); the eyes and mouth change. Pure Pillow, no hardware:
render() returns an image, hw/display.py sends it.

Preview every expression on a computer:
    python -m robot.face            # writes face_preview.png
"""

from PIL import Image, ImageDraw

W, H = 128, 64
EYE_Y = 30
EYE_X = (46, 82)
EYE_W, EYE_H = 22, 26
LOOK_SHIFT = 8                     # pixels the eyes move when looking left/right

EXPRESSIONS = ("normal", "happy", "listening", "thinking", "confused", "sleepy", "scared",
               "surprised", "curious")


def _headset(d):
    """Headband, ear cups and mic arm. Doesn't move when the eyes look around."""
    d.arc((10, 3, 117, 75), start=185, end=355, fill=1, width=3)      # headband
    for x0, x1 in ((2, 17), (110, 125)):                              # ear cups
        d.rounded_rectangle((x0, 22, x1, 48), radius=6, fill=1)
        d.rounded_rectangle((x0 + 4, 28, x1 - 4, 42), radius=3, fill=0)
        d.rectangle((x0 + 6, 31, x1 - 6, 39), fill=1)                 # little light
    d.line((10, 48, 14, 56, 26, 60), fill=1, width=2)                 # mic arm
    d.ellipse((24, 56, 32, 63), fill=1)                               # mic


def _eye(d, cx, cy, w, h):
    r = min(w, h) // 3
    d.rounded_rectangle((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2), radius=r, fill=1)


def _sparkly_eye(d, cx, cy, w, h):
    """Big round eye with a large and a small highlight."""
    d.ellipse((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2), fill=1)
    d.ellipse((cx - w // 2 + 4, cy - h // 2 + 4, cx - w // 2 + 11, cy - h // 2 + 11), fill=0)
    d.ellipse((cx + 2, cy + h // 2 - 9, cx + 5, cy + h // 2 - 6), fill=0)


def _blush(d, dx):
    for cx in (EYE_X[0] - 10 + dx, EYE_X[1] + 10 + dx):
        for i in range(3):                                            # ///
            d.line((cx - 5 + 4 * i, 50, cx - 2 + 4 * i, 45), fill=1)


def _cat_mouth(d, cx, cy):
    """A little "w" mouth."""
    d.arc((cx - 7, cy - 4, cx + 1, cy + 3), start=0, end=180, fill=1, width=2)
    d.arc((cx - 1, cy - 4, cx + 7, cy + 3), start=0, end=180, fill=1, width=2)


def _smile(d, cx, cy, w, h, width=3):
    d.arc((cx - w // 2, cy - h, cx + w // 2, cy + h), start=20, end=160, fill=1, width=width)


def render(expression="normal", look=0, blink=False):
    """look: -1 left, 0 ahead, 1 right. blink: eyes closed for this frame."""
    img = Image.new("1", (W, H), 0)
    d = ImageDraw.Draw(img)
    _headset(d)
    dx = int(look * LOOK_SHIFT)

    if expression == "happy":                   # ^ ^ eyes, blush, open smile
        for x in EYE_X:
            d.arc((x - 11 + dx, EYE_Y - 6, x + 11 + dx, EYE_Y + 12), start=200, end=340, fill=1, width=4)
        _blush(d, dx)
        d.chord((56 + dx, 44, 72 + dx, 56), start=0, end=180, fill=1)
        return img

    if blink:                                   # closed eyes: little smiling curves
        for x in EYE_X:
            d.arc((x - 10 + dx, EYE_Y - 6, x + 10 + dx, EYE_Y + 4), start=20, end=160, fill=1, width=3)
        _blush(d, dx)
        _cat_mouth(d, 64 + dx, 50)
        return img

    if expression == "listening":               # even bigger sparkly eyes, little "o" mouth
        for x in EYE_X:
            _sparkly_eye(d, x, EYE_Y - 1, EYE_W + 4, EYE_H + 4)
        d.ellipse((60, 49, 68, 57), outline=1, width=2)
    elif expression == "thinking":              # eyes up and to the side, flat mouth
        for x in EYE_X:
            _sparkly_eye(d, x + 6, EYE_Y - 4, EYE_W - 4, EYE_H - 6)
        d.line((58, 52, 70, 52), fill=1, width=2)
    elif expression == "confused":              # one squinting eye, crooked mouth
        _sparkly_eye(d, EYE_X[0] + dx, EYE_Y, EYE_W, EYE_H)
        d.line((EYE_X[1] - 9 + dx, EYE_Y - 3, EYE_X[1] + 9 + dx, EYE_Y + 1), fill=1, width=3)
        d.line((57 + dx, 53, 64 + dx, 50, 71 + dx, 53), fill=1, width=2)
    elif expression == "scared":                # wide eyes, tiny pupils, wobbly mouth
        for x in EYE_X:
            d.ellipse((x - 12 + dx, EYE_Y - 14, x + 12 + dx, EYE_Y + 14), outline=1, width=2)
            d.ellipse((x - 3 + dx, EYE_Y - 3, x + 3 + dx, EYE_Y + 3), fill=1)
        d.line([(54 + dx + 3 * i, 53 + (2 if i % 2 else -1)) for i in range(7)], fill=1, width=2)
    elif expression == "surprised":             # raised brows, round eyes, "O" mouth
        for x in EYE_X:
            _sparkly_eye(d, x + dx, EYE_Y + 2, EYE_W, EYE_H)
            d.arc((x - 9 + dx, EYE_Y - 20, x + 9 + dx, EYE_Y - 10), start=200, end=340, fill=1, width=2)
        d.ellipse((59 + dx, 47, 69 + dx, 59), fill=1)
    elif expression == "curious":               # extra big sparkly eyes, blush, tiny smile
        for x in EYE_X:
            _sparkly_eye(d, x + dx, EYE_Y - 1, EYE_W + 6, EYE_H + 4)
        _blush(d, dx)
        _smile(d, 64 + dx, 50, 10, 4, width=2)
    elif expression == "sleepy":                # heavy eyelids: top half of each eye covered
        for x in EYE_X:
            _eye(d, x + dx, EYE_Y, EYE_W, EYE_H)
            d.rectangle((x - EYE_W // 2 + dx - 1, EYE_Y - EYE_H // 2 - 1, x + EYE_W // 2 + dx + 1, EYE_Y + 2), fill=0)
            d.line((x - EYE_W // 2 + dx, EYE_Y + 2, x + EYE_W // 2 + dx, EYE_Y + 2), fill=1, width=2)
        d.line((60 + dx, 52, 68 + dx, 52), fill=1, width=2)
    else:                                       # normal: sparkly eyes, blush, cat mouth
        for x in EYE_X:
            _sparkly_eye(d, x + dx, EYE_Y, EYE_W, EYE_H)
        _blush(d, dx)
        _cat_mouth(d, 64 + dx, 50)
    return img


if __name__ == "__main__":
    frames = [(e, 0, False) for e in EXPRESSIONS] + [("normal", -1, False), ("normal", 1, False),
                                                     ("normal", 0, True)]
    sheet = Image.new("1", ((W + 4) * 3, (H + 4) * 3), 1)
    for i, (e, look, blink) in enumerate(frames):
        sheet.paste(render(e, look, blink), ((i % 3) * (W + 4) + 2, (i // 3) * (H + 4) + 2))
    sheet.save("face_preview.png")
    print("Wrote face_preview.png:", ", ".join(EXPRESSIONS), "+ look left/right + blink")
