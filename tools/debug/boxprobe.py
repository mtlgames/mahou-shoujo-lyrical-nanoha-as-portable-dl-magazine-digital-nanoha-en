"""Stress text.dat boxes on a fresh game state. Line numbers here are zero based, like script/."""
import argparse
import struct
import time
from pathlib import Path

import warp


class Trace(warp.Run):
    """Log the libfont advances read by the game's text measurer."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.widths = {}
        self.deadline = time.monotonic() + 120
        for pc in (0x281D8, 0x281F0):
            self.ws.call("cpu.breakpoint.add", address=warp.BASE + pc, enabled=True)

    def wait_stop(self, target):
        r = super().wait_stop(target)
        if time.monotonic() > self.deadline:
            raise TimeoutError("Text measurement timed out")
        pc = self.ws.call("cpu.status")["pc"] - warp.BASE
        if pc == 0x281D8:
            glyph = self.ws.mem(self.reg("s2"), 2).decode("utf-16-le")
            advance, = struct.unpack("<I", self.ws.mem(self.reg("sp") + 0x54, 4))
            if self.widths.setdefault(glyph, advance) != advance:
                raise ValueError(f"{glyph!r} has multiple widths")
        if pc == 0x281F0:
            n = self.reg("s0") * 2
            line = self.ws.mem(self.reg("s2") - n, n).decode("utf-16-le") if n else ""
            print(self.reg("s4") / 64, repr(line), flush=True)
        return r


def probe(iso, box, cases, out, trace=False, states=warp.STATES):
    state, slot, redraw = warp.BOXES[box]
    state = states / (state + ".ppst")
    if state.stat().st_mtime < iso.stat().st_mtime:
        raise ValueError(f"Regenerate {state.name} for {iso} first")
    run = (Trace if trace else warp.Run)(iso, out, False, state=state)
    try:
        # Other PPSSPP jobs on the host can stretch even 90 frames past 15 seconds.
        run.ws.s.settimeout(120)
        table = warp.Table(run, warp.text_lines(iso))
        # Borrow a zero-filled page while this screen opens, never write it to the state.
        ram = run.ws.mem(0x09E00000, 0x100000)
        offset = ram.find(bytes(8192))
        if offset < 0:
            raise ValueError("No free scratch page")
        page = 0x09E00000 + ((offset + 4095) & ~4095)
        for name, values in cases:
            run.load(state)
            run.deadline = time.monotonic() + 240
            at = page
            for line, text in values.items():
                data = (text + "\0").encode("utf-16-le")
                if at + len(data) > page + 4096 or any(run.ws.mem(at, len(data))):
                    raise ValueError(f"Scratch memory at {at:x} is in use")
                run.write(at, data)
                table.set(slot if line is None else line + 1, struct.pack("<II", len(text), at))
                at += (len(data) + 15) & ~15
            run.play(warp.route(redraw))
            shot = run.shot(name + ".png")
            if warp.psp.blank(shot):
                raise ValueError(f"Blank frame {shot}")
            print(name, flush=True)
        if trace:
            return run.widths
    finally:
        run.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("box", choices=warp.BOXES)
    ap.add_argument("text", nargs="+")
    ap.add_argument("--rom", type=Path, default=warp.disc.BUILD)
    ap.add_argument("--trace", action="store_true")
    args = ap.parse_args()
    widths = probe(args.rom, args.box, [(f"{args.box}{i}", {None: s}) for i, s in enumerate(args.text)],
                   warp.RUNS / ("probe-" + args.box), args.trace)
    if widths:
        print(sorted(widths.items()))
