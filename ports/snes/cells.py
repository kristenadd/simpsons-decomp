"""
Name:        cells.py
Description: the sprites' cells, packed: each is unpacked by itself, by the SA-1 (or the console) when a frame needs it

A cell is 64 words, in 16 groups of 4. A group is a byte that says what its words are, one of PATTERNS, then the bytes these
need. The unpacker is unrolled: each pattern is a routine of its own, made here (the cartridge has it beside the cells).
A cell's number is its table, the high byte, and its place in that: a table has 256 places of cells of one bank.
"""
# a word is: S the one before it, 0 zero, F $FFFF, B a byte twice, I a byte and its inverse, b a low byte alone, h a high byte
# alone, H the one before with a new high byte, L with a new low byte, W two bytes. The 256 that pack the eight stages' best
KINDS = {
    "S": (0, lambda word, last: word == last), "0": (0, lambda word, last: word == 0), "F": (0, lambda word, last: word == 0xFFFF),
    "B": (1, lambda word, last: word & 0xFF == word >> 8), "I": (1, lambda word, last: word & 0xFF ^ 0xFF == word >> 8),
    "b": (1, lambda word, last: word < 0x100), "h": (1, lambda word, last: word & 0xFF == 0),
    "H": (1, lambda word, last: (word ^ last) & 0xFF == 0), "L": (1, lambda word, last: (word ^ last) & 0xFF00 == 0),
    "W": (2, lambda word, last: True)}
PATTERNS = """
    WWWW 0SSS WHHH BBBB bbbb WSSS hhhh WSWW WWWS SSSS SSSW IIII W0SS WWSW hShh HWWW BSBB WLLL FSSS SSWW hhhS ISSS WWWh
    LLLS BBBS WWSS SWWW WSSW bSbb 0SSh WWB0 SSWS WSWS 0SSB hhWW SHHH WWWB SWSS WWhh SBBB WWWL h0SS B0SS WWWH 0Shh BB0S
    hhSh hh0S hhhW SLLL 0SBB WWII 0SSb WLWW BBWW IIWW BBSB hhSS IIIS SWSW hSSh Whhh WW0S hSSS bbSb WBBB hShS bb0S SShS
    BSSS 0hWW BSSB WFSS ISII Wbbb bbbW b0SS SWWS 0Sbb hhh0 BBB0 0ShW BSBS WHWW bSSS SSSh bSSb WIII bbSS IIIW BBBW bSbS
    FSLL WWBB BBSS WWh0 WWFS SHSS WWHW ShSh SSBS SBB0 WWbb LLWW LLLL LWWW S0SS ShhS SSHH IISS SBSS 0SBW bbb0 SLWW SSSL
    WHSS WWHH 0hhh WWLW 0BWW Wh0S WWHS WWLL FSSB SSLS BWWW ISSI SLSL HHHH WSSL BBFS hWWS WSWh WSSH BFSS WHHW SBSB SLSS
    SB0S SHWW WLSS hS0S 0BBB IISI IWWW SSBB WB0S BS0S SSLW Sh0S 0bbb SSLL HSWW SS0S LLBB SSh0 SLLS WLLW SSB0 SWhh WWLS
    WWWI WhSh WHSW WSLW BSB0 WSHW WhhS SIII hSh0 SSS0 hShW hhSW WWWb SBBS ISIS SSSI WHWS WIIS BBBF WBB0 WSLL WWSH bbWW
    Sb0S WSLS SHH0 SSSB WWWF WSHS WLSL SWWB bbbS SHHW WLWS WHHS WHWH ISIW Wb0S BBS0 WWSL bSbW bS0S hhII SSHW hWWh WWb0
    FLLL 0ShS WSHH WHSH WSWB WLLS WIIW hhS0 SSII HWSW hWWW WSW0 hSS0 hhBB WWW0 BBhh WLSW WbSb SHSW WSWH SSb0 FSBB WWhS
    hhWh 0SBS WSWL SLLW SSSH Sbb0 WbbS bSb0 hSSW h0Sh WLWL hWhh FBBB 0hhS hhbb SSSF FSSL IIhh WWbS FISS HHWW 0hWS bSSH
    SFSS WBSB 0SBF
""".split()
# and by the arcade's palette: what each of its pens is in the cells, that they pack better. sprites.s has the colours in this order.
# The palettes that are always there (stages.py's SHARED_PALETTES) are as they were, and so are no pen and the shadow
PENS = [bytes(int(pen, 16) for pen in pens) for pens in """
    0123456789ABCDEF 08E59B3C1D2746AF 0462A5EC8791D3BF 0A27495B368CD1EF 0D21C47B6AE5398F 0D5247B361C9EA8F 03729B46A51CED8F 018245DCE39B6A7F
    0123456789ABCDEF 04C6795A3E2DB18F 0895EA1B43D6C72F 04C2715EA3B9D68F 04C87ED3B69251AF 0D1427B3A9C8E65F 0913584EB72DAC6F 021D9EA54B678C3F
""".split()]
BANK = 0x8000
UNPACK_AT = 0x8000              # the unpacker's place in the first bank of the cells (main.s's CELL_UNPACK)
PAGE = 0x90                     # its variables in the direct page: the cell's place, 4 bytes, where it goes, the last word
SOURCE, TO, LAST = PAGE, PAGE + 4, PAGE + 6
WORDS = 64


def possible(word, last):
    return frozenset(kind for kind, (_, fits) in KINDS.items() if fits(word, last))


class Packer:
    """The cells' packed bytes"""

    def __init__(self):
        self.kinds, self.best = {}, {}
        self.costs = [sum(KINDS[kind][0] for kind in pattern) for pattern in PATTERNS]
        self.order = sorted(range(len(PATTERNS)), key=lambda number: self.costs[number])

    def pack(self, cell):
        out, last = bytearray(), 0
        values = [cell[at] | cell[at + 1] << 8 for at in range(0, 2 * WORDS, 2)]
        for at in range(0, WORDS, 4):
            group = values[at:at + 4]
            before = [last] + group[:3]
            key = tuple(self.kinds.get(pair) or self.kinds.setdefault(pair, possible(*pair)) for pair in zip(group, before))
            number = self.best.get(key)
            if number is None:
                number = self.best[key] = next(number for number in self.order
                                               if all(kind in fits for kind, fits in zip(PATTERNS[number], key)))
            out.append(number)
            for kind, word in zip(PATTERNS[number], group):
                if kind in "BIbL":
                    out.append(word & 0xFF)
                elif kind in "hH":
                    out.append(word >> 8)
                elif kind == "W":
                    out += word.to_bytes(2, "little")
            last = group[3]
        return bytes(out)


def unpack(data):
    """A cell again, as the console's code has it"""
    words, at = [0], 0
    for _ in range(0, WORDS, 4):
        pattern = PATTERNS[data[at]]
        at += 1
        for kind in pattern:
            size, last = KINDS[kind][0], words[-1]
            value = int.from_bytes(data[at:at + size], "little")
            at += size
            words.append({"S": last, "0": 0, "F": 0xFFFF, "B": value * 0x101, "I": value | (value ^ 0xFF) << 8, "b": value, "h": value << 8,
                          "H": last & 0xFF | value << 8, "L": last & 0xFF00 | value, "W": value}[kind])
    return b"".join(word.to_bytes(2, "little") for word in words[1:])


def routine(pattern):
    """A pattern's: Y the cell's next byte, the last word at LAST; it leaves the fourth word in A, and the carry clear"""
    code = bytearray((0xA6, TO))                                    # ldx <TO
    read, low, high = bytes((0xB7, SOURCE)), b"\xE2\x20", b"\xC2\x20"     # lda [SOURCE],y; sep #$20; rep #$20
    if pattern[0] in "SHL":
        code += bytes((0xA5, LAST))
    for index, kind in enumerate(pattern):
        if kind == "0" and index < 3 and pattern[index + 1] not in "SHL":
            code += bytes((0x9E, 2 * index, 0))                     # stz a:2 * index,x
            continue
        code += {"S": b"", "0": b"\xA9\0\0", "F": b"\xA9\xFF\xFF", "W": read + b"\xC8\xC8", "b": read + b"\xC8\x29\xFF\0",
                 "h": read + b"\xC8\x29\xFF\0\xEB", "L": low + read + high + b"\xC8", "H": b"\xEB" + low + read + high + b"\xEB\xC8",
                 "B": low + read + b"\xEB" + read + high + b"\xC8", "I": low + read + b"\x49\xFF\xEB" + read + high + b"\xC8"}[kind]
        code += bytes((0x9D, 2 * index, 0))                         # sta a:2 * index,x
    return bytes(code + b"\x60")


def unpacker(tables):
    """The unpacker, for UNPACK_AT. A the cell's number, X where it goes, the data bank's; the direct page has PAGE; 16 bits.
    It is called by jsl. tables: [(bank, place)] of the cells' tables"""
    code, fixes = bytearray(), []

    def far(opcode, table):                                         # (the tables come behind the code)
        code.extend((opcode, 0, 0, bank))
        fixes.append((len(code) - 3, table))
    bank = 0                                                        # (its own: PROGRAM_BANK, written by lay_out)
    code += bytes((0x85, LAST, 0x8A, 0x38, 0xE9, 8, 0, 0x85, TO))   # sta <LAST; txa; sec; sbc #8; sta <TO
    code += bytes((0xA5, LAST, 0xEB, 0x29, 0xFF, 0, 0x0A, 0xAA))    # lda <LAST; xba; and #$FF; asl; tax
    far(0xBF, "banks")                                              # lda f:banks,x
    code += bytes((0x85, SOURCE + 2))
    far(0xBF, "places")
    code += bytes((0x85, SOURCE, 0xA5, LAST, 0x29, 0xFF, 0, 0x0A, 0xA8, 0xB7, SOURCE, 0x85, SOURCE))    # ... asl; tay; lda [SOURCE],y; sta <SOURCE
    code += b"\xA0\0\0\xA9\0\0"                                   # ldy #0; lda #0
    for group in range(WORDS // 4):
        # sta <LAST; lda <TO; adc #8, or the cell's lower half; sta <TO; lda [SOURCE],y; iny; and #$FF; asl; tax; jsr (routines,x)
        code += bytes((0x85, LAST, 0xA5, TO, 0x69, 0xC8 if group == 8 else 8, 0, 0x85, TO, 0xB7, SOURCE, 0xC8, 0x29, 0xFF, 0, 0x0A, 0xAA, 0xFC, 0, 0))
        fixes.append((len(code) - 2, "routines"))
    code += b"\x6B"
    starts = []
    for pattern in PATTERNS:
        starts.append(UNPACK_AT + len(code))
        code += routine(pattern)
    at = {}
    for name, values in (("routines", starts), ("banks", [bank for bank, _ in tables]), ("places", [place for _, place in tables])):
        at[name] = UNPACK_AT + len(code)
        code += b"".join(value.to_bytes(2, "little") for value in values)
    for place, name in fixes:
        code[place:place + 2] = at[name].to_bytes(2, "little")
    return code, [place + 2 for place, name in fixes if name != "routines"]


def pack(cells):
    packer = Packer()
    return [packer.pack(cell) for cell in cells]


def lay_out(packed, homes):
    """The packed cells in banks of 32 KB, homes' as the programs see them: (their bytes, [each cell's number])"""
    size = len(unpacker([(0, 0)] * 256)[0])
    banks, tables, numbers = [bytearray(size)], [], []
    at = 0
    while at < len(packed):
        # a table, as many cells as the bank has room for
        room, count = BANK - len(banks[-1]), 0
        while at + count < len(packed) and count < 256 and room >= 2 + len(packed[at + count]):
            room -= 2 + len(packed[at + count])
            count += 1
        if not count or count < min(16, len(packed) - at):
            banks.append(bytearray())
            continue
        bank, place = homes[len(banks) - 1], UNPACK_AT + len(banks[-1])
        places, data = bytearray(), bytearray()
        for index in range(count):
            places += (place + 2 * count + len(data)).to_bytes(2, "little")
            data += packed[at + index]
            numbers.append(len(tables) << 8 | index)
        banks[-1] += places + data
        tables.append((bank, place))
        at += count
    if len(tables) > 256 or len(banks) > len(homes):
        raise SystemExit(f"the sprites' cells: {len(tables)} tables of 256, {len(banks)} banks of {len(homes)}")
    code, own = unpacker(tables + [(0, 0)] * (256 - len(tables)))
    for place in own:
        code[place] = homes[0]
    banks[0][:size] = code
    return b"".join(bytes(bank).ljust(BANK, b"\xFF") for bank in banks), numbers
