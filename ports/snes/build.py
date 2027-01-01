"""
Name:        build.py
Description: builds the Super Nintendo port: the data from the ROM set (convert.py), the program (ca65), the cartridge

Usage: python ports/snes/build.py [--stage=N] [--demo] [--meter] [--tune] [--no-check] [--quick] [--sound] [--fewer-npcs] [--hold-goons[=N]]
                                    [--picked=AB] [--pads=FILE] [--lives=N] [--make=N] [--msu1] [--bonus=N]
Writes build/snes/simpsons.sfc (with --demo, simpsons_demo.sfc, whose pads are demo.inc's; with --meter, _meter.sfc, whose screen is dark from the line where a frame's work ends). --tune (_tune)
has the music alone, to compare it with the arcade's. --fewer-npcs (_fewer_npcs) leaves the stage's passers-by out and
--hold-goons (_hold_goons) keeps goons beside the screen while N, or 2, are on it: fewer sprites on a line. --no-check
leaves out the check of the translated code against the captures (translate/make.py). --quick takes the translated code
and the data as the last build left them: the console's own program alone is new; --sound makes the sound's data again too.
--picked=AB (_picked) goes straight to the stage with 1P's character A and 2P's B (0 Marge, 1 Homer, 2 Bart, 3 Lisa,
4 nobody), as --demo does; --pads=FILE (_pads) begins at the select screen with FILE's pads.
--stage=N (simpsons_krustyland, simpsons_stage3) is the same cartridge, but goes straight to that stage, with --picked's characters or 2 and 1,
and N lives each with --lives=N. --bonus=N (simpsons_bonus1, simpsons_bonus2) goes straight to that
bonus round, likewise. --make=N makes the translated code and the data of the stage N alone, for a --quick build after it.
--msu1 (_msu1) is a cartridge that has the arcade's own music from an MSU-1, with its files beside it (sound/msu.py); without
the chip, or a tune's file, it plays its own.
Needs build/bin/kref too.
Needs cc65's ca65 and ld65, the ROM sets in rom/ and assets/versions/simpsons2p (tools/extract_assets.py). The
cartridge image holds game data: it stays in build/, which git ignores.
"""
import hashlib
import os
import pickle
import random
import re
import subprocess
import sys
import time
from pathlib import Path

STAGE = next((int(argument.split("=")[1]) for argument in sys.argv if argument.startswith(("--part=", "--link="))), 1)     # whose part this process makes (main)
os.environ["SNES_STAGE"] = str(STAGE)       # (the translator's and the converter's)
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "build" / "snes"
FIRST_DATA = OUT / "data"
TRANSLATED, DATA = (OUT / "translated", FIRST_DATA) if STAGE == 1 else (OUT / f"translated{STAGE}", OUT / f"data{STAGE}")
sys.path[:0] = [str(HERE), str(HERE / "translate"), str(HERE / "reel")]
import letters  # noqa: E402
import pool  # noqa: E402

# The cartridge: pool.py. The first 32 KB of a stage's block are the console's program
PROGRAMS = (1, 2, 3, 4, 5, 6, 7, 8)        # the stages there are
HEADER_AT = 0x7FB0          # of a program's bank (lorom.cfg.in)
LENT_TO = 4                 # the stage that can have some of its data in stage 1's block (join)
REELS_AT = 0x10000          # the drawn screens, which stage 1 alone has
SOUND_BANK = 0xFFF0         # what a bank of 64 KB has of the sounds, a multiple of the 48 bytes that are handed over at once
BIG_TO = 0x7E3000             # and CONTINUE? (main.s)
IMAGE_TO = 0x7F0000            # where the sound's processor's RAM is unpacked before it is handed over (sound.s),
IMAGE_BASE = 2                  # and the stage whose the others are packed upon: with it they are the smallest
SOUND_RUNS = tuple((block * pool.BLOCK + 0x10000, 15) for block in (4, 5, 6, 7))    # the banks one behind the other that can have them: the last
                                # for the stages from 5 on
REEL_SCRIPTS = (("story_untouched.txt", 1490, 2380), ("attract.txt", 3, 5201), ("one_player_lisa.txt", 3, 754))
import translate  # noqa: E402
import bonus  # noqa: E402
import krustyland  # noqa: E402
import picks  # noqa: E402
import stages  # noqa: E402


def run_kref(script, frames, folder):
    """The arcade's RAM at those frames of a script"""
    folder.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen([str(ROOT / "build/bin/kref"), "--rom", str(ROOT / "rom/simpsons2p.zip"), "--script", str(script),
                             "--frames", str(max(frames) + 3), "--dump-dir", str(folder)]
                            + [part for frame in frames for part in ("--dump", str(frame))], stdout=subprocess.DEVNULL)


def make_krustyland():
    """Stage 2's translated code, data and sound (--stage=2): the status bars are those the first stage's build left"""
    if not (FIRST_DATA / "reels.inc").exists():
        raise SystemExit("build stage 1's first: its status bars are both stages'")
    runs = [subprocess.Popen([sys.executable, str(HERE / "translate" / "make.py")] + (["--no-check"] if "--no-check" in sys.argv else [])),
            run_kref(ROOT / "tests/controls/simpsons2p/stage2.txt", (2600, 13000, 14000, *krustyland.NIGHTFALL, krustyland.DECK, krustyland.CLIFF, 17100, krustyland.ROCK), DATA / "stage2"),
            run_kref(HERE / "start.txt", (picks.HUD,), DATA),
            run_kref(ROOT / "tests/controls/simpsons2p/attract.txt", range(2900, 2980), DATA)]
    picks.capture(ROOT / "build/bin/kref", ROOT / "rom/simpsons2p.zip", DATA / "picks", 2)
    runs.append(run_kref(DATA / "picks/21/pads.txt", range(2505, 2693), DATA / "stage2_title"))
    if any([run.wait() for run in runs]):
        raise SystemExit("the translated code or the arcade's RAM")
    subprocess.run([sys.executable, str(HERE / "convert.py"), str(DATA), "frames"], check=True)
    make_sound()


def make_later():
    """The same for a stage of stages.py"""
    recording, first = ROOT / f"tests/controls/simpsons2p/stage{STAGE}.txt", FIRST_DATA / "reels.inc"
    if not first.exists():
        raise SystemExit("build stage 1's first: its status bars are every stage's")
    scenes = stages.STAGES[STAGE].scenes
    runs = [subprocess.Popen([sys.executable, str(HERE / "translate" / "make.py")] + (["--no-check"] if "--no-check" in sys.argv else [])),
            run_kref(recording, stages.frames(STAGE), DATA / "stage"),
            run_kref(HERE / "start.txt", (picks.HUD,), DATA),
            run_kref(ROOT / "tests/controls/simpsons2p/attract.txt", range(2900, 2980), DATA)]
    if stages.STAGES[STAGE].roll:
        runs += [run_kref(recording, stages.picture_frames(STAGE), DATA / "pictures"),
                 run_kref(recording, range(*stages.STAGES[STAGE].roll, 2), DATA / "roll")]
    elif stages.STAGES[STAGE].pictures:
        # the end's pictures, which the recording's last buttons would leave out; all four players are in them
        script, first = DATA / "pictures.txt", min(steps[0] for _, _, steps in stages.STAGES[STAGE].pictures)
        lines = [line for line in recording.read_text().splitlines() if not line[:1].isdigit() or int(line.split()[0]) < first - 130]
        last = max(steps[-1] for _, _, steps in stages.STAGES[STAGE].pictures)
        script.write_text("\n".join(lines + [f"{last + 200} end", f"{first + 15} poke 4885 0F", f"{last - 48} poke 4885 0F"]) + "\n")
        runs.append(run_kref(script, stages.picture_frames(STAGE), DATA / "pictures"))
    for scene in scenes:
        picks.capture(ROOT / "build/bin/kref", ROOT / "rom/simpsons2p.zip", DATA / f"picks{scene.step}", STAGE, (scene.step, scene.opening))
    if stages.STAGES[STAGE].bonus:
        runs += make_bonus()
    runs.append(run_kref(DATA / f"picks{scenes[0].step}/21/pads.txt", stages.STAGES[STAGE].title_frames, DATA / "title"))
    if any([run.wait() for run in runs]):
        raise SystemExit("the translated code or the arcade's RAM")
    subprocess.run([sys.executable, str(HERE / "convert.py"), str(DATA), "frames"], check=True)
    make_sound()


def make_bonus():
    """The arcade's RAM in the bonus rounds (bonus.py)"""
    recordings = {number: ROOT / f"tests/controls/simpsons2p/bonus{number}.txt" for number in bonus.FRAMES}
    runs = [run_kref(recordings[number], frames, DATA / f"bonus{number}") for number, frames in bonus.FRAMES.items()]
    # the way to the television station with all four of the family, and with each of them missing
    for there in (0xF, 0xE, 0xD, 0xB, 0x7):
        script = DATA / f"bonus2_{there:X}.txt"
        # (without the buttons that the recording has from there on: they end the scene)
        lines = [line for line in recordings[2].read_text().splitlines() if line.split()[:1] and line.split()[0].isdigit() and int(line.split()[0]) < bonus.ROAD_BEGINS]
        script.write_text("\n".join([*lines, f"{bonus.ROAD_BEGINS} poke 4885 {there:02X}", ""]))
        runs.append(run_kref(script, (bonus.ROAD, *[bonus.ROAD_ABOVE] * (there == 0xF)), DATA / f"bonus2_{there:X}"))
    for step in bonus.STEPS.values():
        picks.capture(ROOT / "build/bin/kref", ROOT / "rom/simpsons2p.zip", DATA / f"picks{step}", STAGE, (step, bonus.BEGINS))
    return runs


def make_data():
    """The translated code and the converted data"""
    if STAGE > 2:
        return make_later()
    if STAGE == 2:
        return make_krustyland()
    # the arcade's code (translate/), and its RAM where the stage begins (convert.py); its palettes along the stage
    runs = [subprocess.Popen([sys.executable, str(HERE / "translate" / "make.py")]
                             + (["--no-check"] if "--no-check" in sys.argv else []))]
    for script, frames in ((HERE / "start.txt", (*range(1606, 1797), 1998)), (ROOT / "tests/controls/simpsons2p/stage1.txt", (2142, 7400, 10900)),
                           (ROOT / "tests/controls/simpsons2p/attract.txt", range(2900, 2980))):
        runs.append(subprocess.Popen([str(ROOT / "build/bin/kref"), "--rom", str(ROOT / "rom/simpsons2p.zip"), "--script",
                                      str(script), "--frames", str(frames[-1] + 3), "--dump-dir", str(DATA)]
                                     + [part for frame in frames for part in ("--dump", str(frame))],
                                     stdout=subprocess.DEVNULL))
    (DATA / "story").mkdir(exist_ok=True)
    runs.append(subprocess.Popen([str(ROOT / "build/bin/kref"), "--rom", str(ROOT / "rom/simpsons2p.zip"), "--script",
                                  str(ROOT / "tests/controls/simpsons2p/story_untouched.txt"), "--frames", "1670", "--dump-dir", str(DATA / "story")]
                                 + [part for frame in range(1494, 1668) for part in ("--dump", str(frame))], stdout=subprocess.DEVNULL))
    picks.capture(ROOT / "build/bin/kref", ROOT / "rom/simpsons2p.zip", DATA / "picks")
    if any([run.wait() for run in runs]):
        raise SystemExit("the translated code or the arcade's RAM")
    subprocess.run([sys.executable, str(HERE / "convert.py"), str(DATA), "frames"], check=True)
    make_sound()
    make_reels()


def data_of(stage):
    return OUT / ("data" if stage == 1 else f"data{stage}")


def sound_sets(stage):
    """Where a stage's sounds are: a later one has a set for each scene"""
    return [data_of(stage)] if stage < 3 else [data_of(stage) / f"sound{number}" for number in range(len(stages.sound_scenes(stage)))]


def place_sounds(room):
    """The stages' sounds, each in the cartridge once: {its data: where}. One goes on in the next bank"""
    wanted, early, places, used = {}, set(), {}, [0] * len(SOUND_RUNS)
    for stage in PROGRAMS:
        for folder in sound_sets(stage):
            for sound, _ in pickle.loads((folder / "sounds.pk").read_bytes()):
                wanted.setdefault(sound)
                early.update([sound] if stage < 5 else [])
    for sound in sorted(wanted, key=len, reverse=True):
        run = next((run for run, (_, banks) in (list(enumerate(SOUND_RUNS))[:-1] if sound in early else reversed(list(enumerate(SOUND_RUNS)))) if used[run] + len(sound) <= banks * SOUND_BANK), None)
        if run is None:
            raise SystemExit("the sounds: no room")
        places[sound] = SOUND_RUNS[run][0], used[run]
        for at in range(0, len(sound), 48):
            bank, place = divmod(used[run] + at, SOUND_BANK)
            room.put(SOUND_RUNS[run][0] + (bank << 16) + place, sound[at:at + 48])
        used[run] += len(sound)
    for (first, _), size in zip(SOUND_RUNS, used):
        for bank in range(-(-size // SOUND_BANK)):
            room.reserve(first + (bank << 16), 0x10000 if (bank + 1) * SOUND_BANK <= size else size % SOUND_BANK)
    print(f"the sounds: {sum(used) >> 10} KB")
    return places


def sound_places(stage, places):
    """This stage's sounds' places, as its program sees them (SOUND_n of sound/convert_sound.py), and where each goes on"""
    def seen(first, offset):
        return pool.seen(first, stage) + (offset // SOUND_BANK << 16 | offset % SOUND_BANK)
    lines = []
    for scene, folder in enumerate(sound_sets(stage)):
        prefix = f"S{scene}_" if stage > 2 else ""
        for number, (sound, turn) in enumerate(pickle.loads((folder / "sounds.pk").read_bytes())):
            first, offset = places[sound]
            lines += [f"{prefix}SOUND_{number} = ${seen(first, offset):06X}", f"{prefix}SOUND_{number}_AGAIN = ${seen(first, offset + len(sound) - turn):06X}"]
    return "\n".join(lines) + "\n"


def make_reels():
    """The attract mode's screens and the story's (reel/): the project's own game taken apart by layers.c, a list of copies by reel.cpp"""
    libraries = sorted((ROOT / "build").glob("*/libsimpsons_game_decompiled.a"), key=lambda path: path.stat().st_mtime)
    if not libraries:
        raise SystemExit("the project is not built (cmake): no libsimpsons_game_decompiled.a")
    names = ("game_decompiled", "game_program", "video", "sound", "sound_chips", "assets", "inflate", "runtime")
    stack = ["-Wl,-stack_size,0x4000000"] if sys.platform == "darwin" else []
    subprocess.run(["cc", "-O2", "-w", "-DGAME_VERSIONS", "-I", str(ROOT / "runtime/include"), "-I", str(ROOT / "runtime/src"),
                    "-o", str(OUT / "layers"), str(HERE / "reel/layers.c"),
                    *[str(libraries[-1].with_name(f"libsimpsons_{name}.a")) for name in names], "-lm", *stack], check=True)
    subprocess.run(["c++", "-O2", "-std=c++20", "-o", str(OUT / "reel"), str(HERE / "reel/reel.cpp")], check=True)
    encoder = subprocess.Popen([str(OUT / "reel"), str(HERE / "reel/scenes.txt"), f"{pool.seen(REELS_AT):X}", str(DATA / "reels.bin"),
                                str(DATA / "reels.inc")], stdin=subprocess.PIPE)
    for script, begin, last in REEL_SCRIPTS:
        subprocess.run([str(OUT / "layers"), str(ROOT / "assets/versions/simpsons2p"), str(ROOT / "tests/controls/simpsons2p" / script),
                        str(begin), str(last)], stdout=encoder.stdin, check=True)
    encoder.stdin.close()
    if encoder.wait():
        raise SystemExit("the attract mode's screens")


def make_sound():
    """The sound's tools, built from the project's own sound board (sound/capture.c), and what they make"""
    parts = ["runtime/src/sound_cpu.c", "runtime/src/ym2151.c", "runtime/src/k053260.c", "runtime/src/machine.c", "runtime/src/game_data.c",
             "runtime/src/sound.c", "runtime/src/script.c", "runtime/src/assets.c", "runtime/src/png.c", "runtime/src/music.c",
             "runtime/src/inflate.c"]
    parts = [str(ROOT / part) for part in parts] + [str(path) for path in sorted((ROOT / "src/sound").glob("*.c"))]
    for tool, sources in (("sound_capture", [str(HERE / "sound/capture.c")] + parts), ("sound_wave", [str(HERE / "sound/wave.c")]), ("sound_notes", [str(HERE / "sound/notes.c")])):
        subprocess.run(["cc", "-O2", "-w", "-DGAME_VERSIONS", "-I", str(ROOT / "runtime/include"), "-I", str(ROOT / "runtime/src"),
                        "-I", str(ROOT / "src/sound"), "-I", str(ROOT / "src"),
                        "-o", str(OUT / tool), *sources, "-lm"], check=True)
    runs = []
    for scene, folder in enumerate(sound_sets(STAGE)):
        folder.mkdir(exist_ok=True)
        runs.append(subprocess.Popen([sys.executable, str(HERE / "sound/convert_sound.py"), str(folder)], env={**os.environ, "SNES_SCENE": str(scene)}))
    if any([run.wait() for run in runs]):
        raise SystemExit("the sound")


def translated_of(stage):
    return OUT / ("translated" if stage == 1 else f"translated{stage}")


def units_of(stage):
    return [name for name in ("enemies", "players", "scenery", "stage", "own", "bonus") if (translated_of(stage) / f"{name}_code.o").exists()]


def unit_size(stage, unit):
    """How many bytes of code a unit has (its segment)"""
    sizes = subprocess.run(["od65", "--dump-segsize", str(translated_of(stage) / f"{unit}_code.o")], check=True, stdout=subprocess.PIPE, text=True).stdout
    return int(re.search(rf"^\s*{unit.upper()}:\s+(\d+)", sizes, re.M)[1])


def plan(room):
    """Where the stages' own parts are, but for what is packed: {stage: {"units", "apart", "sounds"}}"""
    places, plans = place_sounds(room), {}
    wanted = []
    for stage in PROGRAMS:
        plans[stage] = {"units": {}, "apart": {}, "sounds": sound_places(stage, places)}
        apart = pickle.loads((data_of(stage) / "apart.pk").read_bytes())
        wanted += [(len(part), stage, "apart", number, part) for number, part in enumerate(apart)]
        wanted += [(unit_size(stage, unit), stage, "units", unit, None) for unit in units_of(stage)]
    for size, stage, kind, name, data in sorted(wanted, key=lambda own: -own[0]):
        place = room.take(size, [stage], f"stage {stage}'s {kind} {name}")
        plans[stage][kind][name] = place, size
        if data:
            room.put(place, data)
    return plans


def link(arguments, options, name):
    """This stage's program: its bank NAME.bank, its translated code NAME.UNIT, what is packed of it, and its symbols"""
    values = {"start_at": arguments.get("start-at"), "hold_goons": arguments.get("hold-goons", "2"), "picked": arguments.get("picked", "21")}
    own = pickle.loads((OUT / f"{name}.plan").read_bytes())
    (DATA / "sound_places.inc").write_text(own["sounds"])
    images = [(folder / "sound_image.bin").read_bytes() for folder in sound_sets(STAGE)]
    scenes = range(len(images))
    if STAGE > 2:
        (DATA / "sound_sets.inc").write_text("\n".join(
            [f'.include "sound{scene}/sound.inc"' for scene in scenes] + ["sound_image_bytes: .word " + ", ".join(f"S{scene}_SOUND_IMAGE_BYTES" for scene in scenes)]
            + ["sound_sets: .word " + ", ".join(f".loword(S{scene}_sound_set)" for scene in scenes)]) + "\n")
    subprocess.run(["ca65", "--bin-include-dir", str(TRANSLATED), "-o", str(DATA / "window.o"), str(DATA / "window.s")], check=True)
    if stages.STAGES.get(STAGE) and STAGE > 2 and stages.STAGES[STAGE].bonus:
        # the bonus rounds' animations, at the same place: a group of their own (bonus.s's BONUS_GROUP)
        subprocess.run(["ca65", "--bin-include-dir", str(TRANSLATED), "-o", str(DATA / "bonus_window.o"), str(DATA / "bonus_window.s")], check=True)
        (DATA / "bonus_window.cfg").write_text('MEMORY { STEPS: start = $410000, size = $10000, type = ro, file = %O; }\nSEGMENTS { ANIMATIONS: load = STEPS, type = ro; }\n')
        subprocess.run(["ld65", "-C", str(DATA / "bonus_window.cfg"), "-o", str(DATA / "bonus_window.bin"), str(DATA / "bonus_window.o")], check=True)
    areas, segments = [], []
    for unit, (place, size) in own["units"].items():
        areas.append(f'    {unit.upper()}: start = ${pool.seen(place, STAGE):06X}, size = ${size:X}, type = ro, file = "{OUT / name}.{unit}", fill = yes;')
        segments.append(f"    {unit.upper()}: load = {unit.upper()}, type = ro;")
    for area, start, size in (("WINDOWS", 0x4F8000, 0x2000), ("FIXED", 0x408000, 0x8000), ("STEPS", 0x410000, 0x10000)):
        areas.append(f'    {area}: start = ${start:06X}, size = ${size:X}, type = ro, file = "{OUT / name}.{area.lower()}"{", fill = yes" * (area != "STEPS")};')
    config = (HERE / "lorom.cfg.in").read_text().replace("@MEMORY@", "\n".join(areas)).replace("@SEGMENTS@", "\n".join(segments)).replace(
        "@WINDOW@", translate.segments(False, "WINDOWS")).replace("@FIXED@", translate.segments(True, "FIXED"))
    (OUT / f"{name}.cfg").write_text(config)
    after = [stage for stage in PROGRAMS if stage > STAGE][:1]
    groups = pickle.loads((DATA / "groups.pk").read_bytes())
    # (behind the groups the converter made: what the sound's processor begins with)
    if (DATA / "bonus_window.bin").exists():
        groups[2 + len(stages.STAGES[STAGE].scenes)] = [(0x410000, (DATA / "bonus_window.bin").read_bytes())]
    big_group = max(groups) + 1     # (CONTINUE? and its seconds: main.s's big_begin)
    groups[big_group] = [(BIG_TO, (DATA / "big.bin").read_bytes())]
    image_group = big_group + 1
    for number, image in enumerate(images):
        groups[image_group + number] = [(IMAGE_TO, image)]
    defines = ["ROM_SIZE=13", f"STAGE={STAGE}", f"PACK_GROUPS={max(groups) + 1}", f"IMAGE_GROUP={image_group}", f"BIG_GROUP={big_group}", f"BIG_TO={BIG_TO}", f"SOUND_IMAGE={IMAGE_TO}", *[f"NEXT_STAGE={stage}" for stage in after],
               *[f"APART_{number}={pool.seen(place, STAGE)}" for number, (place, _) in own["apart"].items()],
               f"CELL_UNPACK={own['unpack']}"] + [
        f"{option.upper()}={values.get(option, 1)}" for option in options]
    if STAGE == 1:
        reels = re.search(r"^reel_start = \$([0-9A-F]+)", (DATA / "reels.inc").read_text(), re.M)[1]
        (DATA / "title.inc").write_text("\n".join(letters.title_words((DATA / "reels.bin").read_bytes(), int(reels, 16) - pool.seen(REELS_AT))) + "\n")
        # the pads of demo.inc begin after the select screen; those of a file, on it
        if "picked" not in options and ("demo" in options or "start_at" in options):
            defines.append(f"PICKED={values['picked']}")
    if "lives" in arguments:
        defines.append(f"START_LIVES={arguments['lives']}")
    if "bonus" in arguments:
        defines.append(f"START_BONUS={arguments['bonus']}")
    defines += ["ZOOMED=1"] * (STAGE == 2 or STAGE > 2 and stages.STAGES[STAGE].zoomed != ())
    if STAGE > 2:
        defines += [f"TITLES={len(stages.STAGES[STAGE].title)}"] + ["BOLTS=1"] * any(scene.bolt for scene in stages.STAGES[STAGE].scenes) + [
            "CYCLES=1"] * any(scene.cycle or any(len(steps) > 1 for _, _, steps in stages.STAGES[STAGE].pictures) for scene in stages.STAGES[STAGE].scenes)
    if "pads" in options:
        defines += ["DEMO=1"] * ("demo" not in options)
    defines.append(f"DEMO_SCRIPT={pool.seen(own['script'], STAGE)}")
    subprocess.run(["ca65", "-g", "-I", str(DATA), "-I", str(FIRST_DATA), "-I", str(HERE), "--bin-include-dir", str(DATA)]
                   + [part for define in defines for part in ("-D", define)]
                   + ["-o", str(OUT / f"{name}.o"), str(HERE / "main.s")], check=True)
    subprocess.run(["ld65", "-C", str(OUT / f"{name}.cfg"), "-o", str(OUT / f"{name}.bank"), "-m", str(OUT / f"{name}.map"),
                    "-Ln", str(OUT / f"{name}.lbl"), str(OUT / f"{name}.o"), *[str(TRANSLATED / f"{unit}_code.o") for unit in translate.UNITS],
                    str(DATA / "window.o")], check=True)
    # what start_fight finds in the cartridge's RAM: the arcade's window and fixed program, one behind the other, and the animations
    tables = ((OUT / f"{name}.windows").read_bytes() + (OUT / f"{name}.fixed").read_bytes()).ljust(0xA000, b"\0")
    groups[1] = [(0x406000, tables), (0x410000, (OUT / f"{name}.steps").read_bytes())] + groups[1]
    (OUT / f"{name}.groups").write_bytes(pickle.dumps(groups))


def packed(pieces):
    """{(a piece's bytes, those that are where it goes already): they packed} (pack.cpp), kept from one build to the next"""
    folder = OUT / "packed"
    folder.mkdir(exist_ok=True)
    tool, source = folder / "pack", HERE / "pack.cpp"
    if not tool.exists() or tool.stat().st_mtime < source.stat().st_mtime:
        subprocess.run(["c++", "-O2", "-std=c++20", "-o", str(tool), str(source)], check=True)
        for path in folder.glob("*.pack"):
            path.unlink()
    paths = {piece: folder / hashlib.sha256(piece[0] + (b"on" + hashlib.sha256(piece[1]).digest() if piece[1] else b"")).hexdigest()[:24] for piece in pieces}
    runs = []
    for piece, path in paths.items():
        if not path.with_suffix(".pack").exists():
            path.write_bytes(piece[0])
            path.with_suffix(".base").write_bytes(piece[1])
            runs.append((path, subprocess.Popen([str(tool), str(path)])))
    for path, run in runs:
        if run.wait():
            raise SystemExit("pack.cpp")
        path.unlink()
        path.with_suffix(".base").unlink()
    for path in paths.values():
        path.with_suffix(".pack").touch()
    # (those no build has asked for lately)
    for path in sorted(folder.glob("*.pack"), key=lambda path: -path.stat().st_mtime)[400:]:
        path.unlink()
    return {piece: path.with_suffix(".pack").read_bytes() for piece, path in paths.items()}


ATTRACT_PADS = 1700             # frames: reel.s's DEMO_SKIPS and DEMO_FRAMES are less


def demo_script(arguments):
    """The pads of --pads or --demo, or the attract mode's game's, which are the first of demo.inc's, as main.s reads them: frames, pad 1,
    pad 2. They have the last bank of the cells' room"""
    lines = Path(arguments.get("pads", HERE / "demo.inc")).read_text()
    words = [int(word.strip().replace("$", "0x"), 0) for line in re.findall(r"^\s*\.word ([^;\n]*)", lines, re.M) for word in line.split(",")]
    if not any(argument.startswith("--pads=") or argument == "--demo" for argument in sys.argv):
        frames = 0
        for at in range(0, len(words), 3):
            frames += words[at]
            if frames > ATTRACT_PADS:
                words = words[:at + 3] + [0]
                break
    script = b"".join(word.to_bytes(2, "little") for word in words)
    # (as much as a bank has: then nothing pressed)
    return script if len(script) <= 0x8000 else script[:0x7FF8 // 6 * 6] + bytes(6)


def on_bases(groups):
    """{stage: {group: [(where it goes, its bytes, what is there already, the stages that have it)]}} of the stages' groups. What all
    the stages begin with is much the same: they have the last stage's first, and unpack over it what is another"""
    found = {}
    for stage, own in groups.items():
        for group, pieces in own.items():
            whole = []
            for to, piece in pieces:                # (those one behind the other are one)
                if whole and whole[-1][0] + len(whole[-1][1]) == to and to & 0xFFFF:
                    whole[-1][1] += piece
                else:
                    whole.append([to, piece])
            found.setdefault(stage, {})[group] = [(to, piece, b"", (stage,)) for to, piece in whole]
    for group in (0, 1):
        bases = {to: piece for to, piece, *_ in found[pool.LAST][group]}
        sharing = {to: tuple(stage for stage in found if len(found[stage][group]) < 3 and any(
            to == own and len(piece) >= len(bases[to]) for own, piece, *_ in found[stage][group])) for to in bases}
        for stage in found:
            pieces = []
            for to, piece, *_ in found[stage][group]:
                over = stage in sharing.get(to, ())
                if over:
                    pieces.append((to, bases[to], b"", sharing[to]))
                if not over or stage != pool.LAST:
                    pieces.append((to, piece, bases[to] if over else b"", (stage,)))
            found[stage][group] = pieces
    # CONTINUE?, the same in all
    bigs = {stage: found[stage][max(groups[stage]) - len(sound_sets(stage))] for stage in found}
    if len({pieces[0][:2] for pieces in bigs.values()}) != 1 or any(pieces[0][0] != BIG_TO for pieces in bigs.values()):
        raise SystemExit("CONTINUE? is not the same in all the stages")
    for pieces in bigs.values():
        pieces[:] = [(*pieces[0][:2], b"", tuple(found))]
    # the instruments: a good part of them is in some stages' songs
    images = {(stage, group): pieces[0][1] for stage in found for group, pieces in found[stage].items() if pieces[0][0] == IMAGE_TO and group > max(
        number for number in groups[stage]) - len(sound_sets(stage))}
    base = next(image for (stage, _), image in images.items() if stage == IMAGE_BASE)
    for (stage, group), image in images.items():
        found[stage][group] = [(IMAGE_TO, base, b"", tuple(found))] + [(IMAGE_TO, image, base, (stage,))] * (image != base)
    # (the bonus rounds' in three, for there is no place left that has room for all of it)
    group = max(group for stage, group in images if stage == LENT_TO)
    image, part = images[LENT_TO, group], -(-len(images[LENT_TO, group]) // 48) * 16
    found[LENT_TO][group] = [(IMAGE_TO, base, b"", tuple(found))] + [(IMAGE_TO + at, image[at:at + part], base[at:at + part], (LENT_TO,)) for at in range(0, len(image), part)]
    return found


def join(room, name):
    """The cartridge: to what is in it already, the stages' programs and what they have packed"""
    groups = {stage: pickle.loads((OUT / f"{name}{part_of(stage)}.groups").read_bytes()) for stage in PROGRAMS}
    groups = on_bases(groups)
    made = packed({own[1:3] for pieces_of in groups.values() for pieces in pieces_of.values() for own in pieces})
    banks, sizes = {}, {}
    for stage in PROGRAMS:
        part = f"{name}{part_of(stage)}"
        banks[stage] = bytearray((OUT / f"{part}.bank").read_bytes())
        for unit, (place, _) in pickle.loads((OUT / f"{part}.plan").read_bytes())["units"].items():
            room.put(place, (OUT / f"{part}.{unit}").read_bytes())
    # what the programs leave of their banks is as good as any other place
    ends = {}
    for stage in PROGRAMS:
        ends[stage] = int(re.search(r"^RODATA +[0-9A-F]+ +([0-9A-F]+) ", (OUT / f"{name}{part_of(stage)}.map").read_text(), re.M)[1], 16) + 1 - 0x8000
        room.free.append([pool.program_block(stage) * pool.BLOCK + ends[stage], HEADER_AT - ends[stage]])
    print(f"the programs leave {sum(HEADER_AT - end for end in ends.values()) >> 10} KB")
    wanted = {}             # (a piece of some stages is there once)
    for stage in PROGRAMS:
        for group, pieces in groups[stage].items():
            for index, (to, piece, base, sharing) in enumerate(pieces):
                wanted.setdefault((sharing, to, made[piece, base]), []).append((stage, group, index))
    # (stage 4 has the bonus rounds besides; what its console's CPU unpacks can be in block 0, which unpack.s shows it meanwhile)
    lent = {own: own[0] == (LENT_TO,) and min(group for _, group, _ in users) > 2 for own, users in wanted.items()}
    # where each is: the largest first, and what had no place left in a try sooner in the next
    free = [list(own) for own in room.free]
    print(f"to be placed: {sum(len(own[2]) for own in wanted)} bytes, in {sum(size for _, size in free)}")
    for attempt in range(6000):
        if attempt % 150 == 0:
            weight = {}         # (from the beginning, with other chances)
        chance = random.Random(attempt)
        room.free, found = [list(own) for own in free], []
        for own in sorted(wanted, key=lambda own: -len(own[2]) * weight.get(own, 1) * (1 + (attempt > 9) * chance.random() * 0.4)):
            in_lent = lent[own] and any(place < pool.BLOCK and size >= len(own[2]) for place, size in room.free)
            try:
                place = room.take(len(own[2]), (1,) if in_lent else own[0], f"group {wanted[own][0][1]} of {own[0]}", (0,) if in_lent else None)
            except SystemExit as full:
                last = full
                weight[own] = weight.get(own, 1) + 0.25
                break
            found.append((own, in_lent, place))
        else:
            break
    else:
        raise last
    for (sharing, to, data), in_lent, place in found:
        users = wanted[sharing, to, data]
        room.put(place, data)
        for stage, group, index in users:
            sizes[stage] = sizes.get(stage, 0) + len(data) // len(sharing)
            # main.s's pack_groups: where it is, where it goes
            table = int(re.search(r"^al ([0-9A-F]+) \.pack_groups$", (OUT / f"{name}{part_of(stage)}.lbl").read_text(), re.M)[1], 16)
            at = (table & 0x7FFF) + 32 * group + 8 * index
            if index > 3:
                raise SystemExit(f"stage {stage}'s group {group}: {index + 1} pieces")
            seen = 0x80D00000 + place if in_lent else pool.seen(place, stage)
            banks[stage][at:at + 8] = seen.to_bytes(4, "little") + to.to_bytes(4, "little")
    for stage, bank in banks.items():
        if len(bank) != pool.BANK:
            raise SystemExit("a stage's bank is not as build.py has it")
        room.put(pool.program_block(stage) * pool.BLOCK, bank[:ends[stage]])
        room.put(pool.program_block(stage) * pool.BLOCK + HEADER_AT, bank[HEADER_AT:])
    print("packed, by stage: " + ", ".join(f"{size >> 10} KB" for _, size in sorted(sizes.items())) + f"; free: {room.left() >> 10} KB")
    cartridge = room.data
    cartridge[0x7FDC:0x7FE0] = b"\xFF\xFF\x00\x00"
    checksum = sum(cartridge) & 0xFFFF
    cartridge[0x7FDC:0x7FE0] = (checksum ^ 0xFFFF).to_bytes(2, "little") + checksum.to_bytes(2, "little")
    (OUT / f"{name}.sfc").write_bytes(cartridge)
    print(f"{OUT / name}.sfc: {len(cartridge) // 1024} KB, checksum {checksum:04X}")


def digest(*parts):
    return hashlib.sha256(b"".join(part if isinstance(part, bytes) else Path(part).read_bytes() for part in parts)).hexdigest()


def with_sprites():
    """The cartridge with the stages' sprites in it (pool.py): as the last build left it, when they are the same"""
    folders = {stage: data_of(stage) for stage in PROGRAMS}
    now = digest(HERE / "pool.py", HERE / "cells.py", *[folder / "frames.pk" for folder in folders.values()],
                 str((data_of(1) / "reels.bin").stat().st_size).encode())
    kept = OUT / "pool.room"
    if kept.exists():
        was, room = pickle.loads(kept.read_bytes())
        if was == now:
            return room
    room = pool.Room()
    room.reserve(REELS_AT, (data_of(1) / "reels.bin").stat().st_size)
    pool.fill(room, folders, OUT)
    kept.write_bytes(pickle.dumps((now, room)))
    return room


def convert_rest():
    """What the converter makes of the stages besides the sprites, of those for which something is new"""
    runs, sources = [], [HERE / name for name in ("convert.py", "bonus.py", "cells.py", "stages.py", "krustyland.py", "picks.py", "translate/animations.py", "translate/translate.py")]
    places = pickle.loads((OUT / "pool.pk").read_bytes())["places"]
    for stage in PROGRAMS:
        folder = data_of(stage)
        own = {key: place for key, place in places.items() if key[0] in ("character", stage)}
        now = digest(*sources, repr(sorted(own.items(), key=str)).encode(), folder / "frames.pk", folder / "made")
        stamp = folder / "rest"
        if not stamp.exists() or stamp.read_text() != now or not (folder / "groups.pk").exists():
            stamp.unlink(missing_ok=True)
            runs.append((stage, stamp, now, subprocess.Popen([sys.executable, str(HERE / "convert.py"), str(folder)],
                                                             env={**os.environ, "SNES_STAGE": str(stage)}, stdout=(folder / "rest.log").open("w"))))
    for stage, stamp, now, run in runs:
        if run.wait():
            raise SystemExit(f"stage {stage}'s data")
        stamp.write_text(now)
        print(f"stage {stage}'s " + (data_of(stage) / "rest.log").read_text().splitlines()[-1])


def part_of(stage):
    return "" if stage == 1 else f"_{stage}"


def main():
    arguments = dict(argument[2:].split("=") for argument in sys.argv[1:] if argument.startswith("--") and "=" in argument)
    options = [option.replace("-", "_") for option in ("demo", "picked", "pads", "meter", "tune", "fewer-npcs", "hold-goons", "msu1")
               if any(argument.split("=")[0] == f"--{option}" for argument in sys.argv[1:])]
    first = 4 if "bonus" in arguments else int(arguments.get("stage", "1"))
    name = "_".join(["simpsons"] + [f"bonus{arguments['bonus']}" if "bonus" in arguments else "krustyland" if first == 2 else f"stage{first}"] * (first > 1) + options)
    words = " ".join(sys.argv)
    if "--part=" in words:
        DATA.mkdir(parents=True, exist_ok=True)
        make_data() if "--sound" not in words else make_sound()
        if "--sound" in words and STAGE == 1:
            make_reels()        # (they are behind it)
        (DATA / "made").write_text(str(time.time()))
        return
    if "--link=" in words:
        if STAGE == 1 and first > 1:
            options.append("start_at")
            arguments["start-at"] = str(first)
        return link(arguments, options, name + part_of(STAGE))
    # a process a stage, for what the translator and the converter have of each is by the environment
    if "--quick" not in sys.argv or "--sound" in sys.argv:
        for stage in [int(arguments["make"])] if "make" in arguments else PROGRAMS:
            if subprocess.run([sys.executable, str(Path(__file__).resolve()), f"--part={stage}", *sys.argv[1:]]).returncode:
                raise SystemExit(f"stage {stage}'s part")
    room = with_sprites()
    convert_rest()
    room.put(REELS_AT, (data_of(1) / "reels.bin").read_bytes())
    plans, script = plan(room), demo_script(arguments)
    place = room.take(len(script), PROGRAMS, "the pads")
    room.put(place, script)
    links = []
    for stage in PROGRAMS:
        plans[stage]["unpack"] = pickle.loads((OUT / "pool.pk").read_bytes())["unpack"]
        plans[stage]["script"] = place
        (OUT / f"{name}{part_of(stage)}.plan").write_bytes(pickle.dumps(plans[stage]))
        links.append(subprocess.Popen([sys.executable, str(Path(__file__).resolve()), f"--link={stage}", *sys.argv[1:]]))
    if any([run.wait() for run in links]):
        raise SystemExit("a stage's program")
    join(room, name)
    if "msu1" in options:
        if subprocess.run([sys.executable, str(HERE / "sound/msu.py"), str(OUT / f"{name}.sfc")]).returncode:
            raise SystemExit("the MSU-1's music")


if __name__ == "__main__":
    main()
