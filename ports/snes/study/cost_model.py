"""
Name:        cost_model.py
Description: what each instruction of the 053248's program would cost the Super Nintendo's 65816, in master clocks

Usage: python ports/snes/study/cost_model.py OUT_FILE [--set SET]     (speed.py runs it)

An estimate, not a translation. A clock count is the 65816's bytes and cycles of the sequence that does the same:
6 a byte fetched from fast ROM or an internal cycle, 8 a byte of work RAM. Two ways to translate:
  mechanical  a translator that keeps the 053248's memory as it is (words high byte first, so an XBA a word), holds two
              of its X, Y, U in the 65816's X and Y and the third in the direct page, reloading them after every
              label, and changes the accumulator's width where the code does
  tuned       the same work with words in the console's order, and the three pointers' reloads and the width changes
              only half as often, as a hand-written or a well optimised loop has them
Branches count as taken 60 % of the time. Work with the arcade's video chips is priced as plain memory: what stands in
for it (the sprite list, the copies to the video RAM) is apart (README.md).
Writes a line an instruction: place, mechanical, tuned (block moves: +N a byte moved, by U), function's place.
"""
import bisect
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(sys.argv[1])
sys.argv = [sys.argv[0]] + (sys.argv[2:] or ["--set", "simpsons2p"])
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "core")]
import game_profile  # noqa: E402
from konami_cpu import analysis as konami_analysis  # noqa: E402

ROM, WORK = 6, 8


def cost(fetched=0, inner=0, data=0):
    return ROM * (fetched + inner) + WORK * data


XBA = WIDTH = cost(1, 2)
LOAD_POINTER = SAVE_POINTER = cost(2, 0, 2)
READS = {"lda", "ldb", "ldd", "ldx", "ldy", "ldu", "lds", "adda", "addb", "addd", "adca", "adcb", "suba", "subb", "subd",
         "sbca", "sbcb", "cmpa", "cmpb", "cmpd", "cmpx", "cmpy", "cmpu", "cmps", "anda", "andb", "ora", "orb", "eora",
         "eorb", "bita", "bitb"}
STORES = {"sta", "stb", "std", "stx", "sty", "stu", "sts"}
MODIFIES = {"inc", "dec", "clr", "neg", "com", "asl", "lsr", "asr", "rol", "ror", "tst"}
SIGNED = {"GE", "LT"}
SIGNED_EQUAL = {"GT", "LE"}


def base(name):
    """An instruction's name without its width: (name, 16 bits?, the register it works on)"""
    if name in READS or name in STORES:
        return name[:-1], name[-1] in "dxyus", name[-1]
    return name, False, ""


class Block:
    """What the 65816 holds as a straight run of code goes on"""

    def __init__(self):
        self.pointers, self.wide, self.half = [], None, None


def address(operand, state, wide):
    """(clocks to reach the operand, clocks of the access with its instruction, clocks of pointer reloads)"""
    data = 2 if wide else 1
    if operand.mode == "immediate":
        return 0, cost(3 if wide else 2), 0
    if operand.mode != "indexed":
        return 0, cost(3, 0, data), 0
    if operand.kind == "direct":
        reach, access = 0, cost(2, 0, data)
        return reach, access, 0
    if operand.kind == "extended":
        reach, access = 0, cost(3, 0, data)
        if operand.indirect:
            reach += cost(3, 0, 2) + cost(2, 0, 2)
        return reach, access, 0
    reload = 0
    if operand.reg in ("X", "Y", "U"):
        if operand.reg not in state.pointers:
            reload = LOAD_POINTER
            if len(state.pointers) == 2:
                reload += SAVE_POINTER
                state.pointers.pop(0)
            state.pointers.append(operand.reg)
        else:
            state.pointers.remove(operand.reg)
            state.pointers.append(operand.reg)
    access = cost(3, 1, data) if operand.reg != "S" else cost(2, 1, data)
    reach = 0
    if operand.kind.startswith(("postinc", "predec")):
        reach = cost(1, 1) * (2 if operand.kind.endswith("2") else 1)
    elif operand.kind == "accumulator":
        # the pointer plus A, B or D into an index: keep it, add, move, use
        reach = cost(3) + cost(1, 1) + cost(2, 0, 2) + cost(1, 1) + cost(2, 0, 2)
    if operand.indirect:
        reach += cost(3, 1, 2) + cost(1, 1)
    return reach, access, reload


def price(instruction, state):
    """(mechanical, tuned, tuned's extra a byte of U)"""
    name = instruction.mnemonic.lower().split()[0]
    operands = instruction.operands
    if name in ("bmove", "move"):
        # MVN, 7 cycles a byte, after its registers are set
        return cost(12, 6), cost(12, 6), cost(3, 2, 2)
    if name in ("bset", "bset2", "bsetw"):
        return cost(9, 3), cost(9, 3), (cost(3, 1, 2) + cost(2, 2) + cost(2, 1)) // (4 if name == "bsetw" else 2)
    if instruction.condition is not None:
        branch = (cost(2, 1) * 6 + cost(2) * 4) // 10
        if instruction.condition in ("HI", "LS"):
            branch += cost(2)
        elif instruction.condition in SIGNED:
            branch += cost(2) + cost(3) // 2
        elif instruction.condition in SIGNED_EQUAL:
            branch += 2 * cost(2) + cost(3) // 2
        if name.startswith("lb"):
            branch += cost(2)
        return branch, branch, 0
    if name in ("bra", "lbra", "brn", "lbrn"):
        return (cost(3), cost(3), 0)
    if name in ("bsr", "lbsr"):
        # a third of the calls go to another bank
        call = (2 * cost(3, 1, 2) + cost(4, 1, 3)) // 3
        return call, call, 0
    if name in ("jsr", "jmp"):
        reach = access = 0
        if operands and operands[0].mode == "indexed":
            reach, access, _ = address(operands[0], state, True)
        both = reach + access + (cost(3, 1, 2) if name == "jsr" else cost(3, 1, 2))
        return both, both, 0
    if name in ("rts", "rti"):
        back = (2 * cost(1, 3, 2) + cost(1, 2, 3)) // 3 if name == "rts" else cost(1, 2, 4)
        return back, back, 0
    if name in ("pushs", "pushu", "puls", "pulls", "pulu", "pullu"):
        total = 0
        for register in operands[0].registers:
            size = 1 if register in ("A", "B", "CC", "DP") else 2
            total += cost(1, 1 if name.startswith("push") else 2, size)
            if register == "PC":
                total += cost(1, 1)
        return total, total, 0
    if name in ("tfr", "exg"):
        both = cost(1, 1) if name == "tfr" else 3 * cost(2, 0, 2)
        return both + cost(2, 0, 2), both, 0
    if name == "setln":
        return cost(10, 4, 3), cost(8, 3, 2), 0
    if name.startswith("lea"):
        reach, _, reload = address(operands[0], state, True)
        target = name[-1].upper()
        if target != "S" and target not in state.pointers:
            state.pointers = (state.pointers + [target])[-2:]
        if operands[0].kind == "offset":
            step = abs(operands[0].disp)
            move = step * cost(1, 1) if step <= 3 else cost(1, 1) + cost(1, 1) + cost(3) + cost(1, 1)
        else:
            move = cost(1, 1)
        return reach + move + reload + (WIDTH if state.wide is False else 0), reach + move + reload // 2, 0
    if name in ("dbjnz", "dxjnz"):
        return (cost(1, 1) + cost(2, 1), cost(1, 1) + cost(2, 1), 0)
    if name == "mul":
        # the console's multiplier: two bytes out, eight cycles, the product back
        both = 2 * cost(3, 0, 1) + cost(3, 3) + cost(3, 0, 2)
        return both + 2 * XBA, both, 0
    if name == "lmul":
        both = 4 * (cost(3, 0, 1) * 2 + cost(3, 1) + cost(3, 0, 2) + cost(3, 1, 2))
        return both, both, 0
    if name.startswith("div"):
        both = cost(9, 9, 6) + cost(3, 0, 4)
        return both, both, 0
    if name == "abx":
        both = cost(2, 0, 2) + cost(1, 1) + cost(1, 1) + cost(3) + cost(1, 1)
        return both + WIDTH, both, 0
    if name == "sex":
        both = cost(3) + cost(2) + cost(2) + cost(3)
        return both, both, 0
    if name in ("nop",):
        return 0, 0, 0
    if name in ("andcc", "orcc", "sync", "cwai"):
        return cost(2, 1), cost(2, 1), 0
    core, wide, register = base(name)
    # inherent (ASLA, CLRD, NEGD...), shifts by a count (LSRDI #n), and the memory's
    if not operands or (name.endswith("di") and operands[0].mode == "immediate") or operands[0].mode != "indexed" \
            and core not in ("ld", "st") and register == "" and name not in READS:
        wide = name.rstrip("i").endswith("d")
        times = operands[0].value if operands and name.endswith("di") else 1
        body = max(1, times) * cost(1, 1)
        if name.startswith(("neg", "abs")):
            body = cost(3) + cost(1, 1)
        if name.startswith("clr"):
            body = cost(3 if wide else 2)
        extra = 0
        if state.wide is not None and state.wide != wide:
            extra += WIDTH
        half = None if wide else name[-1]
        if half and state.half and half != state.half:
            extra += XBA
        state.wide, state.half = wide, half or state.half
        return body + extra, body + extra // 2, 0
    if core in ("ld", "st") and register in "xyus" and register:
        reach, access, reload = address(operands[0], state, True)
        if register != "s":
            wanted = register.upper()
            if wanted in state.pointers:
                state.pointers.remove(wanted)
            state.pointers = (state.pointers + [wanted])[-2:]
        swap = 0 if operands[0].mode == "immediate" else 2 * cost(1, 1) + XBA
        # an indexed load of an index goes through the accumulator
        through = cost(1, 1) if operands[0].mode == "indexed" and operands[0].reg in ("X", "Y", "U") else 0
        return reach + access + reload + swap + through, reach + access + reload // 2 + through, 0
    if name in MODIFIES or name.rstrip("w").rstrip("a") in MODIFIES:
        wide = name.endswith("w")
        times = 1
        size = 2 if wide else 1
        reach, access, reload = address(operands[0], state, wide)
        if core == "tst" or name == "tst":
            body = access
        elif name.startswith("clr"):
            body = access
        else:
            body = access + times * (cost(0, 1, size))
        extra = 0
        if state.wide is not None and state.wide != wide:
            extra += WIDTH
        state.wide = wide
        swap = 2 * XBA + 2 * cost(3, 0, 2) if wide and not name.startswith(("clr", "tst")) else 0
        return reach + body + reload + extra + swap, reach + body + reload // 2 + extra // 2, 0
    if name in READS or name in STORES:
        reach, access, reload = address(operands[0], state, wide)
        extra = 0
        if register in "ab":
            if state.half and state.half != register:
                extra += XBA
            state.half = register
        if register in "abd":
            if state.wide is not None and state.wide != wide:
                extra += WIDTH
            state.wide = wide
        body = access + (cost(1, 1) if core in ("add", "sub") else 0)
        swap = XBA if wide and operands[0].mode != "immediate" else 0
        if wide and core in ("add", "sub", "cmp") and swap:
            swap = 2 * XBA + 2 * cost(2, 0, 2)      # the word is turned apart first
        return reach + body + reload + extra + swap, reach + body + reload // 2 + extra // 2, 0
    raise SystemExit(f"no price for {instruction.text}")


def main():
    found = game_profile.rom.load_set(game_profile.ROM)
    image = game_profile.rom.build_program(found)
    analysis = konami_analysis.Analysis(image, konami_analysis.load_symbols(game_profile.SYMBOLS))
    analysis.run()
    names = {int(match[1], 16): match[2] for match in
             re.finditer(r"^([0-9A-F]{6})\s+func\s+(\w+)", game_profile.SYMBOLS.read_text(encoding="utf-8"), re.M)}
    starts = sorted(names)
    targets = {konami_analysis.place_of(None, i.target) if hasattr(konami_analysis, "place_of") and i.target >= 0x8000
               else (place & ~0x1FFF) | (i.target & 0x1FFF)
               for place, i in analysis.instructions.items() if i.target is not None}
    lines, state, after = [], Block(), None
    for place in sorted(analysis.instructions):
        instruction = analysis.instructions[place]
        if place != after or place in targets:
            state = Block()
        after = place + instruction.length
        mechanical, tuned, byte = price(instruction, state)
        function = starts[max(0, bisect.bisect_right(starts, place) - 1)]
        lines.append(f"{place:06X} {mechanical} {tuned} {byte} {function:06X} {names[function]}")
    OUT.write_text("\n".join(lines) + "\n", encoding="ascii")
    print(f"{len(lines)} instructions priced")


if __name__ == "__main__":
    main()
