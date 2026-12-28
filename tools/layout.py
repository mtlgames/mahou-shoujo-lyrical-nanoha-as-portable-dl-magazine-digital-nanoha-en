"""Text.dat and program layout. Widths are in unscaled libfont texture pixels."""
import re
from pathlib import Path

BOXES = Path(__file__).resolve().parents[1] / "docs/boxes.tsv"
METADATA = {"save_title", "save_label", "save_detail", "xmb"}

# sceFontGetCharInfo at 0x281d8 in the marker run. Codepoints 32..126, in 1/64 px.
# The engine consumes underscore before calling libfont.
ADVANCE = dict(zip(map(chr, range(32, 127)), (
    352, 416, 688, 832, 704, 960, 864, 560, 432, 432, 704, 864, 416, 704, 416, 624,
    896, 896, 896, 896, 896, 896, 896, 896, 896, 896, 416, 416, 864, 864, 864, 688,
    960, 1008, 896, 960, 1024, 880, 880, 1008, 960, 384, 848, 944, 848, 1152, 1040, 1072,
    896, 1072, 944, 880, 896, 944, 960, 1136, 1008, 944, 896, 432, 688, 432, 624, 0,
    576, 752, 800, 832, 768, 800, 560, 768, 752, 272, 400, 784, 352, 1152, 768, 832,
    784, 768, 512, 768, 576, 720, 784, 1072, 784, 784, 736, 432, 432, 432, 784,
), strict=True))
del ADVANCE["_"]
# Symbols the original text uses, allowed in the English at the full 18 px em (an upper bound, not measured).
WIDE = dict.fromkeys("☆♪™®©", 1152)


def width(s):
    return sum(ADVANCE.get(c, 1152) for c in s) // 64


def lines(text):
    return re.split(r"\[[np]\]", text)


def limits():
    rows = (s.split("\t") for s in BOXES.read_text("utf8").splitlines() if s and not s.startswith("#"))
    return {g: int(n) for g, _, n, *_ in rows}


def group(row):
    key = row["id"]
    if key.startswith("utf8_"):
        return {1: "save_title", 2: "save_label", 3: "save_detail"}[row["line"] % 5]
    if key.startswith("utf16_"):
        i = row["line"]
        if i == 16:
            return "confirm"
        if i == 19:
            return "start"
        if i == 20:
            return "copyright"
        if i == 21:
            return "heading"
        if i in (22, 23, 50, 51, 55, 56, 85, 86):
            return "guide_item"
        if i == 43:
            return "install"
        if i in (102, 103, 105, 106):
            return "unit"
        if 114 <= i <= 116:
            return "voice"
        if i in (54, 59, 82, 83, 84):
            return "heading"
        if i in (101, 104, 107, 108, 117, 122, 125, 128, 131, 132, 133, 134):
            return "setting"
    return row["box"]


def expand(text, issue, second):
    return text.replace("%d", "6").replace("%s", issue, 1).replace("%s", second)


def display(rows, values, *, original=False, only=None):
    """Join split messages and account for runtime substitutions before measuring. only: a set of ids to yield."""
    issues = [values[r["id"]] for r in rows if group(r) == "issue"]
    issue = max(issues, key=width)
    for row in rows:
        key = row["id"]
        if only is not None and key not in only:
            continue
        text = expand(values[key], issue, issue)
        if "dup" in row:
            left = row["dup"]
            right = f"utf16_{int(left[-3:]) + 1:03}"
            text = values[left] + "99999" + values[right]
        if key in ("utf16_041", "utf16_042", "utf16_046") and not original:
            # A downloaded theme name (not on the UMD) precedes this message.
            if not text.startswith(("[n]", "[p]")):
                raise ValueError(f"{key}: isolate the theme name on its own line")
            text = "M" * 28 + text
        yield row, text


def measure_row(row, text, *, original=False):
    """The lines of one displayed message, or ValueError when it breaks its box."""
    key, g = row["id"], group(row)
    parts = lines(text)
    if g in METADATA:
        size = len(text.encode("utf8"))
    else:
        # "・" stays Japanese (script/keep_jp.txt).
        if not original and text != row["jp"] and any(c not in ADVANCE and c not in WIDE for part in parts for c in part):
            raise ValueError(f"{key}: unmeasured glyph in {text!r}")
        size = max(map(width, parts))
        if g == "dialog":
            # A paragraph adds six pixels on top of the 18 px line advance.
            if 3 * (len(parts) - 1) + text.count("[p]") > 26:
                raise ValueError(f"{key}: taller than the save prompt")
        elif g in ("choice", "install"):
            if text.count("[p]") != row["jp"].count("[p]") or "[n]" in text:
                raise ValueError(f"{key}: changed choice count")
        elif len(parts) > (11 if g == "description" else 1):
            raise ValueError(f"{key}: too many lines for {g}")
    if size > limits()[g]:
        raise ValueError(f"{key} in {g}: {size} > {limits()[g]} ({text})")
    return parts


def measure(rows, values, *, original=False):
    return {row["id"]: r"\n".join(measure_row(row, text, original=original))
            for row, text in display(rows, values, original=original)}
