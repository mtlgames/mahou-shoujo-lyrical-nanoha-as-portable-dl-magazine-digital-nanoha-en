"""Debug tool: reach any scene from a cold boot, and show any text.dat line in one of the game's own boxes.

    python -X utf8 tools/debug/warp.py regen [--only NAME,..] [--jobs N] [--rom ISO] [--trace]
    python -X utf8 tools/debug/warp.py view LINE[,LINE..] [--box dialog|menu] [--rom ISO]

regen: each row of scenes.tsv is its own cold boot (empty memstick) that plays its route, is proven by the last screen
state the game set, and leaves work/states/<name>.ppst and <name>.png. Exit 1 lists every miss. --trace prints every
state change of each scene (to write a new row's proof column).

scenes.tsv: name, gates, proof, route (tab-separated, "#" comments).
  gates  1 = force the "magazine data present" checks on, options = open ClockOption on missing data, else 0
  proof  CALLER:STATE[,..] (hex): calls of the screen state setter that must all be among the scene's last 10
  route  emu.py route steps separated by ";"; @title and @boot expand to tools/routes/boot.txt up to the title screen
         and up to the main menu"""
import argparse
import base64
import shutil
import struct
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402
import gpda  # noqa: E402
import skill  # noqa: E402

sys.path.append(str(Path(skill.SKILL) / "scripts"))
import psp  # noqa: E402

SCENES = ROOT / "tools" / "debug" / "scenes.tsv"
STATES = ROOT / "work" / "states"
RUNS = ROOT / "work" / "qa" / "warp"

BASE = 0x08804000           # where the EBOOT's only segment loads
SET_STATE = BASE + 0x44DB4  # setState(obj, state, deferred): every screen change goes through it
# the word after each `jal 0x5325c` (the loaded-magazine object): replaced by `li v0, 1`
GATES = [0x531FC, 0x56FFC, 0x57D88, 0x62060, 0x63114, 0x63560, 0x6DA20, 0x6DA90, 0x6DF18, 0x6E6FC, 0x6FA6C, 0x6FEE8]
LI_V0_1 = 0x24020001


class Run(psp.Run):
    """psp.Run that records every screen state change, and can force the magazine-data checks."""

    def __init__(self, iso, out, gates, state=None):
        shutil.rmtree(out / "memstick", ignore_errors=True)
        self.changes = []
        super().__init__(psp.find_emu(None), str(iso), str(out), state and str(state))
        self.deadline = time.monotonic() + 240
        self.ws.s.settimeout(600)
        if gates == "options":
            # At Clock's no-data branch open the standalone options page (state 16).
            pc = BASE + 0x6DF48
            assert self.ws.mem(pc, 4) == struct.pack("<I", 0x24050024)
            self.write(pc, struct.pack("<I", 0x24050010))
        elif gates:
            for a in GATES:
                old, = struct.unpack("<I", self.ws.mem(BASE + a, 4))
                assert old >> 26 == 0x23, f"{a:x} is not a load word: {old:08x}"  # lw: the code moved
                self.write(BASE + a, struct.pack("<I", LI_V0_1))
        self.ws.call("cpu.breakpoint.add", address=SET_STATE, enabled=True)

    def write(self, addr, data):
        self.ws.call("memory.write", address=addr, base64=base64.b64encode(data).decode())

    def load(self, state):
        """Go back to a savestate; frame 0 is then the state's own clock."""
        self.ws.call("game.state.load", path=str(state), wait=True)
        self.base = self.ws.call("cpu.status")["us"]
        self.keys = None

    def reg(self, name):
        return self.ws.call("cpu.getReg", name=name)["uintValue"]

    def wait_stop(self, target):
        r = super().wait_stop(target)
        if time.monotonic() > self.deadline:
            raise TimeoutError("Repeated stops without completing the route")
        if self.ws.call("cpu.status")["pc"] == SET_STATE:
            self.changes.append((self.reg("ra") - BASE, self.reg("a1")))
        return r

    def play(self, steps):
        """Play [(frames, keys)] and stop on the frame after the last one."""
        f = 0
        for n, keys in steps:
            self.press(keys)
            f += n
            self.run_to(f)


def boot_route():
    text = (ROOT / "tools" / "routes" / "boot.txt").read_text(encoding="utf-8")
    steps = [s.strip() for s in text.splitlines() if s.strip() and not s.startswith("#")]
    title = steps[:3]
    return {"@title": ";".join(title), "@boot": ";".join(steps)}


def route(text):
    for k, v in boot_route().items():
        text = text.replace(k, v)
    return psp.parse_route(text)


def scenes():
    rows = []
    for line in SCENES.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            name, gates, proof, r = line.split("\t")
            rows.append((name, {"0": False, "1": True, "options": "options"}[gates], proof, r))
    return rows


def play_scene(iso, row, trace=False, *, runs=RUNS, states=STATES):
    name, gates, proof, r = row
    out = runs / name
    run = None
    try:
        run = Run(iso, out, gates)
        run.play(route(r))
        shot = run.shot("final.png")
        got = ["%x:%x" % c for c in run.changes[-10:]]
        if trace:
            print(name, "changes:", " ".join(got), flush=True)
        if psp.blank(shot):
            return f"{name}: blank final frame ({out})"
        missing = [p for p in proof.split(",") if p not in got]
        if missing:
            return f"{name}: no {','.join(missing)} in the last state changes {' '.join(got)} ({out})"
        run.ws.call("cpu.breakpoint.remove", address=SET_STATE)
        run.save_state(str(states / f"{name}.ppst"))
        shutil.copy(shot, states / f"{name}.png")
    except Exception as e:  # one dead emulator must not hide the other scenes' results
        return f"{name}: {e!r} ({out})"
    finally:
        if run:
            run.close()


def regen(a):
    rows = scenes()
    if a.only:
        only = a.only.split(",")
        rows = [r for r in rows if r[0] in only]
        missing = set(only) - {r[0] for r in rows}
        if missing:
            sys.exit(f"no such scene: {', '.join(sorted(missing))}")
    STATES.mkdir(parents=True, exist_ok=True)
    misses = []
    with ThreadPoolExecutor(a.jobs) as ex:
        for row, miss in zip(rows, ex.map(lambda r: play_scene(a.rom, r, a.trace), rows)):
            print(miss or f"{row[0]}: ok", flush=True)
            misses += [miss] if miss else []
    same = {}
    for name, *_ in rows:
        shot = STATES / f"{name}.png"
        if shot.exists():
            same.setdefault(shot.read_bytes(), []).append(name)
    for group in same.values():
        if len(group) > 1:
            print("SAME PICTURE", *group, "- open one: is it the right screen for each?")
    print(f"{len(rows) - len(misses)}/{len(rows)} scenes ok -> {STATES}")
    return 1 if misses else 0


def text_lines(iso):
    """utf16.txt of the image being run: line n is the string id n."""
    first = disc.read("PSP_GAME/USRDIR/first.dat", iso)
    blob = next(d for p, d in gpda.walk(first) if "utf16.txt" in p)
    return gpda.unzip(blob).decode("utf-16-le").split("\r\n")


class Table:
    """The loaded text.dat: one 0x20-byte string entry per line, {flags, length, data pointer, ..}."""
    STRIDE, LOW, SIZE = 0x20, 0x08800000, 0x1800000
    PROBE = 63  # a long line that occurs once

    def __init__(self, run, lines):
        self.run = run
        ram = b"".join(run.ws.mem(self.LOW + o, 0x100000) for o in range(0, self.SIZE, 0x100000))
        want = lines[self.PROBE - 1].encode("utf-16-le")
        at = ram.find(want)
        while at >= 0:
            ref = ram.find(struct.pack("<I", self.LOW + at))
            while ref >= 0:
                if struct.unpack_from("<I", ram, ref - 4)[0] == len(lines[self.PROBE - 1]):
                    self.base = self.LOW + ref - 4 - (self.PROBE - 1) * self.STRIDE
                    return
                ref = ram.find(struct.pack("<I", self.LOW + at), ref + 1)
            at = ram.find(want, at + 1)
        sys.exit("text table not found in RAM")

    def entry(self, line):
        """(length, pointer) bytes of line's entry."""
        return self.run.ws.mem(self.base + (line - 1) * self.STRIDE, 8)

    def set(self, line, value):
        self.run.write(self.base + (line - 1) * self.STRIDE, value)


# box: (proven state to start from, the line that box shows, keys that redraw it)
BOXES = {
    "dialog": ("block_title", 78, "6 right;60 -;6 circle;90 -"),   # system-data save prompt (yes/no)
    "menu": ("menu_clock", 37, "6 down;60 -;6 up;90 -"),           # menu item description
}  # the menu's button guide is built once when the menu opens, so it has no box here


def view(a):
    """One shot per requested line, drawn by the game in the chosen box."""
    lines = text_lines(a.rom)
    ids = [int(x) for x in a.lines.split(",")]
    bad = [n for n in ids if not 1 <= n <= len(lines)]
    if bad:
        sys.exit(f"no such line: {bad} (1..{len(lines)})")
    state, slot, redraw = BOXES[a.box]
    state = STATES / f"{state}.ppst"
    if not state.exists() or state.stat().st_mtime < a.rom.stat().st_mtime:
        sys.exit(f"{state.name} is missing or older than {a.rom.name}: run `warp.py regen` first")
    out = RUNS / "view"
    run = Run(a.rom, out, False, state=state)
    try:
        table = Table(run, lines)
        values = {n: table.entry(n) for n in ids}  # read before any entry is overwritten
        for n in ids:  # a box keeps the text it opened with, so every line opens it afresh
            run.load(state)
            table.set(slot, values[n])
            run.play(route(redraw))
            run.shot(f"{a.box}_{n:03d}.png")
    finally:
        run.close()
    print(f"{len(ids)} shots -> {out}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("regen")
    p.add_argument("--only")
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--trace", action="store_true")
    p.add_argument("--rom", type=Path, default=disc.BUILD)
    p = sub.add_parser("view")
    p.add_argument("lines")
    p.add_argument("--box", choices=BOXES, default="dialog")
    p.add_argument("--rom", type=Path, default=disc.BUILD)
    a = ap.parse_args(argv)
    return regen(a) if a.cmd == "regen" else view(a)


if __name__ == "__main__":
    sys.exit(main())
