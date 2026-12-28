"""build.py: rom/<dump>.iso -> build/digital_nanoha_en.iso.

    python -X utf8 build.py

Refuses any dump but the one in rom.sha1. edits() returns {path in the image: new bytes}; with no edits the output is
byte-identical to the dump."""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import disc  # noqa: E402
import gpda  # noqa: E402
import iso9660  # noqa: E402


def archives(first_edits, resource_edits):
    """Rebuild both archives from unpacked leaf edits. The resource layout determines seekmap.dat."""
    if "seekmap.dat" in first_edits:
        raise ValueError("seekmap.dat is generated from resource.dat")
    resource = gpda.rebuild_plain(disc.read(disc.RESOURCE), resource_edits)
    first = disc.read(disc.FIRST)
    template = gpda.unzip(dict(gpda.walk(first))["seekmap.dat"])
    changes = {**first_edits, "seekmap.dat": gpda.seekmap(template, resource)}
    return {disc.FIRST: gpda.rebuild_plain(first, changes), disc.RESOURCE: resource}


def edits():
    """script/ (text), gfx/ (still images) and script/credits.tsv (the staff movie)."""
    import extract
    import gfx
    import insert
    import staff
    return {**insert.edits(extract.sources(), *insert.english(), gfx.resource_edits()), **gfx.disc_edits(), **staff.disc_edits()}


def build(out=disc.BUILD, repl=None):
    check_rom.check()
    out.parent.mkdir(parents=True, exist_ok=True)
    iso9660.patch(str(disc.ROM), str(out), edits() if repl is None else repl)
    return out


if __name__ == "__main__":
    path = build()
    with open(path, "rb") as f:
        print(path.relative_to(ROOT), path.stat().st_size, "sha1", hashlib.file_digest(f, "sha1").hexdigest())
