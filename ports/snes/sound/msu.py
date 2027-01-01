"""
Name:        msu.py
Description: the arcade's own music for the MSU-1, for the optional cartridge of build.py --msu1

Usage: python ports/snes/sound/msu.py CARTRIDGE.sfc
Writes CARTRIDGE.msu (empty: the emulators and the flash cartridges look for it) and CARTRIDGE-N.pcm for each tune, N the arcade's
sound command: what the arcade's sound program plays alone (capture.c), in stereo, at 44,100 Hz. A song goes round where it does so
in the arcade: the period is convert_sound.py's, made exact by when its notes begin again. The files hold the game's
music: they stay in build/, which git ignores. Needs build/snes/sound_capture (build.py) and ffmpeg.
"""
from array import array
from concurrent.futures import ThreadPoolExecutor
import os
import struct
import subprocess
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ASSETS, WORK = ROOT / "assets/versions/simpsons2p", ROOT / "build/snes/msu"
CAPTURE = ROOT / "build/snes/sound_capture"
RATE = 44100
CLOCK = 3579545
LOUDER = 1.7                    # the arcade's level times this, as the effects have (convert_sound.py)
BLEND = 882                     # the samples in which a round's end goes over into its beginning
# the songs: the command, the seconds to take down, the seconds it repeats after, from where on (convert_sound.py; two of
# the bosses' get faster and faster, 8D for 5 minutes: here they do until the end of it)
SONGS = {0x81: (62, 50.6304, 2.0), 0x8F: (45, 33.338, 3.6), 0x82: (92, 52.98786, 28.8), 0x8D: (320, 16.1936, 300.0),
         0x84: (60, 24.4339, 26.0), 0xA7: (47, 38.3139, 2.0), 0xA8: (100, 87.9062, 5.0), 0x85: (60, 53.1679, 2.0), 0x8C: (45, 31.8767, 10.0),
         0x86: (62, 26.8753, 5.0), 0x8E: (68, 31.1168, 5.0), 0x93: (46, 37.1986, 2.0), 0x9B: (42, 24.8597, 10.0), 0xDD: (158, 145.0562, 5.0),
         0xDC: (140, 16.6401, 120.0), 0x99: (85, 77.9114, 5.0), 0xAA: (68, 15.5545, 50.0), 0xAC: (97, 89.4519, 5.0),
         0xA4: (80, 35.1967, 5.0), 0xA5: (205, 35.728, 161.0), 0x89: (52, 23.98, 2.0), 0x8A: (37, 16.19, 2.0)}
# (asked for with a fade; alone, they are the same)
CAPTURE_AS = {0x8F: 0xCF, 0x8D: 0xCD, 0xA8: 0xE8, 0x8C: 0xCC}
# the tunes that end, and the most they last
TUNES = {0x80: 60, 0x8B: 80, 0x91: 20, 0x92: 12, 0x94: 14, 0x95: 14, 0x96: 10, 0x97: 12, 0x98: 12, 0x9A: 20, 0x9E: 16, 0xA1: 60, 0xAB: 20, 0x83: 12, 0x7A: 12, 0x87: 11, 0x88: 10, 0xAD: 10, 0xA0: 13}


def capture(command, seconds):
    """What the arcade plays for a command, at 44,100 Hz: its samples, left and right in turns"""
    name = WORK / f"{command:02X}"
    subprocess.run([str(CAPTURE), str(ASSETS), str(seconds), f"{CAPTURE_AS.get(command, command):02X}00", f"{name}.log", f"{name}.wav", "stereo"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{name}.wav", "-af", f"aresample={RATE}:filter_size=128:cutoff=0.97",
                    "-c:a", "pcm_s16le", f"{name}_44.wav"], check=True)
    with wave.open(f"{name}_44.wav") as file:
        return array("h", file.readframes(file.getnframes()))


def exact(command, seconds, after, period):
    """The period in seconds by the notes themselves: how much later the same ones begin again, those from 'after' on; how many agree, and of how many"""
    notes, on, pitch = {}, {}, {}
    for line in open(WORK / f"{command:02X}.log"):
        kind, time, register, value = line.split()
        register, value, time = int(register, 16), int(value, 16), int(time) / CLOCK
        if (kind, register) == ("F", 0x08):
            starts = [(value & 7, value & 0x78)]
        elif (kind, register) == ("P", 0x28):
            starts = [(8 + voice, value >> voice & 1) for voice in range(4)]
        else:
            pitch[kind, register] = value
            continue
        for channel, played in starts:
            if played and not on.get(channel):
                own = pitch.get(("F", 0x28 + channel)) if channel < 8 else (pitch.get(("P", 8 * (channel - 7) + 4)), pitch.get(("P", 8 * (channel - 7) + 5)))
                notes.setdefault((channel < 8, own), []).append(time)
            on[channel] = played
    delays, looked = [], 0
    for times in notes.values():
        for time in times:
            if after <= time < after + period and time + period < seconds - 1:
                looked += 1
                delays += [other - time for other in times if abs(other - time - period) < 0.05]
    delays.sort()
    # where most are together, within 8 ms (the sound program's own steps are 4)
    most, end = (0, 0), 0
    for begin, delay in enumerate(delays):
        while end < len(delays) and delays[end] - delay < 0.008:
            end += 1
        most = max(most, (end - begin, begin))
    count, begin = most
    return sum(delays[begin:begin + count]) / count, count, looked


def make(command, cartridge):
    said = f"{command:02X} (track {command}): "
    if command in SONGS:
        seconds, period, after = SONGS[command]
        seconds += 12
        samples, start = capture(command, seconds), round(after * RATE)
        period, agree, notes = exact(command, seconds, after, period)
        end = start + round(period * RATE)
        for i in range(BLEND):
            for side in (0, 1):
                here, before = 2 * (end - BLEND + i) + side, 2 * (start - BLEND + i) + side
                samples[here] = round((samples[here] * (BLEND - i) + samples[before] * i) / BLEND)
        said += f"{end / RATE:.2f} s, again from {start / RATE:.2f} s; a round {period:.4f} s, {agree} of {notes} notes agree"
    else:
        samples = capture(command, TUNES[command])
        end = max((i for i in range(0, len(samples), 64) if abs(samples[i]) > 4 or abs(samples[i + 1]) > 4), default=0) // 2 + 2048
        end = start = min(end, len(samples) // 2)
        said += f"{end / RATE:.2f} s, once"
    samples = samples[:2 * end]
    if start == end:            # (whoever has it go round hears nothing more)
        end += RATE // 10
        samples += array("h", bytes(4 * (end - start)))
    peak = max(max(samples), -min(samples))
    louder = min(LOUDER, 32700 / peak)
    out = array("h", (round(value * louder) for value in samples))
    if sys.byteorder == "big":
        out.byteswap()
    cartridge.with_name(f"{cartridge.stem}-{command}.pcm").write_bytes(b"MSU1" + struct.pack("<I", start) + out.tobytes())
    return said + f"; at most {round(peak * louder)}" + ("" if louder == LOUDER else f" (only {louder:.2f} times)")


def main():
    cartridge = Path(sys.argv[1])
    WORK.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 2:       # one of them
        print(make(int(sys.argv[2], 16), cartridge))
        return
    commands = [*SONGS, *TUNES]
    with ThreadPoolExecutor(6) as pool:
        for said in pool.map(lambda command: subprocess.run([sys.executable, __file__, str(cartridge), f"{command:02X}"], check=True,
                                                            stdout=subprocess.PIPE, text=True).stdout, commands):
            print(said, end="")
    cartridge.with_suffix(".msu").write_bytes(b"")


if __name__ == "__main__":
    main()
