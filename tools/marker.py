"""Build and verify a diagnostic ISO. Never use marker strings in the release."""
import argparse
import filecmp
import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import disc
import extract
import insert
import layout
import sfo
from layout import BOXES, group, limits, width

sys.path.append(str(disc.ROOT))
sys.path.append(str(disc.ROOT / "tools/debug"))
import build  # noqa: E402

ISO = disc.ROOT / "build/marker.iso"
OUT = disc.ROOT / "work/qa/marker"


def fill(prefix, limit, count=100):
    """Fill to the specified texture width, respecting short program slots."""
    if width(prefix) > limit or len(prefix) > count:
        raise ValueError((prefix, limit, count))
    line = prefix
    for word in " The quick brown fox jumps over two lazy dogs".split():
        candidate = line + " " + word
        if len(candidate) + 3 > count or width(candidate) > limit - 36:
            break
        line = candidate
    while len(line) < count and width(line + "M") <= limit - 36:
        line += "M"
    best = line
    for x in "Mi.o|r#nejftw":
        for y in "Mi.o|r#nejftw":
            for z in "Mi.o|r#nejftw":
                candidate = (line + x + y + z)[:count]
                if width(best) < width(candidate) <= limit:
                    best = candidate
                if width(best) == limit:
                    return best
    return best


def markers(rows):
    budget = limits()
    values = {}
    for r in rows:
        key, g = r["id"], group(r)
        if key.startswith("elf_"):
            tag = f"[{key[-4:]}]"
            if g == "clock":
                text = "[.]"
            elif g == "guide":
                text = "[B]"
            elif "%s" in r["jp"]:
                text = tag + "[n]%s" * r["jp"].count("%s")
            elif key == "elf_1294b8":
                text = "[p]".join([fill(tag, 509), "Turn the PSP on its side.", "Press L or Circle.", "End."])
            else:
                text = fill(tag, budget[g], r["max"])
        elif key.startswith("utf8_"):
            text = f"[S{r['line']}] Save marker"
        elif g == "xmb":
            text = "[XMB] Digital Nanoha marker"
        else:
            i = r["line"]
            tag = f"[{i}]"
            if g == "numeric":
                text = str(i if i < 10 else i - 91) if i < 10 or i >= 91 else ".%s:/"[i - 10]
            elif g == "unit":
                text = fill({102: "[i]", 103: "[j]", 105: "[l]", 106: "[r]"}[i], budget[g])
            elif g in ("choice", "install"):
                text = "[p]".join(fill(tag, budget[g]) for _ in r["jp"].split("[p]"))
            elif g == "description":
                text = "[p]".join([fill(tag, budget[g])] + [fill(f"Row {n}", budget[g]) for n in range(2, 7)])
            elif i == 46:
                text = "[n]" + fill(tag, budget[g])
            elif "dup" in r:
                if key == r["dup"]:
                    text = ("[n]" if i == 41 else "") + fill(tag, budget[g]) + "[n]"
                else:
                    text = fill(tag, budget[g] - 70)
                if i == 63:
                    text = fill("[63a]", 509) + "[n]" + fill("[63b]", 509) + "[n]" + text
                if i == 64:
                    text += "[p]" + "[n]".join(fill(f"[64{x}]", 509) for x in "abc")
                    text += "[p]" + fill("[64d]", 509) + "[n]" + fill("[64e]", 509)
            elif "%d" in r["jp"]:
                text = tag + " Vol.%d"
            else:
                text = fill(tag, budget[g])
        values[key] = text
    return values


def tour():
    """Cold boots, with states kept out of the translation viewer's directory."""
    import warp

    def scene(row):
        name = row[0]
        saved = OUT / (name + ".ppst")
        proof = OUT / (name + ".png")
        frame = OUT / "runs" / name / "final.png"
        # play_scene writes the state and proof together only after checking the
        # last state transitions. Reuse them only for an identical diagnostic ISO.
        if (all(p.exists() and p.stat().st_mtime > ISO.stat().st_mtime for p in (saved, proof, frame))
                and saved.stat().st_size > 0 and filecmp.cmp(frame, proof, shallow=False)
                and not warp.psp.blank(str(proof))):
            print(name, "cached", flush=True)
            return
        error = warp.play_scene(ISO, row, runs=OUT / "runs", states=OUT)
        if error:
            raise RuntimeError(error)
        print(row[0], "ok", flush=True)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(scene, warp.scenes()))


def metadata(values):
    import warp

    # Cross skips save creation. Circle at the first prompt exercises the actual SFO writer.
    run = warp.Run(ISO, OUT / "save", False)
    try:
        if run.ws.call("game.status")["game"]["title"] != values["sfo_TITLE"]:
            raise ValueError("Wrong XMB title")
        run.play(warp.route("300 -;6 circle;400 -"))
        run.shot("created.png")
        save = sfo.read((Path(run.ms) / "PSP/SAVEDATA/NPJH00031/PARAM.SFO").read_bytes())
        for i, k in enumerate(("TITLE", "SAVEDATA_TITLE", "SAVEDATA_DETAIL"), 1):
            if save[k][4] != values[f"utf8_{i:03}"]:
                raise ValueError(f"Missing save marker for {k}")
    finally:
        run.close()


def probes(values):
    import boxprobe

    def raw(key):
        return values[key].replace("[n]", "_").replace("[p]", "＿")

    # ASCII underscore belongs to the line parser. Feed it between the two
    # halves, and verify every printable glyph sent on to libfont.
    ascii_text = "".join(map(chr, range(32, 65))) + "_" + "".join(map(chr, range(65, 127))) + "  a"
    widths = boxprobe.probe(ISO, "dialog", [("ascii", {None: ascii_text})],
                            OUT / "glyphs", trace=True, states=OUT)
    for c, advance in layout.ADVANCE.items():
        if widths.get(c) != advance:
            raise ValueError(f"libfont advance changed for {c!r}: {widths.get(c)} != {advance}")
    cases = [
        ("install", {None: "Install?", 17: raw("utf16_043")}),
        ("issue", {None: raw("elf_129428").replace("%s", raw("elf_129348"))}),
        ("title_cache", {None: raw("utf16_019") + "_" + raw("utf16_020")}),
        ("metadata", {None: "_".join(raw(k) for k in values if k.startswith(("utf8_", "sfo_")))}),
        ("narrow", {None: "i" * 74 + "X"}),
    ]
    boxprobe.probe(ISO, "dialog", cases, OUT, states=OUT)
    description = "＿".join(fill(f"Row {i}", limits()["description"]) for i in range(1, 12))
    boxprobe.probe(ISO, "menu", [("description", {None: description})], OUT, states=OUT)


def check(rows, values, jp, en):
    import warp

    text = OUT / "text.tsv"
    text.write_text("".join(f"{k}\t{group(r)}\t{jp[k]}\t{en[k]}\n"
                            for r in rows for k in [r["id"]]), encoding="utf8")
    skill = [sys.executable, "-X", "utf8", "tools/skill.py"]
    subprocess.run(skill + ["emu.py", str(ISO), "--out", str(OUT / "smoke"),
                             "--route", "tools/routes/boot.txt", "--smoke", "--timeout", "240"],
                   cwd=disc.ROOT, check=True)
    tour()
    metadata(values)
    probes(values)
    subprocess.run(skill + ["boxes.py", str(text), str(BOXES)], cwd=disc.ROOT, check=True)
    print(f"{len(rows)} records, {len(limits())} groups, {len(warp.scenes())} scenes")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=("build", "check"))
    args = ap.parse_args()
    src = extract.sources()
    banks = extract.extract(src)
    rows = [r for bank in banks.values() for r in bank if r["status"] != "data"]
    values = markers(rows)
    jp = layout.measure(rows, {r["id"]: r["jp"] for r in rows}, original=True)
    en = layout.measure(rows, values)
    OUT.mkdir(parents=True, exist_ok=True)
    ISO.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=ISO.parent) as tmp:
        image = build.build(Path(tmp) / ISO.name, insert.edits(src, banks, values))
        if args.command == "build" or not ISO.exists() or not filecmp.cmp(image, ISO, shallow=False):
            shutil.copyfile(image, ISO)
    with ISO.open("rb") as f:
        print(f"{len(values)} markers -> {ISO} SHA1 {hashlib.file_digest(f, 'sha1').hexdigest()}", flush=True)
    if args.command == "check":
        check(rows, values, jp, en)


if __name__ == "__main__":
    main()
