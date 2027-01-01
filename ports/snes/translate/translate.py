"""
Name:        translate.py
Description: translates routines of the 053248's program into 65816 assembly (ca65) for the Super Nintendo

Usage: python ports/snes/translate/translate.py UNIT OUT_FILE [--set SET]
       UNIT: enemies or players: UNIT.txt has the routines to translate, a name of symbols.txt a line, and UNIT.s what
       is written by hand (as by_hand.s, which every unit has). Each is translated whole; a jump or
       call to one that is not there goes to a trap that keeps the arcade's place (translated_trap)

The memory: the arcade's RAM (4000-5FFF) is at 7E4000 and its fixed program (8000-FFFF) copied to 7E8000, with the
window's bank at 7E6000, so its 16-bit pointers stay as they are, words high byte first. The tables of code addresses
are written with this console's. Its direct page (48xx) is this one's (ARCADE_PAGE); 18xx, which it keeps in the tile
RAM, is at 3Fxx (2700 on is where its sprite records are: none here).

The registers: X is X, Y is U, S is S (a return address is 2 bytes on both); the 053248's Y is in memory. A and B are the
accumulator's halves in either order, 'high' and 'low' of the state: a word read raw from the arcade's memory is A in the
low half, and it is turned only when something needs it as a number. A state follows the code: the accumulator's width, its
order, what the processor's flags stand for, the carry's sense (the 65816's is the opposite after a subtraction), what the
stack holds. Where ways meet, the later one is made to fit. What is live says what need not be kept.
Entered with 8 bits, A high and B low (what a table calls), or with A low where A alone is passed.
"""
import bisect
import dataclasses
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ALL = frozenset("ABXYUZNCV")
FLAGS = frozenset("ZNCV")
REGISTERS = frozenset("XYU")
SIGNED = {"GE", "LT", "GT", "LE"}
NEGATED = {"EQ": "NE", "NE": "EQ", "CS": "CC", "CC": "CS", "MI": "PL", "PL": "MI", "HI": "LS", "LS": "HI", "GE": "LT",
           "LT": "GE", "GT": "LE", "LE": "GT", "VS": "VC", "VC": "VS"}
CONDITION_USES = {"EQ": "Z", "NE": "Z", "CS": "C", "CC": "C", "MI": "N", "PL": "N", "HI": "CZ", "LS": "CZ", "GE": "NV",
                  "LT": "NV", "GT": "NZV", "LE": "NZV", "VS": "V", "VC": "V"}
# free bytes of the arcade's direct page: no instruction of the program names them
POINTER, KEEP, KEEP_2, HOME_Y, KEEP_D, JUMP = 0x2A, 0x2C, 0x2E, 0x30, 0x32, 0x34


# the jumps through a table to a routine that returns flags for the one that jumps: where it can go
TABLE_JUMPS = {0x07C78A: (0x07C78C, 0x07C798),       # check_enemy_limit: hold_scroll_over_enemy_limit, compare_enemy_limit
               0x020900: (0x020902, 0x02090A),       # bonus_pan
               0x020CA5: (0x020CA7, 0x020DA1, 0x020E3A, 0x020CB6, 0x020CD9, 0x020CEA, 0x020D0C, 0x020D38, 0x020D66),     # bonus_2_player
               0x020F24: (0x020F26, 0x020F61, 0x020F69, 0x020F7B, 0x020F8D, 0x020F9F, 0x020FAE, 0x020FF9)}       # bonus_results

# after these the carry is clear, though they do not set it: a table's handlers have the one of the ASLA that found them
# there. wrestler_blink_out's ANDA, for its RORA; remove_off_screen's first LDA, when it finds the object gone
# krusty_balloon_throw_spread's SEX, for its ROLB: the ASLA before the table's jump again
CARRY_CLEAR = {0x0213B8, 0x07CE44, 0x026A58}


class Unsupported(Exception):
    pass


def parts(instruction):
    """(core, register): LDA is (ld, A), CLRD (clr, D), NEGW (neg, W), SEX (sex, '')"""
    name = instruction.mnemonic
    if instruction.condition is not None or name in ("sex", "mul", "div", "tfr", "exg", "setln", "nop", "abx", "daa", "bsr", "bmove",
                                                     "lbsr", "jsr", "jmp", "bra", "lbra", "rts", "rti", "lmul", "dbjnz", "dxjnz", "bset"):
        return name, ""
    if name.startswith(("push", "pul")):
        return name, ""
    if name.startswith("lea"):
        return "lea", name[3].upper()
    if name.endswith("di"):
        return name[:-2], "D"
    if name in ("inc", "dec", "clr", "neg", "com", "asl", "lsr", "asr", "rol", "ror", "tst"):
        return name, "M"
    if name.endswith("w"):
        return name[:-1], "W"
    return name[:-1], name[-1].upper()


def halves(register):
    return {"A": "A", "B": "B", "D": "AB"}.get(register, register if register in ("X", "Y", "U") else "")


def operand_uses(operand):
    if operand.mode != "indexed":
        return set()
    used = set()
    if operand.reg in ("X", "Y", "U"):
        used.add(operand.reg)
    if operand.kind == "accumulator":
        used |= set(halves(operand.accumulator))
    return used


def uses_and_defines(instruction):
    """(registers and flags it needs, those it always sets), calls and returns left out"""
    core, register = parts(instruction)
    used, set_ = set(), set()
    for operand in instruction.operands:
        used |= operand_uses(operand)
        if operand.mode == "indexed" and operand.kind.startswith(("postinc", "predec")) and operand.reg in REGISTERS:
            pass
    if instruction.condition is not None:
        return used | set(CONDITION_USES[instruction.condition.upper()]), set_
    own = set(halves(register))
    if core == "ld":
        return used, own | set("ZNV")
    if core == "st":
        return used | own, set("ZNV")
    if core in ("add", "sub", "cmp"):
        return used | own, (own if core != "cmp" else set()) | FLAGS
    if core in ("adc", "sbc"):
        return used | own | {"C"}, own | FLAGS
    if core in ("and", "or", "eor"):
        return used | own, own | set("ZNV")
    if core == "bit":
        return used | own, set("ZNV")
    if core == "lea":
        return used, own | ({"Z"} if register in "XY" else set())
    if core in ("push" + "s", "pushu"):
        for name in instruction.operands[0].registers:
            used |= set(halves(name))
        return used, set_
    if core in ("puls", "pulls"):
        for name in instruction.operands[0].registers:
            set_ |= set(halves(name)) | (FLAGS if name == "CC" else set())
        return used, set_
    if core == "tfr":
        operand = instruction.operands[0]
        return used | set(halves(operand.source)), set(halves(operand.destination))
    if core == "exg" and instruction.operands[0].source + instruction.operands[0].destination in ("AB", "BA"):
        return used | set("AB"), set("AB")
    if core == "bmove":
        return used | set("XYU"), set("XYU")
    if core in ("dbjnz", "dxjnz"):
        own = set(core[1].upper())
        return used | own, own | set("ZNV")
    if core == "lmul":
        return used | set("XY"), set("XYZC")
    if core == "daa":
        return used | set("AC"), set("AZNC")
    if core == "sex":
        return used | {"B"}, set("AZN")
    if core == "mul":
        return used | set("AB"), set("ABZC")
    if core == "div":
        return used | set("XB"), set("XBZC")
    if core == "clr":
        return used, own | FLAGS
    if core in ("inc", "dec"):
        return used | own, own | set("ZNV")
    if core == "tst":
        return used | own, set("ZNV")
    if core == "com":
        return used | own, own | FLAGS
    if core == "neg":
        return used | own, own | FLAGS
    if core == "abs":
        return used | own, own | FLAGS
    if core in ("asl",):
        return used | own, own | FLAGS
    if core in ("lsr", "asr"):
        return used | own, own | set("ZNC")
    if core in ("rol", "ror"):
        return used | own | {"C"}, own | set("ZNC")
    if core == "bset":
        return used | set("AXU") | set("B" if instruction.mnemonic.endswith("w") else ""), set("XU")
    if core in ("setln", "bra", "lbra", "jmp", "jsr", "bsr", "lbsr", "rts", "nop"):
        return used, set_
    raise Unsupported(instruction.text)


class Program:
    """The routines to translate, their flow and what is live in them"""

    def __init__(self, image, analysis, names, wanted, units=()):
        self.units = units      # (each unit's names)
        self.image, self.analysis, self.names = image, analysis, names
        starts = self.starts = sorted(names)
        by_name = {name: place for place, name in names.items()}
        self.places = []
        for name in wanted:
            start = by_name[name]
            following = starts.index(start) + 1
            end = starts[following] if following < len(starts) else len(image)
            self.places += [place for place in analysis.instructions if start <= place < end]
        self.places = sorted(set(self.places))
        self.inside = set(self.places)
        self.code = {place: analysis.instructions[place] for place in self.places}
        self.table_entries = set(analysis.data_words.values())
        self.entries = {by_name[name] for name in wanted} & self.inside
        self.calls = {}
        for place in self.places:
            if self.code[place].flow == "call" and self.code[place].target is not None:
                target = self.target(place)
                self.calls[place] = target
                if target in self.inside:
                    self.entries.add(target)
        self.entries |= self.table_entries & self.inside
        # (a jump or a branch to another routine, or going on into it, may cross from a unit to another: far_NAME)
        for place in self.places:
            code = self.code[place]
            if code.flow in ("branch", "jump") and code.target is not None and \
                    (self.target(place) in names or self.crosses(place, self.target(place))):
                self.entries |= {self.target(place)} & self.inside
            if code.flow in ("normal", "branch", "call") and place + code.length in names:
                self.entries |= {place + code.length} & self.inside
        # (what a name's code is followed by, up to the next name, and nothing here leads to is left out)
        reached = set()
        for entry in self.entries:
            if entry not in reached:
                reached |= self.region(entry)
        self.places = [place for place in self.places if place in reached]
        self.inside = set(self.places)
        self.entries &= self.inside
        self.labels = set(self.entries)
        for place in self.places:
            if self.code[place].flow in ("branch", "jump") and self.code[place].target is not None:
                self.labels.add(self.target(place))
        self.find_live()

    def crosses(self, place, target):
        """Whether a unit has the routine of place and not target's"""
        return any(self.owner_name(place) in unit and self.owner_name(target) not in unit for unit in self.units)

    def target(self, place):
        target = self.code[place].target
        return 0x70000 + target if target >= 0x8000 else (place & ~0x1FFF) + target - 0x6000

    def is_return(self, place):
        return self.code[place].flow == "return"

    def ways(self, place):
        """The places it goes on to, not into a call; None one out of the set"""
        code = self.code[place]
        result = []
        if code.flow in ("branch", "jump"):
            table = [target for target in TABLE_JUMPS.get(place, ()) if target in self.inside]
            result += table or [self.target(place) if code.target is not None and self.target(place) in self.inside else None]
        if code.flow in ("normal", "branch", "call"):
            following = place + code.length
            result.append(following if following in self.inside else None)
        return result

    def region(self, entry):
        seen, work = set(), [entry]
        while work:
            place = work.pop()
            if place in seen or place is None:
                continue
            seen.add(place)
            work += self.ways(place)
        return seen

    def find_live(self):
        regions = {entry: self.region(entry) for entry in self.entries}
        # a routine that pulls a return address it was not called with goes back to its caller's caller
        self.needs = {entry: frozenset() for entry in self.entries}
        self.sets = {entry: ALL for entry in self.entries}
        table = self.table_entries & self.inside
        self.find_dropping(regions)
        used = {place: uses_and_defines(self.code[place]) for place in self.places}
        for place in CARRY_CLEAR & self.inside:
            used[place] = used[place][0], used[place][1] | {"C"}

        def solve(entry, at_return):
            region = regions[entry]
            live = {place: frozenset() for place in region}
            changed = True
            while changed:
                changed = False
                for place in sorted(region, reverse=True):
                    value = self.before(place, self.after(place, live, at_return), used, table)
                    if value != live[place]:
                        live[place], changed = value, True
            return live
        changed = True
        while changed:
            changed = False
            for entry in self.entries:
                needs = solve(entry, lambda place: frozenset())[entry]
                sets = self.always_set(regions[entry], entry, used, table)
                if (needs, sets) != (self.needs[entry], self.sets[entry]):
                    self.needs[entry], self.sets[entry], changed = needs, sets, True
        # what is live where each returns: after the calls that can have led to it
        self.returned = {place: set() for place in self.places if self.is_return(place)}
        self.live_after = {place: set() for place in self.places}
        leads = defaultdict(set)
        for entry, region in regions.items():
            for place in region:
                if self.is_return(place):
                    leads[entry].add(place)
        self.group = {place: place for place in self.returned}
        table_returns = [place for entry in table for place in leads[entry]]
        self.table_live = set("X")
        changed = True
        while changed:
            changed = False
            for entry, region in regions.items():
                live = solve(entry, lambda place: frozenset(self.returned[place]))
                for place in region:
                    after = self.after(place, live, lambda place: frozenset(self.returned[place]))
                    if not after <= self.live_after[place]:
                        self.live_after[place] |= after
                        changed = True
                    code = self.code[place]
                    if code.flow != "call":
                        continue
                    if place in self.calls:
                        returns = leads[self.calls[place]] if self.calls[place] in self.inside else ()
                    else:
                        returns = table_returns
                    for back in returns:
                        needed = after if back not in self.dropping else \
                            set().union(*(self.returned[own] for own in leads[entry] if own not in self.dropping))
                        if not needed <= self.returned[back]:
                            self.returned[back] |= needed
                            changed = True
            for back in table_returns:      # (called from code that is not here too)
                if not self.table_live <= self.returned[back]:
                    self.returned[back] |= self.table_live
                    changed = True
        self.leads = leads
        self.live_in = {}
        for entry, region in regions.items():
            for place, value in solve(entry, lambda place: frozenset(self.returned[place])).items():
                self.live_in[place] = self.live_in.get(place, frozenset()) | value
        # the returns one caller can meet leave the accumulator alike: A alone (low), or B low
        self.returns_low = {}
        groups = {place: {place} for place in self.returned}

        def join(places):
            places = list(places)
            for other in places[1:]:
                if groups[other] is not groups[places[0]]:
                    merged = groups[places[0]] | groups[other]
                    for place in merged:
                        groups[place] = merged
        for entry in self.entries:
            join(place for place in leads[entry] if place not in self.dropping)
        join(table_returns)
        for entry, region in regions.items():
            own = [place for place in leads[entry] if place not in self.dropping]
            for place in region:
                if self.calls.get(place) in self.inside:
                    dropped = [back for back in leads[self.calls[place]] if back in self.dropping]
                    if dropped and own:
                        join(own + dropped)
        for place, group in groups.items():
            live = set().union(*(self.returned[other] for other in group))
            alone = "A" in live and "B" not in live and not group & set(table_returns)
            self.returns_low[place] = "A" if alone else "B"

    def find_dropping(self, regions):
        """The returns that take their caller's return address off first, so go back to its caller's caller"""
        self.dropping = set()
        sizes = {"A": 1, "B": 1, "CC": 1, "DP": 1, "PC": 0}
        for entry in regions:
            depth, work = {}, [(entry, 0)]
            while work:
                place, now = work.pop()
                if place is None or place in depth:
                    continue
                depth[place] = now
                code = self.code[place]
                if code.mnemonic in ("pushs", "pulls"):
                    size = sum(sizes.get(name, 2) for name in code.operands[0].registers)
                    now += size if code.mnemonic == "pushs" else -size
                    if now < 0:
                        self.dropping.add(place)
                for operand in code.operands:
                    if operand.mode == "indexed" and operand.reg == "S" and operand.kind.startswith("postinc"):
                        now -= 2 if operand.kind == "postinc2" else 1
                    if code.mnemonic == "leas":
                        now -= operand.disp
                work += [(way, now) for way in self.ways(place)]

    def after(self, place, live, at_return):
        if self.is_return(place):
            return at_return(place)
        result = set()
        for way in self.ways(place):
            result |= live.get(way, frozenset()) if way is not None else ALL - {"V", "N", "Z", "C", "Y"}
        return frozenset(result)

    def before(self, place, after, used, table):
        code = self.code[place]
        needs, sets = used[place]
        if code.flow == "call":
            if place in self.calls:
                target = self.calls[place]
                if target in self.entries:
                    return (after - self.sets[target]) | self.needs[target] | needs
                return after | {"X", "A", "B", "U"}
            inner = set().union(*(self.needs[entry] for entry in table)) if table else set("X")
            return after | (inner - FLAGS) | needs
        if code.mnemonic == "jmp" and code.target is None:
            inner = set().union(*(self.needs[entry] for entry in table)) if table else set("X")
            return frozenset((inner - FLAGS) | needs | {"X"})
        return (after - sets) | needs

    def always_set(self, region, entry, used, table):
        """What every way from the entry to a return sets"""
        inside = {place: None for place in region}
        inside[entry] = frozenset()
        result = None
        changed = True
        while changed:
            changed, result = False, None
            for place in sorted(region):
                if inside[place] is None:
                    continue
                code = self.code[place]
                now = inside[place] | used[place][1]
                if place in self.calls:
                    now |= self.sets.get(self.calls[place], frozenset())
                if self.is_return(place):
                    result = now if result is None else result & now
                    continue
                if code.mnemonic == "jmp" and code.target is None and place not in TABLE_JUMPS:
                    result = frozenset()
                for way in self.ways(place):
                    if way is None:
                        result = frozenset()
                        continue
                    fresh = now if inside[way] is None else inside[way] & now
                    if fresh != inside[way]:
                        inside[way], changed = fresh, True
        return frozenset(result if result is not None else ALL)


class Operand_:
    """A plain extended operand: where an indirect one's pointer is"""
    mode, kind, reg, disp, indirect = "indexed", "extended", "?", 0, False

    def __init__(self, operand):
        self.value, self.text = operand.value, operand.text


class State:
    """What the 65816's registers and flags stand for at a point"""
    __slots__ = ("wide", "low", "value", "true", "zero", "carry", "over", "compare", "stack")

    def __init__(self, wide=False, low="B", stack=()):
        self.wide = wide        # the accumulator is 16 bits
        self.low = low          # the half of D in the low byte: A or B
        self.value = None       # the arcade's Z and N are those of this register now (A, B, D), else None
        self.true = False       # the processor's Z and N are the arcade's
        self.zero = False       # its Z is, not its N
        self.carry = 0          # 1: its carry is the arcade's; -1: its opposite; 0: neither
        self.over = None        # "zero": the arcade's V is 0; "real": the processor's V is the arcade's; None
        self.compare = None     # the compare the flags are from, to do again for a signed branch: (register, operand)
        self.stack = stack      # (size, turned) from the top: turned, a word kept low byte first

    def copy(self):
        other = State()
        for name in self.__slots__:
            setattr(other, name, getattr(self, name))
        return other

    def fits(self):
        return self.wide, self.low, self.stack


def improve(lines):
    """The same code with less of it: a word turned twice, a subtraction's operand turned with the number put aside"""
    def words(at, count):
        """The next lines that are code, up to a label: [(index, text)]"""
        found = []
        while at < len(lines) and len(found) < count:
            line = lines[at]
            if line and not line.startswith("    ") and not line.startswith("branch_"):
                break
            text = line.strip()
            if text and not text.startswith((";", ".a", "branch_")):
                found.append((at, text))
            at += 1
        return found
    changed = True
    while changed:
        changed = False
        for index in range(len(lines)):
            text = lines[index].strip()
            if text == "xba":
                pair = words(index, 2)
                if len(pair) == 2 and pair[1][1] == "xba":
                    lines[pair[0][0]] = lines[pair[1][0]] = ""
                    changed = True
            elif text.startswith("lda "):
                run = words(index, 9)
                codes = [code for _, code in run]
                if len(run) == 9 and codes[1:3] == ["xba", f"sta <${KEEP_2:02X}"] and codes[3].startswith("lda ") \
                        and codes[4:7] == ["xba", f"sta <${KEEP:02X}", f"lda <${KEEP_2:02X}"] \
                        and (codes[7] == f"cmp <${KEEP:02X}" or codes[7:] == ["sec", f"sbc <${KEEP:02X}"]):
                    fresh = [codes[3], "xba", codes[5], codes[0], "xba", "", ""]
                    for (at, _), code in zip(run, fresh):
                        lines[at] = f"    {code}" if code else ""
                    changed = True
    return lines


class Writer:
    def __init__(self, program, near=frozenset(), own=None):
        self.program = program
        self.own = own          # the names of the routines written here (None: all)
        self.far = {}           # {place: its label}: what is called in another unit
        self.near = near        # the branches (by their number) that reach without a jump
        self.branches = []      # where each goes
        self.out = []
        self.at_label = {}      # {place: the State code goes on with there}
        self.traps = set()
        self.unique = 0
        self.by_hand = set()    # the routines written in by_hand.s
        self.place = 0
        self.carry_over = False     # the carry before the instruction is used after it

    # ---- words ----

    def emit(self, text):
        match = re.fullmatch(r"(jb(\w\w)|jmp) (\w+)", text)
        if match and match[3] != "translated_trap":
            number = len(self.branches)
            self.branches.append(match[3])
            self.out.append(f"branch_{number}:")
            if number in self.near:
                self.out.append(f"    b{match[2] or 'ra'} {match[3]}")
            elif match[2]:
                self.out.append(f"    b{NEGATED[match[2].upper()].lower()} * + 5")
                self.out.append(f"    jmp {match[3]}")
            else:
                self.out.append(f"    jmp {match[3]}")
            return
        self.out.append(f"    {text}")

    def label_of(self, place):
        names = self.program.names
        if place in self.program.inside:
            label = f"at_{place:06X}" if place not in names else names[place]
            owner = self.program.owner_name(place)
            if self.own is None or owner in self.own or owner in self.by_hand:
                return label
            if place not in self.program.entries:
                raise Unsupported(f"into the middle of {owner}, of another unit")
            self.far[place] = label
            return f"far_{label}"
        self.traps.add(place)
        return f"trap_{place:06X}"

    def fresh(self):
        self.unique += 1
        return f"@t{self.unique}" if False else f"t_{self.unique}"

    # ---- the state ----

    def width(self, state, wide):
        if state.wide != wide:
            self.emit("rep #$20" if wide else "sep #$20")
            self.emit(".a16" if wide else ".a8")
            state.wide = wide

    def lost(self, state):
        """The processor's Z and N are not the arcade's any more"""
        state.true = state.zero = False

    def low(self, state, half):
        """That half of D in the low byte"""
        if state.low != half:
            self.emit("xba")
            state.low = half
            self.lost(state)

    def take(self, state, half, live):
        """The low byte is about to be written with that half: the other kept if live"""
        other = "B" if half == "A" else "A"
        if state.low != half:
            if other in live:
                self.emit("xba")
                self.lost(state)
            state.low = half

    def set_flags(self, state, value, true=True, over="zero"):
        state.value, state.true, state.zero, state.over, state.compare = value, true, true, over, None

    def retest(self, state):
        """The processor's Z and N made the arcade's again, from the register they are of"""
        if state.true:
            return
        if state.value is None:
            raise Unsupported("Z and N are lost")
        if state.value == "D":
            self.low(state, "B")
            self.width(state, True)
            self.emit("ora #$0000")
        else:
            self.width(state, False)
            self.low(state, state.value)
            self.emit("ora #$00")
        state.true = state.zero = True

    def carry_right(self, state, sense=1):
        if state.carry == 0:
            raise Unsupported("the carry is lost")
        if state.carry != sense:
            first, second = self.fresh(), self.fresh()
            self.emit(f"bcs {first}")
            self.emit("sec")
            self.emit(f"bra {second}")
            self.out.append(f"{first}:")
            self.emit("clc")
            self.out.append(f"{second}:")
            state.carry = sense

    def fit(self, state, wanted, live):
        """Code that makes the state the wanted one (a label's)"""
        if state.stack != wanted.stack:
            raise Unsupported("the stack differs where ways meet")
        if live & {"C"}:
            self.carry_right(state, wanted.carry)
        if live & {"Z", "N"} and not state.true:
            self.retest(state)
        keep = bool(live & {"Z", "N"})
        if state.low != wanted.low:
            if live & {"A", "B"}:
                if keep:
                    self.emit("php")
                self.emit("xba")
                if keep:
                    self.emit("plp")
            state.low = wanted.low
        self.width(state, wanted.wide)

    def go(self, state, target, live, write):
        """A jump or branch there: 'write' writes it, given the label"""
        if target not in self.program.inside:
            goal = self.table_state()
        else:
            goal = self.at_label.get(target)
        if goal is None:
            goal = self.at_label[target] = self.clean(state, live)
        if live & {"V"}:
            raise Unsupported("V is live where ways meet")
        trial = Writer(self.program)
        trial.unique = self.unique
        trial.fit(state.copy(), goal, live)
        if not trial.out:
            write(self.label_of(target))
            return None
        return goal

    def clean(self, state, live):
        state = state.copy()
        state.compare = None
        if live & {"Z", "N"}:
            state.true = state.zero = True
        else:
            state.true = state.zero = False
            state.value = None
        if not live & {"C"}:
            state.carry = 0
        state.over = None
        return state

    @staticmethod
    def table_state():
        return State(False, "B")

    def entry_state(self, place):
        needs = self.program.live_in.get(place, frozenset())
        table = place in self.program.table_entries
        state = State(False, "B" if table or "B" in needs or "A" not in needs else "A")
        if needs & {"Z", "N"}:
            state.true = state.zero = True
        if needs & {"C"}:
            state.carry = 1
        if needs & {"V"} or table and needs & FLAGS:
            raise Unsupported("a routine passed flags no caller can give")
        return state

    # ---- operands ----

    def direct(self, value):
        return f"<${value:02X}"

    def plain(self, operand, extra=0):
        """The 65816's operand for a place in the page, an address, or an offset from X or U; None for the others"""
        if operand.mode != "indexed" or operand.indirect:
            return None
        if operand.kind == "direct":
            return self.direct(operand.value + extra)
        if operand.kind == "extended":
            value = operand.value + extra
            if 0x4800 <= value < 0x4900:
                return self.direct(value - 0x4800)
            if value < 0x4000:
                if not 0x1800 <= value < 0x1900 and value >= 0x100:     # (0031: an arcade slip, 0 here)
                    raise Unsupported(f"the video's {value:04X}")
                value += 0x2700
            return f"a:${value:04X}"
        if operand.kind in ("offset", "register") and operand.reg in ("X", "U"):
            offset = operand.disp + extra
            if offset < 0:
                return None
            return f"a:${offset:04X},{'x' if operand.reg == 'X' else 'y'}"
        return None

    def locate(self, state, operand, live, wide, keep_low=None):
        """(the 65816's operand, a function that writes what comes after the access). The accumulator may be used only if
        neither half is live, or is kept"""
        found = self.plain(operand)
        if found is not None:
            return found, lambda: None
        if operand.mode == "immediate":
            return None, lambda: None
        if operand.reg == "S" and not operand.indirect:
            return self.on_stack(state, operand, wide)
        register = {"X": "x", "U": "y"}.get(operand.reg)
        if operand.kind in ("postinc", "postinc2") and register and not operand.indirect:
            step = 2 if operand.kind == "postinc2" else 1

            def after():
                for _ in range(step):
                    self.emit(f"in{register}")
                self.lost(state)
            return f"a:$0000,{register}", after
        if operand.kind in ("predec", "predec2") and register and not operand.indirect:
            for _ in range(2 if operand.kind == "predec2" else 1):
                self.emit(f"de{register}")
            self.lost(state)
            return f"a:$0000,{register}", lambda: None
        if operand.kind == "offset" and operand.disp < 0 and register and not operand.indirect and operand.disp >= -8:
            for _ in range(-operand.disp):
                self.emit(f"de{register}")

            def after():
                for _ in range(-operand.disp):
                    self.emit(f"in{register}")
                self.lost(state)
            return f"a:$0000,{register}", after
        if operand.kind == "offset" and operand.disp < 0 and register and not operand.indirect:
            wide = state.wide
            for line in (f"st{register} <${POINTER:02X}", *([] if wide else ["rep #$20", ".a16"]), "pha",
                         f"lda <${POINTER:02X}", "clc", f"adc #${operand.disp & 0xFFFF:04X}", f"sta <${POINTER:02X}", "pla",
                         *([] if wide else ["sep #$20", ".a8"])):
                self.emit(line)
            self.lost(state)
            state.carry = 0
            return f"({self.direct(POINTER)})", lambda: None
        if operand.indirect and operand.kind == "extended":
            if live & {"A", "B"} and keep_low is None:
                raise Unsupported(f"operand {operand.text}: the accumulator is live")
            pointer = Operand_(operand)
            self.width(state, True)
            self.emit(f"lda {self.plain(pointer)}")
            self.emit("xba")
            self.emit(f"sta <${POINTER:02X}")
            self.lost(state)
            return f"({self.direct(POINTER)})", lambda: None
        if operand.reg == "Y" and operand.kind in ("postinc", "postinc2", "predec", "predec2") and not operand.indirect:
            step = 2 if operand.kind.endswith("2") else 1
            self.emit(f"sty <${POINTER:02X}")
            self.emit(f"ldy <${HOME_Y:02X}")
            if operand.kind.startswith("predec"):
                for _ in range(step):
                    self.emit("dey")
                self.emit(f"sty <${HOME_Y:02X}")

            def after():
                if operand.kind.startswith("postinc"):
                    for _ in range(step):
                        self.emit("iny")
                    self.emit(f"sty <${HOME_Y:02X}")
                self.emit(f"ldy <${POINTER:02X}")
                self.lost(state)
            return "a:$0000,y", after
        if operand.reg == "Y" and operand.kind in ("offset", "register") and operand.disp == 0 and not operand.indirect:
            return f"({self.direct(HOME_Y)})", lambda: None
        if operand.reg == "Y" and operand.kind == "offset" and operand.disp > 0 and not operand.indirect:
            self.emit(f"sty <${POINTER:02X}")
            self.emit(f"ldy <${HOME_Y:02X}")

            def after():
                self.emit(f"ldy <${POINTER:02X}")
                self.lost(state)
            return f"a:${operand.disp:04X},y", after
        if operand.reg == "Y" and operand.kind == "offset" and -4 <= operand.disp < 0 and not operand.indirect:
            self.emit(f"sty <${POINTER:02X}")
            self.emit(f"ldy <${HOME_Y:02X}")
            for _ in range(-operand.disp):
                self.emit("dey")
            self.lost(state)

            def after():
                self.emit(f"ldy <${POINTER:02X}")
                self.lost(state)
            return "a:$0000,y", after
        if operand.kind == "accumulator":
            if self.carry_over:
                self.around_carry(state, lambda: self.point(state, operand))
            else:
                self.point(state, operand)
            return f"({self.direct(POINTER)})", lambda: None
        raise Unsupported(f"operand {operand.text}")

    def around_carry(self, state, write):
        """What write writes, with the processor's flags put back after it"""
        wide, carry = state.wide, state.carry
        self.emit("php")
        write()
        self.emit("plp")
        if state.wide != wide:
            self.emit(".a16" if wide else ".a8")
        state.wide, state.carry = wide, carry
        self.lost(state)
        state.value = None

    def on_stack(self, state, operand, wide):
        offset = operand.disp if operand.kind == "offset" else 0
        at, real = 0, 0
        for size, turned in state.stack:
            if size and at <= offset < at + size:
                inner = offset - at
                if size == 2 and wide and turned and inner == 0:
                    found = real + 1, True
                elif size == 2 and turned and not wide:
                    found = real + 1 + (1 - inner), False
                elif size == 1 and not wide:
                    found = real + 1, False
                else:
                    raise Unsupported("a word across the stack's entries")
                break
            at += size
            real += size
        else:
            raise Unsupported("the caller's stack")
        count = {"postinc": 1, "postinc2": 2}.get(operand.kind, 0)
        if count:
            # taken off first, the accumulator's half (or number) kept
            if state.stack[0][0] != count:
                raise Unsupported("half a word off the stack")
            self.width(state, count == 2)
            self.emit(f"sta <${KEEP_2:02X}")
            self.emit("pla")
            self.emit(f"sta <${KEEP:02X}")
            self.emit(f"lda <${KEEP_2:02X}")
            self.lost(state)
            state.stack = state.stack[1:]
            return f"<${KEEP:02X}", lambda: None
        return f"{found[0]},s", lambda: None

    def drop(self, state):
        """The stack's top word taken off, the accumulator kept"""
        self.emit(f"stx <${KEEP_2:02X}")
        self.emit("plx")
        self.emit(f"ldx <${KEEP_2:02X}")
        self.lost(state)
        state.stack = state.stack[1:]

    def point(self, state, operand):
        """POINTER = the register + A, B (signed) or D. Uses the accumulator (kept in KEEP_D, A high, by the caller)"""
        half = operand.accumulator
        if half == "D":
            self.low(state, "B")
            self.width(state, True)
        else:
            self.low(state, half)
            self.width(state, True)
            self.emit("and #$00FF")
            self.emit("bit #$0080")
            skip = self.fresh()
            self.emit(f"beq {skip}")
            self.emit("ora #$FF00")
            self.out.append(f"{skip}:")
        self.emit("clc")
        if operand.reg in ("X", "U"):
            self.emit(f"st{'x' if operand.reg == 'X' else 'y'} <${POINTER:02X}")
            self.emit(f"adc <${POINTER:02X}")
        elif operand.reg == "Y":
            self.emit(f"adc <${HOME_Y:02X}")
        else:
            raise Unsupported(operand.text)
        self.emit(f"sta <${POINTER:02X}")
        self.lost(state)
        state.carry = 0

    def keep(self, state):
        """D to KEEP_D, as a number"""
        self.low(state, "B")
        self.width(state, True)
        self.emit(f"sta <${KEEP_D:02X}")

    def back(self, state, live):
        """D from KEEP_D, the flags kept if they are live"""
        flags = live & FLAGS
        if flags:
            self.emit("php")
        kept = state.wide
        self.width(state, True)
        self.emit(f"lda <${KEEP_D:02X}")
        state.low = "B"
        if flags:
            self.emit("plp")
            if not kept:
                self.emit(".a8")
            state.wide = kept
        else:
            self.lost(state)

    # ---- instructions ----

    def load(self, state, register, operand, live):
        if register in ("X", "Y", "U"):
            return self.load_index(state, register, operand, live)
        other = {"A": "B", "B": "A"}.get(register)
        flags = live & {"Z", "N"}
        if register == "D":
            if operand.mode == "immediate":
                self.width(state, True)
                state.low = "B"
                self.emit(f"lda #${in_window(self.place, operand.value) if self.place in self.TABLES_IN_D else operand.value:04X}")
                self.set_flags(state, "D")
                return
            text, after = self.locate(state, operand, live - {"A", "B"}, True)
            self.width(state, True)
            self.emit(f"lda {text}")
            turned = operand.reg == "S"
            state.low = "B" if turned else "A"
            self.set_flags(state, "D", true=turned)
            state.zero = True
            after()
            return
        if operand.mode == "indexed" and operand.kind == "accumulator":
            kept = other in live
            if kept:
                self.keep(state)
            text, after = self.locate(state, operand, live, False)
            self.width(state, False)
            state.low = register
            self.emit(f"lda {text}")
            self.set_flags(state, register)
            if kept:
                self.emit("xba")
                self.emit(f"lda <${KEEP_D + (1 if other == 'A' else 0):02X}")
                state.low = other
                self.lost(state)
            return
        if operand.mode == "immediate":
            self.width(state, False)
            self.take(state, register, live)
            self.emit(f"lda #${operand.value:02X}")
            self.set_flags(state, register)
            return
        text, after = self.locate(state, operand, live, False)
        self.width(state, False)
        self.take(state, register, live)
        self.emit(f"lda {text}")
        self.set_flags(state, register)
        after()

    # (a table's place in D)
    TABLES_IN_D = {0x3C8F6, 0x35434}

    def load_index(self, state, register, operand, live):
        name = {"X": "x", "U": "y", "Y": None}[register]
        if operand.mode == "immediate":
            value = operand.value
            if 0x4800 <= value < 0x4900:
                value -= 0x4800
            if 0x1850 <= value < 0x1900:
                value += 0x2700
            value = in_window(self.place, value)
            if name:
                self.emit(f"ld{name} #${value:04X}")
                self.set_flags(state, None)
                return
            self.emit(f"stx <${KEEP_2:02X}")
            self.emit(f"ldx #${value:04X}")
            self.emit(f"stx <${HOME_Y:02X}")
            self.emit(f"ldx <${KEEP_2:02X}")
            self.lost(state)
            self.set_flags(state, None, true=False)
            if live & {"Z", "N"}:
                raise Unsupported("LDY's flags")
            return
        busy = live & {"A", "B"}
        if busy:
            self.keep(state)
        text, after = self.locate(state, operand, live, True)
        self.width(state, True)
        self.emit(f"lda {text}")
        if operand.reg != "S":
            self.emit("xba")
        after()
        if name:
            self.emit(f"ta{name}")
            self.set_flags(state, None)
        else:
            self.emit(f"sta <${HOME_Y:02X}")
            if live & {"Z", "N"}:
                self.emit("ora #$0000")
            self.set_flags(state, None, true=bool(live & {"Z", "N"}))
        if busy:
            self.back(state, live)
        else:
            state.low = "B"

    def store(self, state, register, operand, live):
        if register in ("X", "Y", "U"):
            busy = live & {"A", "B"}
            if busy:
                self.keep(state)
            text, after = self.locate(state, operand, live, True)
            self.width(state, True)
            lent = operand.reg == "Y" and text is not None and text.endswith(",y")      # (the index U is in has Y meanwhile: locate)
            self.emit({"X": "txa", "U": f"lda <${POINTER:02X}" if lent else "tya", "Y": f"lda <${HOME_Y:02X}"}[register])
            self.emit("xba")
            self.emit(f"sta {text}")
            after()
            if live & {"Z", "N"}:
                raise Unsupported("flags of a stored index register")
            state.low = "B"
            if busy:
                self.emit(f"lda <${KEEP_D:02X}")
            self.set_flags(state, None, true=False)
            return
        if operand.mode == "indexed" and operand.kind == "accumulator":
            self.keep(state)
            text, after = self.locate(state, operand, live, register == "D")
            self.emit(f"lda <${KEEP_D:02X}")
            state.low = "B"
            if register == "D":
                self.emit("xba")
                state.low = "A"
            else:
                self.width(state, False)
                self.low(state, register)
            self.emit(f"sta {text}")
            self.set_flags(state, register, true=False)
            state.zero = False
            return
        text, after = self.locate(state, operand, live, register == "D")
        if register == "D":
            self.width(state, True)
            self.low(state, "B" if operand.reg == "S" else "A")
        else:
            self.width(state, False)
            self.low(state, register)
        # (the flags stay those of the register, if they were)
        same = state.value == register and state.true
        self.emit(f"sta {text}")
        self.set_flags(state, register, true=same)
        after()

    def number(self, state, operand, live, wide):
        """The operand as something the accumulator can be added to: (text, after). A word of the arcade's is turned
        through KEEP, the accumulator's own number kept in KEEP_2 and back"""
        if operand.mode == "immediate":
            return f"#${operand.value:0{4 if wide else 2}X}", lambda: None
        if operand.kind == "accumulator":
            self.keep(state)
            text, after = self.locate(state, operand, live, wide)
            self.width(state, wide)
            self.emit(f"lda {text}")
            if wide and operand.reg != "S":
                self.emit("xba")
            self.emit(f"sta <${KEEP:02X}")
            self.width(state, True)
            self.emit(f"lda <${KEEP_D:02X}")
            state.low = "B"
            return f"<${KEEP:02X}", lambda: None
        text, after = self.locate(state, operand, live, wide)
        if not wide or operand.reg == "S":
            return text, after
        self.emit(f"sta <${KEEP_2:02X}")
        self.emit(f"lda {text}")
        after()
        self.emit("xba")
        self.emit(f"sta <${KEEP:02X}")
        self.emit(f"lda <${KEEP_2:02X}")
        return f"<${KEEP:02X}", lambda: None

    def arithmetic(self, state, core, register, operand, live, following):
        wide = register == "D"
        if register in ("X", "Y", "U"):
            return self.compare_index(state, register, operand, live, following)
        if wide:
            if core == "cmp" and not live & {"C", "N", "V"} and state.low == "A" and operand.mode == "indexed" \
                    and operand.reg != "S" and self.plain(operand):
                self.width(state, True)
                self.emit(f"cmp {self.plain(operand)}")
                self.set_flags(state, None, over=None)
                state.true, state.zero = False, True
                state.carry = 0
                return
            if core == "cmp" and operand.mode == "immediate" and not live & {"C", "N", "V"} and state.low == "A":
                value = operand.value >> 8 | (operand.value & 0xFF) << 8
                self.width(state, True)
                self.emit(f"cmp #${value:04X}")
                self.set_flags(state, None, over=None)
                state.true, state.zero = False, True
                state.carry = 0
                return
            self.low(state, "B")
            self.width(state, True)
        elif operand.mode != "indexed" or operand.kind != "accumulator":
            self.width(state, False)
            self.low(state, register)
        if core in ("adc", "sbc"):
            if operand.mode == "indexed" and self.plain(operand) is None:
                raise Unsupported(operand.text)
            self.carry_right(state, 1 if core == "adc" else -1)
        if core == "add" and wide and operand.mode == "indexed" and operand.reg != "S" and operand.kind != "accumulator":
            text, after = self.locate(state, operand, live, True)
            self.emit(f"sta <${KEEP:02X}")
            self.emit(f"lda {text}")
            after()
            self.emit("xba")
            text, after = f"<${KEEP:02X}", lambda: None
        else:
            text, after = self.number(state, operand, live, wide)
        if operand.mode == "indexed" and operand.kind == "accumulator":
            self.width(state, wide)
            self.low(state, register if not wide else "B")
        if core == "cmp":
            compare = (register, text)
            signed = following is not None and following.condition is not None and following.condition.upper() in SIGNED
            self.set_flags(state, None, over=None)
            if signed:
                state.true = state.zero = False
                state.carry = 0
            else:
                self.emit(f"cmp {text}")
                state.carry = -1
            after()
            state.compare = compare if state.true or signed else None
            return
        name = {"add": "adc", "sub": "sbc"}.get(core, core)
        if core == "add":
            self.emit("clc")
        if core == "sub":
            self.emit("sec")
        self.emit(f"{name} {text}")
        self.set_flags(state, register, over="real")
        state.carry = 1 if name == "adc" else -1
        after()

    def compare_index(self, state, register, operand, live, following):
        name = {"X": "x", "U": "y"}.get(register)
        signed = following is not None and following.condition is not None and following.condition.upper() in SIGNED
        if register == "Y" and operand.mode == "immediate" and operand.value == 0 and not live & {"C", "V"} \
                and not signed:
            busy = live & {"A", "B"}
            if busy:
                self.keep(state)
            self.width(state, True)
            self.emit(f"lda <${HOME_Y:02X}")
            state.low = "B"
            self.set_flags(state, None)
            if busy:
                self.back(state, live)
            return
        if register == "Y" and operand.mode != "immediate" and not live & {"A", "B", "V"} and not signed:
            text, after = self.locate(state, operand, live, True)
            self.width(state, True)
            self.emit(f"lda {text}")
            after()
            self.emit("xba")
            state.low = "B"
            self.set_flags(state, None, over=None)
            self.emit(f"cmp <${HOME_Y:02X}")
            state.carry = 0
            if live & {"C"}:
                raise Unsupported(f"compare {register} {operand.text}: the carry")
            return
        if live & {"V"} and not signed or name is None and not signed:
            raise Unsupported(f"compare {register} {operand.text}")
        compared = f"#${operand.value:04X}" if operand.mode == "immediate" else f"<${KEEP:02X}"
        if operand.mode != "immediate":
            busy = live & {"A", "B"}
            if busy:
                self.keep(state)
            text, after = self.locate(state, operand, live, True)
            self.width(state, True)
            self.emit(f"lda {text}")
            after()
            self.emit("xba")
            self.emit(f"sta <${KEEP:02X}")
            if busy:
                self.emit(f"lda <${KEEP_D:02X}")
            state.low = "B"
        self.set_flags(state, None, over=None)
        if signed:
            state.true = state.zero = False
            state.carry = 0
            state.compare = (register, compared)
            return
        self.emit(f"cp{name} {compared}")
        state.carry = -1

    def logic(self, state, core, register, operand, live):
        other = "B" if register == "A" else "A"
        if operand.mode == "indexed" and operand.kind == "accumulator":
            text, after = self.number(state, operand, live, False)
        else:
            text, after = None, None
        self.width(state, False)
        self.low(state, register)
        if text is None:
            text, after = (f"#${operand.value:02X}", lambda: None) if operand.mode == "immediate" \
                else self.locate(state, operand, live, False)
        name = {"and": "and", "or": "ora", "eor": "eor", "bit": "bit"}[core]
        if core == "bit" and (operand.mode == "immediate" or "(" in text or ",y" in text or ",s" in text):
            # (BIT # sets Z alone, and there is none through a pointer)
            if live & {"N"} or operand.mode != "immediate":
                if register in live:
                    self.emit(f"sta <${KEEP:02X}")
                self.emit(f"and {text}")
                self.set_flags(state, None)
                if register in live:
                    if live & {"N"}:
                        raise Unsupported("BIT's N with the accumulator live")
                    raise Unsupported("BIT through a pointer with the accumulator live")
                after()
                return
            self.emit(f"bit {text}")
            self.set_flags(state, None, true=False)
            state.zero = True
            return
        self.emit(f"{name} {text}")
        self.set_flags(state, None if core == "bit" else register, true=core != "bit")
        if core == "bit":
            state.zero = True
            if live & {"N"}:
                raise Unsupported("BIT's N")
        after()

    def change(self, state, core, operand, live, wide):
        """INC, DEC, CLR, NEG, COM, TST and the shifts of a byte or word of memory"""
        text = self.plain(operand)
        free = not live & {"A", "B"}
        if text is None and operand.reg == "Y" and operand.kind in ("offset", "register") and operand.disp >= 0 \
                and not operand.indirect:
            self.emit(f"sty <${POINTER:02X}")
            self.emit(f"ldy <${HOME_Y:02X}")
            by_u = Operand_(operand)
            by_u.kind, by_u.reg, by_u.disp = "offset", "U", operand.disp
            self.change(state, core, by_u, live, wide)
            if live & {"Z", "N"}:
                self.retest(state)
                self.emit("php")
                self.emit(f"ldy <${POINTER:02X}")
                self.emit("plp")
                self.set_flags(state, None)
                return
            self.emit(f"ldy <${POINTER:02X}")
            self.lost(state)
            return
        if text is None and operand.indirect and operand.kind == "extended" and wide and core in ("inc", "dec") \
                and not live & FLAGS:
            if not free:
                self.keep(state)
            text, _ = self.locate(state, operand, live, True, True)
            for line in (f"lda {text}", "xba", f"{core} a", "xba", f"sta {text}"):
                self.emit(line)
            self.set_flags(state, None, true=False)
            state.low = "B"
            if not free:
                self.back(state, live)
            return
        if text is None:
            if operand.reg == "S" and not wide and core in ("inc", "dec", "clr", "tst"):
                text, after = self.on_stack(state, operand, False)
                if live & {"A", "B"}:
                    self.keep(state)
                self.width(state, False)
                self.emit("lda " + text if core != "clr" else "lda #$00")
                if core in ("inc", "dec"):
                    self.emit(f"{core} a")
                if core != "tst":
                    self.emit(f"sta {text}")
                self.set_flags(state, None)
                if live & {"A", "B"}:
                    if live & {"Z", "N"}:
                        self.emit("php")
                        self.emit("rep #$20")
                        self.emit(f"lda <${KEEP_D:02X}")
                        self.emit("plp")
                        state.low = "B"
                        return
                    self.width(state, True)
                    self.emit(f"lda <${KEEP_D:02X}")
                    state.low = "B"
                    self.lost(state)
                return
            if core == "clr" and operand.indirect and operand.kind == "offset" and operand.reg == "X" and operand.disp >= 0 \
                    and not wide and not live & FLAGS:
                if not free:
                    self.keep(state)
                self.width(state, True)
                for line in (f"lda a:${operand.disp:04X},x", "xba", f"sta <${POINTER:02X}"):
                    self.emit(line)
                self.width(state, False)
                self.emit("lda #$00")
                self.emit(f"sta (<${POINTER:02X})")
                self.set_flags(state, None, true=False)
                if not free:
                    self.back(state, live)
                return
            raise Unsupported(f"{core} {operand.text}")
        if live & {"V"} and core != "tst":
            raise Unsupported("V of a change")
        by_u = text.endswith(",y")
        if core == "clr":
            if by_u and free:
                self.width(state, wide)
                self.emit(f"lda #${0:0{4 if wide else 2}X}")
                self.emit(f"sta {text}")
                self.set_flags(state, None)
            else:
                self.width(state, wide)
                if by_u:
                    self.emit(f"stx <${KEEP_2:02X}")
                    self.emit("tyx")
                self.emit(f"stz {text.replace(',y', ',x')}")
                if by_u:
                    self.emit(f"ldx <${KEEP_2:02X}")
                if live & {"Z", "N"}:
                    raise Unsupported("flags of a CLR")
                self.set_flags(state, None, true=False)
            state.carry = 0
            if live & {"C"}:
                self.emit("clc")
                state.carry = 1
            return
        if core == "tst":
            if not free and (wide or state.low in live):
                if wide:
                    raise Unsupported("a word's TST with the accumulator live")
                self.width(state, False)
                self.emit(f"sta <${KEEP:02X}")
                if self.place in IN_PAGE:
                    self.emit("phx")
                    self.emit("tyx")
                    self.emit("lda $00,x")
                    self.emit("plx")
                    self.emit("cmp #$00")
                else:
                    self.emit(f"lda {text}")
                self.emit("php")
                self.emit(f"lda <${KEEP:02X}")
                self.emit("plp")
                self.set_flags(state, None)
                return
            self.width(state, wide)
            self.emit(f"lda {text}")
            self.set_flags(state, None, true=not wide)
            state.zero = True
            if wide and live & {"N"}:
                self.emit("bit #$0080")
                raise Unsupported("N of a word's TST")
            return
        if wide or by_u:
            if not free:
                self.keep(state)
            self.width(state, wide)
            carry = state.carry
            if core in ("rol", "ror"):
                raise Unsupported(f"{core} {operand.text}")
            self.emit(f"lda {text}")
            if wide:
                self.emit("xba")
            self.alone(state, core, wide, live)
            if core in ("inc", "dec"):
                state.carry = carry
            true = state.true
            flags = wide and live & {"Z", "N"}
            if flags:
                self.emit("php")
            if wide:
                self.emit("xba")
                true = False
            self.emit(f"sta {text}")
            self.set_flags(state, None, true=true)
            if flags:
                if not free:
                    self.emit(f"lda <${KEEP_D:02X}")
                    state.low = "B"
                self.emit("plp")
                state.true = state.zero = True
            elif not free:
                self.back(state, live)
            return
        self.width(state, False)
        if core in ("inc", "dec", "asl", "lsr", "rol", "ror"):
            if core in ("rol", "ror"):
                self.carry_right(state)
            self.emit(f"{core} {text}")
            self.set_flags(state, None, over=None)
            if core not in ("inc", "dec"):
                state.carry = 1
            return
        if not free:
            self.keep(state)
            self.width(state, False)
        self.emit(f"lda {text}")
        self.alone(state, core, False, live)
        self.emit(f"sta {text}")
        self.set_flags(state, None, true=state.true)
        if not free:
            self.back(state, live)

    def alone(self, state, core, wide, live):
        """The operation on the accumulator as it stands"""
        ones = "#$FFFF" if wide else "#$FF"
        over = None
        if core in ("inc", "dec"):
            self.emit(f"{core} a")
        elif core in ("asl", "lsr"):
            self.emit(f"{core} a")
            state.carry = 1
        elif core in ("rol", "ror"):
            self.emit(f"{core} a")
            state.carry = 1
        elif core == "asr":
            self.emit(f"cmp #${'8000' if wide else '80'}")
            self.emit("ror a")
            state.carry = 1
        elif core == "com":
            self.emit(f"eor {ones}")
            if live & {"C"}:
                self.emit("sec")
            state.carry = 1
            over = "zero"
        elif core == "neg":
            if "C" in live:
                self.emit(f"eor {ones}")
                self.emit("sec")
                self.emit(f"adc #${0:0{4 if wide else 2}X}")    # (its carry: the number was 0)
                state.carry = -1
            else:
                self.emit(f"eor {ones}")
                self.emit("inc a")
                state.carry = 0
        else:
            raise Unsupported(core)
        self.set_flags(state, None, over=over)

    def inherent(self, state, core, register, live, count=1):
        wide = register == "D"
        if core == "clr":
            if register == "D":
                self.width(state, True)
                self.emit("lda #$0000")
                state.low = "B"
            else:
                self.width(state, False)
                self.take(state, register, live)
                self.emit("lda #$00")
            self.set_flags(state, register)
            state.carry = 0
            if live & {"C"}:
                self.emit("clc")
                state.carry = 1
            return
        self.low(state, "B" if wide else register)
        self.width(state, wide)
        if core == "tst":
            state.value, state.over, state.compare = register, "zero", None
            state.true = state.zero = False
            return
        if core == "abs":
            if live & {"C", "V"}:
                raise Unsupported("ABS's carry")
            skip = self.fresh()
            self.emit(f"cmp #${'8000' if wide else '80'}")
            self.emit(f"bcc {skip}")
            self.emit(f"eor #${'FFFF' if wide else 'FF'}")
            self.emit("inc a")
            self.out.append(f"{skip}:")
            self.set_flags(state, register, true=False, over=None)
            state.carry = 0
            return
        if core in ("rol", "ror"):
            self.carry_right(state)
        for _ in range(count):
            self.alone(state, core, wide, live)
        over = state.over
        self.set_flags(state, register, over=over)

    def lea(self, state, register, operand, live):
        if register == "S":
            if operand.kind == "offset" and operand.reg == "S" and operand.disp > 0:
                left = operand.disp
                if live & {"A", "B"} and not (len(state.stack) and state.stack[0][0] == 2):
                    self.keep(state)
                    self.width(state, False)
                while left:
                    size, _ = state.stack[0]
                    if size == 1:
                        self.width(state, False)
                        self.emit("pla")
                        state.stack = state.stack[1:]
                    else:
                        self.drop(state)
                    left -= size
                if live & {"A", "B"}:
                    self.width(state, True)
                    self.emit(f"lda <${KEEP_D:02X}")
                    state.low = "B"
                self.lost(state)
                return
            raise Unsupported(operand.text)
        name = {"X": "x", "U": "y"}.get(register)
        if name is None:
            if live & {"Z"}:
                raise Unsupported("LEAY's flags")
            if self.carry_over:
                self.carry_over = False
                self.around_carry(state, lambda: self.lea(state, register, operand, live))
                return
            if live & {"A", "B"}:
                self.keep(state)
            if operand.kind == "accumulator":
                self.point(state, operand)
            else:
                self.width(state, True)
                self.emit({"X": "txa", "U": "tya", "Y": f"lda <${HOME_Y:02X}"}[operand.reg])
                self.emit("clc")
                self.emit(f"adc #${operand.disp & 0xFFFF:04X}")
            self.emit(f"sta <${HOME_Y:02X}")
            self.set_flags(state, None, true=False)
            state.carry, state.low = 0, "B"
            if live & {"A", "B"}:
                self.back(state, live)
            return
        if operand.reg == register and operand.kind == "offset" and abs(operand.disp) <= 4:
            for _ in range(abs(operand.disp)):
                self.emit(f"{'in' if operand.disp > 0 else 'de'}{name}")
            if register == "X":
                self.set_flags(state, None)
            else:
                self.lost(state)
            return
        if self.carry_over:
            if live & {"Z"} and register == "X":
                raise Unsupported("the carry and Z are live over LEAX")
            self.carry_over = False
            self.around_carry(state, lambda: self.lea(state, register, operand, live))
            return
        busy = live & {"A", "B"}
        if busy:
            self.keep(state)
        if operand.kind == "accumulator":
            self.point(state, operand)
        else:
            self.width(state, True)
            self.emit({"X": "txa", "U": "tya", "Y": f"lda <${HOME_Y:02X}"}[operand.reg])
            self.emit("clc")
            self.emit(f"adc #${operand.disp & 0xFFFF:04X}")
        self.emit(f"ta{name}")
        state.carry = 0
        if register == "X":
            self.set_flags(state, None)
        else:
            self.lost(state)
        state.low = "B"
        if busy:
            if live & {"Z"} and register == "X":
                raise Unsupported("LEAX's Z with the accumulator live")
            self.emit(f"lda <${KEEP_D:02X}")
            self.lost(state)

    def push(self, state, names, live):
        for name in names:
            if name in ("A", "B"):
                self.width(state, False)
                self.low(state, name)
                self.emit("pha")
                state.stack = ((1, False),) + state.stack
            elif name == "D":
                self.low(state, "B")
                self.width(state, True)
                self.emit("pha")
                state.stack = ((2, True),) + state.stack
            elif name in ("X", "U"):
                self.emit("phx" if name == "X" else "phy")
                state.stack = ((2, True),) + state.stack
            elif name == "Y":
                self.emit(f"pei (${HOME_Y:02X})")
                state.stack = ((2, True),) + state.stack
            elif name == "CC":
                state.stack = ((0, False),) + state.stack       # (dead where it is pulled: checked there)
            else:
                raise Unsupported(f"push {name}")

    def pull(self, state, names, live, place):
        for name in names:
            if name == "PC":
                continue
            size = 1 if name in ("A", "B") else 0 if name == "CC" else 2
            if not state.stack:
                # its caller's return address, dropped with it: it goes back to the caller's caller
                if name != "D":         # (D has the address then: nobody can want it)
                    raise Unsupported("a return address pulled")
                self.width(state, True)
                self.emit("pla")
                self.lost(state)
                state.value = None
                continue
            if state.stack[0][0] != size:
                raise Unsupported("pulled otherwise than pushed")
            state.stack = state.stack[1:]
            if name == "CC":
                if live & FLAGS:
                    raise Unsupported("the flags pulled are used")
                continue
            if name == "D":
                self.width(state, True)
                self.emit("pla")
                state.low = "B"
            elif size == 1 and live & FLAGS and len(names) == 1:
                kept = state.copy()
                self.width(state, False)
                self.emit("php")
                if state.low != name:
                    self.emit("xba")
                    state.low = name
                for line in ("pla", f"sta <${KEEP:02X}", "pla", f"sta <${KEEP_2:02X}", f"lda <${KEEP:02X}", "pha",
                             f"lda <${KEEP_2:02X}", "plp"):
                    self.emit(line)
                state.true, state.zero, state.carry, state.value = kept.true, kept.zero, kept.carry, None
                return
            elif size == 1:
                self.width(state, False)
                self.take(state, name, live)
                self.emit("pla")
            elif name in ("X", "U") and live & {"Z", "N"} and state.true and state.value is None and not state.wide:
                for line in (f"sta <${KEEP:02X}", "php", "pla", f"sta <${KEEP_2:02X}", "plx" if name == "X" else "ply",
                             f"lda <${KEEP_2:02X}", "pha", f"lda <${KEEP:02X}", "plp"):
                    self.emit(line)
                continue
            elif name in ("X", "U"):
                self.emit("plx" if name == "X" else "ply")
            elif name == "Y":
                self.emit(f"stx <${KEEP_2:02X}")
                self.emit("plx")
                self.emit(f"stx <${HOME_Y:02X}")
                self.emit(f"ldx <${KEEP_2:02X}")
            if state.value is not None and set(halves(state.value)) & set(halves(name)):
                state.value = None
            self.lost(state)

    def transfer(self, state, source, destination, live):
        if {source, destination} == {"A", "B"}:
            self.width(state, False)
            if source in live:
                self.low(state, source)
                self.emit(f"sta <${KEEP:02X}")
                self.emit("xba")
                self.emit(f"lda <${KEEP:02X}")
                state.low = destination
            else:
                self.low(state, source)
                state.low = destination
            if state.value == destination or state.value == "D":
                state.value = None
            elif state.value == source and source not in live:
                state.value = destination
            self.lost(state)
            return
        busy = live & {"A", "B"}
        if source == "D" and destination in ("X", "U"):
            self.low(state, "B")
            self.width(state, True)
            self.emit("tax" if destination == "X" else "tay")
        elif destination == "D" and source in ("X", "U"):
            self.width(state, True)
            self.emit("txa" if source == "X" else "tya")
            state.low = "B"
        elif destination == "Y" and source in ("X", "U"):
            self.emit(f"st{'x' if source == 'X' else 'y'} <${HOME_Y:02X}")
        elif (source, destination) == ("X", "U"):
            self.emit("txy")
        elif (source, destination) == ("U", "X"):
            self.emit("tyx")
        else:
            raise Unsupported(f"TFR {source},{destination}")
        self.lost(state)
        if destination == "D":
            state.value = None

    def branch(self, state, code, place, live):
        """A conditional branch, both ways' flags kept"""
        condition = code.condition.upper()
        target = self.program.target(place)
        target_live = self.program.live_in.get(target, frozenset("XUAB"))
        next_live = self.program.live_in.get(place + code.length, frozenset())
        if condition in SIGNED:
            self.signed(state, condition, target, target_live, next_live)
            return
        if condition in ("EQ", "NE") and state.zero:
            pass
        elif condition in ("MI", "PL") and state.value == "D" and not state.true and state.low == "A" and state.wide:
            self.emit("bit #$0080")
            self.lost(state)
            self.jump_if(state, "NE" if condition == "MI" else "EQ", target, target_live, next_live)
            return
        elif condition in ("EQ", "NE", "MI", "PL", "HI", "LS"):
            if not (condition in ("HI", "LS") and state.zero):
                self.retest(state)
        if condition in ("CS", "CC", "HI", "LS"):
            if state.carry == 0:
                raise Unsupported("the carry is lost")
            if state.carry < 0 and condition in ("CS", "CC"):
                condition = NEGATED[condition]
            elif condition in ("HI", "LS"):
                self.either(state, condition, target, target_live, next_live)
                return
        if condition in ("VS", "VC"):
            raise Unsupported("a branch on V")
        self.jump_if(state, condition, target, target_live, next_live)

    def jump_if(self, state, condition, target, live, next_live):
        """The processor's own condition: a branch there, or around what makes the state fit"""
        goal = self.go(state, target, live, lambda label: self.emit(f"jb{condition.lower()} {label}"))
        if goal is not None:
            around = self.fresh()
            self.emit(f"b{NEGATED[condition].lower()} {around}")
            other = state.copy()
            self.fit(other, goal, live)
            self.emit(f"jmp {self.label_of(target)}")
            self.out.append(f"{around}:")
            self.emit(".a16" if state.wide else ".a8")

    def either(self, state, condition, target, live, next_live):
        """HI and LS: the carry and Z"""
        clear, set_ = ("CS", "CC") if state.carry < 0 else ("CC", "CS")
        if condition == "LS":
            self.jump_if(state, "EQ", target, live, next_live)
            self.jump_if(state, set_, target, live, next_live)
        else:
            around = self.fresh()
            self.emit(f"beq {around}")
            self.jump_if(state, clear, target, live, next_live)
            self.out.append(f"{around}:")
            self.emit(".a16" if state.wide else ".a8")

    def signed(self, state, condition, target, live, next_live):
        if live & FLAGS:
            raise Unsupported("flags live past a signed branch")
        if state.over == "zero":
            self.retest(state)
            if condition in ("GE", "LT"):
                self.jump_if(state, "PL" if condition == "GE" else "MI", target, live, next_live)
            elif condition == "LE":
                self.jump_if(state, "EQ", target, live, next_live)
                self.jump_if(state, "MI", target, live, next_live)
            else:
                around = self.fresh()
                self.emit(f"beq {around}")
                self.jump_if(state, "PL", target, live, next_live)
                self.out.append(f"{around}:")
            return
        if state.compare is not None and state.compare[0] in REGISTERS:
            # both turned about their top, the second in KEEP_2: carry set when the first is as great or greater
            register, text = state.compare
            compare = state.compare
            if (live | next_live) & {"A", "B"}:
                self.keep(state)
            self.width(state, True)
            own = {"X": "txa", "U": "tya", "Y": f"lda <${HOME_Y:02X}"}[register]
            first, second = (own, f"lda {text}") if condition in ("GE", "LT") else (f"lda {text}", own)
            for line in (second, "eor #$8000", f"sta <${KEEP_2:02X}", first, "eor #$8000", f"cmp <${KEEP_2:02X}"):
                self.emit(line)
            if (live | next_live) & {"A", "B"}:
                self.emit(f"lda <${KEEP_D:02X}")
            state.low = "B"
            self.lost(state)
            state.carry, state.value = 0, None
            if next_live & {"C", "Z", "N"}:
                raise Unsupported("flags live past a signed branch")
            self.jump_if(state, {"GE": "CS", "LT": "CC", "LE": "CS", "GT": "CC"}[condition], target, live, next_live)
            state.compare = compare
            return
        if state.compare is not None:
            register, text = state.compare
            wide = register == "D"
            top = 0x8000 if wide else 0x80
            digits = 4 if wide else 2
            self.width(state, wide)
            self.low(state, "B" if wide else register)
            kept = set(halves(register)) & (live | next_live)
            if text.startswith("#"):
                value = int(text[2:], 16)
                if condition in ("GT", "LE"):
                    if value == top - 1:
                        raise Unsupported("a compare with the greatest")
                    value += 1
                self.emit(f"eor #${top:0{digits}X}")
                self.emit(f"cmp #${value % (2 * top) ^ top:0{digits}X}")
                if kept or next_live & FLAGS:
                    self.emit(f"eor #${top:0{digits}X}")
                happens = "CS" if condition in ("GE", "GT") else "CC"
            else:
                # both turned about their top: KEEP_2 the register's, KEEP the memory's
                self.emit(f"pha")
                self.emit(f"eor #${top:0{digits}X}")
                self.emit(f"sta <${KEEP_2:02X}")
                self.emit(f"lda {text}" if not text.endswith(",s") else "lda ERROR")
                self.emit(f"eor #${top:0{digits}X}")
                self.emit(f"cmp <${KEEP_2:02X}")       # (carry set: the memory's is as great or greater)
                if condition in ("GE", "LT"):           # (register >= memory: not greater, so the other way about)
                    self.emit(f"sta <${KEEP_2:02X}")
                    self.out.pop()
                    self.out.pop()
                    self.emit(f"pha")
                    self.emit(f"lda <${KEEP_2:02X}")
                    self.emit(f"cmp 1,s")
                    self.emit(f"sta <${KEEP_2:02X}")
                    self.emit("pla")
                self.emit("pla")
                happens = {"GE": "CS", "LT": "CC", "LE": "CS", "GT": "CC"}[condition]
            self.lost(state)
            state.carry = 0
            compare = state.compare
            self.jump_if(state, happens, target, live, next_live)
            state.compare = compare
            if next_live & FLAGS:
                if next_live & {"C", "Z", "N"}:
                    self.emit(f"cmp {text}")
                    state.true = state.zero = True
                    state.carry = -1
            return
        if state.over == "real" and state.true:
            first, second = self.fresh(), self.fresh()
            if condition == "LE":
                self.jump_if(state, "EQ", target, live, next_live)
            if condition == "GT":
                self.emit(f"beq {second}")
            less = condition in ("LT", "LE")
            self.emit(f"bvs {first}")
            self.jump_if(state, "MI" if less else "PL", target, live, next_live)
            self.emit(f"bra {second}")
            self.out.append(f"{first}:")
            self.jump_if(state, "PL" if less else "MI", target, live, next_live)
            self.out.append(f"{second}:")
            return
        raise Unsupported(f"a signed branch after {state.over}")

    def leave(self, state, place, live):
        """A return, the accumulator as this one's callers expect it"""
        if state.stack:
            raise Unsupported("a return with something on the stack")
        if "V" in live and state.over != "zero":
            # N = less and Z = equal, as if V were 0 (what a signed branch after the call takes: State.over)
            if state.compare is None or state.compare[0] != "D" or live & {"C"}:
                raise Unsupported("V is live at a return")
            text, equal, less, done = state.compare[1], self.fresh(), self.fresh(), self.fresh()
            self.low(state, "B")
            self.width(state, True)
            for line in (f"sta <${KEEP_D:02X}", "eor #$8000", f"sta <${KEEP_2:02X}", f"lda {text}", "eor #$8000",
                         f"cmp <${KEEP_2:02X}", f"beq {equal}", f"bcs {less}", "lda #$0001", f"bra {done}"):
                self.emit(line)
            self.out.append(f"{less}:")
            self.emit("lda #$8000")
            self.emit(f"bra {done}")
            self.out.append(f"{equal}:")
            self.emit("lda #$0000")
            self.out.append(f"{done}:")
            self.set_flags(state, None)
            self.back(state, live)
            live = live - {"V"}
        wanted = State(False, self.program.returns_low[place])
        wanted.carry = 1
        self.fit(state, wanted, live)
        self.emit("rts")

    def call(self, state, place, code, live):
        """A call to a place, and the state after it"""
        if code.target is not None:
            target = self.program.calls[place]
            if target in self.program.inside:
                goal = self.at_label.setdefault(target, self.entry_state(target))
                needed = self.program.live_in[target]
                kept = state.stack
                state.stack = ()
                self.fit(state, goal, needed)
                label = self.label_of(target)
                if target in self.far and any(back in self.program.dropping for back in self.program.leads[target]):
                    raise Unsupported(f"{label} returns to its caller's caller: it has to be in this unit")
                self.emit(f"jsr {label}")
                returns = self.program.leads[target]
                low = next((self.program.returns_low[back] for back in returns if back not in self.program.dropping), "B")
            else:
                kept = state.stack
                state.stack = ()
                self.fit(state, self.table_state(), frozenset("AB"))
                self.emit(f"jsr {self.label_of(target)}")
                low = "B"
        else:
            kept = state.stack
            self.through(state, code)
            state.stack = ()
            self.emit(f"jsr through_jump")
            low = "B"
        after = State(False, low, kept)
        after.true = after.zero = True
        after.carry = 1
        if code.target is not None and target in self.program.inside and "V" in self.program.live_after[place]:
            after.over = "zero"     # (leave)
        return after

    def through(self, state, code):
        """JUMP = where a table's entry goes, D as it was"""
        operand = code.operands[0]
        if not (operand.indirect and operand.kind == "accumulator"):
            raise Unsupported(code.text)
        self.keep(state)
        self.point(state, operand)
        self.emit(f"lda (<${POINTER:02X})")
        self.emit(f"sta <${JUMP:02X}")
        self.emit(f"lda <${KEEP_D:02X}")
        state.low = "B"
        self.width(state, False)
        self.lost(state)

    # ---- the whole ----

    def one(self, state, place):
        """An instruction; the state after it, or None if nothing goes on"""
        program = self.program
        code = program.code[place]
        live = frozenset(program.live_after[place])
        core, register = parts(code)
        operand = code.operands[0] if code.operands else None
        self.carry_over = "C" in live and "C" not in uses_and_defines(code)[1]
        if code.condition is not None:
            self.branch(state, code, place, live)
            return state
        if core in ("bra", "lbra") or (core == "jmp" and code.target is not None):
            target = program.target(place)
            wanted_live = program.live_in.get(target, frozenset("XABU"))
            goal = self.go(state, target, wanted_live, lambda label: self.emit(f"jmp {label}"))
            if goal is not None:
                self.fit(state, goal, wanted_live)
                self.emit(f"jmp {self.label_of(target)}")
            return None
        if core == "jmp":
            if state.stack:
                raise Unsupported("a jump with something on the stack")
            self.through(state, code)
            self.emit("jmp through_jump")
            return None
        if core in ("bsr", "lbsr", "jsr"):
            return self.call(state, place, code, live)
        if core in ("dbjnz", "dxjnz"):
            if live & FLAGS:
                raise Unsupported("flags of a count")
            if core == "dxjnz":
                self.emit("dex")
            else:
                self.width(state, False)
                self.low(state, "B")
                self.emit("dec a")
            self.lost(state)
            state.value = None
            target = program.target(place)
            self.jump_if(state, "NE", target, program.live_in[target], frozenset())
            return state
        if core == "st" and operand.kind == "extended" and operand.value in (0x1FC2, 0x1FB9, 0x1FBA):
            return state            # (the board's registers: which RAM the program sees, the layers' colours)
        if core == "tst" and operand is not None and operand.mode == "indexed" and operand.reg == "Y" and not live & {"A"}:
            self.load(state, "A", operand, live)
            return state
        if core == "rts":
            self.leave(state, place, live)
            return None
        if core == "pushs":
            self.push(state, operand.registers, live)
            return state
        if core in ("pulls", "puls"):
            leaving = "PC" in operand.registers
            self.pull(state, operand.registers, live, place)
            if leaving:
                self.leave(state, place, live)
                return None
            return state
        if core == "bset":
            # U bytes from X on = A, or U words = D
            if live & FLAGS:
                raise Unsupported("BSET's flags")
            again, done = self.fresh(), self.fresh()
            words = code.mnemonic.endswith("w")
            self.width(state, words)
            self.low(state, "A")        # (the high byte comes first)
            self.emit("cpy #$0000")
            self.emit(f"beq {done}")
            self.out.append(f"{again}:")
            self.emit("sta a:$0000,x")
            self.emit("inx")
            if words:
                self.emit("inx")
            self.emit("dey")
            self.emit(f"bne {again}")
            self.out.append(f"{done}:")
            self.set_flags(state, None, true=False)
            state.carry = 0
            return state
        if core in ("setln", "nop"):
            return state        # (the bank's number is already in the page, where the program keeps it)
        following = program.code.get(place + code.length)
        if place + code.length in program.labels:
            following = None if following is None or following.condition is None else following
        if core == "ld":
            self.load(state, register, operand, live)
        elif core == "st":
            self.store(state, register, operand, live)
        elif core in ("add", "sub", "cmp", "adc", "sbc"):
            self.arithmetic(state, core, register, operand, live, following)
        elif core in ("and", "or", "eor", "bit"):
            self.logic(state, core, register, operand, live)
        elif core == "lea":
            self.lea(state, register, operand, live)
        elif core == "tfr":
            self.transfer(state, operand.source, operand.destination, live)
        elif core == "exg":
            self.width(state, False)
            state.low = "A" if state.low == "B" else "B"       # (the halves change their names)
            state.value = {"A": "B", "B": "A"}.get(state.value)
        elif core == "bmove":
            # U bytes from Y on to X on
            if live & (FLAGS | {"A", "B", "Y"}):
                raise Unsupported("BMOVE's registers")
            again = self.fresh()
            self.width(state, False)
            self.out.append(f"{again}:")
            for line in (f"lda (<${HOME_Y:02X})", "sta a:$0000,x", "inx", f"inc <${HOME_Y:02X}", "bne :+",
                         f"inc <${HOME_Y + 1:02X}"):
                self.emit(line)
            self.out.append(":")
            self.emit("dey")
            self.emit(f"bne {again}")
            self.set_flags(state, None, true=False)
            state.carry = 0
        elif core == "sex":
            self.low(state, "B")
            self.width(state, True)
            skip = self.fresh()
            self.emit("and #$00FF")
            self.emit("bit #$0080")
            self.emit(f"beq {skip}")
            self.emit("ora #$FF00")
            self.out.append(f"{skip}:")
            self.set_flags(state, "D", true=False)
        elif core == "mul":
            if live & {"C"}:
                raise Unsupported("MUL's carry")
            self.width(state, True)
            # the SA-1's own multiplier (signed 16 bits by 16: both halves made words)
            for line in ("pha", "and #$00FF", "sta f:$002251", "pla", "xba", "and #$00FF", "sta f:$002253", "nop",
                         "lda f:$002306"):
                self.emit(line)
            state.low = "B"
            self.set_flags(state, "D")
            state.carry = 0
        elif core == "div":
            self.divide(state, live)
        elif core in ("inc", "dec", "clr", "neg", "com", "asl", "lsr", "asr", "rol", "ror", "tst", "abs"):
            if register in ("M", "W"):
                self.change(state, core, operand, live, register == "W")
            else:
                count = operand.value if operand is not None and operand.mode == "immediate" else 1
                self.inherent(state, core, register, live, count)
        else:
            raise Unsupported(code.text)
        return state

    def divide(self, state, live):
        """X and B = X / B and the rest, 0 and 0 for B 0"""
        if live & FLAGS:
            raise Unsupported("DIV's flags")
        self.keep(state)
        none, done = self.fresh(), self.fresh()
        self.emit("and #$00FF")
        self.emit(f"beq {none}")
        self.emit("jsr divide_x")
        self.emit(f"bra {done}")
        self.out.append(f"{none}:")
        self.emit("tax")
        self.out.append(f"{done}:")
        state.low = "B"
        if "A" in live:
            self.width(state, False)
            self.emit("xba")
            self.emit(f"lda <${KEEP_D + 1:02X}")
            state.low = "A"
        self.set_flags(state, None, true=False)
        state.carry = 0

    def write(self):
        program = self.program
        problems = []
        for entry in sorted(program.entries):
            try:
                self.at_label[entry] = self.entry_state(entry)
            except Unsupported as problem:
                if program.owner_name(entry) in self.by_hand:
                    continue
                self.at_label[entry] = self.table_state()
                if self.own is None or program.owner_name(entry) in self.own:
                    problems.append(f"{entry:06X}: {problem}   [{program.owner_name(entry)}, "
                                    f"which takes {''.join(sorted(program.live_in[entry]))}]")
        state, before = None, None
        for place in program.places:
            if before is not None and state is not None and before != place:
                self.go_on(state, before, problems)
                state = None
            if self.own is not None and program.owner_name(place) not in self.own:
                if before is not None and state is not None:
                    self.go_on(state, before, problems)
                state = before = None
                continue
            if place not in program.live_in and program.owner_name(place) not in self.by_hand:
                state = None        # (dead: nothing leads there)
                before = None
                continue
            if program.owner_name(place) in self.by_hand:
                if state is not None and place in program.names:    # (the routine before it goes on into it)
                    self.width(state, False)
                    self.emit(f"jmp {program.names[place]}")
                before = place + program.code[place].length
                state = None
                continue
            if place in program.labels:
                goal = self.at_label.get(place)
                live = program.live_in.get(place, frozenset())
                if state is not None:
                    if goal is None:
                        goal = self.at_label[place] = self.clean(state, live)
                    self.place = place
                    try:
                        self.fit(state, goal, live)
                    except Unsupported as problem:
                        problems.append(f"{place:06X} (reached from above): {problem}")
                if goal is None:
                    goal = self.at_label[place] = self.table_state()     # (reached only from below)
                    if live & (FLAGS):
                        goal.carry, goal.true, goal.zero = 1, True, True
                if place in program.names:
                    self.out.append("")
                self.out.append(f"{self.label_of(place)}:")
                self.emit(".a16" if goal.wide else ".a8")
                state = goal.copy()
            elif state is None:
                before = None
                continue            # (nothing goes there)
            self.place = place
            code = program.code[place]
            self.out.append(f"    ; {place:06X} {code.text}")
            try:
                state = self.one(state, place)
                if place in CARRY_CLEAR:
                    self.emit("clc")
                    state.carry = 1
            except (Unsupported, IndexError) as problem:
                problems.append(f"{place:06X} {code.text}: {problem}   [{program.owner_name(place)}]")
                state = State(False, "B") if code.flow not in ("return", "jump") else None
                if state:
                    state.true = state.zero = True
                    state.carry = 1
            before = place + code.length
        return problems


    def go_on(self, state, place, problems):
        """The code goes on at a place that is not written after it"""
        try:
            if place in self.program.inside:
                goal = self.at_label.get(place) or self.table_state()
                self.fit(state, goal, self.program.live_in.get(place, frozenset()))
            self.emit(f"jmp {self.label_of(place)}")
        except Unsupported as problem:
            problems.append(f"{place:06X} (gone on to): {problem}")


def owner_name(self, place):
    return self.names[self.starts[bisect.bisect_right(self.starts, place) - 1]]


Program.owner_name = owner_name


# stage_boss_turn_toward's branches on N and V, one after the other (BLT, BVS, BVS), come to N alone: a BMI and a BRA
REPLACED = {0x03C1B7: {"text": "BMI    $61BF", "condition": "mi", "target": 0x61BF},
            0x03C1B9: {"mnemonic": "bra", "text": "BRA    $61C0", "flow": "jump", "condition": None, "target": 0x61C0},
            # football_player_start_charge's: the same
            0x03C48E: {"text": "BMI    $6498", "condition": "mi", "target": 0x6498},
            0x03C490: {"mnemonic": "bra", "text": "BRA    $6492", "flow": "jump", "condition": None, "target": 0x6492},
            0x03C496: {"mnemonic": "bra", "text": "BRA    $6492", "flow": "jump", "condition": None, "target": 0x6492},    # (never now)
            # football_player_run's sign of a word: its first byte's
            0x03C4F5: {"mnemonic": "tst", "text": "TST    #$0F,X"},
            # stage_boss_player_is_near's and its likes' distances, never less than 0, after a PULLS: without a sign the carry has it
            **{place: {"text": f"BCC    ${target:X}", "condition": "cc"} for place, target in
               ((0x03CF5C, 0x6F9E), (0x03C20F, 0x6223), (0x03C21F, 0x6223), (0x03A161, 0x6175), (0x03A171, 0x6175))},
            # football_player_start_tackle's branch that a CLR before it has decided
            0x03C674: {"mnemonic": "nop", "text": "NOP", "flow": "normal", "operands": [], "condition": None, "target": None}}

# the bonus rounds' addresses of the 1800 page in a register, and what is counted from one of them to the arcade's RAM
SPARE_PLACES = {0x0201D3: 0x2700, 0x020224: 0x2700, 0x02025B: 0x2700, 0x020302: 0x2700, 0x021178: 0x2700, 0x0211E2: 0x2700,
                0x021280: 0x2700, 0x0211DA: -0x2700, 0x0211F7: -0x2700,
                0x020221: -0xA00}     # (48F0, in the direct page: bonus.s's bonus_results_read_places keeps what it reads at 3EF0 too)

# story_actor_run's pointer to the players' presses (4842), which are in the direct page: what it reads through it
SPARE_PLACES[0x03E1EF] = -0x4800
IN_PAGE = {0x03E1F6}

# what the analysis takes for a routine's address in a table, and is not: two of barney_animations
NOT_CODE = {0x31F7C}


def load(set_name="simpsons2p"):
    sys.argv = [sys.argv[0], "--set", set_name]
    sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "core")]
    import game_profile
    from konami_cpu import analysis as konami_analysis
    image = game_profile.rom.build_program(game_profile.rom.load_set(game_profile.ROM))
    analysis = konami_analysis.Analysis(image, konami_analysis.load_symbols(game_profile.SYMBOLS))
    analysis.run()
    for place, change in REPLACED.items():
        analysis.instructions[place] = dataclasses.replace(analysis.instructions[place], **change)
    for place, by in SPARE_PLACES.items():
        code = analysis.instructions[place]
        operand = code.operands[0]
        field = "value" if operand.mode == "immediate" else "disp"
        analysis.instructions[place] = dataclasses.replace(code, operands=[
            dataclasses.replace(operand, **{field: getattr(operand, field) + by}), *code.operands[1:]])
    for place in NOT_CODE:
        analysis.data_words.pop(place, None)
    analysis.data_words[0x03BA3C] = 0x03A6F3        # stage 8's boss's 31st state, which symbols.txt's count leaves out
    names = {int(match[1], 16): match[2] for match in
             re.finditer(r"^([0-9A-F]{6})\s+func\s+(\w+)", game_profile.SYMBOLS.read_text(encoding="utf-8"), re.M)}
    names |= BODIES
    if STAGE > 1:
        # a bank's vector (a LBRA to code that has no name of its own, and would be the end of the routine before it)
        for place, name in sorted(names.items()):
            code = analysis.instructions.get(place)
            if code is not None and code.mnemonic == "lbra" and code.target is not None and 0x6000 <= code.target < 0x8000:
                names.setdefault((place & ~0x1FFF) + code.target - 0x6000, f"{name}_body")
    return bytes(image), analysis, names


def wanted_of(unit, names):
    """The unit's routines: its list's, and the bodies that load names"""
    wanted = file_of(unit, "txt").read_text().split()
    there = set(names.values())
    return wanted + [f"{name}_body" for name in wanted if f"{name}_body" in there and f"{name}_body" not in wanted]


# where the banks' entry vectors (a LBRA each) go, when symbols.txt has the name at the vector alone
BODIES = {0x02136D: "wrestler_update_body", 0x024024: "stage_1_end_body",
          0x040D66: "rank_update_body", 0x078FD5: "floor_cell_under_body", 0x0790E4: "clear_enemy_objects_body",
          0x07B164: "stage_players_still_in", 0x03CFDC: "hurry_up_body"}


HEADER = """; made by ports/snes/translate/translate.py: do not edit
.p816
.smart -
.i16
.a8
.import ARCADE_PAGE, TRAPPED
"""
# the stage whose code and tables these are: the environment's SNES_STAGE
STAGE = int(os.environ.get("SNES_STAGE", "1"))
APART = 0 if STAGE == 1 else 0xFE0000      # where the stage's program sees what is not in its block (build.py)
OUT = ROOT / "build" / "snes" / ("translated" if STAGE == 1 else f"translated{STAGE}")
# the code is in units, each with its bank: UNIT.txt has its routines and UNIT.s what is written by hand (and here its
# declarations). A routine another unit has is called through far_NAME; one in two units is written in both
UNITS = {
    "enemies": """.import ENEMY_FRAME, ENEMY_FRAME_BANK
.import ANIMATION_WINDOW : far, ANIMATION_SET : far, ANIMATION_LIST : far, ANIMATION_BANK : far
.export enemies_update_far : far, objects_move_far : far, animate_far : far
.export spawn_far : far, children_far : far, events_far : far
.export FIXED_START : far, WINDOW_START : far
""",
    "players": """.export players_update_far : far, collisions_far : far, second_sprites_far : far
""",
    "scenery": """.export scenery_far : far
""",
    "stage": """.export opening_far : far, over_far : far, exit_far : far, ending_far : far, ending_story_far : far, rank_far : far
""",
}
if STAGE == 3:
    UNITS["stage"] = UNITS["stage"].replace("rank_far : far", "rank_far : far, play_end_far : far")
if STAGE in (5, 6, 7, 8):
    UNITS["stage"] = UNITS["stage"].replace("rank_far : far", "rank_far : far, closing_far : far")
if STAGE == 8:
    UNITS["stage"] = UNITS["stage"].replace("rank_far : far", "rank_far : far, entrance_far : far, robot_story_far : far")
if STAGE > 1:
    UNITS["own"] = {3: ".export scroll_far : far\n", 7: ".export scroll_far : far\n"}.get(STAGE, "")      # (what no other stage has: its boss's, and its own enemies')
if STAGE == 4:                  # (the two bonus rounds are in this stage's program: bonus.s)
    UNITS["bonus"] = ".export bonus_intro_far : far, bonus_contest_far : far\n"
# the window's 8 KB are the goons' bank, 20. Tables of other banks are laid where it or the fixed program have code, which
# is not needed: (unit whose code their tables of code name, bank, places in the window, how far they move)
WINDOW_BANK = 20
FIXED = 0x78000                 # the program's place of 8000-FFFF
OVERLAYS = [
    ("players", 31, range(0x7E5B, 0x7F00), -0x1D00),    # the second sprites'
    ("enemies", 21, range(0x7518, 0x7A00), -0x1000),    # the fat goons'
    ("enemies", 23, range(0x7BE1, 0x7CA0), -0x1000),    # the fireman goon's
    ("players", 28, range(0x7D51, 0x7FD5), -0x1000),    # the players'
    ("scenery", 0x3B, range(0xF457, 0xF4DF), 0),        # the fixed program's own: list 1's routines by type
]
FIXED_CODE = range(0x8200, 0xB700)      # no table there
for _unit, _bank, _places in (
        ("enemies", 21, range(0x7A00, 0x8000)),     # the police car's
        ("scenery", 22, range(0x7A14, 0x8000)),     # stage 1's scenery, the obstacles
        ("scenery", 23, range(0x6151, 0x61A9)),     # the bystanders', the food's, the bird's, the clouds'
        ("scenery", 23, range(0x785E, 0x7BE1)),
        ("scenery", 23, range(0x7CA0, 0x8000)),
        ("scenery", 27, range(0x63C6, 0x6900)),     # the doors'
        ("scenery", 30, range(0x7ECC, 0x7F08)),     # HURRY UP's
        ("stage", 16, range(0x7E09, 0x7EC1)),       # the wrestler's
        ("stage", 18, range(0x7700, 0x7760)),       # the stage's end's
        ("stage", 18, range(0x7962, 0x79A4)),
        ("stage", 31, range(0x662E, 0x6634)),       # the actors' scripts
        ("stage", 31, range(0x68A7, 0x69B4)),
        ("stage", 31, range(0x7000, 0x7E5B)),
        ("stage", 31, range(0x7F00, 0x8000)),
        ("stage", 32, range(0x78E1, 0x7930))):      # the rank's
    _at = max([FIXED_CODE.start] + [places.stop + by for _, _, places, by in OVERLAYS if by > 0])
    _by = (_at - _places.start + 0xFF) & ~0xFF       # (the low bytes stay as they are)
    OVERLAYS.append((_unit, _bank, _places, _by))
    assert _places.stop + _by <= FIXED_CODE.stop


def home(bank):
    """Where the cartridge's bank (32 KB) is: the first 2 MB at 00, the rest at 80"""
    return bank if bank < 0x40 else bank + 0x40


# the tables a later stage needs, besides those that stay where stage 1 has them
STAGE_TABLES = {
    # Krustyland
    2: (("own", 19, range(0x600C, 0x602B)),         # the boss's
        ("own", 19, range(0x7903, 0x796F)),
        ("own", 19, range(0x79F8, 0x8000)),
        ("scenery", 21, range(0x79F1, 0x8000)),     # the doors', the vendors', the waves'
        ("scenery", 22, range(0x7A14, 0x8000)),     # the obstacles', the rabbits'
        ("scenery", 23, range(0x6151, 0x61A9)),     # the rides', the clown's
        ("scenery", 23, range(0x785E, 0x7BE1)),
        ("scenery", 23, range(0x7CA0, 0x8000)),
        ("own", 30, range(0x78BB, 0x7B67)),         # the scripted objects'
        ("own", 30, range(0x7FAA, 0x7FCC)),
        ("scenery", 27, range(0x63C6, 0x685D)),     # the doors'
        ("scenery", 30, range(0x7ECC, 0x7F08)),     # HURRY UP's
        ("stage", 18, range(0x7700, 0x772A)),       # the stage's end's
        ("stage", 18, range(0x77BA, 0x7830)),
        ("stage", 18, range(0x7962, 0x79A4)),
        ("stage", 18, range(0x7E40, 0x7E60)),
        ("stage", 31, range(0x662E, 0x6634)),       # the actors' scripts
        ("stage", 31, range(0x68A7, 0x69B4)),
        ("stage", 31, range(0x7000, 0x7E5B)),
        ("stage", 31, range(0x7F00, 0x8000)),
        ("stage", 32, range(0x78E1, 0x7930))),      # the rank's
    # the forest and the cemetery
    3: (("own", 19, range(0x7930, 0x793C)),         # the lift's, the door's
        ("own", 19, range(0x7A61, 0x7A81)),
        ("own", 19, range(0x7CBC, 0x7CD6)),
        ("enemies", 25, range(0x78A4, 0x78D8)),      # the props that bounce off
        ("own", 19, range(0x7FF3, 0x7FF9)),
        ("scenery", 21, range(0x79F1, 0x7D6C)),     # the waves', the cemetery's pieces'
        ("scenery", 21, range(0x7E89, 0x7EDF)),
        ("scenery", 22, range(0x7A98, 0x7BB2)),     # what lies about
        ("scenery", 22, range(0x7C6D, 0x7DDB)),
        ("scenery", 22, range(0x7F2B, 0x7F75)),
        ("scenery", 23, range(0x6151, 0x61A9)),     # the food's
        ("scenery", 23, range(0x7A00, 0x7AE6)),
        ("own", 24, range(0x7880, 0x7B0E)),         # the zombies', the ghosts'
        ("own", 30, range(0x78BB, 0x7B67)),         # the scripted objects', the bosses'
        ("scenery", 30, range(0x7ECC, 0x7EDC)),     # HURRY UP's, with the boss's after it
        ("own", 30, range(0x7EDC, 0x7F62)),
        ("own", 30, range(0x7FAA, 0x8000)),
        ("stage", 31, range(0x662E, 0x6634)),
        ("stage", 31, range(0x68A7, 0x69B4)),
        ("stage", 31, range(0x7000, 0x7E5B)),
        ("stage", 31, range(0x7F00, 0x8000)),
        ("stage", 32, range(0x78E1, 0x7930))),
    # Moe's Tavern
    4: (("bonus", 16, range(0x7B80, 0x7E09)),       # the bonus rounds'
        ("scenery", 21, range(0x79F1, 0x7D80)),     # the waves', Moe's
        ("scenery", 21, range(0x7E19, 0x7E53)),     # the props'
        ("enemies", 21, range(0x7E6F, 0x7E7F)),     # Bleeding Gums Murphy's
        ("scenery", 21, range(0x7F0B, 0x7F63)),     # the goon's hat's
        ("own", 19, range(0x7CBC, 0x7CD6)),         # the balloon that is shot at
        ("enemies", 25, range(0x78A4, 0x78D8)),
        ("scenery", 22, range(0x7A98, 0x7B20)),     # what lies about, the counter's, what rises and comes down
        ("scenery", 22, range(0x7BD0, 0x7C1E)),
        ("scenery", 22, range(0x7C6D, 0x7D2F)),
        ("scenery", 22, range(0x7D9B, 0x7DDB)),
        ("scenery", 22, range(0x7F9B, 0x7FAB)),
        ("scenery", 23, range(0x6151, 0x61A9)),     # the food's
        ("scenery", 23, range(0x7A68, 0x7AE6)),
        ("own", 24, range(0x7EA0, 0x7ED8)),         # the guests'
        ("own", 24, range(0x7F1C, 0x8000)),
        ("scenery", 27, range(0x6410, 0x6418)),     # the doors'
        ("scenery", 27, range(0x64EC, 0x65B0)),
        ("own", 30, range(0x78BB, 0x7B67)),         # the scripted objects'
        ("own", 30, range(0x7D70, 0x7DEC)),         # the football player's
        ("scenery", 30, range(0x7ECC, 0x7EDC)),     # HURRY UP's
        ("own", 30, range(0x7FAA, 0x8000)),
        ("stage", 31, range(0x662E, 0x6634)),
        ("stage", 31, range(0x68A7, 0x69B4)),
        ("stage", 31, range(0x7000, 0x7E5B)),
        ("stage", 31, range(0x7F00, 0x8000)),
        ("stage", 32, range(0x78E1, 0x7930))),
    # the gorge
    5: (("scenery", 21, range(0x79F1, 0x7D6C)),     # the waves'
        ("scenery", 21, range(0x7E19, 0x7E53)),     # the props'
        ("enemies", 25, range(0x78A4, 0x78D8)),
        ("scenery", 22, range(0x7A98, 0x7B30)),     # what lies about, the boulder's, the rocks', what is shaken, the animals'
        ("scenery", 22, range(0x7C6D, 0x7D2F)),
        ("scenery", 22, range(0x7D9B, 0x7F15)),
        ("scenery", 22, range(0x7F67, 0x7F83)),
        ("scenery", 23, range(0x6151, 0x61A9)),     # the food's, who carries it, the birds'
        ("scenery", 23, range(0x7A68, 0x7BC5)),
        ("scenery", 23, range(0x7EE1, 0x7FA5)),
        ("own", 24, range(0x7B0E, 0x7C6F)),         # the lumberjacks', the gorillas'
        ("own", 30, range(0x78BB, 0x7B67)),         # the scripted objects'
        ("own", 30, range(0x7DEC, 0x7ECC)),         # the bear's
        ("scenery", 30, range(0x7ECC, 0x7EDC)),     # HURRY UP's
        ("own", 30, range(0x7FAA, 0x8000)),
        ("stage", 18, range(0x771A, 0x7732)),       # the stage's end's
        ("stage", 18, range(0x77BA, 0x7830)),
        ("stage", 18, range(0x7962, 0x7996)),
        ("stage", 31, range(0x662E, 0x6634)),
        ("stage", 31, range(0x68A7, 0x69B4)),
        ("stage", 31, range(0x7000, 0x7E5B)),
        ("stage", 31, range(0x7F00, 0x8000)),
        ("stage", 32, range(0x78E1, 0x7930))),
    # Dreamland
    6: (("scenery", 21, range(0x79F1, 0x7D6C)),     # the waves'
        ("scenery", 21, range(0x7E19, 0x7E53)),     # the props'
        ("enemies", 21, range(0x7E7F, 0x7EA1)),     # the balls' the boss leaves
        ("enemies", 25, range(0x78A4, 0x78D8)),
        ("enemies", 25, range(0x7D9E, 0x8000)),     # the workers', the saxophones'
        ("scenery", 22, range(0x7A98, 0x7B58)),     # what lies about
        ("scenery", 22, range(0x7C6D, 0x7D2F)),
        ("scenery", 22, range(0x7D9B, 0x7DDB)),
        ("scenery", 22, range(0x7F2B, 0x7F75)),
        ("scenery", 23, range(0x6151, 0x61A9)),     # the food's
        ("scenery", 23, range(0x7A68, 0x7AE6)),
        ("scenery", 23, range(0x7CA0, 0x7D98)),
        ("scenery", 23, range(0x7E49, 0x7E91)),
        ("own", 24, range(0x6FB1, 0x6FB9)),         # the knights', the cloud devils'
        ("own", 24, range(0x7C6F, 0x7EF4)),
        ("own", 26, range(0x72FC, 0x730C)),         # the boss's
        ("own", 26, range(0x7754, 0x8000)),
        ("own", 30, range(0x78BB, 0x7B67)),         # the scripted objects'
        ("scenery", 30, range(0x7ECC, 0x7EDC)),     # HURRY UP's
        ("own", 30, range(0x7F42, 0x8000)),
        ("stage", 18, range(0x7732, 0x7740)),       # the stage's end's
        ("stage", 18, range(0x77BA, 0x7830)),
        ("stage", 18, range(0x7962, 0x7996)),
        ("stage", 31, range(0x662E, 0x6634)),
        ("stage", 31, range(0x68A7, 0x69B4)),
        ("stage", 31, range(0x7000, 0x7E5B)),
        ("stage", 31, range(0x7F00, 0x8000)),
        ("stage", 32, range(0x78E1, 0x7930))),
    # Channel 6
    7: (("own", 17, range(0x7980, 0x7AA0)),         # the boss's, his helpers'
        ("scenery", 21, range(0x79F1, 0x7D80)),     # the waves', who has the star's place
        ("enemies", 21, range(0x7E53, 0x7E6F)),     # the posters'
        ("scenery", 21, range(0x7F0B, 0x7F63)),     # the goon's hat's
        ("own", 25, range(0x78A4, 0x7DB6)),     # the ninjas', the robots'
        ("own", 25, range(0x7E62, 0x8000)),     # the lift's goons', the octopuses'
        ("scenery", 22, range(0x7A98, 0x7B58)),     # what lies about, what is shaken
        ("scenery", 22, range(0x7C6D, 0x7D2F)),
        ("scenery", 22, range(0x7D9B, 0x7DDB)),
        ("scenery", 22, range(0x7E11, 0x7F2F)),
        ("scenery", 23, range(0x6151, 0x61A9)),     # the food's, who reads the news, the birds'
        ("scenery", 23, range(0x7A68, 0x7AE6)),
        ("scenery", 23, range(0x7C91, 0x7CA8)),
        ("scenery", 23, range(0x7F51, 0x7FA5)),
        ("own", 24, range(0x7F30, 0x7F4A)),
        ("scenery", 27, range(0x6410, 0x64EC)),     # the doors'
        ("own", 30, range(0x78BB, 0x7B67)),         # the scripted objects'
        ("scenery", 30, range(0x7ECC, 0x7EDC)),     # HURRY UP's
        ("own", 30, range(0x7FAA, 0x8000)),
        ("stage", 18, range(0x774A, 0x7766)),       # the closing scenes'
        ("stage", 18, range(0x77BA, 0x790A)),
        ("stage", 31, range(0x662E, 0x6634)),
        ("stage", 31, range(0x68A7, 0x69B4)),
        ("stage", 31, range(0x7000, 0x7E5B)),
        ("stage", 31, range(0x7F00, 0x8000)),
        ("stage", 32, range(0x78E1, 0x7930))),
    # the Springfield Nuclear Power Plant
    8: (("own", 29, range(0x7A00, 0x7DE8)),         # Smithers', the robot's
        ("own", 30, range(0x7D70, 0x7DEC)),
        ("enemies", 21, range(0x7E53, 0x7E6F)),     # the posters'
        ("enemies", 21, range(0x7D44, 0x7D60)),
        ("scenery", 22, range(0x7A98, 0x7B58)),     # what lies about, the bombs
        ("scenery", 22, range(0x7BB2, 0x7BD0)),
        ("own", 19, range(0x7FF9, 0x8000)),        # the door's
        ("own", 16, range(0x7EC1, 0x7EC5)),
        ("scenery", 22, range(0x7C6D, 0x7D2F)),
        ("scenery", 22, range(0x7D9B, 0x7DDB)),
        ("scenery", 30, range(0x7ECC, 0x7EDC)),     # HURRY UP's
        ("stage", 18, range(0x7700, 0x770A)),       # the scenes' before and after
        ("stage", 18, range(0x7766, 0x79E4)),
        ("stage", 31, range(0x662E, 0x6634)),
        ("stage", 31, range(0x68A7, 0x69B4)),
        ("stage", 31, range(0x7000, 0x7E5B)),
        ("stage", 31, range(0x7E77, 0x8000)),
        ("stage", 32, range(0x78E1, 0x7930))),
}
if STAGE > 1:
    # the tables all the stages have stay where stage 1 has them; the rest where there is room, the largest first:
    # the fixed program's code, then the goons' bank's own code in the window (6085-75C5, where 7000 on is the stage's list)
    OVERLAYS = [OVERLAYS[0], ("enemies", 21, range(0x7518, 0x79F1), -0x1000), ("enemies", 23, range(0x7BE1, 0x7C91 if STAGE == 7 else 0x7CA0), -0x1000), OVERLAYS[3], ("scenery", 0x3B, range({3: 0xF415, 4: 0xF411, 6: 0xF413}.get(STAGE, 0xF417), 0xF4DF), 0)]
    _free = [[FIXED_CODE.start, FIXED_CODE.stop], [0x6100, 0x615B], [0x6200, 0x6518], [0x6A00, 0x6BE1], [0x6CA0, 0x6D51],
             [0x7300, 0x75C6]]
    for _unit, _bank, _places in sorted(STAGE_TABLES[STAGE], key=lambda overlay: -len(overlay[2])):
        for _room in _free:
            _by = (_room[0] - _places.start + 0xFF) & ~0xFF     # (the low bytes stay as they are)
            if _places.stop + _by <= _room[1]:
                OVERLAYS.append((_unit, _bank, _places, _by))
                _room[0] = _places.stop + _by
                break
        else:
            raise SystemExit(f"no room for bank {_bank}'s tables at {_places.start:X}")


def file_of(unit, kind):
    """The unit's list (txt) or what is written by hand (s): a stage's own, UNIT_2, where it has one"""
    own = Path(__file__).resolve().parent / f"{unit}_{STAGE}.{kind}"
    return own if STAGE > 1 and own.exists() else Path(__file__).resolve().parent / f"{unit}.{kind}"


def in_window(place, value):
    """Where the console has what the code at place knows at value"""
    for _, bank, places, by in OVERLAYS:
        if place >> 13 == bank and value in places:
            return value + by
    return value


def pointer_words(image):
    """{place of a word of the overlays that points into its own bank's: where that is now}: the fields and tables of
    symbols.txt that are pointers, the hit boxes of the objects' setups, and POINTER_TABLES"""
    import game_profile
    text = game_profile.SYMBOLS.read_text(encoding="utf-8")
    sizes = {match[1]: int(match[2], 16) for match in re.finditer(r"^struct (\w+) ([0-9A-F]+)", text, re.M)}
    fields = defaultdict(list)
    for match in re.finditer(r"^field (\w+) ([0-9A-F]+) \w+ u16[ \t]+(\w+)", text, re.M):
        fields[match[1]].append(int(match[2], 16))
    places = set()
    for match in re.finditer(r"^([0-9A-F]{6}) +table +\w+\[(\d+)\] +(\w+)[ \t]*(\w*)", text, re.M):
        start, count, kind, of = int(match[1], 16), int(match[2]), match[3], match[4]
        if kind == "u16" and of:
            places |= {start + 2 * number for number in range(count)}
        for number in range(count) if kind in fields else ():
            places |= {start + sizes[kind] * number + field for field in fields[kind]}
    for match in re.finditer(r"^([0-9A-F]{6}) +data +(\w+)", text, re.M):
        if match[2].endswith("_setup"):
            places.add(int(match[1], 16) + 2)
    for start, count in POINTER_TABLES:
        places |= {start + 2 * number for number in range(count)}
    found = {}
    for place in places:
        value = image[place] << 8 | image[place + 1]
        now = in_window(place, value)
        if now != value and in_window(place, (place & 0x1FFF) + 0x6000) != (place & 0x1FFF) + 0x6000:
            found[place] = now
    # the scripts' variables at 1800: story_actor_wait_for_object's, story_actor_face_object's, story_actor_set_variable's and
    # story_actor_random_player_faces's operand
    for place in range(0x3F150, 0x3FE5B):
        value = image[place - 3] == 0x18 and image[place - 2] >> 3 == 9       # (18 is what a variable gets, before the next 18)
        if image[place + 1] == 0x18 and not value and (image[place] in (0x10, 0x14, 0x18) or image[place - 1] == 0x12):
            # (stage 1's end faces a player by the object 184B points to; that is no object's address but two bytes of
            # others, and the arcade reads a colour there, less than his place: 1852's object is at 0)
            found[place + 1] = VARIABLES + (0x52 if image[place + 2] == 0x4B else image[place + 2])
    return found


# the last two of the 16 entries of what touches a player (039E8D; player_take_touches allows them: "CMPB #$10"), which the
# analysis leaves out: 0E is Krustyland's trampoline
MISSED_ENTRIES = {0x39EA9: 0x39589, 0x39EAB: 0x397A0, 0x3DF7E: 0x3D74E}

# the pointers symbols.txt has no type for: (place, words)
POINTER_TABLES = (
    (0x2B64E, 1), (0x2B7C8, 1), (0x2FC57, 1), (0x2FC85, 1),
    (0x3655D, 4), (0x3650A, 4),     # the doors' lists of goons
    (0x3F078, 108),         # the actors' scripts
    (0x2FFB1, 1), (0x2FFB5, 1), (0x2FFB9, 1),
    (0x2DFA1, 2), (0x2FB2A, 4),
    (0x2BDC4, 1), (0x2BDC8, 1), (0x2BDCC, 1),       # Krustyland's doors' lists of who comes out
    (0x2BDCE, 1), (0x2BDD5, 1), (0x2BDDE, 1),
    (0x2FA70, 3), (0x2FA78, 1), (0x2FA7E, 1), (0x2FA84, 1),
    (0x2FB7C, 3), (0x2FB84, 1), (0x2FB8A, 1), (0x2FB90, 1), (0x2FB94, 3),   # what is carried
    (0x3D8BB, 10),
    (0x2DE3F, 1), (0x2DE43, 1), (0x2DE47, 1), (0x2DE4B, 1), (0x2DE4F, 1), (0x2DE53, 1),     # what is shaken: when it drops food
) + (tuple(
    # the paths of the boss's chain: each ends with where it goes on, and where to after that
    (0x34000 + end - 0x6000, 2) for end in (0x7A55, 0x7A7C, 0x7B03, 0x7C0A, 0x7C61, 0x7C98, 0x7CDF, 0x7D26, 0x7D6D, 0x7DD4, 0x7E7B, 0x7E92, 0x7EA9,
                                            0x7F30, 0x7F57, 0x7F9E)) + ((0x359E4, 1), (0x359E8, 1), (0x359EC, 1)) if STAGE == 6 else ()) + (
    # Channel 6: the lift's lists of goons, the robots' sparks by the frame
    ((0x36498, 4), (0x33C16, 16), (0x33C3C, 10), (0x33C76, 10)) if STAGE == 7 else ())


def pieces_of(fixed):
    """The window, or the fixed program, in order: (segment, unit, the program's place, bytes)"""
    base, end, origin = (0x8000, 0x10000, FIXED) if fixed else (0x6000, 0x8000, WINDOW_BANK * 0x2000)
    pieces, at = [], base

    def add(unit, start, size):
        if size:
            pieces.append((f"{'FIXED' if fixed else 'WINDOW'}_{len(pieces)}", unit, start, size))
    for unit, bank, places, by in sorted(OVERLAYS, key=lambda overlay: overlay[2].start + overlay[3]):
        if (places.start + by >= 0x8000) == fixed:
            add("enemies", origin + at - base, places.start + by - at)
            add(unit, bank * 0x2000 + places.start - 0x6000, len(places))
            at = places.stop + by
    add("enemies", origin + at - base, end - at)
    return pieces


def segments(fixed, bank):
    """The linker's lines for them"""
    return "\n".join(f"    {segment}: load = {bank}, type = ro;" for segment, *_ in pieces_of(fixed))


VARIABLES = 0x3F00      # where the 1800 page is (HEADER)
LAST = None     # the last Writer
BY_HAND = Path(__file__).resolve().parent / "by_hand.s"


PROGRAM = None


def program_of(image, analysis, names):
    """All the units' routines, analysed together: they hand each other the registers alike"""
    global PROGRAM
    if PROGRAM is None:
        units = [set(wanted_of(unit, names)) for unit in UNITS]
        PROGRAM = Program(image, analysis, names, sorted(set().union(*units)), units)
    return PROGRAM


def write_file(image, analysis, names, unit, out, near, called=()):
    """The assembly of a unit's routines (UNIT.txt); what could not be translated. called: {place: label} of what the
    other units call here"""
    global LAST
    wanted, hand = wanted_of(unit, names), file_of(unit, "s")
    program = program_of(image, analysis, names)
    writer = LAST = Writer(program, near, set(wanted))
    writer.by_hand = set(re.findall(r"^(\w+):", BY_HAND.read_text() + (hand.read_text() if hand.exists() else ""), re.M))
    problems = writer.write()
    # how a hand-written routine's callers take the accumulator: B low, or A alone
    lows = [f"{name}_low_b = {int(program.returns_low[back] == 'B')}" for place, name in names.items()
            if name in writer.by_hand and place in program.entries
            for back in [place for place in program.leads[place] if place not in program.dropping][:1]]
    # (what is written by hand names a bank's table, wherever that is now, TABLE_BANK_PLACE)
    lows += [f"TABLE_{bank}_{place} = ${in_window(int(bank) << 13, int(place, 16)):04X}" for bank, place in
             sorted(set(re.findall(r"TABLE_(\d+)_([0-9A-F]{4})", hand.read_text() if hand.exists() else "")))]
    text = [HEADER + UNITS[unit]] + lows + [f'.segment "{unit.upper()}"'] + improve(writer.out) \
        + ['.include "by_hand.s"'] + ([f'.include "{hand.name}"'] if hand.exists() else [])
    # the tables of code: which places hold an address, and what is there
    pieces = [(segment, start, size) for segment, owner, start, size in pieces_of(True) + pieces_of(False) if owner == unit]
    entries = {place: target for place, target in {**analysis.data_words, **MISSED_ENTRIES}.items()
               if any(start <= place < start + size for _, start, size in pieces)}
    pointers = pointer_words(image)
    text.append("through_jump:\n    jmp (ARCADE_PAGE + $%02X)" % JUMP)
    text.append("""divide_x:
    ; X = X / the byte KEEP_D, and the rest in A (16 bits), by the SA-1's divider, whose dividend has a sign: one past
    ; 7FFF is halved first
    .a16
    lda #$0001
    sta f:$002250
    lda <$KEEP_D
    and #$00FF
    pha
    txa
    bmi :+
    sta f:$002251
    lda 1,s
    sta f:$002253
    nop
    nop
    lda f:$002306
    tax
    lda f:$002308
    sta 1,s
    bra :++++
:   lsr a
    sta f:$002251
    lda 1,s
    sta f:$002253
    nop
    nop
    lda f:$002306
    asl a
    pha
    txa
    lsr a
    lda f:$002308
    rol a
    cmp 3,s
    bcc :+
    sbc 3,s
    tax
    pla
    inc a
    bra :++
:   tax
    pla
:   phx
    tax
    pla
    sta 1,s
:   lda #$0000
    sta f:$002250
    pla
    rts
""".replace("$KEEP_D", f"${KEEP_D:02X}"))
    text.append("""translated_trap:
    ; what is not translated: its place is on the stack
    rep #$20
    .a16
    pla
    sta a:TRAPPED + 2
    pla
    sta a:TRAPPED
stopped_%s:
    bra stopped_%s
""" % (unit, unit))
    for target in entries.values():
        writer.label_of(target)
    for place in sorted(entries.values()):
        if place in writer.far and any(back in program.dropping for back in program.leads[place]):
            problems.append(f"{names.get(place)} returns to its caller's caller, from a table of another unit")
    for place, label in sorted(writer.far.items()):
        text.append(f"far_{label}:\n    jsl from_far_{label}\n    rts")
        text.append(f".import from_far_{label} : far")
    for place, label in sorted(dict(called).items()):
        text.append(f"from_far_{label}:\n    jsr {label}\n    rtl")
        text.append(f".export from_far_{label} : far")
    for place in sorted(writer.traps):
        text.append(f"trap_{place:06X}:\n    pea ${place & 0xFFFF:04X}\n    pea ${place >> 16:04X}\n    jmp translated_trap")
    for segment, start, size in pieces:
        text.append(f'.segment "{segment}"')
        if segment == "FIXED_0":
            text.append("FIXED_START:")
        elif segment == "WINDOW_0":
            text.append("WINDOW_START:")
        at = start
        for place in sorted(place for place in {**entries, **pointers} if start <= place < start + size):
            if place < at:
                continue
            if place > at:
                text.append(f'    .incbin "program.bin", ${at:06X}, ${place - at:04X}')
            if place in pointers:
                value = pointers[place]
                text.append(f"    .byte ${value >> 8:02X}, ${value & 0xFF:02X}")
            else:
                text.append(f"    .word .loword({writer.label_of(entries[place])})")
            at = place + 2
        if at < start + size:
            text.append(f'    .incbin "program.bin", ${at:06X}, ${start + size - at:04X}')
    out.write_text("\n".join(text) + "\n", encoding="ascii")
    print(f"{unit}: {sum(program.owner_name(place) in writer.own for place in program.places)} instructions of {len(wanted)} routines, "
          f"{len(writer.traps)} places left to traps, {len(writer.far)} routines of other units")
    for problem in problems:
        print("  not translated:", problem)
    return len(problems)


def main():
    unit, out = sys.argv[1], Path(sys.argv[2])
    image, analysis, names = load()
    return bool(write_file(image, analysis, names, unit, out, set()))


if __name__ == "__main__":
    sys.exit(main())
