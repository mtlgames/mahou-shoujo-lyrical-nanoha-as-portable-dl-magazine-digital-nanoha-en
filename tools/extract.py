"""Extract the original script. Create only missing banks, or print one with --show BANK."""
import argparse
import hashlib
import json
import re

import check_rom
import disc
import gpda
import sfo
from tbl import Table

SCRIPT = disc.ROOT / "script"
ELF = disc.ROOT / "work/re/EBOOT.ELF"
ELF_SHA256 = "00eebaa4ed3836c3ef890e9259b02b27055c627cf22f4eec7f8382b9014eea01"
# The last character of each GPDA key is an ASCII space.
MEMBERS = {"utf8": "text.dat/utf8.txt.gz ", "utf16": "text.dat/utf16.txt.gz "}
ENCODING = {"utf8": "utf-8", "utf16": "utf-16-le", "program": "shift_jis", "sfo": "utf-8"}


def sources():
    check_rom.check()
    program = ELF.read_bytes() if ELF.is_file() else b""
    if hashlib.sha256(program).hexdigest() != ELF_SHA256:
        raise ValueError(f"Need the original plain program at {ELF} (see docs/re/program.md)")
    first = dict(gpda.walk(disc.read(disc.FIRST)))
    return {**{bank: gpda.unzip(first[path]) for bank, path in MEMBERS.items()},
            "program": program, "sfo": disc.read(disc.SFO)}


def codec(bank, strings):
    """Build the bank's table from the native character set in use, plus printable ASCII."""
    encoding = ENCODING[bank]
    chars = set(map(chr, range(32, 127)))
    for raw in strings:
        chars.update(raw.decode(encoding, errors="ignore"))
    tokens = {" ": r"\s", "\n": "[lf]"}
    if bank in ("utf16", "program"):
        tokens.update({"_": "[n]", "＿": "[p]"})
    return Table(f"{c.encode(encoding).hex()}={tokens.get(c, c)}" for c in sorted(chars))


def entry(table, raw, key, offset, box, *, lang, limit=None, notes="", **extra):
    jp, used = table.decode(raw, length=len(raw))
    if used != len(raw) or table.encode(jp) != raw:
        raise ValueError(f"{key}: failed round trip")
    return dict(id=key, offset=offset, **extra, jp=jp, **{lang: ""}, max=limit, box=box,
                status="data" if box == "data" else "todo", notes=notes)


# Provisional groups until the in-game measurements. End indices are inclusive.
GROUPS = (
    (14, "numeric"), (16, "dialog"), (18, "choice"), (20, "title"),
    (25, "guide"), (30, "menu"), (34, "subtitle"), (35, "data"),
    (40, "description"), (42, "dialog"), (43, "choice"), (49, "dialog"),
    (53, "guide"), (54, "theme"), (58, "guide"), (59, "movie"),
    (81, "dialog"), (84, "clock"), (90, "guide"), (100, "numeric"),
    (134, "clock"), (136, "dialog"), (137, "data"),
)
PAIRS = {41: 42, 47: 48, 61: 62, 63: 64, 65: 66}


def line_entries(bank, data, lang):
    enc = ENCODING[bank]
    # Split on code-unit boundaries. Keep the empty suffix after the last CRLF.
    crlf = "\r\n".encode(enc)
    lines = data.split(crlf)
    if bank == "utf16" and any(len(line) % 2 for line in lines):
        raise ValueError("Unaligned UTF-16LE line in text.dat")
    table = codec(bank, lines)
    offset = 0
    for i, raw in enumerate(lines):
        notes = ""
        extra = {}
        if bank == "utf8":
            box = "data" if i in (0, 4, 5, 9) else "save"
            if i in (0, 4, 5):
                notes = "Save identifier. Keep unchanged."
        else:
            box = next(group for end, group in GROUPS if i <= end)
            if i == 35:
                notes = "Fullwidth spacer."
            if i in (17, 18, 43):
                notes = "[p] separates choices."
            for left, right in PAIRS.items():
                if i in (left, right):
                    extra["dup"] = f"utf16_{left:03}"
                    notes = f"The game inserts a number between lines {left} and {right}."
        if not raw:
            notes = "Empty suffix after the last CRLF."
        yield entry(table, raw, f"{bank}_{i:03}", offset, box, lang=lang, line=i, notes=notes, **extra)
        offset += len(raw) + len(crlf)


# Plain ELF file offsets. Each of the five features has its own seven pointers.
ISSUES = (0x129348, 0x129574, 0x1297C8, 0x129B9C, 0x129E30)
DIALOGS = (
    0x128B44, 0x129428, 0x1294B8, 0x129654, 0x129674, 0x1298A8, 0x1298C8,
    0x129C7C, 0x129C9C, 0x129D74, 0x129F10, 0x129F30, 0x129F74, 0x129FB4,
    0x12A114, 0x12A154, 0x12A844,
)
SEPARATORS = (0x128BA8, 0x128D78, 0x128D7C, 0x1299D8, 0x129DDC, 0x12A8CC)
LOGS = (
    0x128E40, 0x128E54, 0x129AD4, 0x129AF4, 0x129B0C, 0x129B24, 0x12A4FC, 0x12A510,
    0x12A618, 0x12A64C, 0x12A67C, 0x12A6BC, 0x12A6E8, 0x12A6FC, 0x12A714, 0x12A724,
)


def program_entries(data, lang):
    groups = {off: "dialog" for off in DIALOGS}
    groups.update({0x12A0E8: "guide", 0x12A480: "clock"})
    for base in ISSUES:
        for i in range(7):
            groups[base + i * 28] = "issue"
    groups.update(dict.fromkeys(LOGS + SEPARATORS, "data"))
    for hit in re.compile(rb"\[(?:WAR|ERR)\]").finditer(data, 0x1308B4, 0x130DCC):
        groups[hit.start()] = "data"
    strings = {off: data[off:data.index(0, off)] for off in sorted(groups)}
    table = codec("program", strings.values())
    for off, raw in strings.items():
        notes = ""
        if off in SEPARATORS:
            notes = "Break delimiters. Keep unchanged."
        elif groups[off] == "data":
            notes = "Diagnostic log."
        # Includes only padding to the next word, minus the required NUL.
        limit = len(raw) | 3
        yield entry(table, raw, f"elf_{off:06x}", off, groups[off], lang=lang, limit=limit, notes=notes)


def extract(src, lang="en"):
    _, size, capacity, offset, _ = sfo.read(src["sfo"])["TITLE"]
    raw = src["sfo"][offset:offset + size - 1]
    title = entry(codec("sfo", [raw]), raw, "sfo_TITLE", offset, "xmb", lang=lang, limit=capacity - 1)
    banks = {bank: list(line_entries(bank, src[bank], lang)) for bank in MEMBERS}
    banks["program"] = list(program_entries(src["program"], lang))
    banks["sfo"] = [title]
    return banks


def dump(banks, folder=SCRIPT):
    folder.mkdir(parents=True, exist_ok=True)
    for bank, rows in banks.items():
        path = folder / f"{bank}.json"
        if path.exists():
            print(f"Keeping {path}")
            continue
        with path.open("x", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rows, ensure_ascii=False, indent=1) + "\n")
        print(f"Wrote {path} ({len(rows)} entries)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--show", choices=ENCODING)
    args = parser.parse_args()
    banks = extract(sources())
    if args.show:
        print(json.dumps(banks[args.show], ensure_ascii=False, indent=1))
    else:
        dump(banks)
