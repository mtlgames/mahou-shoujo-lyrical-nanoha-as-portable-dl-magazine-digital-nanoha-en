"""Build disc edits for the four script banks from a mapping of text IDs to strings."""
import json
import re
from tempfile import TemporaryDirectory
from pathlib import Path

import disc
import extract
import sfo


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


def edits(src, banks, values, resource=None):
    """{path in the image: new bytes}. resource: more edits to resource.dat, {leaf path: unpacked bytes}."""
    import build

    expected = {r["id"] for rows in banks.values() for r in rows if r["status"] != "data"}
    if expected != values.keys():
        raise ValueError(f"Missing or unexpected ids: {expected ^ values.keys()}")
    files = {}
    for bank, path in extract.MEMBERS.items():
        crlf = "\r\n".encode(extract.ENCODING[bank])
        files[path] = crlf.join(encode(bank, r, values.get(r["id"], r["jp"])) for r in banks[bank])
    elf = bytearray(src["program"])
    for r in banks["program"]:
        if r["status"] == "data":
            continue
        data = encode("program", r, values[r["id"]])
        start, size = r["offset"], r["max"] + 1
        original = encode("program", r, r["jp"])
        if elf[start:start + size] != original.ljust(size, b"\0"):
            raise ValueError(f"{r['id']}: not zero padded")
        elf[start:start + size] = data.ljust(size, b"\0")
    title = values["sfo_TITLE"]
    encode("sfo", banks["sfo"][0], title)
    return {**build.archives(files, resource or {}), disc.EBOOT: signed(elf),
            disc.SFO: sfo.set_str(src["sfo"], "TITLE", title)}
