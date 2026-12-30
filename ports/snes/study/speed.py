"""
Name:        speed.py
Description: estimates how much of a Super Nintendo frame the arcade's 053248 program would take on its 65816

Usage: python ports/snes/study/speed.py [--all] [SCRIPT ...]     (the 2 players World version's; the nine by default)

Runs the reference (build/bin/kref) over the scripts at once, prices each instruction it executes with cost_model.py,
and writes the frames' costs as parts of a frame: 262 lines of 1364 master clocks less the RAM refresh's 40.
Counts a script's last 8000 frames, the stage and its boss, or with --all every frame from the first of play (2430) on,
which takes two minutes instead of one. The frames that load a stage are in the counts. Leaves its work in build/snes/study.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "build" / "snes" / "study"
# the scripts and their last frames of play (stage 8's goes on with the ending)
SCRIPTS = {"stage1": 13099, "stage2": 19099, "stage3": 27599, "stage4": 24099, "stage5": 26599, "stage6": 26099,
           "stage7": 27599, "stage8": 29749, "two_players": 8999}
WINDOW = 8000
FRAME = (1364 - 40) * 262
FIRST = 2430
GROUPS = ("game", "status bars", "sprite list", "palette")
SPRITE_LIST = {"sort_objects_by_depth", "write_object_sprites", "clear_object_sprites", "borrow_object_for_sprites",
               "draw_object"}


def group(name):
    if name.startswith("gauge"):
        return 1
    if name in SPRITE_LIST:
        return 2
    if "palette_job" in name or "palette_effect" in name:
        return 3
    return 0


def run(script, first, last):
    read, write = os.pipe()
    reference = subprocess.Popen([ROOT / "build/bin/kref", "--rom", ROOT / "rom/simpsons2p.zip", "--script",
                                  ROOT / f"tests/controls/simpsons2p/{script}.txt", "--frames", str(last + 1), "--order", str(first), str(last),
                                  f"/dev/fd/{write}"], pass_fds=(write,), stdout=subprocess.DEVNULL)
    counter = subprocess.Popen([OUT / "count_costs", OUT / "groups.txt", OUT / f"{script}.frames",
                                OUT / f"{script}.functions"], stdin=read)
    os.close(read)
    os.close(write)
    return reference, counter


def main():
    every = "--all" in sys.argv
    scripts = [name for name in sys.argv[1:] if name != "--all"] or list(SCRIPTS)
    first = {script: FIRST if every else max(FIRST, SCRIPTS[script] + 1 - WINDOW) for script in scripts}
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, HERE / "cost_model.py", OUT / "costs.txt"], check=True)
    lines = (OUT / "costs.txt").read_text().splitlines()
    (OUT / "groups.txt").write_text("".join(f"{line} {group(line.split()[5])}\n" for line in lines))
    subprocess.run(["cc", "-O2", "-o", OUT / "count_costs", HERE / "count_costs.c"], check=True)
    for script, processes in [(script, run(script, first[script], SCRIPTS[script])) for script in scripts]:
        if any(process.wait() for process in processes):
            raise SystemExit(f"{script}: failed")
    print("| script | instructions | mechanical | tuned | tuned over 1 | " + " | ".join(GROUPS) + " |")
    print("|---" * (5 + len(GROUPS)) + "|")
    everything = []

    def row(name, frames):
        def at(column, unit=FRAME):
            values = sorted(frame[column] / unit for frame in frames)
            pair = [values[int(len(values) * part)] for part in (0.5, 0.95)]
            return " / ".join(f"{value:.0f}" if unit == 1 else f"{value:.2f}" for value in pair)
        over = sum(frame[3] > FRAME for frame in frames) / len(frames)
        print(f"| {name} | {at(1, 1)} | {at(2)} | {at(3)} | {100 * over:.0f} % | "
              + " | ".join(at(4 + index) for index in range(len(GROUPS))) + " |")
    for script in scripts:
        if not re.search(r"^unpriced 0$", (OUT / f"{script}.functions").read_text(), re.M):
            print(f"{script}: instructions without a price", file=sys.stderr)
        frames = [tuple(map(int, line.split())) for line in (OUT / f"{script}.frames").open()]
        frames = [frame for frame in frames if frame[0] >= first[script]]
        everything += frames
        row(script, frames)
    row("all", everything)
    print(f"{len(everything)} frames")


if __name__ == "__main__":
    main()
