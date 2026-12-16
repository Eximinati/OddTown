"""Draws the extra feeling faces for the classic cast -> assets/generated/faces/<name>.png (original art).
    python tools/extra_faces.py && python bounce/core/provenance.py --lock
"""
import os

from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "generated", "faces")
INK, PINK, HOT, BLUE, RED, WHITE = "#141414", "#FFAEC0", "#E8718D", "#7CC6FF", "#E03131", "#FFFFFF"
W = 24                                                           # line width of the existing faces


def eye(d, x, r=(120, 118), pupil=34, dx=0, dy=20):
    d.ellipse([x - r[0], 480 - r[1], x + r[0], 480 + r[1]], fill=WHITE, outline=INK, width=W)
    d.ellipse([x + dx - pupil, 480 + dy - pupil, x + dx + pupil, 480 + dy + pupil], fill=INK)


def brows(d, inner_y, outer_y):
    for a, b in ((236, 468), (788, 556)):
        d.line([(a, outer_y), (b, inner_y)], fill=INK, width=W)


def blush(d, hatch=True):
    for x in (300, 724):
        d.ellipse([x - 122, 630, x + 122, 724], fill=PINK)
        if hatch:
            for k in (-56, 0, 56):
                d.line([(x + k - 16, 706), (x + k + 16, 650)], fill=HOT, width=12)


def drop(d, x, y):
    d.polygon([(x, y - 90), (x - 46, y + 10), (x + 46, y + 10)], fill=BLUE)
    d.ellipse([x - 46, y - 34, x + 46, y + 58], fill=BLUE)


def wave(d, y, half=110, amp=22):
    d.line([(512 - half + i * half / 3, y + (amp if i % 2 else -amp)) for i in range(7)], fill=INK, width=W, joint="curve")


def star(d, x, y, r):
    d.polygon([(x, y - r), (x + r * .28, y - r * .28), (x + r, y), (x + r * .28, y + r * .28), (x, y + r),
               (x - r * .28, y + r * .28), (x - r, y), (x - r * .28, y - r * .28)], fill=WHITE)


def shy(d):
    for x in (345, 679):                                         # closed, looking down
        d.arc([x - 110, 400, x + 110, 540], 20, 160, fill=INK, width=W)
    brows(d, 300, 344)
    blush(d)
    wave(d, 740, 76, 14)


def flustered(d):
    for x in (345, 679):
        eye(d, x, (134, 134), 26, 0, 0)
    brows(d, 244, 306)
    blush(d)
    d.ellipse([436, 724, 588, 840], fill=INK)
    drop(d, 880, 330)


def nervous(d):
    for x in (345, 679):
        eye(d, x, (116, 112), 30, -38, 8)
    brows(d, 262, 312)
    d.rounded_rectangle([356, 690, 668, 790], 40, fill=WHITE, outline=INK, width=W)
    d.line([(356, 740), (668, 740)], fill=INK, width=12)
    drop(d, 880, 300)


def annoyed(d):
    for x in (345, 679):
        eye(d, x, (118, 100), 34, 0, 34)
        d.chord([x - 118, 380, x + 118, 580], 180, 360, fill=INK)   # heavy lids
    brows(d, 350, 316)
    d.line([(420, 750), (604, 738)], fill=INK, width=W)
    for a in (0, 90, 180, 270):                                  # the anger vein
        cx, cy = 860 + (50 if a in (0, 270) else -50), 250 + (50 if a in (0, 90) else -50)
        d.arc([cx - 46, cy - 46, cx + 46, cy + 46], a + 90 if a % 180 == 0 else a + 270, a + 180 if a % 180 == 0 else a + 360,
              fill=RED, width=18)


def starry(d):
    for x in (345, 679):
        eye(d, x, (130, 130), 92, 0, 0)
        star(d, x - 24, 448, 52)
        star(d, x + 36, 522, 26)
    blush(d, hatch=False)
    d.chord([402, 632, 622, 836], 0, 180, fill=INK)


def cooked(d):
    for x in (345, 679):
        d.line([(x - 100, 480), (x + 100, 480)], fill=INK, width=W)
        d.arc([x - 62, 440, x + 62, 560], 20, 160, fill=INK, width=W)
    for x in (250, 312, 374):
        d.line([(x, 250), (x, 370)], fill="#5B6B8C", width=14)
    d.line([(430, 760), (594, 760)], fill=INK, width=W)


if __name__ == "__main__":
    for make in (shy, flustered, nervous, annoyed, starry, cooked):
        img = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        make(ImageDraw.Draw(img))
        img.save(os.path.join(OUT, make.__name__ + ".png"))
        print(make.__name__)
