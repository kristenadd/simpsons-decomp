"""
Name:        make.py
Description: translates the units' routines, assembles them and checks them against captures of the arcade

Usage: python ports/snes/translate/make.py [CAPTURE ...]     (capture.py's files; default: all in build/snes/translated)

With SNES_STAGE=2 in the environment, all of it for stage 2, in build/snes/translated2.
Writes build/snes/translated/UNIT_code.s and .o, and code.bin (the units' banks of code, the fixed program with this
console's code addresses in its tables, the window) and .lbl. Assembled twice: the first tells which branches reach.
"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import animations
import translate as translator

ARGUMENTS = list(sys.argv)      # (translate.load changes them)
HERE = Path(__file__).resolve().parent
OUT = translator.OUT
UNITS = tuple(translator.UNITS)
CONFIG = """MEMORY {
    CODEBANK: start = $808000, size = $8000, type = ro, file = %O, fill = yes;
    FIXEDBANK: start = $818000, size = $8000, type = ro, file = %O, fill = yes;
    WINDOWS: start = $828000, size = $8000, type = ro, file = %O, fill = yes;
    CODEBANK2: start = $838000, size = $8000, type = ro, file = %O, fill = yes;
    STEPS: start = $C20000, size = $10000, type = ro, file = %O, fill = yes;
    CODEBANK3: start = $868000, size = $8000, type = ro, file = %O, fill = yes;
    CODEBANK4: start = $878000, size = $8000, type = ro, file = %O, fill = yes;
    CODEBANK5: start = $888000, size = $8000, type = ro, file = %O, fill = yes;
    CODEBANK6: start = $898000, size = $8000, type = ro, file = %O, fill = yes;
}
SEGMENTS {
    ENEMIES: load = CODEBANK, type = ro;
@FIXED@
@WINDOW@
    ANIMATIONS: load = STEPS, type = ro;
    PLAYERS: load = CODEBANK2, type = ro;
    SCENERY: load = CODEBANK3, type = ro;
    STAGE: load = CODEBANK4, type = ro;
    OWN: load = CODEBANK5, type = ro, optional = yes;
    BONUS: load = CODEBANK6, type = ro, optional = yes;
}
SYMBOLS {
    ARCADE_PAGE: type = export, value = $0000;
    TRAPPED: type = export, value = $1C00;
    ENEMY_FRAME: type = export, value = $1C04;
    ENEMY_FRAME_BANK: type = export, value = $1C06;
    PALETTE_EFFECT: type = export, value = $1C08;
    FIXED_ROM: type = export, value = $8000;
    WINDOW_ROM: type = export, value = $10000;
}
"""


def translate():
    """The units' UNIT_code.s in OUT, their long branches made short where they reach. The number of problems"""
    image, analysis, found = translator.load()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "program.bin").write_bytes(image)
    problems, branches, own, far = 0, {}, {}, {}
    for unit in UNITS:
        problems += translator.write_file(image, analysis, found, unit, OUT / f"{unit}_code.s", set())
        branches[unit] = translator.LAST.branches
        far[unit], own[unit] = translator.LAST.far, translator.LAST.own | translator.LAST.by_hand
    # what each has to hand the others: the first unit that has it
    called = {unit: {} for unit in UNITS}
    for place, label in {place: label for unit in UNITS for place, label in far[unit].items()}.items():
        owner = translator.PROGRAM.owner_name(place)
        called[next(unit for unit in UNITS if owner in own[unit])][place] = label
    assemble()
    for unit in UNITS:
        # (each unit's own places, in its object's list: labels have the same names in both)
        labels = {match[2]: int(match[1], 16) for match in re.finditer(
            r"^([0-9A-F]{6})r? \d +(\w+):", (OUT / f"{unit}_code.lst").read_text(), re.M)}
        near = {number for number, target in enumerate(branches[unit])
                if target in labels and -120 < labels[target] - labels[f"branch_{number}"] < 120}
        translator.write_file(image, analysis, found, unit, OUT / f"{unit}_code.s", near, called[unit])
        print(f"{len(near)} of {len(branches[unit])} branches and jumps short")
    assemble()
    link()
    return problems


def assemble():
    runs = [subprocess.Popen(["ca65", "--bin-include-dir", str(OUT), "-I", str(HERE), "-g", "-l", str(OUT / f"{unit}_code.lst"),
                              "-o", str(OUT / f"{unit}_code.o"), str(OUT / f"{unit}_code.s")]) for unit in UNITS]
    if any([run.wait() for run in runs]):
        raise SystemExit("ca65")


def link():
    """The code alone, for check.c"""
    (OUT / "link.cfg").write_text(CONFIG.replace("@WINDOW@", translator.segments(False, "WINDOWS")).replace(
        "@FIXED@", translator.segments(True, "FIXEDBANK")))
    # where check.c finds the tables of the other banks
    (OUT / "moves.txt").write_text("".join(f"{bank} {places.start:X} {places.stop:X} {by}\n"
                                           for _, bank, places, by in translator.OVERLAYS))
    window = OUT / "window.s"
    window.write_text(animations.windows((OUT / "program.bin").read_bytes(), lambda name, place: place, lambda name: 0)[0])
    subprocess.run(["ca65", "--bin-include-dir", str(OUT), "-o", str(OUT / "window.o"), str(window)], check=True)
    subprocess.run(["ld65", "-C", str(OUT / "link.cfg"), "-Ln", str(OUT / "code.lbl"), "-m", str(OUT / "code.map"), "-o",
                    str(OUT / "code.bin"), *[str(OUT / f"{unit}_code.o") for unit in UNITS], str(OUT / "window.o")], check=True)


def routine(capture):
    """check's arguments for what the capture NAME.ROUTINE.cap is of"""
    names = capture.name.split(".")[1:-1]
    # (the calls through a table, whose routine each case tells: enemies, what they throw, the stage's events)
    if not names:
        return []
    if translator.STAGE > 1 and names[0] in ("children", "scenery", "boss", "events") + (("enemies",) if translator.STAGE > 2 else ()):
        return ["-every"]
    if names == ["phases"]:
        return ["-list", capture.with_suffix(".txt")]
    return ["-list", OUT.parent / "translated/shared_moves.txt"] if names == ["shared_moves"] else [] if names[0] in ("children", "events", "scenery", "boss", "children_late", "enemies") else \
        [names[0].removesuffix("_late")]


# the captures known to differ, and by how much (different, stopped); anything else fails. An object whose frame has over 8
# sprites borrows a spare object's on the arcade and marks it (55E0...: 1); this console's sprites are no object's, so
# animate_enemy does not. What stops is another stage's: animations not converted, and moves not translated
KNOWN = {
    "join.animate_enemy": (3, 5),
    "one_player_homer.animate_enemy": (4, 3),
    "stage2.animate_enemy": (6, 5),
    "stage5.shared_moves": (0, 33),
    "stage2.stage_2_end": (3, 0),       # (what it clears and draws is the console's own work: stage_2.s)
}
if translator.STAGE == 2:   # (its script is the select screen and stage 1 until then, whose animations are not here)
    os.environ["CHECK_FROM"] = "2560"
    KNOWN["stage2.animate_enemy"] = (4, 0)
if translator.STAGE > 2:
    os.environ["CHECK_FROM"] = "2573"
    # (the food an obstacle of the cemetery's becomes has another bank's pointer left)
    KNOWN["stage3.scenery"] = (1, 0)
    KNOWN["stage3.animate_enemy"] = (5, 0)
    KNOWN["stage3.phases"] = (2, 0)     # (the lift's music and the palettes at the end: the console's own)
    KNOWN["stage4.animate_enemy"] = (4, 0)
    KNOWN["stage4.phases"] = (1, 0)
    # (where a table is now, the bear's counter that the arcade has outside its variables, and what the console clears)
    KNOWN.update({"stage5.enemies": (15, 0), "stage5.scenery": (2, 0), "stage5.animate_enemy": (2, 0), "stage5.phases": (3, 0)})
    # (knights without a player to go for yet, who read what is at the arcade's address 0; the river bank's wave and the
    # button that leaves it, and the palettes: the console's own)
    KNOWN.update({"stage6.enemies": (11, 0), "stage6.animate_enemy": (11, 0), "stage6.phases": (50, 0)})
    # (the frame the boss is set up in, with his palette; a helper's count that looks like a table's address; the console's own)
    KNOWN.update({"stage7.enemies": (1, 0), "stage7.scenery": (1, 0), "stage7.animate_enemy": (2, 0), "stage7.phases": (55, 0)})
    # (the palettes asked for, the counters of what blanks the wall, the yard and the end's pictures: the console's own; and
    # Maggie's countdown at the end, which the check takes for a script's address)
    KNOWN.update({"stage8.enemies": (10, 0), "stage8.children": (7, 0), "stage8.animate_enemy": (6, 0), "stage8.phases": (69, 0)})
# those of code that only stage 2's has
KRUSTYLAND = {f"stage2.{name}" for name in ("scenery", "children", "events", "boss", "stage_2_events", "rank_update",
                                            "player_run_all_late", "stage_over", "stage_players_exit", "story_stage_2_end",
                                            "stage_2_end")}


# and of the later stages', what each checks with its own code alone (capture.py's PHASES)
LATER_ONLY = {"enemies", "scenery", "children", "events", "rank_update", "player_run_all_late", "check_collisions_late", "animate_enemy", "phases"}      # (and the bonus rounds', stage 4's)


def as_known(capture, output):
    found = re.search(r"(\d+) different, (\d+) stopped", output)
    return found is not None and (int(found[1]), int(found[2])) == KNOWN.get(Path(capture).name.removesuffix(".cap"))


def main():
    problems = translate()
    subprocess.run(["cc", "-O2", f"-DSTAGE_5={int(translator.STAGE == 5)}", f"-DSTAGE_7={int(translator.STAGE == 7)}", "-o", str(OUT / "check"), str(HERE / "check.c")], check=True)
    if "--no-check" in ARGUMENTS:
        return bool(problems)
    # (all the captures are in the first stage's folder; of the others, a stage has its own to check)
    captures = ARGUMENTS[1:] or [path for path in sorted((OUT.parent / "translated").glob("*.cap"))
                                 if (path.stem not in KRUSTYLAND and not (path.name[5:6] in "345678" and path.stem.split(".")[-1] in LATER_ONLY)
                                     if translator.STAGE == 1 else
                                     path.name.startswith((f"stage{translator.STAGE}.", f"stage{translator.STAGE}_bonus")))]
    # (a capture of another routine is NAME.ROUTINE.cap)
    def check(capture):
        return subprocess.run([OUT / "check", OUT / "code.bin", OUT / "code.lbl", capture] + routine(Path(capture)),
                              stdout=subprocess.PIPE, text=True)

    failed = False
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        for capture, run in zip(captures, pool.map(check, captures)):
            lines = [line for line in run.stdout.splitlines() if not (line.startswith("routine") and " 0 different" in line)]
            print("\n".join(line[:240] for line in lines[-14:]))
            # (what stops is a failure too: on the console it is the red screen)
            clean = run.returncode == 0 and " 0 stopped" in run.stdout
            if not clean and not as_known(capture, run.stdout):
                failed = True
                print(f"FAILED: {Path(capture).name}")
    return bool(problems) or failed


if __name__ == "__main__":
    sys.exit(main())
