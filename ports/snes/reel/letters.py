"""
Name:        letters.py
Description: the title screen's letters: what build.py's reels.bin leaves in the video RAM has the copyright lines, whose
             letters the words that come and go on it (reel.s: PRESS START, INSERT COIN, CREDIT) are made of
"""
TEXT = 0x7000                   # the third layer's map (reel.s's REEL_TEXT)
DIGIT = 508                     # the tile for the credits' number, which the screen leaves free
LINES = {17: (5, "THE SIMPSONS"), 18: (8, "CENTURY FOX FILM CORP"), 19: (7, "ALL RIGHTS RESERVED")}
RED, WHITE = 0x3000, 0x2800     # palette 4, reel.s's own, and the lines'


def word(data, at):
    return data[at] | data[at + 1] << 8


def play(data, x):
    """The video RAM after the reel at x (reel.cpp has the format)"""
    ring, video = bytearray(0x10000), bytearray(0x10000)
    to, record = 0x4000, 0x4000
    while (size := word(data, x)) != 0:
        x += 2
        while True:
            token = data[x]
            x += 1
            if token & 0x80:
                count, source = (token & 0x7F) + 3, word(data, x)
                x += 2
                for at in range(count):
                    ring[to + at & 0xFFFF] = ring[source + at & 0xFFFF]
            elif token == 0x7F:
                then = data[x]
                x += 1
                if then == 0:
                    break
                if then == 1:
                    x = (x & ~0xFFFF) + 0x10000
                else:
                    to = 0x4000
                continue
            else:
                count = token + 1
                ring[to:to + count] = data[x:x + count]
                x += count
            to += count
        to = 0x4000 if to & 0xFFFF == 0 else to
        head, following = word(ring, record), word(ring, record + 14)
        if head & 0x2000:
            break
        if not head & 0x1000:
            for copy in range(word(ring, record + 16)):
                at = record + 18 + 8 * copy
                place, source, size = word(ring, at), word(ring, at + 2), word(ring, at + 6)
                step = 32 if ring[at + 5] & 3 == 1 else 1
                for part in range(0, size, 2):
                    there = 2 * (place + step * (part // 2) & 0x7FFF)
                    video[there:there + 2] = bytes((ring[source + part & 0xFFFF], ring[source + part + 1 & 0xFFFF]))
        record = following
    return video


def title_words(data, at):
    """title.inc's lines"""
    video, letters = play(data, at), {}
    cells = [[word(video, 2 * (TEXT + 32 * row + column)) for column in range(32)] for row in range(32)]
    blank = cells[16][0]
    for row, (column, text) in LINES.items():
        for letter, cell in zip(text, cells[row][column:]):
            if letters.setdefault(letter, cell & 0x3FF) != cell & 0x3FF:
                raise SystemExit(f"the title screen's {letter} is not where letters.py looks")
    if letters[" "] != blank & 0x3FF or max(cell & 0x3FF for row in cells for cell in row) >= DIGIT:
        raise SystemExit("the title screen's letters")
    if any(cell != blank for cell in cells[15] + cells[27][:10]):
        raise SystemExit("the title screen has no room for its words")
    lines = [f"TITLE_BLANK = ${blank:04X}", f"TITLE_DIGIT = {DIGIT}"]
    for name, text, palette in (("title_press", "PRESS START", RED), ("title_insert", "INSERT COIN", RED), ("title_credit", "CREDIT ", WHITE)):
        lines.append(f"{name}: .word " + ", ".join(f"${palette | letters[letter]:04X}" if letter != " " else "TITLE_BLANK" for letter in text))
    return [*lines, f"    .word ${WHITE | DIGIT:04X}"]
