"""
Name:        kernels.py
Description: times kernels.s's hand-written routines in an emulator, and checks their answers, against cost_model.py's
             price for the calls the arcade made of the same routines on the same work RAM

Usage: python ports/snes/study/kernels.py COSTS ORDER WORK_RAM FRAME
       COSTS       what cost_model.py wrote
       ORDER       kref --order of FRAME + 1 (simpsons2p, stage1.txt)
       WORK_RAM    kref --dump's work RAM at the end of FRAME
Needs cc65, mednafen and ffmpeg. Builds in build/snes/study (it holds the arcade's RAM: not for the repository).
"""
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "build" / "snes" / "study"
LINE = 1364 - 40            # a line's master clocks, less the RAM's refresh
NAMES = ("nothing", "sort_clean", "sort_and_clean", "sort_answer", "collide", "boxes_far", "boxes_near", "floor", "cells")
ROUNDS = (8000, 400, 200, 1, 500, 2000, 1000, 2000, 500)
FAR, NEAR = (0x4A40, 0x5340), (0x4A40, 0x4B00)
CONFIG = """MEMORY {
    ZP: start = $0000, size = $0100, type = rw;
    LOW: start = $0200, size = $1000, type = rw;
    ROM0: start = $808000, size = $7FB0, type = ro, file = %O, fill = yes;
    HEAD: start = $80FFB0, size = $0050, type = ro, file = %O, fill = yes;
    ROM1: start = $818000, size = $8000, type = ro, file = %O, fill = yes;
}
SEGMENTS {
    ZEROPAGE: load = ZP, type = zp;
    LOWRAM: load = LOW, type = bss;
    CODE: load = ROM0, type = ro;
    RODATA: load = ROM0, type = ro;
    HEADER: load = HEAD, type = ro;
    IMAGE: load = ROM1, type = ro;
}
"""


def image(work_ram):
    """The arcade's work RAM with the words the kernels read in the console's order"""
    ram = bytearray(work_ram.read_bytes())

    def turn(place, size):
        at = place - 0x4000
        ram[at:at + size] = ram[at:at + size][::-1]
    for number in range(32):
        base = 0x4A40 + 0x60 * number
        for field, size in ((0x0C, 3), (0x11, 3), (0x16, 2)):
            turn(base + field, size)
        ram[base + 0x5E - 0x4000:base + 0x60 - 0x4000] = b"\0\0"
    turn(0x48AC, 2)
    turn(0x48B2, 2)
    for place in (0x48E9, 0x48EA, 0x48ED, 0x48EE):      # the traced call's offsets are 0
        ram[place - 0x4000] = 0
    return bytes(ram)


def run(cartridge):
    movie = OUT / "kernels.mov"
    movie.unlink(missing_ok=True)
    settings = OUT / "mednafen"         # not the user's settings
    settings.mkdir(exist_ok=True)
    process = subprocess.Popen(["mednafen", "-sound", "0", "-video.fs", "0", "-qtrecord", str(movie), str(cartridge)],
                               env={**os.environ, "MEDNAFEN_HOME": str(settings)}, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
    time.sleep(35)
    process.send_signal(signal.SIGTERM)
    process.wait()
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(movie), "-vf", "crop=1:1:100:100", "-pix_fmt", "rgb24",
                          "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    colours = [(raw[i] >> 3) | (raw[i + 1] >> 3) << 5 | (raw[i + 2] >> 3) << 10 for i in range(0, len(raw), 3)]
    first = colours.index(0x7FFF)
    # 12 frames a value: read each in its middle
    return [colours[first + 6 + 12 * index] for index in range(2 + 2 * len(NAMES))][2:]


def traced(costs, order, frame):
    """{kernel: (instructions, mechanical, tuned)} of the arcade's own calls"""
    lines = []
    for line in order.open():
        if line.startswith(f"{frame} "):
            fields = line.split()
            lines.append((int(fields[1], 16), int(fields[3][2:], 16), int(fields[5][2:], 16)))

    def price(places):
        return (len(places), sum(costs[place][0] for place in places), sum(costs[place][1] for place in places))

    def call(entry, last, wanted=lambda x, u: True):
        places, inside = [], False
        for place, x, u in lines:
            if place == entry and wanted(x, u):
                inside = True
            if inside:
                if place in last:
                    return price(places)
                places.append(place)
        raise SystemExit(f"{entry:06X}: no such call")
    return {"sort": price([place for place, _, _ in lines if 0x79536 <= place <= 0x79579]),
            # its calls of the hit test are not in it: no pair is on
            "collide": price([place for place, _, _ in lines if 0x7BCA1 <= place < 0x7BCD7]),
            "boxes_far": call(0x7BDA1, (0x7BE44, 0x7BE46), lambda x, u: (x, u) == FAR),
            "boxes_near": call(0x7BDA1, (0x7BE44, 0x7BE46), lambda x, u: (x, u) == NEAR),
            "floor": call(0x79034, (0x79090, 0x79091), lambda x, u: x == 0x4F80)}


def main():
    costs = {int(fields[0], 16): (int(fields[1]), int(fields[2])) for fields in
             (line.split() for line in Path(sys.argv[1]).read_text().splitlines())}
    prices = traced(costs, Path(sys.argv[2]), int(sys.argv[4]) + 1)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "work_ram.bin").write_bytes(image(Path(sys.argv[3])))
    (OUT / "kernels.inc").write_text("".join(f"{name} = ${value:04X}\n" for name, value in (
        ("FAR_X", FAR[0]), ("FAR_Y", FAR[1]), ("NEAR_X", NEAR[0]), ("NEAR_Y", NEAR[1]))))
    (OUT / "kernels.cfg").write_text(CONFIG)
    subprocess.run(["ca65", "-I", str(OUT), "--bin-include-dir", str(OUT), "-o", str(OUT / "kernels.o"),
                    str(HERE / "kernels.s")], check=True)
    subprocess.run(["ld65", "-C", str(OUT / "kernels.cfg"), "-o", str(OUT / "kernels.sfc"), str(OUT / "kernels.o")],
                   check=True)
    values = run(OUT / "kernels.sfc")
    clocks = {}
    for index, name in enumerate(NAMES):
        clocks[name] = values[2 * index] * LINE / ROUNDS[index]
        print(f"{name:16} {values[2 * index]:6} lines  {clocks[name]:9.0f} clocks a call   answer {values[2 * index + 1]:04X}")
    calls = clocks["nothing"]
    # (sort_and_clean calls both: one more call and return each)
    measured = {"sort": clocks["sort_and_clean"] - clocks["sort_clean"] - 80,
                **{name: clocks[name] - calls for name in ("collide", "floor")},
                **{name: clocks[name] - calls - 80 - 60 for name in ("boxes_far", "boxes_near")}}
    print(f"\n{'':12} {'arcade':>7} {'mechanical':>11} {'tuned':>7} {'measured':>9}   measured / tuned")
    totals = [0, 0, 0, 0]
    for name, (count, mechanical, tuned) in prices.items():
        row = (count, mechanical, tuned, measured[name])
        totals = [a + b for a, b in zip(totals, row)]
        print(f"{name:12} {count:7} {mechanical:11} {tuned:7} {measured[name]:9.0f}   {measured[name] / tuned:.2f}")
    print(f"{'all':12} {totals[0]:7} {totals[1]:11} {totals[2]:7} {totals[3]:9.0f}   {totals[3] / totals[2]:.2f}")
    print(f"\na sprite cell into the list: {(clocks['cells'] - calls) / 10:.0f} clocks")


if __name__ == "__main__":
    main()
