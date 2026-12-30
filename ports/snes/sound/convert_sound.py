"""
Name:        convert_sound.py
Description: the stage's sound for the Super Nintendo: what the arcade's own sound program tells its chips, for that console's

Usage: python ports/snes/sound/convert_sound.py OUT       (build.py runs it)
The game's sound board (capture.c: the decompiled sound program on the project's YM2151 and K053260) plays every command
the stage asks for, and this makes of it, in OUT:
  sound_image.bin   the audio RAM as the driver (driver.py) finds it: the driver, the instruments' table, the music's instruments
  sound_rom.bin     what the console hands over while it plays (sound.s): the two songs of the stage as notes, the short tunes
                    and the effects as samples
  sound.inc         sound.s's table of the commands, and where all of it is
The songs are notes, on eight voices: an instrument is an FM patch (or a sample of the arcade's) played by the chip itself at a few
heights and recorded, its beginning and a loop. The arcade has twelve voices: where more than eight sound, the quietest and
the echoes give way.
"""
import math
import subprocess
import sys
from array import array
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import wave

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build/snes/data"
WORK = ROOT / "build/snes/sound"
ASSETS = ROOT / "assets/versions/simpsons2p"
sys.path.insert(0, str(HERE))
import driver  # noqa: E402

CLOCK = 3579545
CHIP_RATE = CLOCK / 64
RATE = 32000                    # the console's
TICK = 0.004                    # the driver's
LOUDER = 1.7                    # the arcade's level times this is the console's
PEAK = 29000
# the songs of the stage: the command, the seconds to take down, the seconds it repeats after, from where on
SONGS = {0x8100: (62, 50.6304, 2.0), 0x8F00: (45, 33.338, 3.6)}
CAPTURE_AS = {0x8F00: 0xCF00}   # (the boss's is asked for with a fade; alone, it is the same)
# the short tunes, as samples: seconds, the rate, whether 
TUNES = {0x9500: 8.6, 0x9600: 4.4, 0x9800: 7.0, 0x9200: 7.4, 0xA100: 16}
TURNING = {}         # (the seconds it plays before what repeats)
EFFECT_RATE, TUNE_RATE = driver.EFFECT_RATE, driver.MUSIC_RATE
VOICE_GROUPS = (0x00, 0x04, 0x08, 0x0C, 0x10, 0x14, 0x18, 0x1C, 0x20, 0x24, 0x28, 0x2C)
EFFECTS = [0x0700, 0x0900, 0x0C01, 0x1600, 0x1700, 0x1800, 0x1900, 0x1A00, 0x1B00, 0x1C00, 0x1D00, 0x2200, 0x2401] + [
    0x3F00 + group + who for group in VOICE_GROUPS for who in (1, 2)] + [
    0x3901, 0x4300, 0x4400, 0x4500, 0x4600, 0x4800, 0x4A00, 0x5400, 0x6000, 0x6100, 0x6300, 0x6400, 0x6600, 0x6700, 0x6800, 0x6900, 0x6C00]
# the attract mode's: the family's song, as a sample like the tunes, and its effects. They are with its screens in the cartridge
TUNES[0x8000] = 43.4
# and the two characters' that stage 1's first pick has not: in the banks before them
EFFECTS += [0x3F00 + group + who for group in VOICE_GROUPS for who in (0, 3)] + [0x0501]
PICKED = EFFECTS[-2 * len(VOICE_GROUPS) - 1:] + [0x9200, 0x9600]        # (and two tunes, for the room)
# the story's between the select screen and the title card (story.s): its tune is with the players' choice
TUNES[0x9100] = 15
EFFECTS += [0x0101, 0x5900, 0x6F00]
STORY = (0x9100,)
REEL = (0x8000, 0x4300, 0x4400, 0x4500)
CARRIERS = {0: (3,), 1: (3,), 2: (3,), 3: (3,), 4: (2, 3), 5: (1, 2, 3), 6: (1, 2, 3), 7: (0, 1, 2, 3)}
PAN = {0: (0, 0), 1: (1, 0.25), 2: (0.25, 1), 3: (0.8, 0.8)}
SEMITONE = {0: 0, 1: 1, 2: 2, 4: 3, 5: 4, 6: 5, 8: 6, 9: 7, 10: 8, 12: 9, 13: 10, 14: 11}
# the envelope's rates, in samples a step (a step takes 1/256 off)
STEPS = (0, 2048, 1536, 1280, 1024, 768, 640, 512, 384, 320, 256, 192, 160, 128, 96, 80, 64, 48, 40, 32, 24, 20, 16, 12, 10, 8, 6,
         5, 4, 3, 2, 1)


def decay_rate(tau):
    """The envelope's rate whose time constant is the nearest to 'tau' seconds"""
    if tau > 24:
        return 0
    return min(range(1, 32), key=lambda rate: abs(math.log(256 * STEPS[rate] / RATE / tau)))


def capture(command, seconds):
    name = WORK / f"{command:04X}"
    subprocess.run([str(ROOT / "build/snes/sound_capture"), str(ASSETS), str(seconds), f"{command:04X}", f"{name}.log",
                    f"{name}.wav"], check=True)
    return name


def read_log(name):
    return [(kind, int(time), int(register, 16), int(value, 16))
            for kind, time, register, value in (line.split() for line in open(f"{name}.log"))]


def read_wav(path):
    with wave.open(str(path)) as file:
        return array("h", file.readframes(file.getnframes())), file.getframerate()


class Waves:
    """Pieces of WAVs to compress (wave.c), all at once"""
    def __init__(self):
        self.jobs = []

    def add(self, source, name, rate, start, count, peak=PEAK, grow=0.0, loop=0, fade=0):
        self.jobs.append((f"{source} {WORK / name}.brr {rate} {start} {count} {peak} {grow} {loop} {fade}\n", name))

    def run(self):
        parts = [self.jobs[index::8] for index in range(8)]

        def work(part):
            result = subprocess.run([str(ROOT / "build/snes/sound_wave")], input="".join(job for job, _ in part), text=True,
                                    capture_output=True, check=True).stdout.split("\n")
            return {name: (float(line.split()[0]), (WORK / f"{name}.brr").read_bytes()) for (_, name), line in zip(part, result)}
        done = {}
        with ThreadPoolExecutor(8) as pool:
            for result in pool.map(work, parts):
                done.update(result)
        return done


# ---- the songs' notes ----

def fm_notes(log):
    registers, on, notes = [0] * 256, {}, []
    for kind, time, register, value in log:
        if kind != "F":
            continue
        if register == 8:
            channel = value & 7
            if channel in on:
                note = on.pop(channel)
                note["off"] = time
                notes.append(note)
            if value & 0x78:
                shape = registers[0x20 + channel] & 0x3F
                levels = [registers[0x60 + channel + 8 * op] & 127 for op in range(4)]
                quiet = min(levels[op] for op in CARRIERS[shape & 7])
                patch = (shape, value >> 3 & 15) + tuple(registers[at + channel + 8 * op]
                                                         for at in (0x40, 0x80, 0xA0, 0xC0, 0xE0) for op in range(4)) + tuple(
                    levels[op] - quiet if op in CARRIERS[shape & 7] else levels[op] for op in range(4))
                key = registers[0x28 + channel]
                height = (key >> 4) * 12 + SEMITONE[key & 15] + (registers[0x30 + channel] >> 2) / 64
                left, right = PAN[registers[0x20 + channel] >> 6]
                on[channel] = dict(on=time, off=None, kind="fm", what=patch, height=height, left=left, right=right,
                                   level=10 ** (-0.75 * quiet / 20), channel=channel)
        registers[register] = value
    notes += [dict(note, off=log[-1][1]) for note in on.values()]
    return notes


def pcm_notes(log):
    registers, on, notes = [0] * 64, {}, []
    sides = {0: (0, 0), 1: (1, 0), 2: (0.9, 0.4), 3: (0.85, 0.55), 4: (0.71, 0.71), 5: (0.55, 0.85), 6: (0.4, 0.9), 7: (0, 1)}
    for kind, time, register, value in log:
        if kind != "P":
            continue
        if register == 0x28:
            for voice in range(4):
                bit = 1 << voice
                if voice in on and (not value & bit or not registers[0x28] & bit):
                    note = on.pop(voice)
                    note["off"] = min(time, note["off"])
                    notes.append(note)
                if value & bit and not registers[0x28] & bit:
                    pitch, high, low, long, a, b, c, volume = registers[8 + 8 * voice:16 + 8 * voice]
                    packed = registers[0x2A] >> voice + 4 & 1
                    length = (low | long << 8) * (2 if packed else 1)
                    rate = CLOCK / (4096 - (pitch | (high & 15) << 8))
                    left, right = sides[registers[0x2C + (voice >> 1)] >> 3 * (voice & 1) & 7]
                    if volume:
                        on[voice] = dict(on=time, off=time + int(length / rate * CLOCK), kind="pcm", height=rate,
                                         what=(a | b << 8 | c << 16, packed), length=length, left=left, right=right,
                                         level=volume / 127, channel=8 + voice)
        registers[register] = value
    return notes + list(on.values())


def song_notes(command):
    seconds, period, _ = SONGS[command]
    name = capture(CAPTURE_AS.get(command, command), seconds)
    log = read_log(name)
    notes = sorted(fm_notes(log) + pcm_notes(log), key=lambda note: note["on"])
    first = notes[0]["on"]
    for note in notes:
        note["at"] = (note["on"] - first) / CLOCK
        note["seconds"] = (note["off"] - note["on"]) / CLOCK
    return [note for note in notes if note["seconds"] > 0.004], period


# ---- the instruments ----

def fm_log(patch, height, hold):
    shape, operators, rest = patch[0], patch[1], patch[2:]
    semitone = round(height) % 12
    key = (round(height) // 12) << 4 | next(code for code, value in SEMITONE.items() if value == semitone)
    lines = [(0, 0x20, 0xC0 | shape), (0, 0x38, 0), (0, 0x28, key), (0, 0x30, 0), (0, 0x0F, 0)]
    for index, at in enumerate((0x40, 0x80, 0xA0, 0xC0, 0xE0, 0x60)):
        lines += [(0, at + 8 * op, rest[4 * index + op]) for op in range(4)]
    lines += [(CLOCK // 100, 8, operators << 3), (int(CLOCK * (0.01 + hold)), 8, 0)]
    return "".join(f"F {time} {register:02X} {value:02X}\n" for time, register, value in lines)


def play(name, lines, seconds):
    (WORK / f"{name}.in").write_text(lines)
    subprocess.run([str(ROOT / "build/snes/sound_capture"), str(ASSETS), str(seconds), "-", str(WORK / f"{name}.in"),
                    str(WORK / f"{name}.wav")], check=True)
    return read_wav(WORK / f"{name}.wav")


def loudness(samples, rate, start, end):
    piece = samples[int(start * rate):int(end * rate)]
    return math.sqrt(sum(value * value for value in piece) / max(1, len(piece))) + 1e-3


def slope(samples, rate, start, end, step=0.01):
    """The sound's decay in nepers a second from 'start' to 'end' (a line through its level's logarithm)"""
    points = []
    time = start
    while time + step <= end:
        points.append((time, math.log(loudness(samples, rate, time, time + step))))
        time += step
    middle = sum(time for time, _ in points) / len(points), sum(level for _, level in points) / len(points)
    return -sum((time - middle[0]) * (level - middle[1]) for time, level in points) / sum(
        (time - middle[0]) ** 2 for time, _ in points)


FM_WIDTH = 12                   # semitones an instrument's recording serves
FM_ATTACK = 0.085               # the seconds of its beginning, before the loop


def fm_instruments(notes, waves):
    """{patch: [(the lowest height, instrument)]}; an instrument: its name, its root's pitch, its envelope"""
    by_patch = defaultdict(list)
    for note in notes:
        by_patch[note["what"]].append(note)
    jobs = []
    for number, (patch, played) in enumerate(sorted(by_patch.items(), key=lambda item: -len(item[1]))):
        heights = Counter(round(note["height"]) for note in played)
        low, high = min(heights), max(heights)
        zones = max(1, math.ceil((high - low + 1) / (FM_WIDTH if len(played) > 300 else 20)))
        edge = low
        for zone in range(zones):
            top = low + (high - low + 1) * (zone + 1) / zones
            here = [note for note in played if edge - 0.5 <= note["height"] < top - 0.5 + (1 if zone == zones - 1 else 0)]
            if here:
                spread = sorted(note["height"] for note in here)
                root = round((spread[0] + spread[-1]) / 2)
                jobs.append((number, zone, patch, edge, root, max(note["seconds"] for note in here), len(here), here))
            edge = top

    def make(job):
        number, zone, patch, edge, root, longest, count, here = job
        name = f"fm{number}_{zone}"
        samples, rate = play(name, fm_log(patch, root, 1.2), 1.0)
        tail, _ = play(name + "_tail", fm_log(patch, root, 0.12), 0.6)
        tone = 440 * 2 ** ((root - 56) / 12)
        wanted = min(16000, max(9000, tone * 40))
        attack = min(FM_ATTACK, longest)
        decay = slope(samples, rate, 0.01 + attack * 0.5, 0.01 + attack + 0.25)
        before, after = loudness(tail, rate, 0.12, 0.13), loudness(tail, rate, 0.145, 0.155)
        release = 0.025 / max(0.05, math.log(max(1.05, before / after)))
        return name, tone, wanted, attack, decay, release
    with ThreadPoolExecutor(8) as pool:
        made = list(pool.map(make, jobs))
    instruments = defaultdict(list)
    for (number, zone, patch, edge, root, longest, count, here), (name, tone, wanted, attack, decay, release) in zip(jobs, made):
        periods = max(4, round(0.022 * tone / 2) * 2)
        loop = max(16, 16 * round(periods * wanted / tone / 16))
        rate = loop * tone / periods
        rate_step = 0 if decay < 0.06 else decay_rate(1 / decay)
        grow = 0 if rate_step == 0 else RATE / (256 * STEPS[rate_step])
        count = 16 * math.ceil(attack * rate / 16) + loop
        waves.add(WORK / f"{name}.wav", name, rate, 0.01, count, grow=grow, loop=loop)
        instruments[patch].append((edge, dict(name=name, rate=rate, root=root, tone=tone, adsr=(0x8F, 0xE0 | rate_step), loop=count - loop,
                                              release=0xA0 | decay_rate(min(0.06, max(0.008, release))), uses=len(here),
                                              count=count)))
    return instruments


def pcm_instruments(notes, waves):
    by_sample = defaultdict(list)
    for note in notes:
        by_sample[note["what"]].append(note)
    instruments = {}
    for (start, packed), played in sorted(by_sample.items()):
        if start in PCM_LEFT_OUT:
            continue
        # the arcade's samples it plays at most, as the chip itself decodes them
        used = max(min(note["length"], note["seconds"] * note["height"]) for note in played)
        name = f"pcm{start:06X}"
        highest = max(note["height"] for note in played)
        common = sorted(note["height"] for note in played)[len(played) // 2]
        length = int(max(note["length"] for note in played) / (2 if packed else 1))
        play(name, "".join(f"P 0 {register:02X} {value:02X}\n" for register, value in (
            (0x2F, 2), (0x2A, 0x10 if packed else 0), (0x2C, 4), (8, 0xC0), (9, 0x0F), (10, length & 255), (11, length >> 8), (12, start & 255),
            (13, start >> 8 & 255), (14, start >> 16), (15, 127), (0x28, 1))), used / CHIP_RATE + 0.05)
        # (one of the arcade's samples to one of the recording's, whatever its rate says)
        loop, adsr = 0, (0x8F, 0xE0)
        if start in PCM_LOOPS:
            period, turns, taken, step = PCM_LOOPS[start]
            loop = round(period * turns * step)
            count = 16 * round(taken * step / 16)
            fade = 0
            if start in PCM_DECAY:
                adsr = 0x8F, 0xE0 | PCM_DECAY[start]
        else:
            take = min(used, (PCM_LONGEST if len(played) > 20 else PCM_RARE) * common)
            step = min(1.0, (PCM_RATE if len(played) > 20 else PCM_RARE_RATE) / common)          # samples kept for one of the arcade's
            count = 16 * max(1, round(take * step / 16))
            fade = min(count, int(0.012 * common * step))
        waves.add(WORK / f"{name}.wav", name, CHIP_RATE * step, 0, count, loop=loop, fade=fade)
        instruments[start, packed] = dict(name=name, step=step, adsr=adsr, loop=count - loop if loop else None, release=0, uses=len(played),
                                          count=count, highest=highest)
    return instruments


# the samples that are held notes: the period, how many of them repeat, what comes before, the samples kept for one
PCM_LOOPS = {0x0BA2AB: (54, 16, 7000, 0.5), 0x0A0F13: (32, 16, 6000, 0.5), 0x0B44E1: (54, 16, 7000, 0.5)}
PCM_DECAY = {0x0BA2AB: 14, 0x0B44E1: 11}
PCM_LEFT_OUT = {0x0C704C, 0x0E0CA9, 0x06856C, 0x0F37E0}       # a swell of more than a second, five times in a turn; three heard once a turn
PCM_LONGEST = 0.34
PCM_RARE = 0.16
PCM_RARE_RATE = 10000
PCM_RATE = 12500


# ---- eight voices ----

def give_voices(notes, period):
    """The notes on the console's voices: a note takes a free voice, or the least important one's that sounds. The voices the
    effects take (6 and 7) are the last to be given"""
    import bisect
    starts = [note["at"] for note in notes]
    for index, note in enumerate(notes):
        note["weight"] = 20 * math.log10(max(1e-3, note["level"] * (note["left"] + note["right"]))) + (4 if note["kind"] == "pcm" else 0)
        if note["kind"] == "fm" and note["height"] < 40:
            note["weight"] += 5                      # the bass
        # an echo or a double: the same note, from a louder or an earlier voice
        for other in notes[bisect.bisect_left(starts, note["at"] - 0.1):index]:
            if other["kind"] == note["kind"] == "fm" and abs(other["height"] - note["height"]) < 0.5 and other["what"] == note["what"] and (
                    other["seconds"] + other["at"] > note["at"]):
                note["weight"] -= 7
                break
    busy, dropped = [None] * 8, 0
    for note in notes:
        order = (0, 1, 2, 3, 4, 5, 6, 7) if note["weight"] > -26 else (6, 7, 0, 1, 2, 3, 4, 5)
        free = [voice for voice in order if busy[voice] is None or busy[voice]["at"] + busy[voice]["seconds"] <= note["at"] + 0.002]
        note["cut"] = None
        if free:
            # of the free ones, one whose last note has died away
            voice = min(free, key=lambda voice: (0 if busy[voice] is None or note["at"] - busy[voice]["at"] - busy[voice]["seconds"] > 0.03 else 1,
                                                 order.index(voice)))
        else:
            voice = min(order, key=lambda voice: busy[voice]["weight"] - 6 * min(1, (note["at"] - busy[voice]["at"]) / 0.2))
            if busy[voice]["weight"] > note["weight"]:
                note["voice"] = None
                dropped += 1
                continue
            busy[voice]["cut"] = note["at"]
        note["voice"] = voice
        busy[voice] = note
    return dropped


def song_events(notes, period, after, fm, pcm, places, waves):
    """The song as the driver reads it: its beginning, then what repeats"""
    notes = [note for note in notes if note["kind"] == "fm" or note["what"] in pcm]
    dropped = give_voices(notes, period)
    events = []
    # it repeats from a place in its first turn that is the same in the second: past the longest note
    turn = round(period / TICK)
    start = next(note["at"] for note in notes if note["at"] > after) - 0.002
    begin = round(start / TICK)
    for note in notes:
        if note["voice"] is None:
            continue
        if note["kind"] == "fm":
            instrument = [found for edge, found in fm[note["what"]] if edge - 0.5 <= note["height"]][-1:] or [fm[note["what"]][0][1]]
            instrument = instrument[0]
            pitch = instrument["rate"] * 2 ** ((note["height"] - instrument["root"]) / 12) / RATE
        else:
            instrument = pcm[note["what"]]
            pitch = instrument["step"] * note["height"] / RATE
        gain = waves[instrument["name"]][0]
        scale = LOUDER * note["level"] / gain * 128
        left, right = (min(127, max(0, round(scale * side))) for side in (note["left"], note["right"]))
        if not left and not right:
            continue
        at = round(note["at"] / TICK)
        pitch = min(0x3FFF, round(pitch * 4096))
        events.append((at, 1, bytes((0x80 | note["voice"], places[instrument["name"]], pitch & 255, pitch >> 8, left, right))))
        end = note["at"] + note["seconds"]
        if note["cut"] is None:
            events.append((max(at + 1, round(end / TICK)), 0, bytes((0x40 | note["voice"], instrument["release"] or 0xBF))))
    events.sort(key=lambda event: (event[0], event[1]))

    def stream(first, last, clock):
        data = bytearray()
        for at, _, body in events:
            if first <= at < last:
                while at - clock > 250:
                    data += bytes((250, 0))
                    clock += 250
                data += bytes((at - clock,)) + body
                clock = at
        while last - clock > 250:
            data += bytes((250, 0))
            clock += 250
        data += bytes((last - clock, 0))
        if len(data) & 1:
            data += bytes((0, 0x20, 0))
        while len(data) % 48:
            data += bytes((0, 0))
        return bytes(data)
    head, body = stream(0, begin, 0), stream(begin, begin + turn, begin)
    return head, body, dropped


class Rom:
    """What the console hands over: pieces in banks of 64 KB, 65520 bytes in each, a multiple of 48 (what is handed over at once never crosses into the next)"""
    def __init__(self):
        self.data = bytearray()

    @staticmethod
    def place(offset):
        return offset // 0xFFF0 << 16 | offset % 0xFFF0

    def add(self, piece):
        """The piece's offset: place() tells where a byte of it is"""
        assert len(piece) % 48 == 0
        self.data += piece
        return len(self.data) - len(piece)

    def bytes(self):
        return (b"\xFF" * 16).join(bytes(self.data[at:at + 0xFFF0]) for at in range(0, len(self.data), 0xFFF0))


def heard(samples, rate, least=40):
    """The seconds between which something is heard"""
    step = rate // 200
    loud = [index for index in range(0, len(samples), step) if max(map(abs, samples[index:index + step]), default=0) > least]
    return (loud[0] / rate, (loud[-1] + step) / rate) if loud else None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    waves = Waves()
    songs = {command: song_notes(command) for command in SONGS}
    notes = [note for played, _ in songs.values() for note in played]
    fm = fm_instruments([note for note in notes if note["kind"] == "fm"], waves)
    pcm = pcm_instruments([note for note in notes if note["kind"] == "pcm"], waves)

    # the effects and the short tunes: recordings of what the arcade plays
    tables = {}
    for line in (ROOT / "assets/sound_data/tables.txt").read_text().split("\n\n"):
        rows = line.strip().split("\n")
        if rows[0].endswith("] table"):
            tables[rows[0][1:-7]] = [int(value, 16) for row in rows[1:] if row.startswith("u8 ") for value in row.split()[1:]]
    pieces = {}
    with ThreadPoolExecutor(8) as pool:
        names = dict(zip(EFFECTS + list(TUNES), pool.map(lambda command: capture(command, 5 if command in EFFECTS else TUNES[command] + 4),
                                                         EFFECTS + list(TUNES))))
    for command, name in names.items():
        samples, rate = read_wav(f"{name}.wav")
        between = heard(samples, rate)
        if between is None:
            continue
        start, end = between
        tune, turn = command in TUNES, 0
        high = max(map(abs, samples))
        wanted = TUNE_RATE if tune else EFFECT_RATE
        if command in TURNING:
            turn = TUNES[command]
            end = start + TURNING[command] + turn
        count = 16 * math.ceil((end - start) * wanted / 16)
        loop = 0
        if turn:
            loop = 16 * round(turn * wanted / 16)
            wanted = loop / turn
            count = loop + 16 * round(TURNING[command] * wanted / 16)
        waves.add(f"{name}.wav", f"{command:04X}", wanted, start, count, fade=0 if turn else int(wanted * 0.02))
        pieces[command] = wanted, count, loop, high
    made = waves.run()

    # the audio RAM: the driver, its tables, the instruments
    image = driver.Image()
    places = {}
    for instrument in [found for zones in fm.values() for _, found in zones] + list(pcm.values()):
        name = instrument["name"]
        places[name] = image.add_sample(made[name][1], instrument["loop"], instrument["adsr"])
    rom, reel, picked, story = Rom(), Rom(), Rom(), Rom()
    table = []
    for command, (played, period) in songs.items():
        head, body, dropped = song_events(played, period, SONGS[command][2], fm, pcm, places, made)
        head_at = rom.add(head + body)
        table.append((command, 2, 0, len(head) + len(body), head_at, len(body), 0, 0, 0))
        print(f"{command >> 8:02X}: {len(played)} notes, {dropped} left out, {len(head) + len(body)} bytes")
    for command, (rate, count, loop, high) in pieces.items():
        gain, data = made[f"{command:04X}"]
        data += bytes(-len(data) % 48)
        home = story if command in STORY else reel if command in REEL else picked if command in PICKED else rom
        number, which = command >> 8, command & 255
        if command in TUNES:
            data = bytearray(data)
            if loop:
                data[-9] &= 0xFC
            place, turn = home.add(bytes(data)), loop // 16 * 9
            kind, priority = 3, 0
        else:
            place, turn = home.add(data), 0
            if number < 0x38:
                kind, priority = 1, tables["effect_priorities"][number]
            elif number == 0x3F:
                kind, priority = 0, tables["effect_priorities_2"][which]
            else:
                kind, priority = 0, tables["effect_priorities_40"][number - 0x40]
        volume = min(127, round(LOUDER / gain * 128))
        table.append((command, kind, priority, len(data), place, turn, round(rate / RATE * 4096), volume, math.ceil(count / rate * 60)))
    (OUT / "sound_image.bin").write_bytes(image.bytes())
    (OUT / "sound_rom.bin").write_bytes(rom.bytes())
    (OUT / "sound_reel.bin").write_bytes(reel.bytes())
    (OUT / "sound_picked.bin").write_bytes(picked.bytes())
    (OUT / "sound_story.bin").write_bytes(story.bytes())
    lines = [f"SOUND_ROM_BYTES = {len(rom.bytes())}", f"SOUND_IMAGE_BYTES = {len(image.bytes())}", f"SOUND_DRIVER_AT = {driver.START}", f"SOUND_SAMPLES_AT = {driver.SAMPLES}",
             f"SOUND_DRIVER_BYTES = {image.program_bytes}", "sound_table:",
             "; the command, its kind and priority, its pieces of 48 bytes, where it is, where it goes on (pieces of the turn, 0: it ends), pitch, volume, frames"]
    for command, kind, priority, size, offset, turn, pitch, volume, frames in sorted(table, key=lambda row: row[1]):
        base = "SOUND_STORY" if command in STORY else "SOUND_REEL" if command in REEL else "SOUND_PICKED" if command in PICKED else "SOUND_ROM"
        place, again = rom.place(offset), rom.place(offset + size - turn)
        lines.append(f"    .word ${command >> 8 | (command & 255) << 8:04X}, ${priority << 8 | kind:04X}, {size // 48}, ${place & 0xFFFF:04X}, "
                     f".loword(^{base} + {place >> 16}), ${again & 0xFFFF:04X}, .loword(^{base} + {again >> 16}), {turn // 48}, "
                     f"${pitch:04X}, {volume}, {min(frames, 32767)}")
    # each command's row (from 1, 0 none), and each of the group 3F's
    rows = {command: number for number, (command, *_) in enumerate(sorted(table, key=lambda row: row[1]), 1)}
    for name, numbers in (("sound_by_command", [next((rows[command] for command in rows if command >> 8 == number != 0x3F), 0) for number in range(256)]),
                          ("sound_by_which", [rows.get(0x3F00 | which, 0) for which in range(64)])):
        lines += [f"{name}:"] + ["    .byte " + ", ".join(map(str, numbers[at:at + 32])) for at in range(0, len(numbers), 32)]
    (OUT / "sound.inc").write_text("\n".join(lines) + "\n")
    print(f"sound: {len(image.bytes())} bytes of audio RAM, {len(rom.data) // 1024} KB handed over, {len(reel.data) // 1024} KB with the attract mode, {len(picked.data) // 1024} KB of Marge's and Lisa's")
    for instrument in sorted([found for zones in fm.values() for _, found in zones] + list(pcm.values()), key=lambda one: -len(made[one["name"]][1])):
        print(f"  {instrument['name']}: {len(made[instrument['name']][1])} bytes, {instrument['uses']} notes, {instrument}")


if __name__ == "__main__":
    main()
