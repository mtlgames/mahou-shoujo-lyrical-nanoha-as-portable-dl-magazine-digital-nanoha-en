"""gfx.py: the still images with Japanese lettering, redrawn in English (survey: docs/re/graphics.md).

    python -X utf8 tools/gfx.py draw [NAME ..]     original art + English -> build/gfx/<name>.png (upright, as the player sees it)
    python -X utf8 tools/gfx.py sheet OUT.png [NAME ..] [--zoom 2]   original left, what the build stores right
    python -X utf8 tools/gfx.py check              generated images stay inside the declared rects, files encode

The build calls resource_edits() and disc_edits(), which generate into gitignored build/gfx/ on demand. Fonts: docs/fonts.md."""
import argparse
import functools
import io
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import disc
import gim
import gpda

GFX = disc.ROOT / "build/gfx"
FONTS = disc.ROOT / "fonts"
SS = 4  # text is drawn this much larger, then reduced

# name -> (leaf in resource.dat, quarter turns that make it upright)
GIMS = {
    "char_name": ("block.dat/select.dat/char_name.gim", 1),
    "blockhelp1": ("block.dat/title.dat/blockhelp1.gim", 1),
    "blockhelp2": ("block.dat/title.dat/blockhelp2.gim", 1),
    "vine_help": ("clock.dat/ClockTitle.dat/vine_help.gim", 0),
    "vine_title": ("clock.dat/ClockTitle.dat/vine_title.gim", 0),
    "titlebg": ("title.dat/titlebg.gim", 0),
}
PNGS = {"icon0": "PSP_GAME/ICON0.PNG", "pic0": "PSP_GAME/PIC0.PNG", "pic1": "PSP_GAME/PIC1.PNG"}
# Pixels outside these boxes (x0, y0, x1, y1, upright) must stay as they are.
RECTS = {
    "char_name": [(0, 0, 256, 340)],
    "blockhelp1": [(14, 181, 126, 203), (14, 203, 272, 318), (16, 334, 100, 354), (140, 356, 272, 435)],
    "blockhelp2": [(72, 164, 150, 180), (73, 193, 272, 443)],
    "vine_help": [(74, 5, 152, 24), (68, 122, 126, 149), (120, 36, 272, 172)],
    "vine_title": [(216, 182, 308, 268)],
    "titlebg": [(122, 244, 358, 270)],
    "icon0": [(10, 55, 138, 80)],
    "pic0": [(8, 4, 302, 36), (8, 48, 302, 160)],
    "pic1": [(7, 231, 134, 258), (128, 258, 352, 271)],
}


@functools.cache
def stored(name):
    """The file the build writes for build/gfx/<name>.png (draws on demand)."""
    path = GFX / f"{name}.png"
    if not path.is_file():
        GFX.mkdir(parents=True, exist_ok=True)
        DRAW[name]().save(path)
    img = Image.open(path).convert("RGBA")
    if name in PNGS:
        mode = Image.open(io.BytesIO(disc.read(PNGS[name]))).mode
        out = io.BytesIO()
        img.convert(mode).save(out, "PNG", optimize=True)
        return out.getvalue()
    leaf, turns = GIMS[name]
    img = img.rotate(-90 * turns, expand=True)
    data = resource()[leaf]
    raw, step = img.tobytes(), img.width * 4
    return gim.encode(data, gim.parse(data)[0], [raw[i:i + step] for i in range(0, len(raw), step)])


@functools.cache
def resource():
    return {path: gpda.unzip(blob) for path, blob in gpda.walk(disc.read(disc.RESOURCE)) if path in
            {leaf for leaf, _ in GIMS.values()}}


def decode(data):
    w, h, rows = gim.to_rgba(data, gim.parse(data)[0])
    return Image.frombytes("RGBA", (w, h), b"".join(rows))


@functools.cache
def original(name):
    """The disc's image, upright, RGBA."""
    if name in PNGS:
        return Image.open(io.BytesIO(disc.read(PNGS[name]))).convert("RGBA")
    leaf, turns = GIMS[name]
    return decode(resource()[leaf]).rotate(90 * turns, expand=True)


# ---- drawing

def font(name, size, weight=None):
    f = ImageFont.truetype(str(FONTS / name), size)
    if weight:
        f.set_variation_by_axes([weight])
    return f


def ink(size, text, x, y, name, px, weight=None, align="l", xscale=1.0, tracking=0.0):
    """Coverage (L image) of one line of text; y is its baseline."""
    f = font(name, round(px * SS), weight)
    layer = Image.new("L", (size[0] * SS, size[1] * SS), 0)
    length = f.getlength(text) + tracking * SS * (len(text) - 1)
    line = Image.new("L", (int(length) + 8 * SS, layer.height), 0)
    d, at = ImageDraw.Draw(line), 4.0 * SS
    if tracking:
        for c in text:
            d.text((at, y * SS), c, font=f, fill=255, anchor="ls")
            at += f.getlength(c) + tracking * SS
    else:
        d.text((at, y * SS), text, font=f, fill=255, anchor="ls")
    if xscale != 1.0:
        line = line.resize((round(line.width * xscale), line.height), Image.LANCZOS)
    left = x * SS - 4 * SS * xscale - {"l": 0, "c": 0.5, "r": 1}[align] * length * xscale
    layer.paste(line, (round(left), 0))
    return layer.resize(size, Image.LANCZOS)


def grow(mask, px):
    """The mask widened by px (a round brush), antialiased."""
    big = np.array(mask.resize((mask.width * SS, mask.height * SS), Image.BICUBIC))
    k = int(round(px * SS)) * 2 + 1
    big = cv2.dilate(big, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    return Image.fromarray(big).resize(mask.size, Image.LANCZOS)


def blur(mask, px, gain=1.0):
    return mask.filter(ImageFilter.GaussianBlur(px)).point(lambda v: min(255, int(v * gain)))


def paint(img, mask, colour):
    """Colour (RGB, or an RGB image) over img through mask."""
    layer = colour.convert("RGBA") if isinstance(colour, Image.Image) else Image.new("RGBA", img.size, colour + (255,))
    layer.putalpha(mask)
    img.alpha_composite(layer)


def union(masks):
    return functools.reduce(ImageChops.lighter, masks)


def surface(img, rect, ring=6, avoid=None):
    """Replace rect by a smooth surface fitted to the pixels around it."""
    a = np.array(img).astype(float)
    x0, y0, x1, y1 = rect
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    near = (xx >= x0 - ring) & (xx < x1 + ring) & (yy >= y0 - ring) & (yy < y1 + ring)
    inside = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    use = near & ~inside & (yy < 271) & (xx < 480)
    if avoid is not None:
        use &= ~avoid

    def terms(m):
        x, y = xx[m] / 100, yy[m] / 100
        return np.stack([np.ones_like(x), x, y, x * y, x * x, y * y], 1)
    for c in range(3):
        k = np.linalg.lstsq(terms(use), a[..., c][use], rcond=None)[0]
        a[..., c][inside] = terms(inside) @ k
    return Image.fromarray(a.round().clip(0, 255).astype("uint8"))


# ---- Bind Breaker help pages: the brick paper repeats every 99 x 60 pixels, so the art under the text is known

@functools.cache
def paper():
    """One 99 x 60 repeat, from both pages."""
    pages = [np.array(original(n).convert("RGB"))[32:452] for n in ("blockhelp1", "blockhelp2")]
    tile = np.zeros((60, 99, 3), "uint8")
    for y in range(60):
        for x in range(99):
            seen, count = np.unique(np.concatenate([p[y::60, x::99].reshape(-1, 3) for p in pages]), axis=0, return_counts=True)
            tile[y, x] = seen[count.argmax()]
    return tile


def on_paper(name):
    img = original(name).copy()
    a = np.array(img)
    for x0, y0, x1, y1 in RECTS[name]:
        yy, xx = np.mgrid[y0:y1, x0:x1]
        a[y0:y1, x0:x1, :3] = paper()[(yy - 32) % 60, xx % 99]
    return Image.fromarray(a)


BLACK, NAVY = (0, 0, 0), (24, 28, 100)
BODY = dict(name="Nunito-wght.ttf", px=13, weight=600)
HEAD = dict(name="Nunito-wght.ttf", px=17, weight=900)


def blockhelp1():
    img = on_paper("blockhelp1")
    put = functools.partial(ink, img.size)
    paint(img, put("How to Play", 17, 196, **HEAD), NAVY)
    lines = ["Nanoha and friends star in a brick", "breaker game! Hit the glowing blocks",
             "with the ball to change their outfits.", "Catch falling items to use their powers.",
             "The Raising Heart icons at the top left", "show how many paddles you have left."]
    paint(img, union([put(t, 17, 216 + 19 * i, **BODY) for i, t in enumerate(lines)]), BLACK)
    paint(img, put("Controls", 20, 350, **HEAD), NAVY)
    rows = [("Moves the paddle left", 371), ("Moves the paddle right", 390.5), ("Launches the ball", 410.5), ("Pauses the game", 430)]
    paint(img, union([put(t, 142, y, name=BODY["name"], px=12, weight=600, xscale=0.98) for t, y in rows]), BLACK)
    return img


def blockhelp2():
    img = on_paper("blockhelp2")
    put = functools.partial(ink, img.size)
    paint(img, put("Item Guide", 74, 177, name="Nunito-wght.ttf", px=14, weight=900, xscale=0.96), NAVY)
    rows = [("The ball goes through blocks!", 205.5), ("The paddle moves faster!", 239.5),
            ("The ball splits into four!", 273), ("The paddle gets longer!", 307), ("You get an extra paddle!", 341.5),
            ("Freezes and breaks the blocks", 371), ("around the one you hit!", 389),
            ("A barrier at the bottom stops", 419), ("the ball from falling!", 437)]
    paint(img, union([put(t, 76, y, **BODY) for t, y in rows]), BLACK)
    return img


# ---- character names of the Bind Breaker stage select (one 48 px band each)

NAMES = ["Nanoha", "Fate", "Hayate", "Signum", "Vita", "Shamal", "Reinforce"]


def char_name():
    old = np.array(original("char_name")).astype(float)
    img = Image.new("RGBA", original("char_name").size, (0, 0, 0, 0))
    for i, name in enumerate(NAMES):
        band = old[48 * i:48 * i + 48].reshape(-1, 4)
        grey = band[:, :3].max(1) - band[:, :3].min(1)
        glow = band[(band[:, 3] > 90) & (grey > 40)]
        glow = tuple(int(v) for v in np.median(glow, axis=0)[:3])
        letters = (0, 0, 0) if name == "Reinforce" else (255, 255, 255)
        base = 48 * i + 35
        text = ink(img.size, name, 119, base, "MysteryQuest-Regular.ttf", 34, align="c", tracking=1.8, xscale=1.2)
        # The original has thin streaks near the foot of the letters: the word again, flattened like a reflection.
        flat = text.crop((0, 48 * i, 256, 48 * i + 48)).transpose(Image.FLIP_TOP_BOTTOM).resize((286, 7), Image.LANCZOS)
        streak = Image.new("L", img.size, 0)
        streak.paste(flat.crop((15, 0, 271, 7)).point(lambda v: v * 3 // 4), (0, base - 9))
        shape = union([text, streak])
        halo = union([blur(grow(shape, 1.5), 2.2, 1.6), grow(shape, 0.6)])
        clip = Image.new("L", img.size, 0)
        clip.paste(255, (0, 48 * i + 1, 256, 48 * i + 47))
        paint(img, ImageChops.multiply(halo, clip), glow)
        paint(img, ImageChops.multiply(shape, clip), letters)
    return img


# ---- the Vinette clock's title menu and controls page

def vine_title():
    rect, = RECTS["vine_title"]
    img = original("vine_title").copy()
    a = np.array(img).astype(int)
    img = surface(img, rect, ring=12, avoid=np.abs(a[..., 1] - 230) > 22)
    ramp = np.zeros((272, 512, 3), "uint8")
    for base in (205, 233, 261):
        for y in range(base - 17, base + 5):
            t = min(1, max(0, (y - (base - 15)) / 15))
            ramp[y] = [round(p + (q - p) * t) for p, q in zip((240, 130, 175), (230, 0, 80))]
    for text, base in (("Start", 205), ("Controls", 233), ("Exit", 261)):
        m = ink(img.size, text, 223, base, "Nunito-wght.ttf", 19.5, 900)
        paint(img, grow(m, 1.2), (255, 255, 255))
        paint(img, m, Image.fromarray(ramp))
    return img


def vine_help():
    img = original("vine_help").copy()
    a = np.array(img.convert("RGB"))
    # The heading's bar is a vertical gradient: take each row from beside the text.
    head, hold, body = RECTS["vine_help"]
    a[head[1]:head[3], head[0]:head[2]] = a[head[1]:head[3], 60:61]
    # The city under the options is lost behind the letters' white haze: fill it in from what shows between them.
    mask = np.zeros(a.shape[:2], "uint8")
    for x0, y0, x1, y1 in [(72, 127, 109, 145)] + [(127, y, x, y + 18) for y, x in
                           zip((43, 64, 85, 106, 126, 147), (192, 230, 192, 252, 202, 216))]:
        mask[y0:y1, x0:x1] = 255
    a = cv2.inpaint(a, mask, 4, cv2.INPAINT_TELEA)
    img = Image.merge("RGBA", (*Image.fromarray(a).split(), img.getchannel("A")))
    paint(img, ink(img.size, "Controls", 112, 20, "Nunito-wght.ttf", 16, 800, align="c", tracking=0.8), (255, 255, 255))
    rows = [("Play the time signal", 56), ("Show or hide the clock", 77), ("Open the settings", 98),
            ("Exit the application", 119), ("Turn off snooze", 140), ("Full-screen clock", 161)]
    m = union([ink(img.size, t, 129, y, "Nunito-wght.ttf", 13, 700) for t, y in rows]
              + [ink(img.size, "Hold", 78, 140, "Nunito-wght.ttf", 13, 900)])
    paint(img, union([blur(grow(m, 1.6), 1.6, 1.7), grow(m, 1)]), (255, 255, 255))
    paint(img, m, BLACK)
    return img


# ---- copyright line: the original's own pixel letters, with NANOHA for なのは

@functools.cache
def copyright_mask():
    """Coverage of "(c)NANOHA A's PROJECT (c)2010 NBGI", from the letters of the line on PIC1."""
    a = np.array(original("pic1").convert("RGB")).astype(float)[259:269, 146:334]
    paper_ = a[:, :1]
    red = np.array([230, 0, 80.0])
    cover = ((paper_ - a)[..., 1:].sum(2) / (paper_ - red)[..., 1:].sum(2)).clip(0, 1)
    cover[cover < 0.12] = 0
    n, o, a_ = cover[:, 159:166], cover[:, 76:83], cover[:, 40:48]
    h = np.zeros((10, 7))
    h[1:9, [0, 6]] = 1
    h[4, 1:6], h[5, 1:6] = 1, 0.3
    gap, space = np.zeros((10, 1)), np.zeros((10, 4))
    word = [n, gap, a_, gap, n, gap, o, gap, h, gap, a_, space]
    return np.concatenate([cover[:, :11], gap, *word, cover[:, 40:]], 1)


def place_copyright(size, y):
    m = copyright_mask()
    out = np.zeros((size[1], size[0]))
    x = 239 - m.shape[1] // 2
    out[y:y + 10, x:x + m.shape[1]] = m
    return Image.fromarray((out * 255).astype("uint8"))


def titlebg():
    rect, = RECTS["titlebg"]
    img = surface(original("titlebg"), rect, ring=2)
    m = place_copyright(img.size, 252)
    paint(img, blur(grow(m, 1.2), 1.9, 1.5), (233, 30, 105))
    paint(img, m, (255, 255, 255))
    return img


# ---- the XMB pictures

def caption(img, text, x, base, px, xscale=1.0):
    """The カタログバインダー style: red letters, a white rim, a dark red line and a soft shadow."""
    m = ink(img.size, text, x, base, "Nunito-wght.ttf", px, 900, align="c", xscale=xscale, tracking=1.4)
    outer = grow(m, 2.2)
    paint(img, blur(ImageChops.offset(outer, 2, 2), 1.4, 0.55), (60, 50, 55))
    paint(img, outer, (130, 0, 15))
    paint(img, grow(m, 1.1), (255, 255, 255))
    paint(img, m, (232, 0, 50))


def pic1():
    img = original("pic1").copy()
    a = np.array(img)
    for (x0, y0, x1, y1), clean in zip(RECTS["pic1"], (6, 125)):
        a[y0:y1, x0:x1] = a[y0:y1, clean:clean + 1]
    img = Image.fromarray(a)
    caption(img, "CATALOG BINDER", 67, 248, 13, 0.8)
    paint(img, place_copyright(img.size, 259), (230, 0, 80))
    return img


def icon0():
    img = original("icon0").copy()
    a = np.array(img.convert("RGB"))
    mask = np.zeros(a.shape[:2], "uint8")
    mask[57:77, 18:130] = 255
    img = Image.fromarray(cv2.inpaint(a, mask, 5, cv2.INPAINT_TELEA)).convert("RGBA")
    caption(img, "CATALOG BINDER", 73, 72, 13, 0.82)
    return img


def pic0():
    img = original("pic0").copy()
    a = np.array(img)
    # The panel is one colour; its alpha falls off toward the four edges. Row 45 and column 290 hold no text.
    across, down = a[45, :, 3] / 191, a[:, 290, 3].astype(float)
    for x0, y0, x1, y1 in RECTS["pic0"]:
        a[y0:y1, x0:x1, :3] = a[45, 100, :3]
        a[y0:y1, x0:x1, 3] = np.outer(down[y0:y1], across[x0:x1]).round()
    img = Image.fromarray(a)
    small, body = ("Nunito-wght.ttf", 12, 700), ("Nunito-wght.ttf", 14, 700)
    rows = [("Magical Girl Lyrical Nanoha A's PORTABLE", 15, small), ("DL Magazine Digital Nanoha Catalog Binder", 28, small),
            ("This is the Catalog Binder for Digital", 66, body), ("Nanoha. It cannot be used on its own.", 85, body),
            ("To play an issue of Digital Nanoha,", 104, body), ("you also need the magazine data for", 123, body),
            ("that issue.", 142, body)]
    m = union([ink(img.size, t, 15, y, *f) for t, y, f in rows])
    paint(img, blur(ImageChops.offset(m, 1, 2), 1.3, 1.1), (120, 60, 80))
    paint(img, m, (255, 255, 255))
    return img


DRAW = {f.__name__: f for f in (char_name, blockhelp1, blockhelp2, vine_help, vine_title, titlebg, icon0, pic0, pic1)}


# ---- build and check

def shown(name):
    """What the game shows after the build: the stored file decoded again, upright."""
    data = stored(name)
    if name in PNGS:
        return Image.open(io.BytesIO(data)).convert("RGBA")
    return decode(data).rotate(90 * GIMS[name][1], expand=True)


def resource_edits():
    return {GIMS[n][0]: stored(n) for n in GIMS}


def disc_edits():
    return {PNGS[n]: stored(n) for n in PNGS}


def problems(name):
    old = np.array(original(name).convert("RGBA")).astype(int)
    gen = np.array(DRAW[name]().convert("RGBA")).astype(int)
    path = GFX / f"{name}.png"
    new = np.array(Image.open(path).convert("RGBA")).astype(int) if path.is_file() else gen
    if old.shape != new.shape:
        return ["wrong size"]
    out = []
    if path.is_file() and np.abs(gen - new).max() > 2:
        out.append("build/gfx/ differs from the generator: run gfx.py draw")
    outside = np.ones(old.shape[:2], bool)
    for x0, y0, x1, y1 in RECTS[name]:
        outside[y0:y1, x0:x1] = False
    changed = (np.abs(old - new).max(2) > 0) & outside & (old[..., 3] + new[..., 3] > 0)
    if changed.any():
        out.append(f"{changed.sum()} pixels changed outside the rects")
    if (old[~outside] == new[~outside]).all():
        out.append("nothing changed inside the rects")
    alpha = new[..., 3:] / 255
    error = np.abs(np.array(shown(name)).astype(int) - new)
    error = np.concatenate([error[..., :3] * alpha, error[..., 3:]], 2)
    if error.mean() > 2.5:
        out.append(f"the palette loses too much (mean error {error.mean():.1f})")
    if name in GIMS and len(stored(name)) != len(resource()[GIMS[name][0]]):
        out.append("the GIM changed size")
    return out


def all_problems():
    """{name: problems}; each image is drawn, encoded and compared in its own process."""
    with ProcessPoolExecutor(5) as pool:
        return dict(zip(DRAW, pool.map(problems, DRAW)))


def sheet(out, names, zoom):
    rows = []
    for n in names:
        pair = Image.new("RGBA", (original(n).width * 2 + 8, original(n).height), (70, 70, 110, 255))
        for i, im in enumerate((original(n), shown(n))):
            pair.alpha_composite(im, (i * (im.width + 8), 0))
        rows.append(pair)
    page = Image.new("RGB", (max(r.width for r in rows), sum(r.height + 8 for r in rows)))
    y = 0
    for r in rows:
        page.paste(r.convert("RGB"), (0, y))
        y += r.height + 8
    page.resize((page.width * zoom, page.height * zoom), Image.LANCZOS).save(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("draw").add_argument("names", nargs="*")
    p = sub.add_parser("sheet")
    p.add_argument("out")
    p.add_argument("names", nargs="*")
    p.add_argument("--zoom", type=int, default=2)
    sub.add_parser("check")
    a = ap.parse_args()
    if a.cmd == "draw":
        GFX.mkdir(parents=True, exist_ok=True)
        for n in a.names or DRAW:
            DRAW[n]().save(GFX / f"{n}.png")
            print(n)
    elif a.cmd == "sheet":
        sheet(a.out, a.names or list(DRAW), a.zoom)
    else:
        bad = [f"{n}: {p}" for n, found in all_problems().items() for p in found]
        print("\n".join(bad) or f"{len(DRAW)} images ok")
        return bool(bad)
    return 0


if __name__ == "__main__":
    sys.exit(main())
