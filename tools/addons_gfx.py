"""addons_gfx.py: redraw the 21 PARAM.pbp images (ICON0, PIC0, PIC1 x 7 issues) in English.

    python -X utf8 tools/addons_gfx.py draw [ISSUE ..]
    python -X utf8 tools/addons_gfx.py sheet OUT.png [icon0|pic0|pic1] [--zoom 2]
    python -X utf8 tools/addons_gfx.py check

Generated upright PNGs live under build/addons_gfx/<issue>/{icon0,pic0,pic1}.png (gitignored, built from the user's
decrypted PARAM.pbp files so no original artwork is committed).
Original logos stay per docs/decisions.md D5 and D9; only the issue captions, PIC0 text, and copyright line change.
"""
import argparse
import functools
import io
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import addons  # noqa: E402
import gfx  # noqa: E402

GFX_DIR = ROOT / "build/addons_gfx"
KINDS = ("icon0", "pic0", "pic1")
PBP_KEY = {"icon0": "ICON0.PNG", "pic0": "PIC0.PNG", "pic1": "PIC1.PNG"}

# Issue label text (upper-case for ICON0/PIC1 badge, title-case for PIC0 header) and PIC1 badge center-x.
ISSUE_INFO = {
    "NPJH00027": ("PREVIEW", "Preview", 162, (122, 231, 204, 258)),
    "NPJH00032": ("ISSUE 1", "Issue 1", 209, (171, 231, 247, 258)),
    "NPJH00033": ("ISSUE 2", "Issue 2", 258, (220, 231, 296, 258)),
    "NPJH00034": ("ISSUE 3", "Issue 3", 307, (269, 231, 345, 258)),
    "NPJH00035": ("ISSUE 4", "Issue 4", 353, (315, 231, 391, 258)),
    "NPJH00036": ("ISSUE 5", "Issue 5", 403, (365, 231, 441, 258)),
    "NPJH00037": ("ISSUE 6", "Issue 6", 442, (404, 231, 479, 258)),
}


def rects(issue, kind):
    """Allowed pixel-edit boxes (x0, y0, x1, y1) for (issue, kind)."""
    if kind == "icon0":
        return [(28, 53, 118, 80)]
    if kind == "pic0":
        return [(8, 4, 302, 36), (8, 48, 302, 160)]
    if kind == "pic1":
        return [ISSUE_INFO[issue][3], (128, 258, 352, 271)]
    raise ValueError(kind)


@functools.cache
def original_bytes(issue, kind):
    _, secs = addons.unpack_pbp((addons.ORIG_DIR / issue / "PARAM.pbp").read_bytes())
    return secs[PBP_KEY[kind]]


@functools.cache
def original(issue, kind):
    return Image.open(io.BytesIO(original_bytes(issue, kind))).convert("RGBA")


@functools.cache
def clean_pic1_bg():
    """Exact original PIC1 artwork with no issue badge, stitched from NPJH00027 (x>=190) and NPJH00037 (x<190)."""
    a = np.array(original("NPJH00027", "pic1")).copy()
    b = np.array(original("NPJH00037", "pic1"))
    a[231:258, 124:200] = b[231:258, 124:200]
    return a


@functools.cache
def copyright_mask():
    """Coverage of '(c)NANOHA A's PROJECT (c)2010 NBGI' from NPJH00027 PIC1's own pixel letters."""
    a = np.array(original("NPJH00027", "pic1").convert("RGB")).astype(float)[259:269, 146:334]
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


def draw_icon0(issue):
    badge, _, _, _ = ISSUE_INFO[issue]
    img = original(issue, "icon0").copy()
    a = np.array(img.convert("RGB"))
    # Erase only the Japanese issue caption + drop shadow (y=57..79), keeping the star tip above y=57 crisp.
    mask = np.zeros(a.shape[:2], "uint8")
    mask[57:79, 47:99] = 255
    img = Image.fromarray(cv2.inpaint(a, mask, 5, cv2.INPAINT_TELEA)).convert("RGBA")
    gfx.caption(img, badge, 73, 72, 13, 0.90)
    return img


def draw_pic0(issue):
    _, title_label, _, _ = ISSUE_INFO[issue]
    img = original(issue, "pic0").copy()
    a = np.array(img)
    # Column 296 is 100% text-free across y=48..160; row 45 is 100% text-free across x.
    across = a[45, :, 3] / float(a[45, 296, 3])
    down = a[:, 296, 3].astype(float)
    for x0, y0, x1, y1 in rects(issue, "pic0"):
        a[y0:y1, x0:x1, :3] = a[45, 100, :3]
        a[y0:y1, x0:x1, 3] = np.outer(down[y0:y1], across[x0:x1]).round().clip(0, 255)
    img = Image.fromarray(a)
    small, body = ("Nunito-wght.ttf", 12, 700), ("Nunito-wght.ttf", 14, 700)
    rows = [
        ("Magical Girl Lyrical Nanoha A's PORTABLE", 15, small),
        (f"DL Magazine Digital Nanoha: {title_label}", 28, small),
        ("This is magazine data for Digital", 66, body),
        ("Nanoha. It cannot be used on its own.", 85, body),
        ("To play this title, you also need the", 104, body),
        ("Digital Nanoha Catalog Binder.", 123, body),
    ]
    m = gfx.union([gfx.ink(img.size, t, 15, y, *f) for t, y, f in rows])
    gfx.paint(img, gfx.blur(ImageChops.offset(m, 1, 2), 1.3, 1.1), (120, 60, 80))
    gfx.paint(img, m, (255, 255, 255))
    return img


def draw_pic1(issue):
    badge, _, cx, badge_rect = ISSUE_INFO[issue]
    img = original(issue, "pic1").copy()
    a = np.array(img)
    bg = clean_pic1_bg()
    # Restore exact original artwork under the Japanese issue badge from the clean composite.
    x0, y0, x1, y1 = badge_rect
    a[y0:y1, x0:x1] = bg[y0:y1, x0:x1]
    # Clear the Japanese copyright line with the adjacent clean stripe pattern (col 125).
    cx0, cy0, cx1, cy1 = (128, 258, 352, 271)
    a[cy0:cy1, cx0:cx1] = a[cy0:cy1, 125:126]
    img = Image.fromarray(a)
    gfx.caption(img, badge, cx, 248, 13, 0.90)
    gfx.paint(img, place_copyright(img.size, 259), (230, 0, 80))
    return img


DRAW_FN = {"icon0": draw_icon0, "pic0": draw_pic0, "pic1": draw_pic1}


def stored_png(issue, kind):
    """Encoded PNG bytes for (issue, kind) in the original PNG's color mode (draws on demand)."""
    path = GFX_DIR / issue / f"{kind}.png"
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        DRAW_FN[kind](issue).save(path)
    img = Image.open(path).convert("RGBA")
    mode = "RGBA" if kind == "pic0" else "RGB"
    out = io.BytesIO()
    img.convert(mode).save(out, "PNG", optimize=True)
    return out.getvalue()


def draw_all(issues=None):
    for iss in issues or addons.ISSUE_IDS:
        out_dir = GFX_DIR / iss
        out_dir.mkdir(parents=True, exist_ok=True)
        for k in KINDS:
            DRAW_FN[k](iss).save(out_dir / f"{k}.png")


def pbp_edits():
    """Return {issue: {'ICON0.PNG': bytes, 'PIC0.PNG': bytes, 'PIC1.PNG': bytes}} for all 7 issues."""
    return {iss: {PBP_KEY[k]: stored_png(iss, k) for k in KINDS} for iss in addons.ISSUE_IDS}


def problems(issue, kind):
    old = np.array(original(issue, kind).convert("RGBA")).astype(int)
    new = np.array(DRAW_FN[kind](issue).convert("RGBA")).astype(int)
    if old.shape != new.shape:
        return ["wrong size"]
    out = []
    path = GFX_DIR / issue / f"{kind}.png"
    if path.is_file():
        disk = np.array(Image.open(path).convert("RGBA")).astype(int)
        if np.abs(new - disk).max() > 2:
            out.append("build/addons_gfx/ differs from generator: run tools/addons_gfx.py draw")
    outside = np.ones(old.shape[:2], bool)
    for x0, y0, x1, y1 in rects(issue, kind):
        outside[y0:y1, x0:x1] = False
    changed = (np.abs(old - new).max(2) > 0) & outside & (old[..., 3] + new[..., 3] > 0)
    if changed.any():
        out.append(f"{changed.sum()} pixels changed outside declared rects")
    if (old[~outside] == new[~outside]).all():
        out.append("nothing changed inside declared rects")
    return out


def all_problems():
    return {f"{iss}/{k}": problems(iss, k) for iss in addons.ISSUE_IDS for k in KINDS}


def make_sheet(out, kind, zoom):
    rows = []
    for iss in addons.ISSUE_IDS:
        old = original(iss, kind)
        new = Image.open(io.BytesIO(stored_png(iss, kind))).convert("RGBA")
        pair = Image.new("RGBA", (old.width * 2 + 8, old.height), (45, 45, 70, 255))
        pair.alpha_composite(old, (0, 0))
        pair.alpha_composite(new, (old.width + 8, 0))
        rows.append(pair)
    page = Image.new("RGB", (max(r.width for r in rows), sum(r.height + 6 for r in rows)), (20, 20, 20))
    y = 0
    for r in rows:
        page.paste(r.convert("RGB"), (0, y))
        y += r.height + 6
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    page.resize((page.width * zoom, page.height * zoom), Image.LANCZOS).save(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_d = sub.add_parser("draw")
    p_d.add_argument("issues", nargs="*")
    p_s = sub.add_parser("sheet")
    p_s.add_argument("out")
    p_s.add_argument("kind", choices=KINDS)
    p_s.add_argument("--zoom", type=int, default=2)
    sub.add_parser("check")
    a = ap.parse_args(argv)

    if a.cmd == "draw":
        targets = a.issues or list(addons.ISSUE_IDS)
        for iss in targets:
            out_dir = GFX_DIR / iss
            out_dir.mkdir(parents=True, exist_ok=True)
            for k in KINDS:
                DRAW_FN[k](iss).save(out_dir / f"{k}.png")
            print(f"drawn {iss} (icon0, pic0, pic1)")
    elif a.cmd == "sheet":
        make_sheet(a.out, a.kind, a.zoom)
        print(f"wrote {a.out}")
    else:
        bad = [f"{name}: {p}" for name, ps in all_problems().items() for p in ps]
        print("\n".join(bad) or f"{len(addons.ISSUE_IDS) * len(KINDS)} addon images ok")
        return bool(bad)
    return 0


if __name__ == "__main__":
    sys.exit(main())
