"""One-off: draws the wallpapers and fire, shrinks the icons, turns the fonts into shapes. Needs pillow, numpy, fonttools."""
import json, pathlib
import numpy as np
from PIL import Image
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.varLib.instancer import instantiateVariableFont

A = pathlib.Path(__file__).parent / "assets"
rng = np.random.default_rng(4)
BAYER = np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]) / 16 - .47
W, H = 425, 444

def rgb(h): return np.array([int(h[i:i+2], 16) for i in (1, 3, 5)], float)
def bayer(h, w): return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]

def ramp(t, colors):
    """Dithered pick from an ordered list of colours, t in 0..1."""
    c = np.array([rgb(x) for x in colors])
    i = np.clip(np.floor(t * (len(c) - 1) + .5 + bayer(*t.shape)), 0, len(c) - 1).astype(int)
    return c[i]

def wallpaper(name, sky, hills, orb, orb_at, stars):
    y, x = np.mgrid[0:H, 0:W].astype(float)
    img = ramp(y / (H * .78), sky)
    ox, oy, r = orb_at
    if stars:
        s = (rng.random((H, W)) > .9975) & (y < H * .55)
        img[s] = rgb("#f3ead2")
    else:
        for cx, cy, s in [(70, 60, 1.1), (300, 118, .9), (390, 40, .8), (170, 160, .7)]:
            d = sum(np.exp(-(((x-cx-dx*s)/(20*s))**2 + ((y-cy-dy*s)/(8*s))**2)) for dx, dy in [(-24,3),(0,-4),(22,2),(40,5)])
            img[d + bayer(H, W) * .5 > .62] = rgb("#fdf8ea")
    img[(x-ox)**2 + (y-oy)**2 < r*r] = rgb(orb)
    for k, (base, amp, freq, ph) in enumerate([(.62, 20, 2.1, .4), (.72, 26, 1.5, 2.6), (.84, 18, 2.4, 5.0)]):
        top = H * base - amp * np.sin(x / W * freq * np.pi + ph)
        m = y > top
        img[m] = ramp(np.clip((y - top) / 90, 0, 1), hills[k])[m]
    Image.fromarray(img.astype("uint8")).quantize(48, dither=0).save(A / f"wall-{name}.png", optimize=True)

wallpaper("day", ["#5fa8cf", "#83bfdb", "#a9d5e3", "#d3e8e2", "#f6edcf"],
          [["#a8cf86", "#8fbd74", "#77a864"], ["#86bd62", "#6da653", "#568f47"], ["#5f9f49", "#4b8a40", "#3a7337"]],
          "#fff4c2", (330, 70, 20), False)
wallpaper("night", ["#0d1b2a", "#12293a", "#1b3d4c", "#33585c", "#8a7a5c", "#d08a52"],
          [["#24443f", "#1d3936", "#172e2d"], ["#1b3a33", "#15302b", "#102523"], ["#122a25", "#0d211e", "#091917"]],
          "#f6e7c1", (330, 62, 17), True)

# Fire: the classic heat-spreads-upward effect on a tile that wraps sideways.
FW, FH, N = 213, 26, 10
pal = ["#000000", "#3b0f0a", "#7a1f0d", "#b8390f", "#e0641a", "#f2952b", "#f9c74f", "#fdf0b0"]
heat = np.zeros((FH + 2, FW)); frames = []
for step in range(120 + N * 3):
    heat[-2:] = 1.0
    x = (np.arange(FW) + rng.integers(-1, 2, heat.shape)) % FW
    n = np.vstack([heat[1:], heat[-1:]])[np.arange(FH + 2)[:, None], x]
    heat = np.clip(n - rng.random(heat.shape) * .1, 0, 1)
    if step >= 120 and step % 3 == 0: frames.append(heat[:FH].copy())
f = np.vstack(frames)
idx = np.clip((f * 9).astype(int), 0, 7)
rgba = np.dstack([np.array([rgb(c) for c in pal])[idx], np.where(idx == 0, 0, 255)]).astype("uint8")
Image.fromarray(rgba, "RGBA").quantize(16, method=2, dither=0).save(A / "fire.png", optimize=True)

for n, size in [("theia", 96), ("splat", 96), ("wifi", 96), ("rotor", 56), ("acm", 56)]:
    im = Image.open(A / f"raw-{n}.png").convert("RGBA")
    if n == "rotor": im = im.crop((0, 0, 64, 58))
    im.thumbnail((size, size), Image.LANCZOS)
    im.quantize(128, method=2).save(A / f"{n}.png", optimize=True)

# Letters become shapes, because an SVG can be painted before an embedded font has loaded.
glyphs = {}
for key, raw in (("h", "raw-pixelify.ttf"), ("b", "raw-vt323.ttf")):
    font = TTFont(A / raw)
    if key == "h": font = instantiateVariableFont(font, {"wght": 600})
    gs, cmap, scale = font.getGlyphSet(), font.getBestCmap(), 1000 / font["head"].unitsPerEm
    for code in range(32, 127):
        pen = SVGPathPen(gs, lambda v: f"{v:.0f}")
        gs[cmap[code]].draw(TransformPen(pen, (scale, 0, 0, -scale, 0, 0)))
        glyphs[key + chr(code)] = [round(gs[cmap[code]].width * scale), pen.getCommands()]
(A / "glyphs.json").write_text(json.dumps(glyphs))
