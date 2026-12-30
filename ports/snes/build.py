"""
Name:        build.py
Description: builds the Super Nintendo port: the data from the ROM set (convert.py), the program (ca65), the cartridge

Usage: python ports/snes/build.py [--demo] [--meter] [--tune] [--no-check] [--quick] [--sound] [--fewer-npcs] [--hold-goons[=N]]
Writes build/snes/simpsons.sfc (with --demo, simpsons_demo.sfc, whose pads are demo.inc's; with --meter, _meter.sfc, whose screen is dark from the line where a frame's work ends). --tune (_tune)
has the music alone, to compare it with the arcade's. --fewer-npcs (_fewer_npcs) leaves the stage's passers-by out and
--hold-goons (_hold_goons) keeps goons beside the screen while N, or 2, are on it: fewer sprites on a line. --no-check
leaves out the check of the translated code against the captures (translate/make.py). --quick takes the translated code
and the data as the last build left them: the console's own program alone is new; --sound makes the sound's data again too.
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
sys.path.insert(0, str(HERE / "translate"))
import translate  # noqa: E402


def make_data():
    """The translated code and the converted data"""
    # the arcade's code (translate/), and its RAM where the stage begins (convert.py); its palettes along the stage
    runs = [subprocess.Popen([sys.executable, str(HERE / "translate" / "make.py")]
                             + (["--no-check"] if "--no-check" in sys.argv else []))]
    for script, frames in ((HERE / "start.txt", (*range(1606, 1797), 1998)), (ROOT / "tests/controls/simpsons2p/stage1.txt", (2142, 7400, 10900))):
        runs.append(subprocess.Popen([str(ROOT / "build/bin/kref"), "--rom", str(ROOT / "rom/simpsons2p.zip"), "--script",
                                      str(script), "--frames", str(frames[-1] + 3), "--dump-dir", str(DATA)]
                                     + [part for frame in frames for part in ("--dump", str(frame))],
                                     stdout=subprocess.DEVNULL))
    if any([run.wait() for run in runs]):
        raise SystemExit("the translated code or the arcade's RAM")
    subprocess.run([sys.executable, str(HERE / "convert.py"), str(DATA)], check=True)
    subprocess.run(["ca65", "--bin-include-dir", str(TRANSLATED), "-o", str(DATA / "window.o"), str(DATA / "window.s")],
                   check=True)
    make_sound()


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
    options = [option for option in ("demo", "meter", "tune", "fewer-npcs", "hold-goons")
               if any(argument.split("=")[0] == f"--{option}" for argument in sys.argv[1:])]
    goons = next((argument.split("=")[1] for argument in sys.argv[1:] if argument.startswith("--hold-goons=")), "2")
    DATA.mkdir(parents=True, exist_ok=True)
    if "--quick" not in sys.argv:
        make_data()
    if "--sound" in sys.argv:
        make_sound()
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
    defines = [f"ROM_SIZE={5 + total.bit_length() - 1}", f"SOUND_IMAGE={0xC00000 + (sound_at << 15)}",
               f"SOUND_ROM={0xC10000 + (sound_at << 15)}"] + [
        f"{option.upper()}={goons if option == 'hold_goons' else 1}" for option in options]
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
    data[0x7FDC:0x7FE0] = b"\xFF\xFF\x00\x00"
    checksum = sum(data) & 0xFFFF
    data[0x7FDC:0x7FE0] = (checksum ^ 0xFFFF).to_bytes(2, "little") + checksum.to_bytes(2, "little")
    cartridge.write_bytes(data)
    print(f"{cartridge}: {len(data) // 1024} KB, checksum {checksum:04X}")


if __name__ == "__main__":
    main()
