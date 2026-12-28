"""staff.py: the staff roll movie (USRDIR/staff.pmf) with its credits in English (script/credits.tsv).

    python -X utf8 tools/staff.py build           English movie -> work/staff/<key>.pmf (kept until an input changes)
    python -X utf8 tools/staff.py check           credits fit the picture; the movie keeps the original's layout
    python -X utf8 tools/staff.py sheet OUT.png [FRAME ..]   original left, English right (default: the middle of each card)

The credits are part of the video. The sky, frame and flowers stand still while their colour drifts, and Nanoha sways in a
40-frame cycle, so what is under a letter shows in other frames of the same phase where no text covers it. Each frame takes
those pixels, corrected by the difference seen around the letters, and gets the English text with the original's fade."""
import argparse
import csv
import functools
import hashlib
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
from PIL import Image, ImageChops

import disc
import gfx
import pmf

MOVIE = "PSP_GAME/USRDIR/staff.pmf"
CREDITS = disc.ROOT / "script" / "credits.tsv"
WORK = disc.ROOT / "work" / "staff"
FONT, SIZE = "PatrickHand-Regular.ttf", 17
PHASE = 40                    # frames in one sway
NANOHA = (352, 138, 480, 272)  # her part of the picture; she walks in before frame SETTLED
SETTLED = 175
DARK = 2588                   # the picture starts to fade to black
BLACK = 2664                  # and is black from here
SAFE = (38, 442)              # columns for text
# card -> (last frame before it, first frame after it, rows of the picture it uses). A fade lasts 20 frames; check()
# tests that nothing of a card shows at either end.
CARDS = {"1": (116, 258, (120, 165)), "cast": (258, 544, (38, 76)), "2": (257, 400, (112, 184)),
         "3": (399, 542, (92, 220)), "4": (540, 682, (100, 215)), "5": (681, 824, (100, 228)),
         "6": (822, 966, (55, 240)), "7": (962, 1108, (55, 240)), "8": (1102, 1248, (82, 228)),
         "9": (1244, 1388, (124, 175)), "10": (1384, 1530, (104, 234)), "11": (1524, 1670, (115, 204)),
         "12": (1665, 1812, (110, 200)), "13": (1806, 1952, (48, 240)), "14": (1947, 2094, (96, 222)),
         "15": (2088, 2234, (98, 226)), "16": (2229, 2374, (130, 162)), "17": (2369, 2514, (128, 160)),
         "18": (2508, BLACK - 1, (130, 162)), "19": (2680, 2870, (110, 160))}


@functools.cache
def credits():
    with open(CREDITS, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    return {c: [r for r in rows if r["card"] == c] for c in CARDS}


def width(text):
    return gfx.font(FONT, SIZE * gfx.SS).getlength(text) / gfx.SS


def layout_problems():
    out = []
    if sum(map(len, credits().values())) != len(CREDITS.read_text(encoding="utf-8").splitlines()) - 1:
        out.append("a credit names an unknown card")
    boxes = []
    for card, rows in credits().items():
        for r in rows:
            w = width(r["en"])
            left = int(r["x"]) - {"l": 0, "c": w / 2, "r": w}[r["align"]]
            boxes.append((card, left, left + w, int(r["y"]), r["en"]))
            if left < SAFE[0] or left + w > SAFE[1]:
                out.append(f"card {card}: {r['en']!r} spans {left:.0f}-{left + w:.0f}, outside {SAFE}")
    for i, (c, a, b, y, t) in enumerate(boxes):
        for c2, a2, b2, y2, t2 in boxes[i + 1:]:
            if c == c2 and abs(y - y2) < 14 and a < b2 + 6 and a2 < b + 6:
                out.append(f"card {c}: {t!r} and {t2!r} touch")
    return out


@functools.cache
def lettering(card):
    """(coverage of the letters, coverage of their shadow) for one card, 0..1."""
    m = gfx.union([gfx.ink((pmf.W, pmf.H), r["en"], int(r["x"]), int(r["y"]), FONT, SIZE, align=r["align"])
                   for r in credits()[card]])
    m = gfx.grow(m, 0.3).point(lambda v: min(255, int(v * 1.25)))
    shadow = gfx.blur(ImageChops.offset(gfx.grow(m, 0.3), 2, 2), 0.7)
    return np.array(m, "f4")[..., None] / 255, np.array(shadow, "f4")[..., None] / 255 * (0 if card == "19" else 0.6)


# ---- the original's text

def gop_starts(movie):
    out, at = [], 0
    for *_, n in pmf.gops(pmf.packs(movie)):
        out.append(at)
        at += n
    return out


def old_text(frames, card):
    """(letters, letters with shadow and halo, the letters' solid parts): bool masks of a card's Japanese text."""
    first, last, (y0, y1) = CARDS[card]
    a, b = first + 28, (last if first > BLACK else min(last, DARK)) - 28
    still = np.percentile(frames[a:b:max(1, (b - a) // 24)].min(3), 25, axis=0)
    core = still > 178
    core[:y0] = core[y1:] = False
    # What is as bright while the card is away is part of the picture: the sky's highlights, her dress.
    around = [i for i in (*range(first - 200, first - 2, 9), *range(last + 20, last + 220, 9)) if SETTLED < i < DARK]
    if around and card != "19":
        away = np.percentile(frames[around].min(3), 60, axis=0)
        core &= still - away > 28
    core = cv2.morphologyEx(core.astype("u1"), cv2.MORPH_CLOSE, np.ones((2, 2), "u1"))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(core, connectivity=8)
    core = np.isin(labels, [i for i in range(1, n) if stats[i][4] >= 4])
    wide = cv2.dilate(core.astype("u1"), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    wide |= np.roll(wide, (2, 2), (0, 1))
    wide = cv2.morphologyEx(wide, cv2.MORPH_CLOSE, np.ones((9, 9), "u1"))
    solid = core & (still >= np.percentile(still[core], 70))
    return core, wide.astype(bool), solid


def drift(frames, masks):
    """The sky's colour by frame and row, from the sky pixels no card covers: a cubic in y per frame."""
    free = np.zeros((pmf.H, pmf.W), bool)
    free[20:232, 48:350] = True
    free[:115, 155:320] = False
    for _, wide, _ in masks.values():
        free &= ~wide
    ys = np.nonzero(free.sum(1) > 12)[0]
    y = (np.arange(pmf.H) - 130) / 130
    fit = np.linalg.pinv(np.stack([y[ys] ** k for k in range(4)], 1))
    out = np.empty((len(frames), pmf.H, 3), "f4")
    for t in range(len(frames)):
        rows = np.asarray(frames[t][ys]).astype("f4") * free[ys][..., None]
        out[t] = np.stack([y ** k for k in range(4)], 1) @ (fit @ (rows.sum(1) / free[ys].sum(1)[:, None]))
    return out


def light(frames):
    """How bright the picture is while it fades to black, 1 before."""
    level = frames[DARK - 20:BLACK, 100:250:3, 20:45].mean((1, 2, 3))
    out = np.ones(len(frames), "f4")
    out[DARK:BLACK] = np.minimum(1, level[20:] / level[:20].mean())
    out[BLACK:] = 0
    return out


# ---- one frame

STATE = {}


def load(path, masks, dirty, gain, sky):
    cv2.setNumThreads(1)
    STATE.update(frames=np.load(path, mmap_mode="r"), masks=masks, dirty=dirty, gain=gain, sky=sky)


def under(t, mask):
    """The picture of frame t without text, for the pixels of mask."""
    frames, gain = STATE["frames"], STATE["gain"]
    ys, xs = np.nonzero(mask)
    if t >= BLACK:
        return ys, xs, np.zeros((len(ys), 3), "f4")
    x0, y0, x1, y1 = NANOHA
    hers = (xs >= x0) & (ys >= y0)
    # Only the sky changes colour. Past DARK the drift is the last one seen; the fade is in gain.
    sky, here = STATE["sky"], min(t, DARK - 1)
    flowers = (ys < 112) & (xs > 155) & (xs < 320)
    tinted = ~hers & ~flowers  # near her, only what has the sky's colour
    want = 3
    found = np.full((2, want, len(ys), 3), np.nan, "f4")
    when = np.full((2, want, len(ys)), np.nan, "f4")
    for side, step in enumerate((-PHASE, PHASE)):
        have = np.zeros(len(ys), int)
        s = t + step
        while 0 <= s < DARK and have.min() < want:
            clean = have < want
            for c, (a, b) in STATE["dirty"].items():
                if a <= s <= b:
                    clean &= ~STATE["masks"][c][1][ys, xs]
            if s < SETTLED:
                clean &= ~hers
            i = np.nonzero(clean)[0]
            if len(i):
                seen = np.asarray(frames[s])[ys[i], xs[i]].astype("f4")
                is_sky = tinted[i] | (hers[i] & (np.abs(seen - sky[s][ys[i]]).max(1) < 60))
                found[side, have[i], i] = seen + (sky[here] - sky[s])[ys[i]] * is_sky[:, None]
                when[side, have[i], i] = s
                have[i] += 1
            s += step
    # Three estimates, each between one earlier and one later frame; their median drops a passing ferret or snowflake.
    d0, d1 = t - when[0], when[1] - t
    w = np.where(np.isnan(d0), 1, np.where(np.isnan(d1), 0, d0 / (d0 + d1)))[..., None]
    guess = np.nan_to_num(found[0]) * (1 - w) + np.nan_to_num(found[1]) * w
    guess[np.isnan(d0) & np.isnan(d1)] = np.nan
    base = np.full((len(ys), 3), np.nan, "f4")  # NaN: never free of text, clean_frame() fills it in
    known = ~np.isnan(guess).any(2).all(0)
    base[known] = np.nanmedian(guess[:, known], axis=0) * gain[t]
    return ys, xs, base


def clean_frame(t, layers):
    """Frame t with the old text of the layers taken out (float RGB)."""
    frames = STATE["frames"]
    now = np.asarray(frames[t]).astype("f4")
    wide = functools.reduce(np.logical_or, [STATE["masks"][c][1] for c in layers])
    ring = cv2.dilate(wide.astype("u1"), np.ones((5, 5), "u1")).astype(bool)
    ys, xs, base = under(t, ring)
    lost = np.isnan(base).any(1)
    base[lost] = 0
    guess = now.copy()
    guess[ys, xs] = base
    # The colours differ a little from the other frames': carry the difference around the letters over them.
    hole = wide.copy()
    hole[ys[lost], xs[lost]] = True
    diff = np.clip((now - guess) / 2 + 128, 0, 255).astype("u1")
    if t < BLACK:
        fill = cv2.inpaint(diff, hole.astype("u1"), 3, cv2.INPAINT_TELEA).astype("f4") * 2 - 256
        fill = cv2.GaussianBlur(fill, (0, 0), 1.5)
        guess[wide] += fill[wide]
    if lost.any():
        guess = cv2.inpaint(guess.clip(0, 255).astype("u1"), hole.astype("u1"), 3, cv2.INPAINT_TELEA).astype("f4")
    out = now.copy()
    out[wide] = guess[wide]
    return now, out


def strength(t, card, now, clean):
    """How visible the card's text is in frame t, from the letters' own pixels."""
    core = STATE["masks"][card][2]
    if card == "19" or t >= DARK:
        full = 250 * (STATE["gain"][t] if t < BLACK else 1)
        if card == "18":
            return 1.0
        return float(np.clip(np.median(now[core].min(1)) / full, 0, 1))
    room = 250 - clean[core]
    ok = room.min(1) > 40
    a = np.median((now[core][ok] - clean[core][ok]) / room[ok]) if ok.sum() > 20 else 0
    return float(np.clip(a / 0.92, 0, 1)) if a > 0.05 else 0.0


def english(job):
    t, layers = job
    now, out = clean_frame(t, layers)
    clean, seen = out.copy(), {}
    for c in layers:
        first, last, _ = CARDS[c]
        a = seen[c] = strength(t, c, now, clean) if first <= t <= last else 0.0
        letters, shadow = lettering(c)
        white = 252 * (STATE["gain"][t] if t < BLACK else 1)
        out = out * (1 - shadow * a)
        out = out * (1 - letters * a) + white * letters * a
    return t, out.round().clip(0, 255).astype("u1"), seen


# ---- the movie

@functools.cache
def frames_file():
    """The original's frames on disk, so that worker processes share them."""
    movie = disc.read(MOVIE)
    path = WORK / f"{hashlib.sha1(movie).hexdigest()[:12]}.npy"
    if not path.is_file():
        WORK.mkdir(parents=True, exist_ok=True)
        np.save(path, pmf.decode(movie))
    return path


def plan(frames, movie):
    """(masks, the frames in which each card's text is in the way). Traces of a faded card stay until the next I frame."""
    masks = {c: old_text(frames, c) for c in CARDS}
    starts = gop_starts(movie) + [len(frames)]
    return masks, {c: (a, min(s for s in starts if s > b) - 1) for c, (a, b, _) in CARDS.items()}


def redraw(only=None, jobs=3):
    """(frame, picture, {card: how visible}) for every frame with credits, or only some."""
    path = frames_file()
    frames = np.load(path, mmap_mode="r")
    masks, dirty = plan(frames, disc.read(MOVIE))
    todo = []
    for t in range(len(frames)) if only is None else only:
        layers = [c for c, (a, b) in dirty.items() if a <= t <= b]
        if layers:
            todo.append((t, layers))
    with ProcessPoolExecutor(jobs, initializer=load, initargs=(path, masks, dirty, light(frames), drift(frames, masks))) as pool:
        yield from pool.map(english, todo, chunksize=8)


def window_problems():
    """Cards whose Japanese text still shows at an end of its window (18 ends with the fade to black)."""
    ends = {}
    for c, (a, b, _) in CARDS.items():
        for t in (a, b)[:1 if c == "18" else 2]:
            ends.setdefault(t, []).append(c)
    return [f"card {c}: {seen[c]:.0%} of its text shows in frame {t}, outside its window"
            for t, _, seen in redraw(sorted(ends)) for c in ends[t] if seen[c] > 0.08]


def key():
    h =hashlib.sha1(disc.read(MOVIE))
    for p in (disc.ROOT / "tools/staff.py", disc.ROOT / "tools/pmf.py"):
        h.update(p.read_bytes().replace(b"\r\n", b"\n"))
    for card in CARDS:
        for part in lettering(card):
            h.update((part * 255).round().astype("u1").tobytes())
    return h.hexdigest()[:12]


def build():
    """The English movie; encoded once per state of its inputs."""
    path = WORK / f"{key()}.pmf"
    if not path.is_file():
        bad = layout_problems()
        if bad:
            raise ValueError("\n".join(bad))
        # The pictures go to a file: two copies of the movie in memory are 2 GB.
        drawn = path.with_suffix(".npy")
        shutil.copyfile(frames_file(), drawn)
        frames = np.load(drawn, mmap_mode="r+")
        changed = np.zeros(len(frames), bool)
        for t, picture, _ in redraw():
            frames[t], changed[t] = picture, True
        data = pmf.rebuild(disc.read(MOVIE), frames, changed, jobs=4)
        del frames
        path.write_bytes(data)
        drawn.unlink()
    return path.read_bytes()


def disc_edits():
    return {MOVIE: build()}


def middles():
    return [(a + b) // 2 for c, (a, b, _) in CARDS.items() if c != "cast"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    sub.add_parser("check")
    p = sub.add_parser("sheet")
    p.add_argument("out")
    p.add_argument("frames", nargs="*", type=int)
    p.add_argument("--draft", action="store_true", help="the pictures before encoding")
    a = ap.parse_args()
    if a.cmd == "build":
        print(len(build()), "bytes", WORK / f"{key()}.pmf")
        return 0
    bad = layout_problems()
    if a.cmd == "check":
        bad += window_problems() + pmf.problems(disc.read(MOVIE), build())
        print("\n".join(bad) or f"{sum(map(len, credits().values()))} credits ok, movie layout ok")
        return bool(bad)
    print("\n".join(bad))
    want = a.frames or middles()
    old = np.load(frames_file(), mmap_mode="r")
    new = {t: p for t, p, _ in redraw(want)} if a.draft else pmf.decode(build())
    page = Image.new("RGB", (968, 276 * len(want)))
    for i, t in enumerate(want):
        page.paste(Image.fromarray(np.asarray(old[t])), (0, 276 * i))
        page.paste(Image.fromarray(np.asarray(new[t] if not a.draft or t in new else old[t])), (488, 276 * i))
    page.save(a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
