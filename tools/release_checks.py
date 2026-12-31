"""Release gate helpers for Digital Nanoha (invoked by tools/release.py).

    python -X utf8 tools/release_checks.py jp_left
    python -X utf8 tools/release_checks.py debug_off
"""
import argparse
import os
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/debug"))
import disc  # noqa: E402
import extract  # noqa: E402
import gpda  # noqa: E402
import insert  # noqa: E402
import sfo  # noqa: E402
import skill  # noqa: E402
import tour  # noqa: E402
import warp  # noqa: E402

JAPANESE = re.compile(r"[぀-ヿ一-鿿]")


def decrypt_eboot(iso_path):
    """Decrypt PSP_GAME/SYSDIR/EBOOT.BIN from an ISO using pyeboot (silencing C stdout)."""
    import pyeboot

    raw = disc.read(disc.EBOOT, iso_path)
    if raw[:4] != b"~PSP":
        sys.exit(f"{iso_path}: EBOOT.BIN is not ~PSP-signed (got {raw[:4]!r})")
    with tempfile.TemporaryDirectory() as tmp:
        eb = Path(tmp, "EBOOT.BIN")
        elf = Path(tmp, "EBOOT.ELF")
        eb.write_bytes(raw)
        devnull = os.open(os.devnull, os.O_WRONLY)
        saved = os.dup(1)
        try:
            os.dup2(devnull, 1)
            pyeboot.decrypt(str(eb), str(elf))
        finally:
            os.dup2(saved, 1)
            os.close(saved)
            os.close(devnull)
        return elf.read_bytes()


def check_jp_left():
    """Verify zero leftover Japanese in built first.dat text, PARAM.SFO, and decrypted EBOOT.ELF."""
    banks, _ = insert.english()
    keep = insert.keep_jp()
    built_first = {k: gpda.unzip(v) for k, v in gpda.walk(disc.read(disc.FIRST, disc.BUILD))}
    bad = []
    for bank, member in extract.MEMBERS.items():
        lines = built_first[member].decode(extract.ENCODING[bank]).split("\r\n")
        for row, line in zip(banks[bank], lines):
            if row["status"] == "data" or row["id"] in keep:
                continue
            if JAPANESE.search(line):
                bad.append(f"{row['id']}: {line!r}")
    title = sfo.read(disc.read(disc.SFO, disc.BUILD))["TITLE"][4]
    if JAPANESE.search(title):
        bad.append(f"sfo_TITLE: {title!r}")
    if bad:
        sys.exit("leftover Japanese in built text:\n  " + "\n  ".join(bad))

    built_elf = decrypt_eboot(disc.BUILD)
    with tempfile.TemporaryDirectory() as tmp:
        elf = Path(tmp, "EBOOT.ELF")
        elf.write_bytes(built_elf)
        cmd = [
            sys.executable, "-X", "utf8",
            str(Path(skill.SCRIPTS) / "jp_left.py"),
            str(elf),
            "--sjis", "--kanji-runs", "--min", "2",
            "--range", "128B44-12A8D0",
            "--known", str(ROOT / "docs/jp_kept.txt"),
        ]
        r = subprocess.run(cmd, cwd=ROOT)
        if r.returncode:
            sys.exit(r.returncode)
    print("jp_left: 0 unexpected Japanese in first.dat, PARAM.SFO, and decrypted EBOOT.ELF")


def check_debug_off():
    """Verify BUILT has a ~PSP-signed EBOOT with no debug warps/gates, fresh build tables, and empty QA scope."""
    orig_elf = extract.sources()["program"]
    built_elf = decrypt_eboot(disc.BUILD)
    if len(orig_elf) != len(built_elf):
        sys.exit(f"EBOOT.ELF size changed: {len(orig_elf)} != {len(built_elf)}")
    # Confirm none of warp.py's runtime debug hooks/gates were baked into the binary.
    for vaddr in [*warp.GATES, 0x6DF48, 0x44DB4]:
        off = vaddr + 0x54
        if built_elf[off:off + 4] != orig_elf[off:off + 4]:
            got, = struct.unpack("<I", built_elf[off:off + 4])
            want, = struct.unpack("<I", orig_elf[off:off + 4])
            sys.exit(f"debug patch found at vaddr {vaddr:#x}: {got:08x} != {want:08x}")
    # Confirm build/strings.tsv and build/text.tsv match current script/ (not stale).
    rows, values = tour.non_data_rows()
    want_strings = "".join(f"{r['id']}\t{tour.string_addr(r):08X}\n" for r in rows)
    want_text = "id\tgroup\tjp\ten\n" + "".join(
        f"{r['id']}\t{tour.layout.group(r)}\t{r['jp']}\t{values[r['id']]}\n" for r in rows
    )
    if not tour.BUILD_STRINGS.exists() or tour.BUILD_STRINGS.read_text(encoding="utf-8") != want_strings:
        sys.exit("build/strings.tsv is missing or stale: run `python -X utf8 tools/tour.py export`")
    if not tour.BUILD_TEXT.exists() or tour.BUILD_TEXT.read_text(encoding="utf-8") != want_text:
        sys.exit("build/text.tsv is missing or stale: run `python -X utf8 tools/tour.py export`")
    # Confirm qa_gate.py scope has nothing left to re-tour.
    scope = subprocess.run(
        [sys.executable, "-X", "utf8", str(Path(skill.SCRIPTS) / "qa_gate.py"), "scope", "work/qa/manifest.tsv"],
        cwd=ROOT, capture_output=True, text=True,
    )
    out = (scope.stdout + scope.stderr).strip()
    if scope.returncode or "0 scenes to re-tour" not in out:
        sys.exit(f"qa_gate scope is not clean (rc={scope.returncode}):\n{out}")
    print("debug_off: ~PSP signed, no debug gates baked in, build tables current, qa_gate scope clean")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("check", choices=("jp_left", "debug_off"))
    args = ap.parse_args()
    if args.check == "jp_left":
        check_jp_left()
    else:
        check_debug_off()


if __name__ == "__main__":
    main()
