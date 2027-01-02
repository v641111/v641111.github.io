"""Cover pictures for the blog, drawn in the dot style of the globe on the homepage.

    python scripts/blog_cover.py print ai-security-daily     # motif, file name -> assets/blog/<name>.jpg
    python scripts/blog_cover.py                             # lists the motifs

Needs numpy and Pillow, so it runs by hand and the picture is committed with the post. A post without a
`cover:` line gets assets/blog/cover-<motif>.jpg, chosen from its tags in blog_ui.cover().
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, STEP, S = 1600, 900, 11, 2
SKY, VIO, DEEP, HOT = (np.array(c, float) for c in ((124, 214, 240), (166, 132, 230), (86, 52, 170), (255, 120, 170)))


def grid():
    x, y = np.meshgrid(np.arange(STEP / 2, W, STEP), np.arange(STEP / 2, H, STEP))
    return x, y


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def fingerprint(x, y, rng):
    """A fingerprint that breaks up into loose dots to the right."""
    u, v = (x - 800) / 350, (y - 450) / 440
    r = np.hypot(u, v)
    a = np.arctan2(v + .18, u)
    w = np.hypot(u * 1.05 + .10 * np.sin(v * 3.1), (v + .12) * (.80 + .22 * (v > 0) * v)) + .035 * np.sin(3 * a) + .02 * np.sin(u * 7 + v * 4)
    ridge = .5 + .5 * np.cos(w * 2 * np.pi * 9.5)
    k = smooth(ridge, .25, .85) * (1 - smooth(r, .86, 1.0))
    loose = smooth(x, 800, 1190)
    k = k * (rng.random(x.shape) > loose * .85)
    dx = loose ** 1.5 * rng.gamma(1.6, 130, x.shape)
    return k, x + dx, y + loose * rng.normal(0, 46, x.shape), np.clip((x - 430) / 700, 0, 1)


def wafer(x, y, rng):
    """A silicon wafer with its grid of dies, lit from one side."""
    u, v = (x - 860) / 560, (y - 560) / 560
    r = np.hypot(u, v)
    g = ((x - 860) % 99 > 11) & ((y - 560) % 77 > 11)
    cell = np.sin(np.floor((x - 860) / 99) * 12.9898 + np.floor((y - 560) / 77) * 78.233) * 43758.5453
    cell = cell - np.floor(cell)
    sheen = np.exp(-((u * .8 + v * .6 + .28) / .30) ** 2)
    k = g * (r < .97) * (.16 + .34 * cell + .75 * sheen) + (np.abs(r - 1) < .012) * .8
    return np.clip(k, 0, 1), x, y, np.clip(.15 + .55 * (u + .8) / 1.6 + .5 * (1 - sheen) * .4, 0, 1)


def market(x, y, rng):
    """Daily bars climbing into a jump, with one that gives some back."""
    n = 27
    i = np.floor(x / (W / n)).astype(int).clip(0, n - 1)
    r2 = np.random.default_rng(5)
    close = 560 - np.cumsum(r2.normal(5, 34, n))
    close[-7:] = close[-8] + np.array([40, 84, 52, 104, -170, -262, -196])
    op = np.r_[close[0] + 20, close[:-1]]
    hi, lo = np.minimum(op, close) - 26 - 26 * r2.random(n), np.maximum(op, close) + 22 + 26 * r2.random(n)
    mid = (x % (W / n)) / (W / n)
    body = (mid > .17) & (mid < .80) & (y > np.minimum(op, close)[i]) & (y < np.maximum(op, close)[i] + STEP)
    wick = (np.abs(mid - .485) < .095) & (y > hi[i]) & (y < lo[i])
    under = smooth(y, 300, 900) * (y > np.maximum(op, close)[i]) * .16
    up = (close < op)[i]
    return np.clip(body * np.where(up, .98, .62) + wick * .55 + under, 0, 1), x, y, np.where(up, .05, .85)


def wave(x, y, rng):
    """Plain rolling field for posts without a picture of their own."""
    f = np.sin(x / 210 + np.sin(y / 170) * 1.4) + np.sin(y / 120 - x / 420) * .9 + np.sin((x + y) / 330)
    return smooth(f, -1.2, 2.4) * (.35 + .65 * smooth(y, 60, 800)), x, y, np.clip(x / W * .9 + .05 * f, 0, 1)


def retire(x, y, rng):
    """A wafer losing its dies on one side: shares being bought back and cancelled."""
    k, _, _, t = wafer(x, y, rng)
    cx, cy = np.floor((x - 860) / 99), np.floor((y - 560) / 77)
    h = np.sin(cx * 39.3468 + cy * 11.135) * 24634.6345
    h = h - np.floor(h)
    gone = h < smooth((cx + .5) * 99 / 560 - .35 * (cy + .5) * 77 / 560, .02, .80) * 1.15   # a whole die or none
    k = np.where(gone, np.maximum(k, .5) * (k > 0) * .55 * (rng.random(x.shape) < .62), k)
    out = gone * (70 + 210 * h)
    return k, x + out, y - out * .42 + gone * rng.normal(0, 7, x.shape), np.where(gone, .02, np.clip(t + .25, 0, 1))


MOTIFS = {"print": fingerprint, "wafer": wafer, "market": market, "wave": wave, "retire": retire}


def draw(motif, name):
    rng = np.random.default_rng(11)
    k, px, py, t = MOTIFS[motif](*grid(), rng)
    im = Image.new("RGB", (W * S, H * S), (12, 13, 32))
    d = ImageDraw.Draw(im)
    for kk, a, b, c in zip(k.ravel(), px.ravel(), py.ravel(), np.broadcast_to(t, k.shape).ravel()):
        if kk < .05 or not (-9 < a < W + 9):
            continue
        col = SKY * (1 - c) + VIO * c if c < .7 else VIO * (1 - (c - .7) / .3 * .6) + DEEP * (c - .7) / .3 * .6
        col = col * (.45 + .55 * kk) + np.array([12, 13, 32]) * (.55 - .55 * kk)
        r = (1.0 + 3.7 * kk) * S
        d.ellipse((a * S - r, b * S - r, a * S + r, b * S + r), fill=tuple(int(v) for v in col))
    im = im.resize((W, H), Image.LANCZOS)
    glow = im.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(14)).resize((W, H), Image.BICUBIC)
    a = np.asarray(im, float) + np.asarray(glow, float) * .55 - np.array([7, 7, 17])
    out = os.path.join(ROOT, "assets", "blog", name + ".jpg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    Image.fromarray(a.clip(0, 255).astype("uint8")).resize((1280, 720), Image.LANCZOS).save(out, quality=80, optimize=True, progressive=True)
    print(out, os.path.getsize(out) // 1024, "KB")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in MOTIFS:
        sys.exit(__doc__ + "\nMotifs: " + ", ".join(MOTIFS))
    draw(*sys.argv[1:])
