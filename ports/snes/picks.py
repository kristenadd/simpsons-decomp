"""
Name:        picks.py
Description: the arcade's RAM where stage 1 begins, for every pick of characters the select screen allows

Each is a game of the arcade's own (kref): the two seats' pads choose the characters, the story is skipped. The files,
in build/snes/data/picks/AB (A the first seat's character, B the second's: 0 Marge, 1 Homer, 2 Bart, 3 Lisa, 4 nobody),
hold the game's data. build.py runs it, convert.py reads them.
"""
import subprocess
from concurrent.futures import ThreadPoolExecutor

NOBODY = 4
PICKS = [(one, two) for one in range(5) for two in range(5) if one != two]
OPENING, HUD = 1796, 1998       # the frames where stage 1's opening has just begun, and with the status bars
KRUSTYLAND_STEP, KRUSTYLAND = 4, 2696   # with stage 2: its step, and where its opening has begun, once the game has been sent there and its title shown
GLOW = 100                      # the frames kept after a pick, of one that plays alone


def pads(pick):
    """The script of a pick, and the frame of each seat's choice"""
    seats = [seat for seat in (0, 1) if pick[seat] != NOBODY]
    lines = [f"{700 + 10 * seat} press coin{seat + 1}" for seat in seats]
    lines += [f"{760 + 10 * seat} press start{seat + 1}" for seat in seats]
    # where the arcade puts their hands at first: Marge, then Homer; the second player alone, Lisa
    begin = (0, 1) if len(seats) == 2 else (0, NOBODY) if seats == [0] else (NOBODY, 3)
    queue, seen = [(begin, ())], {begin}
    while queue[0][0] != pick:
        state, moves = queue.pop(0)
        for seat in seats:
            for way, step in (("right", 1), ("left", 3)):
                to = (state[seat] + step) % 4
                while to == state[1 - seat]:
                    to = (to + step) % 4
                new = (to, state[1]) if seat == 0 else (state[0], to)
                if new not in seen:
                    seen.add(new)
                    queue.append((new, moves + (f"{way}{seat + 1}",)))
    at = 800
    for move in queue[0][1]:
        lines.append(f"{at} press {move} 6")
        at += 16
    lines += [f"{at + 10 * seat} press attack{seat + 1} 6" for seat in seats]
    return lines + [f"1600 press attack{seat + 1} 8" for seat in seats], at + 10 * seats[0]


def capture(kref, rom, out, stage=1, sent=None):
    """sent: (the arcade's step of the game to send it to, the frame where that has begun), for the stages after the first"""
    to, begun = sent or (KRUSTYLAND_STEP, KRUSTYLAND)

    def run(pick):
        own = out / f"{pick[0]}{pick[1]}"
        own.mkdir(parents=True, exist_ok=True)
        lines, chosen = pads(pick)
        if stage > 1:           # (as stage2.txt: the step that follows stage 1)
            lines += [f"2500 poke {place} 00" for place in (4804, 4805, 4806)] + [f"2500 poke 4803 {to:02X}"]
        (own / "pads.txt").write_text("\n".join(lines) + "\n")
        frames = [OPENING, HUD] + (list(range(chosen, chosen + GLOW)) if pick[1] == NOBODY else [])
        if stage > 1:
            frames.append(begun)
        subprocess.run([str(kref), "--rom", str(rom), "--script", str(own / "pads.txt"), "--frames", str(max(frames) + 3), "--dump-dir", str(own)]
                       + [part for frame in frames for part in ("--dump", str(frame))], stdout=subprocess.DEVNULL, check=True)
        ram = (own / f"{begun if stage > 1 else OPENING}_work_ram.bin").read_bytes()
        seats = tuple(next((who for who in range(4) if ram[0xA3A + who] == seat), NOBODY) for seat in (0, 1))
        if seats != pick or ram[0x803] != (to if stage > 1 else 2):
            raise SystemExit(f"the pick {pick}: the arcade begins with {seats}")
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(run, PICKS))
