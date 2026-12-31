"""addons.py: extract, check, rebuild and patch the 7 downloaded magazine issues (NPJH00027, NPJH00032..NPJH00037).

    python -X utf8 tools/addons.py extract           create missing script/addons/<id>.json banks
    python -X utf8 tools/addons.py identity          verify byte-identical rebuild of all 21 files
    python -X utf8 tools/addons.py build [--out DIR] build translated DLRESOURCE.edat, MAP.edat, PARAM.pbp
    python -X utf8 tools/addons.py patch [--version 1.0] [--force]   build + verify xdelta3 patches and zip

Each issue stores 3 editable files under work/addons/memstick/PSP/GAME/<id>/:
  DLRESOURCE.edat   plain GPDA archive (clothes.csv, event.csv, text.ptf, text.txt; Scene.csv stays untouched)
  MAP.edat          u32 gz_len + gzip(seekmap) + u32 CRC-32/MPEG-2(gz)  (verified at EBOOT vaddr 0x50fb8..0x51040)
  PARAM.pbp         standard PSP PBP container (PARAM.SFO, ICON0.PNG, PIC0.PNG, PIC1.PNG, DATA.PSAR)
"""
import argparse
import filecmp
import gzip
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gpda  # noqa: E402
import layout  # noqa: E402
import sfo  # noqa: E402

ORIG_DIR = ROOT / "work/addons/memstick/PSP/GAME"
SCRIPT_DIR = ROOT / "script/addons"
BUILD_DIR = ROOT / "build/addons/PSP/GAME"
SHA1_FILE = ROOT / "addons.sha1"

ISSUES = (
    ("NPJH00027", "Junbi-Gou", "Preview"),
    ("NPJH00032", "Dai-1-Gou", "Issue 1"),
    ("NPJH00033", "Dai-2-Gou", "Issue 2"),
    ("NPJH00034", "Dai-3-Gou", "Issue 3"),
    ("NPJH00035", "Dai-4-Gou", "Issue 4"),
    ("NPJH00036", "Dai-5-Gou", "Issue 5"),
    ("NPJH00037", "Dai-6-Gou", "Issue 6"),
)
ISSUE_IDS = tuple(i[0] for i in ISSUES)
MOD_FILES = ("DLRESOURCE.edat", "MAP.edat", "PARAM.pbp")
PBP_SECTIONS = ("PARAM.SFO", "ICON0.PNG", "ICON1.PMF", "PIC0.PNG", "PIC1.PNG", "SND0.AT3", "DATA.PSP", "DATA.PSAR")

# Unscaled libfont pixel limits (measured from Vinette Settings, Movies, and Custom Themes screenshots).
LIMITS = {
    "addon_char": 270,
    "addon_outfit": 270,
    "addon_room": 270,
    "addon_event": 270,
    "addon_theme_title": 190,
    "addon_theme_desc": 288,
    "addon_movie_title": 190,
    "addon_movie_body": 288,
    "xmb": 127,
}

CLOTHES_LEAF = "dlclock.dat/text.dat/clothes.csv"
EVENT_LEAF = "dlclock.dat/text.dat/event.csv"
THEME_LEAF = "dlcustomtheme.dat/text.ptf"
NEWS_LEAF = "dlnews.dat/text.txt"

# CRC-32/MPEG-2 (poly 0x04C11DB7, init 0xFFFFFFFF, MSB-first, no final XOR), matching EBOOT vaddr 0x4290c.
_CRC_TABLE = []
for _i in range(256):
    _c = _i << 24
    for _ in range(8):
        _c = ((_c << 1) ^ 0x04C11DB7) & 0xFFFFFFFF if (_c & 0x80000000) else (_c << 1) & 0xFFFFFFFF
    _CRC_TABLE.append(_c)
_CRC_TABLE = tuple(_CRC_TABLE)


def mpeg_crc32(data):
    """CRC-32/MPEG-2 matching EBOOT.ELF vaddr 0x4290c (used for MAP.edat trailer and seekmap entry hashes)."""
    c = 0xFFFFFFFF
    tbl = _CRC_TABLE
    for b in data:
        c = ((c << 8) & 0xFFFFFFFF) ^ tbl[(c >> 24) ^ b]
    return c


def pinned_sha1():
    """Map 'NPJH00027/DLRESOURCE.edat' -> sha1 hex from addons.sha1."""
    out = {}
    for line in SHA1_FILE.read_text("utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        sha, rel = line.split(None, 1)
        out[rel.strip()] = sha.lower()
    return out


def addons_present(orig_dir=ORIG_DIR):
    return all((orig_dir / rel).is_file() for rel in pinned_sha1())


def check_originals(orig_dir=ORIG_DIR):
    """Verify all 21 addon source files exist and match addons.sha1."""
    for rel, want in pinned_sha1().items():
        path = orig_dir / rel
        if not path.is_file():
            raise FileNotFoundError(f"missing addon file: {path}")
        with path.open("rb") as f:
            got = hashlib.file_digest(f, "sha1").hexdigest()
        if got != want:
            raise ValueError(f"{rel}: sha1 {got} != expected {want}")


# ---- PBP container (PARAM.pbp)

def unpack_pbp(data):
    """Return (version, {section_name: bytes}) for a PSP PBP file."""
    if data[:4] != b"\x00PBP":
        raise ValueError("not a PBP file")
    ver, = struct.unpack_from("<I", data, 4)
    offs = struct.unpack_from("<8I", data, 8)
    ends = list(offs[1:]) + [len(data)]
    return ver, {name: data[o:e] for name, o, e in zip(PBP_SECTIONS, offs, ends)}


def pack_pbp(ver, sections):
    """Rebuild a PSP PBP file from (version, {section_name: bytes})."""
    pos = 40
    offs, chunks = [], []
    for name in PBP_SECTIONS:
        blob = sections.get(name, b"")
        offs.append(pos)
        chunks.append(blob)
        pos += len(blob)
    header = struct.pack("<4sI8I", b"\x00PBP", ver, *offs)
    return header + b"".join(chunks)


def patch_pbp(orig_pbp, title=None, pngs=None):
    """Patch PARAM.SFO TITLE and/or ICON0/PIC0/PIC1 PNG sections in a PARAM.pbp."""
    ver, secs = unpack_pbp(orig_pbp)
    changed = False
    if title is not None:
        new_sfo = sfo.set_str(secs["PARAM.SFO"], "TITLE", title)
        if new_sfo != secs["PARAM.SFO"]:
            secs["PARAM.SFO"] = new_sfo
            changed = True
    if pngs:
        for key, blob in pngs.items():
            if key not in ("ICON0.PNG", "PIC0.PNG", "PIC1.PNG"):
                raise ValueError(f"unsupported PBP image section: {key}")
            if blob != secs[key]:
                secs[key] = blob
                changed = True
    return pack_pbp(ver, secs) if changed else orig_pbp


# ---- MAP.edat (seekmap + CRC-32/MPEG-2)

def unpack_map(raw):
    """Verify length prefix and CRC-32/MPEG-2 trailer of MAP.edat and return the uncompressed seekmap bytes."""
    gz_len, = struct.unpack_from("<I", raw, 0)
    if len(raw) != gz_len + 8:
        raise ValueError(f"MAP.edat length mismatch: total {len(raw)} != {gz_len} + 8")
    gz = raw[4:4 + gz_len]
    want_crc, = struct.unpack_from("<I", raw, 4 + gz_len)
    got_crc = mpeg_crc32(gz)
    if got_crc != want_crc:
        raise ValueError(f"MAP.edat CRC mismatch: got {got_crc:08x}, expected {want_crc:08x}")
    return gzip.decompress(gz)


def _walk_blobs(data, name, base=0, depth=0):
    yield b"\t" * depth + name, base, len(data), data
    if data.startswith(b"GPDA"):
        for child, off, size in gpda.members(data):
            yield from _walk_blobs(data[off:off + size], child, base + off, depth + 1)


def rebuild_map(orig_map_raw, orig_dl, new_dl):
    """Rewrite MAP.edat offsets, sizes and CRC-32/MPEG-2 hashes for new_dl. Byte-identical when unchanged."""
    orig_plain = unpack_map(orig_map_raw)
    lines = orig_plain.splitlines(keepends=True)
    root_name = lines[0].split(b" ", 1)[0]
    out = bytearray()
    for line, (_, _, _, orig_blob), (name, off, size, new_blob) in zip(
        lines, _walk_blobs(orig_dl, root_name), _walk_blobs(new_dl, root_name), strict=True
    ):
        parts = line.split(b" ", 4)
        label, _, _, old_hash, rest = parts[0], parts[1], parts[2], parts[3], parts[4]
        if label != name:
            raise ValueError(f"MAP.edat: expected {name!r}, found {label!r}")
        new_hash = old_hash if new_blob == orig_blob else str(mpeg_crc32(new_blob)).encode("ascii")
        out += b"%s %d %d %s %s" % (name, off, size, new_hash, rest)
    new_plain = bytes(out)
    if new_plain == orig_plain:
        return orig_map_raw
    gz = gpda.zip_(new_plain)
    return struct.pack("<I", len(gz)) + gz + struct.pack("<I", mpeg_crc32(gz))


# ---- Text extraction, encoding, width checking and insertion

def _to_tokens(text):
    return text.replace("_", "[n]").replace("＿", "[p]")


def _from_tokens(text):
    return text.replace("[n]", "_").replace("[p]", "＿")


def extract_issue(issue, orig_dir=ORIG_DIR):
    """Extract all player-facing text rows for one magazine issue (38..43 rows; 281 across all 7)."""
    d = orig_dir / issue
    leaves = dict(gpda.walk((d / "DLRESOURCE.edat").read_bytes()))
    rows = []

    # 1. clothes.csv (4 lines: char, outfit1, room, outfit2)
    clothes_raw = leaves[CLOTHES_LEAF].decode("cp932")
    clothes_lines = clothes_raw.split("\r\n")
    if len(clothes_lines) != 5 or clothes_lines[-1] != "":
        raise ValueError(f"{issue}: unexpected clothes.csv line count {len(clothes_lines)}")
    clothes_meta = [
        ("addon_char", "Character name (joined with '・' + outfit in Vinette Settings)."),
        ("addon_outfit", "Special outfit name (shown after 'Char・')."),
        ("addon_room", "Room name in Vinette Settings."),
        ("addon_outfit", "Default outfit name (shown after 'Char・')."),
    ]
    for i, (box, note) in enumerate(clothes_meta):
        rows.append(dict(
            id=f"{issue}_clothes_{i}", issue=issue, file=CLOTHES_LEAF, line=i,
            jp=_to_tokens(clothes_lines[i]), en="", max=None, box=box, status="todo", notes=note,
        ))

    # 2. event.csv (30 lines: char_id,title,scene_a,scene_b)
    event_raw = leaves[EVENT_LEAF].decode("cp932")
    event_lines = event_raw.split("\r\n")
    if len(event_lines) != 31 or event_lines[-1] != "":
        raise ValueError(f"{issue}: unexpected event.csv line count {len(event_lines)}")
    for i, raw_line in enumerate(event_lines[:-1]):
        cols = raw_line.split(",")
        if len(cols) != 4:
            raise ValueError(f"{issue}: event.csv line {i} has {len(cols)} columns")
        note = "Vinette Settings event title ([p] breaks to line 2; no commas)." if i < 12 else "System/holiday event title in event.csv (no commas)."
        rows.append(dict(
            id=f"{issue}_event_{i:02d}", issue=issue, file=EVENT_LEAF, line=i, col=1,
            jp=_to_tokens(cols[1]), en="", max=None, box="addon_event", status="todo", notes=note,
        ))

    # 3. dlcustomtheme.dat/text.ptf (title + description; line 2 is NANOCT0x.ptf)
    ptf_raw = leaves[THEME_LEAF].decode("utf-16-le")
    ptf_lines = ptf_raw.split("\r\n")
    if len(ptf_lines) != 4 or ptf_lines[-1] != "":
        raise ValueError(f"{issue}: unexpected text.ptf line count {len(ptf_lines)}")
    rows.append(dict(
        id=f"{issue}_theme_title", issue=issue, file=THEME_LEAF, line=0,
        jp=_to_tokens(ptf_lines[0]), en="", max=None, box="addon_theme_title", status="todo",
        notes="Custom theme title (centered on theme list and prepended to install/overwrite prompts).",
    ))
    rows.append(dict(
        id=f"{issue}_theme_desc", issue=issue, file=THEME_LEAF, line=1,
        jp=_to_tokens(ptf_lines[1]), en="", max=None, box="addon_theme_desc", status="todo",
        notes="Custom theme description ([p] line breaks, x289..469).",
    ))

    # 4. dlnews.dat/text.txt (count, then pairs of caption + movie filename)
    news_raw = leaves[NEWS_LEAF].decode("utf-16-le")
    news_lines = news_raw.split("\r\n")
    if news_lines[-1] != "":
        raise ValueError(f"{issue}: text.txt missing trailing CRLF")
    count = int(news_lines[0])
    if len(news_lines) != 2 + 2 * count:
        raise ValueError(f"{issue}: text.txt expected {2 + 2 * count} lines, got {len(news_lines)}")
    for i in range(count):
        line_no = 1 + 2 * i
        rows.append(dict(
            id=f"{issue}_movie_{i:02d}", issue=issue, file=NEWS_LEAF, line=line_no,
            jp=_to_tokens(news_lines[line_no]), en="", max=None, box="addon_movie", status="todo",
            notes=f"Movie caption for {news_lines[line_no + 1]} (line 0 before [p] is centered title; lines after [p] are body).",
        ))

    # 5. PARAM.pbp -> PARAM.SFO TITLE
    _, secs = unpack_pbp((d / "PARAM.pbp").read_bytes())
    _, _, mx, _, title = sfo.read(secs["PARAM.SFO"])["TITLE"]
    rows.append(dict(
        id=f"{issue}_sfo_TITLE", issue=issue, file="PARAM.pbp/PARAM.SFO", line=0,
        jp=title, en="", max=mx - 1, box="xmb", status="todo",
        notes="XMB issue title in PARAM.pbp (UTF-8, max 127 bytes).",
    ))
    return rows


def extract_all(orig_dir=ORIG_DIR):
    return {iss: extract_issue(iss, orig_dir) for iss in ISSUE_IDS}


def dump(banks, folder=SCRIPT_DIR):
    folder.mkdir(parents=True, exist_ok=True)
    for iss, rows in banks.items():
        path = folder / f"{iss}.json"
        if path.exists():
            print(f"Keeping {path}")
            continue
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"Wrote {path} ({len(rows)} entries)")


def load_script(folder=SCRIPT_DIR):
    """Load {issue: rows} from script/addons/NPJH*.json."""
    return {iss: json.loads((folder / f"{iss}.json").read_text("utf-8")) for iss in ISSUE_IDS}


def english(folder=SCRIPT_DIR):
    """Return (banks, {id: en}) for all 7 addon issues; fails if any entry lacks English."""
    banks = load_script(folder)
    values = {r["id"]: r["en"] for rows in banks.values() for r in rows if r["status"] != "data"}
    if missing := [k for k, v in values.items() if not v]:
        raise ValueError(f"no English for {len(missing)} addon entries: {missing[:8]}")
    return banks, values


def encode_row(row, value):
    """Validate and encode one addon row's text into the target member's raw string/bytes."""
    key, fpath = row["id"], row["file"]
    if any(c in value for c in "\r\n\0"):
        raise ValueError(f"{key}: embedded delimiter")
    if fpath == EVENT_LEAF and "," in value:
        raise ValueError(f"{key}: comma not allowed in event.csv")
    if fpath == "PARAM.pbp/PARAM.SFO":
        raw = value.encode("utf-8")
        if row["max"] is not None and len(raw) > row["max"]:
            raise ValueError(f"{key}: {len(raw)} bytes > {row['max']}")
        return raw
    if "_" in value:
        raise ValueError(f"{key}: raw underscore not allowed (use [n] or [p])")
    text = _from_tokens(value)
    enc = "cp932" if fpath in (CLOTHES_LEAF, EVENT_LEAF) else "utf-16-le"
    try:
        return text.encode(enc)
    except UnicodeEncodeError as e:
        raise ValueError(f"{key}: cannot encode in {enc}: {e}") from e


def measure_row(row, value, char_name=None, *, original=False):
    """Check libfont pixel width, line count, and glyph encodability for one addon row."""
    key, box = row["id"], row["box"]
    if box == "xmb":
        size = len(value.encode("utf-8"))
        if size > LIMITS["xmb"]:
            raise ValueError(f"{key}: {size} bytes > {LIMITS['xmb']}")
        return [value]

    parts = layout.lines(value)
    if not original:
        for part in parts:
            bad = [c for c in part if c not in layout.ADVANCE and c not in layout.WIDE]
            if bad:
                raise ValueError(f"{key}: unmeasured glyph(s) {bad!r} in {value!r}")

    if box == "addon_char":
        if len(parts) != 1:
            raise ValueError(f"{key}: must be 1 line")
        if layout.width(parts[0]) > LIMITS["addon_char"]:
            raise ValueError(f"{key}: {layout.width(parts[0])} px > {LIMITS['addon_char']} px")
    elif box == "addon_outfit":
        if len(parts) != 1:
            raise ValueError(f"{key}: must be 1 line")
        w = layout.width(parts[0])
        if char_name is not None:
            # Game joins char_name + '・' (18 px) + outfit in Main/Second Outfit.
            w = layout.width(char_name) + 18 + w
        if w > LIMITS["addon_outfit"]:
            raise ValueError(f"{key}: {w} px > {LIMITS['addon_outfit']} px (char={char_name!r}, outfit={value!r})")
    elif box == "addon_room":
        if len(parts) != 1:
            raise ValueError(f"{key}: must be 1 line")
        w = layout.width(parts[0])
        if w > LIMITS["addon_room"]:
            raise ValueError(f"{key}: {w} px > {LIMITS['addon_room']} px")
    elif box == "addon_event":
        if "[n]" in value:
            raise ValueError(f"{key}: use [p] (not [n]) in event.csv")
        if len(parts) > 2:
            raise ValueError(f"{key}: max 2 lines for event title, got {len(parts)}")
        for part in parts:
            w = layout.width(part)
            if w > LIMITS["addon_event"]:
                raise ValueError(f"{key}: line {part!r} is {w} px > {LIMITS['addon_event']} px")
    elif box == "addon_theme_title":
        if len(parts) != 1:
            raise ValueError(f"{key}: must be 1 line")
        w = layout.width(parts[0])
        if w > LIMITS["addon_theme_title"]:
            raise ValueError(f"{key}: {w} px > {LIMITS['addon_theme_title']} px")
    elif box == "addon_theme_desc":
        if "[n]" in value:
            raise ValueError(f"{key}: use [p] in theme description")
        if len(parts) > 10:
            raise ValueError(f"{key}: {len(parts)} lines > 10")
        for part in parts:
            w = layout.width(part)
            if w > LIMITS["addon_theme_desc"]:
                raise ValueError(f"{key}: line {part!r} is {w} px > {LIMITS['addon_theme_desc']} px")
    elif box == "addon_movie":
        if "[n]" in value:
            raise ValueError(f"{key}: use [p] in movie caption")
        if len(parts) > 9:
            raise ValueError(f"{key}: {len(parts)} lines > 9")
        w0 = layout.width(parts[0])
        if w0 > LIMITS["addon_movie_title"]:
            raise ValueError(f"{key}: title {parts[0]!r} is {w0} px > {LIMITS['addon_movie_title']} px")
        for part in parts[1:]:
            w = layout.width(part)
            if w > LIMITS["addon_movie_body"]:
                raise ValueError(f"{key}: body {part!r} is {w} px > {LIMITS['addon_movie_body']} px")
    else:
        raise ValueError(f"{key}: unknown addon box {box!r}")
    return parts


def measure_all(rows, values, *, original=False):
    """Validate encoding and width for all addon rows together (including char・outfit joins)."""
    chars = {r["issue"]: values[r["id"]] for r in rows if r["box"] == "addon_char" and r["id"] in values}
    for r in rows:
        if r["status"] == "data":
            continue
        val = values[r["id"]]
        encode_row(r, val)
        char_name = chars.get(r["issue"]) if r["box"] == "addon_outfit" else None
        measure_row(r, val, char_name=char_name, original=original)


def rebuild_issue(issue, rows=None, values=None, pngs=None, orig_dir=ORIG_DIR):
    """Rebuild DLRESOURCE.edat, MAP.edat, PARAM.pbp for one issue. With rows=values=pngs=None -> byte-identical."""
    d = orig_dir / issue
    orig_dl = (d / "DLRESOURCE.edat").read_bytes()
    orig_map = (d / "MAP.edat").read_bytes()
    orig_pbp = (d / "PARAM.pbp").read_bytes()

    leaf_edits = {}
    new_title = None
    if rows is not None and values is not None:
        leaves = dict(gpda.walk(orig_dl))
        by_file = {}
        for r in rows:
            by_file.setdefault(r["file"], []).append(r)

        # 1. clothes.csv
        clothes_lines = leaves[CLOTHES_LEAF].decode("cp932").split("\r\n")
        for r in by_file[CLOTHES_LEAF]:
            clothes_lines[r["line"]] = encode_row(r, values[r["id"]]).decode("cp932")
        leaf_edits[CLOTHES_LEAF] = "\r\n".join(clothes_lines).encode("cp932")

        # 2. event.csv
        event_lines = leaves[EVENT_LEAF].decode("cp932").split("\r\n")
        for r in by_file[EVENT_LEAF]:
            cols = event_lines[r["line"]].split(",")
            cols[1] = encode_row(r, values[r["id"]]).decode("cp932")
            event_lines[r["line"]] = ",".join(cols)
        leaf_edits[EVENT_LEAF] = "\r\n".join(event_lines).encode("cp932")

        # 3. text.ptf
        ptf_lines = leaves[THEME_LEAF].decode("utf-16-le").split("\r\n")
        for r in by_file[THEME_LEAF]:
            ptf_lines[r["line"]] = encode_row(r, values[r["id"]]).decode("utf-16-le")
        leaf_edits[THEME_LEAF] = "\r\n".join(ptf_lines).encode("utf-16-le")

        # 4. text.txt
        news_lines = leaves[NEWS_LEAF].decode("utf-16-le").split("\r\n")
        for r in by_file[NEWS_LEAF]:
            news_lines[r["line"]] = encode_row(r, values[r["id"]]).decode("utf-16-le")
        leaf_edits[NEWS_LEAF] = "\r\n".join(news_lines).encode("utf-16-le")

        # 5. PARAM.pbp TITLE
        sfo_row, = by_file["PARAM.pbp/PARAM.SFO"]
        new_title = encode_row(sfo_row, values[sfo_row["id"]]).decode("utf-8")

    new_dl = gpda.rebuild_plain(orig_dl, leaf_edits)
    new_map = rebuild_map(orig_map, orig_dl, new_dl)
    new_pbp = patch_pbp(orig_pbp, title=new_title, pngs=pngs)
    return {"DLRESOURCE.edat": new_dl, "MAP.edat": new_map, "PARAM.pbp": new_pbp}


def build_all(out_dir=BUILD_DIR, orig_dir=ORIG_DIR, include_gfx=True):
    """Build all 7 translated addon issues into out_dir/<issue>/{DLRESOURCE.edat,MAP.edat,PARAM.pbp}."""
    check_originals(orig_dir)
    banks, values = english()
    all_rows = [r for rows in banks.values() for r in rows]
    measure_all(all_rows, values)
    pngs_by_issue = {}
    if include_gfx:
        import addons_gfx
        pngs_by_issue = addons_gfx.pbp_edits()
    written = {}
    for iss in ISSUE_IDS:
        rebuilt = rebuild_issue(iss, banks[iss], values, pngs_by_issue.get(iss), orig_dir=orig_dir)
        dst = out_dir / iss
        dst.mkdir(parents=True, exist_ok=True)
        for fn, blob in rebuilt.items():
            p = dst / fn
            p.write_bytes(blob)
            written[f"{iss}/{fn}"] = p
    return written


def xdelta_exe():
    local = sorted((ROOT / "tools/xdelta3").glob("xdelta3*"))
    exe = next((str(p) for p in local if p.is_file()), None) or shutil.which("xdelta3")
    if not exe:
        raise FileNotFoundError("xdelta3 not found in tools/xdelta3/ or PATH")
    return exe


def sums(path):
    crc, sha = 0, hashlib.sha1()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 22):
            crc = zlib.crc32(chunk, crc)
            sha.update(chunk)
    return path.stat().st_size, f"{crc:08X}", sha.hexdigest()


def make_patches(version="1.0", *, force=False, orig_dir=ORIG_DIR, build_dir=BUILD_DIR):
    """Build 21 xdelta3 patches (3 per issue), verify each by re-applying to a clean copy, and zip them."""
    build_all(out_dir=build_dir, orig_dir=orig_dir, include_gfx=True)
    exe = xdelta_exe()
    patch_root = ROOT / "release" / f"Digital_Nanoha_Addons_EN_v{version}"
    zip_path = ROOT / "release" / f"Digital_Nanoha_Addons_EN_v{version}.zip"
    if (patch_root.exists() or zip_path.exists()) and not force:
        raise FileExistsError(f"{patch_root} or {zip_path} already exists (pass --force)")
    if patch_root.exists():
        shutil.rmtree(patch_root)
    patch_root.mkdir(parents=True, exist_ok=True)

    manifest_rows = []
    for iss, jp_slug, en_name in ISSUES:
        out_iss = patch_root / iss
        out_iss.mkdir(parents=True, exist_ok=True)
        for fn in MOD_FILES:
            orig_p = orig_dir / iss / fn
            built_p = build_dir / iss / fn
            patch_p = out_iss / f"{fn}.xdelta"
            size = max(orig_p.stat().st_size, 1 << 20)
            cmd = [exe, "-f", "-e", "-9", "-A=", "-B", str(size), "-W", str(min(size, 1 << 24)), "-I", "0",
                   "-s", str(orig_p), str(built_p), str(patch_p)]
            subprocess.run(cmd, check=True)
            # Verify by re-applying to a fresh copy of the original and comparing byte-for-byte + hashes.
            with tempfile.TemporaryDirectory() as td:
                clean = Path(td) / fn
                reapplied = Path(td) / f"reapplied_{fn}"
                shutil.copy2(orig_p, clean)
                subprocess.run([exe, "-f", "-d", "-s", str(clean), str(patch_p), str(reapplied)], check=True)
                if not filecmp.cmp(reapplied, built_p, shallow=False):
                    raise RuntimeError(f"xdelta re-apply mismatch for {iss}/{fn}")
                if sums(reapplied) != sums(built_p):
                    raise RuntimeError(f"xdelta hash mismatch for {iss}/{fn}")
            manifest_rows.append((iss, en_name, fn, sums(orig_p), sums(built_p), sums(patch_p), patch_p))

    readme_tpl = ROOT / "docs/release/ADDONS_README.md"
    readme_text = readme_tpl.read_text("utf-8").replace("{VERSION}", version)
    table_lines = [
        "| Issue | File | Original size / CRC32 / SHA-1 | Patched size / CRC32 / SHA-1 |",
        "|---|---|---|---|",
    ]
    for iss, en_name, fn, o, b, _, _ in manifest_rows:
        table_lines.append(
            f"| `{iss}` ({en_name}) | `{fn}` | {o[0]:,} / `{o[1]}` / `{o[2]}` | {b[0]:,} / `{b[1]}` / `{b[2]}` |"
        )
    readme_text = readme_text.replace("{HASH_TABLE}", "\n".join(table_lines))
    if left := sorted(set(re.findall(r"\{[A-Z][A-Z0-9_]*\}", readme_text))):
        raise ValueError(f"unfilled placeholders in ADDONS_README.md: {left}")
    (patch_root / "README.md").write_text(readme_text, encoding="utf-8", newline="\n")

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_STORED) as z:
        z.writestr("README.md", readme_text)
        for iss, _, fn, _, _, _, patch_p in manifest_rows:
            z.write(patch_p, f"{iss}/{fn}.xdelta")
    print(f"Verified 21 patches in {patch_root.relative_to(ROOT).as_posix()} and {zip_path.relative_to(ROOT).as_posix()}")
    return patch_root, zip_path, manifest_rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("extract")
    sub.add_parser("identity")
    p_b = sub.add_parser("build")
    p_b.add_argument("--out", default=str(BUILD_DIR))
    p_b.add_argument("--no-gfx", action="store_true")
    p_p = sub.add_parser("patch")
    p_p.add_argument("--version", default="1.0")
    p_p.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "extract":
        check_originals()
        dump(extract_all())
    elif a.cmd == "identity":
        check_originals()
        for iss in ISSUE_IDS:
            rebuilt = rebuild_issue(iss)
            for fn, blob in rebuilt.items():
                orig = (ORIG_DIR / iss / fn).read_bytes()
                if blob != orig:
                    sys.exit(f"identity mismatch: {iss}/{fn}")
        print(f"identity ok: all {len(ISSUE_IDS) * len(MOD_FILES)} files byte-identical")
    elif a.cmd == "build":
        written = build_all(Path(a.out), include_gfx=not a.no_gfx)
        print(f"built {len(written)} files into {a.out}")
    elif a.cmd == "patch":
        make_patches(a.version, force=a.force)
    return 0


if __name__ == "__main__":
    sys.exit(main())
