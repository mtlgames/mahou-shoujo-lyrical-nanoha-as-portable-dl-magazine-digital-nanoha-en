"""disc.py: where the dump and the build live, and how to read a file out of either image."""
from pathlib import Path

import iso9660

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom" / "Mahou Shoujo Lyrical Nanoha As Portable - DL Magazine Digital Nanoha (Japan).iso"
BUILD = ROOT / "build" / "digital_nanoha_en.iso"
FIRST = "PSP_GAME/USRDIR/first.dat"
RESOURCE = "PSP_GAME/USRDIR/resource.dat"
EBOOT = "PSP_GAME/SYSDIR/EBOOT.BIN"
SFO = "PSP_GAME/PARAM.SFO"


def read(path, iso=ROM):
    """Bytes of one file in the image, by its path without a leading slash."""
    with open(iso, "rb") as f:
        for name, lba, size, _ in iso9660.listing(f):
            if name.lstrip("/") == path:
                f.seek(lba * 2048)
                return f.read(size)
    raise FileNotFoundError(f"{path} in {iso}")
