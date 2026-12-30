"""
Name:        build.py
Description: builds the Super Nintendo port: the data from the ROM set (convert.py), the program (ca65), the cartridge

Usage: python ports/snes/build.py [--demo] [--meter] [--tune] [--no-check] [--quick] [--sound] [--fewer-npcs] [--hold-goons[=N]]
                                    [--picked=AB] [--pads=FILE]
Writes build/snes/simpsons.sfc (with --demo, simpsons_demo.sfc, whose pads are demo.inc's; with --meter, _meter.sfc, whose screen is dark from the line where a frame's work ends). --tune (_tune)
has the music alone, to compare it with the arcade's. --fewer-npcs (_fewer_npcs) leaves the stage's passers-by out and
--hold-goons (_hold_goons) keeps goons beside the screen while N, or 2, are on it: fewer sprites on a line. --no-check
leaves out the check of the translated code against the captures (translate/make.py). --quick takes the translated code
and the data as the last build left them: the console's own program alone is new; --sound makes the sound's data again too.
--picked=AB (_picked) goes straight to the stage with 1P's character A and 2P's B (0 Marge, 1 Homer, 2 Bart, 3 Lisa,
4 nobody), as --demo does; --pads=FILE (_pads) begins at the select screen with FILE's pads.
Needs build/bin/kref too.
Needs cc65's ca65 and ld65, the ROM sets in rom/ and assets/versions/simpsons2p (tools/extract_assets.py). The
cartridge image holds game data: it stays in build/, which git ignores.
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "build" / "snes"
TRANSLATED = OUT / "translated"
DATA = OUT / "data"
CODE_BANKS = 6              # the enemies' code, the arcade's fixed program, its window, the players', the scenery's and the
                            # stage's code
# the cartridge's upper 4 MB, from C0 on: 3 MB of the sounds for the players' choice, the attract mode's song and the drawn
# screens, one after the other; then what the select screen, the story and the street have in the place of the last
# megabyte of those (main.s): convert.py's, and the story's tune in its last two banks
UPPER_ROOM = 0x300000
PLAYERS_ROOM, STORY_ROOM = 0xE0000, 0x20000
REEL_SCRIPTS = (("story_untouched.txt", 1490, 2380), ("attract.txt", 3, 5201), ("one_player_lisa.txt", 3, 754))
sys.path[:0] = [str(HERE), str(HERE / "translate")]
import translate  # noqa: E402
import picks  # noqa: E402


def make_data():
    """The translated code and the converted data"""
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
    subprocess.run([sys.executable, str(HERE / "convert.py"), str(DATA)], check=True)
    subprocess.run(["ca65", "--bin-include-dir", str(TRANSLATED), "-o", str(DATA / "window.o"), str(DATA / "window.s")],
                   check=True)
    make_sound()
    make_reels()


def sounds_first():
    """What the upper 4 MB have before the drawn screens, and where those begin"""
    data = (DATA / "sound_picked.bin").read_bytes()
    data += b"\xFF" * (-len(data) % 0x10000) + (DATA / "sound_reel.bin").read_bytes()
    return data, 0xC00000 + len(data)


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
    encoder = subprocess.Popen([str(OUT / "reel"), str(HERE / "reel/scenes.txt"), f"{sounds_first()[1]:X}", str(DATA / "reels.bin"),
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
    for tool, sources in (("sound_capture", [str(HERE / "sound/capture.c")] + parts), ("sound_wave", [str(HERE / "sound/wave.c")])):
        subprocess.run(["cc", "-O2", "-w", "-DGAME_VERSIONS", "-I", str(ROOT / "runtime/include"), "-I", str(ROOT / "runtime/src"),
                        "-I", str(ROOT / "src/sound"), "-I", str(ROOT / "src"),
                        "-o", str(OUT / tool), *sources, "-lm"], check=True)
    subprocess.run([sys.executable, str(HERE / "sound/convert_sound.py"), str(DATA)], check=True)


def main():
    arguments = dict(argument[2:].split("=") for argument in sys.argv[1:] if argument.startswith("--") and "=" in argument)
    options = [option for option in ("demo", "picked", "pads", "meter", "tune", "fewer-npcs", "hold-goons")
               if any(argument.split("=")[0] == f"--{option}" for argument in sys.argv[1:])]
    values = {"hold_goons": arguments.get("hold-goons", "2"), "picked": arguments.get("picked", "21")}
    DATA.mkdir(parents=True, exist_ok=True)
    if "--quick" not in sys.argv:
        make_data()
    if "--sound" in sys.argv:
        make_sound()
        make_reels()            # (they are behind it)
    banks = int(re.search(r"DATA_BANKS = (\d+)", (DATA / "data.inc").read_text())[1])
    first = banks + 1 + (banks + 1 & 1)     # the animations' bank of 64 KB, then the code's
    total = 2
    while total < first + 2 + CODE_BANKS:
        total *= 2
    # the sound's data in the banks that are left, 64 KB each, laid in once the rest is linked
    sound = [(DATA / name).read_bytes() for name in ("sound_image.bin", "sound_rom.bin")]
    sound_at = first + 2 + CODE_BANKS
    if (sound_at << 15) + 0x10000 + len(sound[1]) > total << 15:
        raise SystemExit("the sound's data: no room in the cartridge")
    upper, reels_at = sounds_first()
    reels = {name: int(value, 16) for name, value in re.findall(r"(\w+) = \$(\w+)", (DATA / "reels.inc").read_text())}
    if reels["REELS_AT"] != reels_at or not reels["reel_story"] < reels["reel_family"] or reels["reel_story"] >= 0xDF0000:
        raise SystemExit("the drawn screens are not where the sounds leave off")
    upper += (DATA / "reels.bin").read_bytes()
    print(f"the sounds and the drawn screens: {len(upper) >> 10} KB of {UPPER_ROOM >> 10}")
    if len(upper) > UPPER_ROOM:
        raise SystemExit("no room in the cartridge")
    lines, segments, bank = [], [], 1
    while bank < total:
        name, size, start = f"ROM{bank}", 0x8000, translate.home(bank) << 16 | 0x8000
        if bank == first:
            name, size, start = "STEPS", 0x10000, 0xC00000 + 0x8000 * bank
        elif first + 2 <= bank < first + 2 + CODE_BANKS:
            name = f"CODE{bank - first - 1}"
        else:
            segments.append(f"    BANK{bank:02}: load = {name}, type = ro, optional = yes;")
        lines.append(f"    {name}: start = ${start:06X}, size = ${size:X}, type = ro, file = %O, fill = yes, fillval = $FF;")
        bank += size // 0x8000
    config = (HERE / "lorom.cfg.in").read_text().replace("@MEMORY@", "\n".join(lines)).replace(
        "@SEGMENTS@", "\n".join(segments)).replace("@WINDOW@", translate.segments(False, "CODE3")).replace(
        "@FIXED@", translate.segments(True, "CODE2"))
    (OUT / "lorom.cfg").write_text(config)
    options = [option.replace("-", "_") for option in options]
    name = "_".join(["simpsons"] + options)
    defines = [f"ROM_SIZE={5 + total.bit_length()}", f"SOUND_IMAGE={0xC00000 + (sound_at << 15)}",
               f"SOUND_ROM={0xC10000 + (sound_at << 15)}", f"SOUND_REEL={reels_at - (DATA / 'sound_reel.bin').stat().st_size}",
               "SOUND_PICKED=$C00000", f"SOUND_STORY={0xE00000 + PLAYERS_ROOM}"] + [
        f"{option.upper()}={values.get(option, 1)}" for option in options]
    # the pads of demo.inc begin after the select screen; those of a file, on it
    if "demo" in options and "picked" not in options:
        defines.append("PICKED=21")
    if "pads" in options:
        defines.append("DEMO=1")
        (DATA / "pads.inc").write_text(Path(arguments["pads"]).read_text())
    subprocess.run(["ca65", "-g", "-I", str(DATA), "-I", str(HERE), "--bin-include-dir", str(DATA)]
                   + [part for define in defines for part in ("-D", define)]
                   + ["-o", str(OUT / f"{name}.o"), str(HERE / "main.s")], check=True)
    cartridge = OUT / f"{name}.sfc"
    subprocess.run(["ld65", "-C", str(OUT / "lorom.cfg"), "-o", str(cartridge), "-m", str(OUT / f"{name}.map"),
                    "-Ln", str(OUT / f"{name}.lbl"), str(OUT / f"{name}.o"), *[str(TRANSLATED / f"{unit}_code.o") for unit in translate.UNITS],
                    str(DATA / "window.o")], check=True)
    data = bytearray(cartridge.read_bytes())
    for piece, at in zip(sound, (sound_at << 15, (sound_at << 15) + 0x10000)):
        assert set(data[at:at + len(piece)]) == {0xFF}
        data[at:at + len(piece)] = piece
    if len(data) != 0x400000 or first < 0x60:
        raise SystemExit("the cartridge's first 4 MB are not as main.s has them")
    players, story = (DATA / "upper.bin").read_bytes(), (DATA / "sound_story.bin").read_bytes()
    if len(players) > PLAYERS_ROOM or len(story) > STORY_ROOM:
        raise SystemExit("what the players' choice and the story need: no room in the cartridge")
    data += upper.ljust(UPPER_ROOM, b"\xFF") + players.ljust(PLAYERS_ROOM, b"\xFF") + story.ljust(STORY_ROOM, b"\xFF")
    data[0x7FDC:0x7FE0] = b"\xFF\xFF\x00\x00"
    checksum = sum(data) & 0xFFFF
    data[0x7FDC:0x7FE0] = (checksum ^ 0xFFFF).to_bytes(2, "little") + checksum.to_bytes(2, "little")
    cartridge.write_bytes(data)
    print(f"{cartridge}: {len(data) // 1024} KB, checksum {checksum:04X}")


if __name__ == "__main__":
    main()
