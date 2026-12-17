"""The robot's face, drawn for the 128x64 OLED: a round kawaii Miku head.

A round head with a fringe, two long twin tails with square hair ties, and a headset
(ear cups and a mic). Only the eyes and mouth change between expressions.
Pure Pillow, no hardware: render() returns an image, hw/display.py sends it.

Preview every expression on a computer:
    python -m robot.face            # writes face_preview.png
"""

from PIL import Image, ImageChops, ImageDraw

W, H = 128, 64
HEAD_X, HEAD_Y, HEAD_R = 64, 37, 26        # round head (its bottom is just off screen)
EYE_Y = 35
EYE_X = (54, 74)
EYE_W, EYE_H = 12, 15
MOUTH_Y = 49
LOOK_SHIFT = 4                     # pixels the eyes move when looking left/right

EXPRESSIONS = ("normal", "happy", "listening", "thinking", "confused", "sleepy", "scared",
               "surprised", "curious")


def _mirror(points):
    return [(W - 1 - x, y) for x, y in points]


def _bezier(p0, p1, p2, p3, t):
    u = 1 - t
    return tuple(u ** 3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t ** 3 * e
                 for a, b, c, e in zip(p0, p1, p2, p3))


def _tail(steps=24):
    """Left twin tail: (outline polygon, strand lines). Follows a curve from the hair tie,
    out to the side and gently back in, widest in the middle, pointed at the end."""
    import math
    curve = ((41, 17), (24, 16), (10, 36), (17, 63))     # control points of the centre line
    left, right, mid = [], [], []
    for i in range(steps + 1):
        t = i / steps
        x, y = _bezier(*curve, t)
        x2, y2 = _bezier(*curve, min(1, t + 0.01))
        x1, y1 = _bezier(*curve, max(0, t - 0.01))
        dx, dy = x2 - x1, y2 - y1
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n                        # sideways from the centre line
        w = 1.5 + 4.6 * math.sin(math.pi * t) ** 0.8 * (1 - 0.3 * t)    # half width
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
        mid.append((x, y, nx, ny, w))
    outline = [(round(x), round(y)) for x, y in left + right[::-1]]
    strands = []
    for k in (0.1,):                                     # a strand down the middle
        pts = [(round(x + nx * w * k), round(y + ny * w * k)) for x, y, nx, ny, w in mid[5:-4]]
        strands.append(pts)
    return outline, strands


def _head(img):
    """Head outline, fringe, twin tails with hair ties, headset. Doesn't move with the eyes."""
    d = ImageDraw.Draw(img)
    box = (HEAD_X - HEAD_R, HEAD_Y - HEAD_R, HEAD_X + HEAD_R, HEAD_Y + HEAD_R)

    # Twin tails: each one a smooth curve from its hair tie, swelling out and tapering
    # to a point, with strand lines following the flow.
    outline, strands = _tail()
    for side in (outline, _mirror(outline)):
        d.polygon(side, fill=1)
    for strand in strands:
        d.line(strand, fill=0)
        d.line(_mirror(strand), fill=0)

    d.ellipse(box, fill=0, outline=1, width=2)          # the head, in front of the tails

    # Fringe: the top of the head filled, with a jagged bottom edge.
    hair = Image.new("1", (W, H), 0)
    hd = ImageDraw.Draw(hair)
    hd.ellipse(box, fill=1)
    edge = [(HEAD_X - HEAD_R, 0)]
    for i, x in enumerate(range(HEAD_X - HEAD_R, HEAD_X + HEAD_R + 1, 6)):
        edge.append((x, 22 if i % 2 else 17 + (i % 3)))
    edge += [(HEAD_X + HEAD_R, 0)]
    hd.polygon([(0, H)] + [(x, y) for x, y in edge[1:-1]] + [(W, H)], fill=0)
    img.paste(ImageChops.lighter(img, hair))

    # Square hair ties where the tails start.
    for x0 in (38, 84):
        d.rectangle((x0, 13, x0 + 6, 19), fill=0, outline=1)

    # Headset: ear cups on the sides of the head, mic arm on the left.
    for x0 in (34, 88):
        d.rounded_rectangle((x0, 29, x0 + 6, 45), radius=3, fill=1)
    d.line((37, 45, 39, 53, 45, 57), fill=1, width=2)
    d.ellipse((44, 54, 49, 59), fill=1)


def _eye(d, cx, cy, w, h):
    r = min(w, h) // 3
    d.rounded_rectangle((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2), radius=r, fill=1)


def _sparkly_eye(d, cx, cy, w, h):
    """Round eye with a big and a small highlight."""
    d.ellipse((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2), fill=1)
    d.ellipse((cx - w // 2 + 2, cy - h // 2 + 2, cx - w // 2 + 6, cy - h // 2 + 6), fill=0)
    d.point((cx + 2, cy + h // 2 - 4), fill=0)
    d.point((cx + 3, cy + h // 2 - 4), fill=0)


def _blush(d, dx):
    for cx in (EYE_X[0] - 5 + dx, EYE_X[1] + 5 + dx):
        for i in range(2):                                            # //
            d.line((cx - 2 + 3 * i, 46, cx + 3 * i, 43), fill=1)


def _cat_mouth(d, cx, cy):
    """A little "w" mouth."""
    d.arc((cx - 5, cy - 3, cx + 1, cy + 2), start=0, end=180, fill=1)
    d.arc((cx - 1, cy - 3, cx + 5, cy + 2), start=0, end=180, fill=1)


def _smile(d, cx, cy, w, h, width=2):
    d.arc((cx - w // 2, cy - h, cx + w // 2, cy + h), start=20, end=160, fill=1, width=width)


def render(expression="normal", look=0, blink=False):
    """look: -1 left, 0 ahead, 1 right. blink: eyes closed for this frame."""
    img = Image.new("1", (W, H), 0)
    _head(img)
    d = ImageDraw.Draw(img)
    dx = int(look * LOOK_SHIFT)
    m = HEAD_X + dx                                   # mouth centre

    if expression == "happy":                   # ^ ^ eyes, blush, open smile
        for x in EYE_X:
            d.arc((x - 6 + dx, EYE_Y - 4, x + 6 + dx, EYE_Y + 6), start=200, end=340, fill=1, width=2)
        _blush(d, dx)
        d.chord((m - 5, MOUTH_Y - 4, m + 5, MOUTH_Y + 4), start=0, end=180, fill=1)
        return img

    if blink:                                   # closed eyes: little smiling curves
        for x in EYE_X:
            d.arc((x - 6 + dx, EYE_Y - 4, x + 6 + dx, EYE_Y + 3), start=20, end=160, fill=1, width=2)
        _blush(d, dx)
        _cat_mouth(d, m, MOUTH_Y)
        return img

    if expression == "listening":               # bigger sparkly eyes, little "o" mouth
        for x in EYE_X:
            _sparkly_eye(d, x + dx, EYE_Y, EYE_W + 2, EYE_H + 2)
        d.ellipse((m - 3, MOUTH_Y - 2, m + 3, MOUTH_Y + 4), outline=1)
    elif expression == "thinking":              # eyes up and to the side, flat mouth
        for x in EYE_X:
            _sparkly_eye(d, x + 3, EYE_Y - 2, EYE_W - 2, EYE_H - 3)
        d.line((m - 4, MOUTH_Y + 1, m + 4, MOUTH_Y + 1), fill=1)
    elif expression == "confused":              # one squinting eye, crooked mouth
        _sparkly_eye(d, EYE_X[0] + dx, EYE_Y, EYE_W, EYE_H)
        d.line((EYE_X[1] - 5 + dx, EYE_Y - 2, EYE_X[1] + 5 + dx, EYE_Y + 1), fill=1, width=2)
        d.line((m - 5, MOUTH_Y + 2, m, MOUTH_Y, m + 5, MOUTH_Y + 2), fill=1)
    elif expression == "scared":                # wide eyes, tiny pupils, wobbly mouth
        for x in EYE_X:
            d.ellipse((x - 7 + dx, EYE_Y - 8, x + 7 + dx, EYE_Y + 8), outline=1)
            d.ellipse((x - 2 + dx, EYE_Y - 2, x + 2 + dx, EYE_Y + 2), fill=1)
        d.line([(m - 6 + 2 * i, MOUTH_Y + (1 if i % 2 else -1)) for i in range(7)], fill=1)
    elif expression == "surprised":             # raised brows, round eyes, "O" mouth
        for x in EYE_X:
            _sparkly_eye(d, x + dx, EYE_Y + 1, EYE_W, EYE_H)
            d.arc((x - 5 + dx, EYE_Y - 12, x + 5 + dx, EYE_Y - 6), start=200, end=340, fill=1)
        d.ellipse((m - 3, MOUTH_Y - 3, m + 3, MOUTH_Y + 4), fill=1)
    elif expression == "curious":               # extra big sparkly eyes, blush, tiny smile
        for x in EYE_X:
            _sparkly_eye(d, x + dx, EYE_Y, EYE_W + 3, EYE_H + 2)
        _blush(d, dx)
        _smile(d, m, MOUTH_Y, 6, 2, width=1)
    elif expression == "sleepy":                # heavy eyelids: top half of each eye covered
        for x in EYE_X:
            _eye(d, x + dx, EYE_Y, EYE_W, EYE_H)
            d.rectangle((x - EYE_W // 2 + dx - 1, EYE_Y - EYE_H // 2 - 1, x + EYE_W // 2 + dx + 1, EYE_Y + 1), fill=0)
            d.line((x - EYE_W // 2 + dx, EYE_Y + 1, x + EYE_W // 2 + dx, EYE_Y + 1), fill=1)
        d.line((m - 3, MOUTH_Y + 1, m + 3, MOUTH_Y + 1), fill=1)
    else:                                       # normal: sparkly eyes, blush, cat mouth
        for x in EYE_X:
            _sparkly_eye(d, x + dx, EYE_Y, EYE_W, EYE_H)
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
