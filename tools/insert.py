"""Build disc edits for the four script banks from a mapping of text IDs to strings."""
import json
import re
import struct
from tempfile import TemporaryDirectory
from pathlib import Path

import disc
import extract
import sfo

# In-place EBOOT layout patch for ClockOption (docs/re/program.md, docs/re/layout.md):
# - Alarm Pattern row: scales both columns and their selection boxes from 0.85f (0x3f59999a) to 0.78f (0x3f47ae14),
#   and shifts the voice column from x=370 (0x172) to x=392 (0x188) (box x=369 -> 391) so full weekday ranges
#   ("Monday-Saturday", "Sundays/Holidays") fit beside "Voice 1"/"Voice 2"/"Effect".
# - Vinette Settings selection highlight box: reduces width multiplier from 1.5f (0x3fc00000) to 1.1875f (0x3f980000)
#   so the highlight bar and right selection arrow stay clear of the x=213 value column on every selectable row
#   (Room, Mode, Event, Main Outfit, Second Outfit).
CLOCK_PATCH = (
    (0x7A9F4, 0x3C023F59, 0x3C023F47),  # 0x7a9a0: lui v0, 0.78f (Alarm Pattern text scale)
    (0x7A9F8, 0x3442999A, 0x3442AE14),  # 0x7a9a4: ori v0, 0.78f
    (0x7AA40, 0x3C023F59, 0x3C023F47),  # 0x7a9ec: lui v0, 0.78f (Voice text scale)
    (0x7AA44, 0x3442999A, 0x3442AE14),  # 0x7a9f0: ori v0, 0.78f
    (0x7AA58, 0x24060172, 0x24060188),  # 0x7aa04: addiu a2, zero, 392 (Voice text x)
    (0x7AC70, 0x3C023F59, 0x3C023F47),  # 0x7ac1c: lui v0, 0.78f (Alarm Pattern highlight scale)
    (0x7AC74, 0x3442999A, 0x3442AE14),  # 0x7ac20: ori v0, 0.78f
    (0x7ACE4, 0x3C023F59, 0x3C023F47),  # 0x7ac90: lui v0, 0.78f (Voice highlight scale)
    (0x7ACE8, 0x3442999A, 0x3442AE14),  # 0x7ac94: ori v0, 0.78f
    (0x7AD10, 0x24420171, 0x24420187),  # 0x7acbc: addiu v0, v0, 391 (Voice highlight x)
    (0x7B5DC, 0x3C023FC0, 0x3C023F98),  # 0x7b588: lui v0, 1.1875f (Vinette Settings highlight width multiplier)
)


def encode(bank, row, value):
    key = row["id"]
    if row["status"] == "data" and value != row["jp"]:
        raise ValueError(f"{key}: data changed")
    if re.findall(r"%[sd]", value) != re.findall(r"%[sd]", row["jp"]):
        raise ValueError(f"{key}: changed arguments")
    if any(c in value for c in "\r\n\0"):
        raise ValueError(f"{key}: embedded delimiter")
    value = value.replace("[lf]", "\n")
    if bank in ("utf16", "program"):
        value = value.replace("[n]", "_").replace("[p]", "＿")
    data = value.encode(extract.ENCODING[bank])
    if row["max"] is not None and len(data) > row["max"]:
        raise ValueError(f"{key}: {len(data)} bytes exceeds {row['max']}")
    return data


def keep_jp():
    """Ids that stay Japanese, from script/keep_jp.txt ("id reason" lines)."""
    lines = (extract.SCRIPT / "keep_jp.txt").read_text("utf8").splitlines()
    return {line.split()[0] for line in lines if line.strip() and not line.startswith("#")}


def english():
    """(banks, {id: text to insert}) from script/. A string with no English fails unless keep_jp.txt lists it."""
    banks = {bank: json.loads((extract.SCRIPT / f"{bank}.json").read_text("utf8")) for bank in extract.ENCODING}
    keep = keep_jp()
    values = {r["id"]: r["jp"] if r["id"] in keep else r["en"]
              for rows in banks.values() for r in rows if r["status"] != "data"}
    if missing := [k for k, v in values.items() if not v]:
        raise ValueError(f"no English: {missing}")
    return banks, values


def signed(elf):
    import pyeboot

    with TemporaryDirectory() as directory:
        plain, program, check = [Path(directory) / name for name in ("in.elf", "EBOOT.BIN", "check.elf")]
        plain.write_bytes(elf)
        if not pyeboot.sign(str(plain), str(program), "1"):
            raise ValueError("EBOOT signing failed")
        pyeboot.decrypt(str(program), str(check))
        if check.read_bytes() != elf:
            raise ValueError("EBOOT round trip failed")
        return program.read_bytes()


def patch_elf(orig_elf, program_rows, values, writes=None):
    """Apply CLOCK_PATCH and program string edits to orig_elf, logging (off, orig, new, writer) if writes is given."""
    elf = bytearray(orig_elf)

    def put(off, want, repl, writer):
        got = orig_elf[off:off + len(want)]
        if got != want:
            raise ValueError(f"EBOOT patch at {off:#x} ({writer}): expected {want.hex()}, got {got.hex()}")
        if writes is not None:
            writes.append((off, want, repl, writer))
        elf[off:off + len(repl)] = repl

    for off, want, repl in CLOCK_PATCH:
        put(off, struct.pack("<I", want), struct.pack("<I", repl), f"CLOCK_PATCH@{off:x}")
    for r in program_rows:
        if r["status"] == "data":
            continue
        data = encode("program", r, values[r["id"]])
        start, size = r["offset"], r["max"] + 1
        original = encode("program", r, r["jp"])
        put(start, original.ljust(size, b"\0"), data.ljust(size, b"\0"), r["id"])
    return bytes(elf)


def format_writes(writes):
    """Format write tuples for romdiff.py --writes."""
    return "".join(f"{off:X} {want.hex()} {repl.hex()} {writer}\n" for off, want, repl, writer in writes)


def edits(src, banks, values, resource=None, writes=None):
    """{path in the image: new bytes}. resource: more edits to resource.dat, {leaf path: unpacked bytes}."""
    import build

    expected = {r["id"] for rows in banks.values() for r in rows if r["status"] != "data"}
    if expected != values.keys():
        raise ValueError(f"Missing or unexpected ids: {expected ^ values.keys()}")
    files = {}
    for bank, path in extract.MEMBERS.items():
        crlf = "\r\n".encode(extract.ENCODING[bank])
        files[path] = crlf.join(encode(bank, r, values.get(r["id"], r["jp"])) for r in banks[bank])
    elf = patch_elf(src["program"], banks["program"], values, writes=writes)
    title = values["sfo_TITLE"]
    encode("sfo", banks["sfo"][0], title)
    return {**build.archives(files, resource or {}), disc.EBOOT: signed(elf),
            disc.SFO: sfo.set_str(src["sfo"], "TITLE", title)}
