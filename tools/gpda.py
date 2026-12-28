"""gpda.py: read and rebuild this game's GPDA archives (first.dat, resource.dat), nested to any depth.

    python -X utf8 tools/gpda.py list ARCHIVE...
    python -X utf8 tools/gpda.py x ARCHIVE... --out DIR      (.gim/.gz members are gunzipped)

Layout (verified by the byte-identical rebuild in tests/test_identity.py):
  +0  'GPDA'   +4  u64 archive size   +12 u32 member count
  +16 count * (u64 offset, u32 size, u32 name offset)
  then the names (u32 length + bytes, no terminator), zero padding, members on 0x800 boundaries.
Members starting 1f 8b are gzip streams (header XFL 02, OS 0b)."""
import argparse
import gzip
import struct
import sys
import zlib
from pathlib import Path

ALIGN = 0x800


def align(n):
    return (n + ALIGN - 1) // ALIGN * ALIGN


def members(data):
    """[(name bytes, offset, size)] of one archive (not recursive)."""
    if data[:4] != b"GPDA":
        raise ValueError("not a GPDA archive")
    count = struct.unpack_from("<I", data, 12)[0]
    out = []
    for i in range(count):
        off, size, noff = struct.unpack_from("<QII", data, 16 + 16 * i)
        n = struct.unpack_from("<I", data, noff)[0]
        out.append((data[noff + 4:noff + 4 + n], off, size))
    return out


def pack(items):
    """[(name bytes, data)] -> archive bytes."""
    names, noffs, pos = b"", [], 16 + 16 * len(items)
    for name, _ in items:
        noffs.append(pos + len(names))
        names += struct.pack("<I", len(name)) + name
    out = bytearray(align(pos + len(names)))
    out[pos:pos + len(names)] = names
    for i, (_, data) in enumerate(items):
        struct.pack_into("<QII", out, 16 + 16 * i, len(out), len(data), noffs[i])
        out += data
        out += bytes(align(len(out)) - len(out))
    struct.pack_into("<4sQI", out, 0, b"GPDA", len(out), len(items))
    return bytes(out)


def walk(data, prefix=""):
    """Yield (path, data) for every leaf member, e.g. 'clock.dat/ClockTitle.dat/vine_help.gim'."""
    for name, off, size in members(data):
        path = prefix + name.decode("ascii")
        blob = data[off:off + size]
        if blob[:4] == b"GPDA":
            yield from walk(blob, path + "/")
        else:
            yield path, blob


def rebuild(data, new, prefix=""):
    """Repack an archive, swapping in new[path] (stored bytes) for the leaves named there. Every key must exist."""
    paths = {p for p, _ in walk(data, prefix)}
    missing = {k for k in new if k.startswith(prefix)} - paths
    if missing:
        raise KeyError(f"not in the archive: {sorted(missing)}")
    items = []
    for name, off, size in members(data):
        path = prefix + name.decode("ascii")
        blob = data[off:off + size]
        blob = rebuild(blob, new, path + "/") if blob[:4] == b"GPDA" else new.get(path, blob)
        items.append((name, blob))
    return pack(items)


def unzip(blob):
    return gzip.decompress(blob) if blob[:2] == b"\x1f\x8b" else blob


def zip_(plain, limit=None):
    """gzip with the game's own header bytes; limit = the largest stored size allowed."""
    c = zlib.compressobj(9, zlib.DEFLATED, -15, 9)
    body = c.compress(plain) + c.flush()
    out = (bytes.fromhex("1f8b080000000000020b") + body
           + struct.pack("<II", zlib.crc32(plain), len(plain) & 0xFFFFFFFF))
    if limit is not None and len(out) > limit:
        raise ValueError(f"compressed to {len(out)} bytes, over the {limit} allowed")
    return out


def rebuild_plain(data, changes):
    """Rebuild with unpacked leaf bytes, preserving the disc's gzip encoding for unchanged content."""
    stored = dict(walk(data))
    replacements = {}
    for path, plain in changes.items():
        original = stored[path]
        if original.startswith(b"\x1f\x8b"):
            replacements[path] = original if plain == unzip(original) else zip_(plain)
        else:
            replacements[path] = plain
    return rebuild(data, replacements)


def _layout(data, name=b"resource.dat", base=0, depth=0):
    """The map lists each container before its children, with offsets from the start of resource.dat."""
    yield b"\t" * depth + name, base, len(data)
    if data.startswith(b"GPDA"):
        for child, off, size in members(data):
            yield from _layout(data[off:off + size], child, base + off, depth + 1)


def seekmap(template, resource):
    """Rewrite the unpacked map for a rebuilt resource.dat. Preserve hashes, flags and line endings."""
    out = bytearray()
    for line, (name, off, size) in zip(template.splitlines(keepends=True), _layout(resource), strict=True):
        label, _, _, tail = line.split(b" ", 3)
        if label != name:
            raise ValueError(f"seekmap.dat: expected {name!r}, found {label!r}")
        out += b"%s %d %d %s" % (name, off, size, tail)
    return bytes(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["list", "x"])
    ap.add_argument("archive", nargs="+")
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "x" and not a.out:
        ap.error("x needs --out DIR")
    for arc in a.archive:
        for path, blob in walk(Path(arc).read_bytes()):
            if a.cmd == "list":
                print(f"{len(blob):8d} {len(unzip(blob)):8d}  {Path(arc).name}/{path}")
            else:
                p = Path(a.out) / Path(arc).name / path
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(unzip(blob))


if __name__ == "__main__":
    sys.exit(main())
