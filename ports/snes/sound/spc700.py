"""
Name:        spc700.py
Description: a small assembler for the SPC700, the Super Nintendo's sound processor (ca65 has none): the instructions the driver uses

A line: "label:", "name = value", or an instruction, "; comment" after it. Values are Python expressions of the names; $ is a
hexadecimal number's mark. The direct page and absolute forms are told by the "!" before an absolute place.
"""
import re

# the operands' shape (what a value is: # a byte, d a direct page place, ! an absolute one, r a branch) and the opcode
FORMS = {
    "mov a,#": 0xE8, "mov a,d": 0xE4, "mov a,d+x": 0xF4, "mov a,!": 0xE5, "mov a,!+x": 0xF5, "mov a,!+y": 0xF6, "mov a,[d]+y": 0xF7,
    "mov x,#": 0xCD, "mov x,d": 0xF8, "mov x,!": 0xE9, "mov y,#": 0x8D, "mov y,d": 0xEB, "mov y,d+x": 0xFB, "mov y,!": 0xEC,
    "mov a,x": 0x7D, "mov a,y": 0xDD, "mov x,a": 0x5D, "mov y,a": 0xFD, "mov x,sp": 0x9D, "mov sp,x": 0xBD,
    "mov d,a": 0xC4, "mov d,x": 0xD8, "mov d,y": 0xCB, "mov d,#": 0x8F, "mov d,d": 0xFA, "mov d+x,a": 0xD4, "mov d+x,y": 0xDB,
    "mov !,a": 0xC5, "mov !,x": 0xC9, "mov !,y": 0xCC, "mov !+x,a": 0xD5, "mov !+y,a": 0xD6, "mov [d]+y,a": 0xD7, "mov (x)+,a": 0xAF,
    "movw ya,d": 0xBA, "movw d,ya": 0xDA, "addw ya,d": 0x7A, "subw ya,d": 0x9A, "cmpw ya,d": 0x5A, "incw d": 0x3A, "decw d": 0x1A,
    "adc a,#": 0x88, "adc a,d": 0x84, "sbc a,#": 0xA8, "sbc a,d": 0xA4, "adc d,#": 0x98, "sbc d,#": 0xB8, "adc a,d+x": 0x94,
    "cmp a,!+x": 0x75, "sbc a,!+x": 0xB5, "cmp a,#": 0x68, "cmp a,d": 0x64, "cmp x,#": 0xC8, "cmp x,d": 0x3E, "cmp y,#": 0xAD, "cmp d,#": 0x78, "cmp y,d": 0x7E, "cmp a,d+x": 0x74,
    "and a,#": 0x28, "and a,d": 0x24, "or a,#": 0x08, "or a,d": 0x04, "eor a,#": 0x48, "or d,#": 0x18, "and d,#": 0x38, "and a,!+x": 0x35,
    "or d,d": 0x09, "and d,d": 0x29, "or a,!+x": 0x15, "and a,!+y": 0x36,
    "inc a": 0xBC, "dec a": 0x9C, "inc x": 0x3D, "dec x": 0x1D, "inc y": 0xFC, "dec y": 0xDC, "inc d": 0xAB, "dec d": 0x8B,
    "inc d+x": 0xBB, "asl a": 0x1C, "lsr a": 0x5C, "rol a": 0x3C, "xcn a": 0x9F, "mul ya": 0xCF, "clrc": 0x60, "setc": 0x80, "nop": 0x00,
    "clrp": 0x20, "di": 0xC0, "ret": 0x6F, "push a": 0x2D, "pop a": 0xAE, "push x": 0x4D, "pop x": 0xCE, "push y": 0x6D, "pop y": 0xEE,
    "bra r": 0x2F, "beq r": 0xF0, "bne r": 0xD0, "bcc r": 0x90, "bcs r": 0xB0, "bmi r": 0x30, "bpl r": 0x10, "dbnz d,r": 0x6E,
    "dbnz y,r": 0xFE, "jmp !": 0x5F, "jmp [!+x]": 0x1F, "call !": 0x3F, "cbne d,r": 0x2E,
}
REGISTERS = {"a", "x", "y", "ya", "sp"}


def operand(text, branch):
    """The operand's shape and its value's expression"""
    text = text.strip()
    if text in REGISTERS or text == "(x)+":
        return text, None
    if text.startswith("#"):
        return "#", text[1:]
    match = re.fullmatch(r"\[!(.+)\+x\]", text)
    if match:
        return "[!+x]", match[1]
    match = re.fullmatch(r"\[(.+)\]\+y", text)
    if match:
        return "[d]+y", match[1]
    match = re.fullmatch(r"(!?)(.+?)(\+[xy])?", text)
    return (match[1] or ("r" if branch else "d")) + (match[3] or ""), match[2]


def value_of(text, names):
    return eval(text.replace("$", "0x").replace("/", "//"), {}, names)


def assemble(source, start, names=None):
    names = dict(names or {})
    lines, at = [], start
    for line in source.split("\n"):
        line = line.split(";")[0].strip()
        if not line:
            continue
        if re.fullmatch(r"\w+:", line):
            names[line[:-1]] = at
            continue
        match = re.fullmatch(r"(\w+)\s*=\s*(.+)", line)
        if match:
            names[match[1]] = value_of(match[2], names)
            continue
        if line.startswith(".word"):
            values = [value.strip() for value in line[5:].split(",")]
            lines.append((at, None, values, line))
            at += 2 * len(values)
            continue
        word, _, rest = line.partition(" ")
        parts = [part for part in rest.split(",")] if rest.strip() else []
        shapes = [operand(part, index == len(parts) - 1 and (word.startswith("b") or word in ("dbnz", "cbne"))) for index, part in enumerate(parts)]
        form = (word + " " + ",".join(shape for shape, _ in shapes)).strip()
        if form not in FORMS:
            raise SystemExit(f"spc700: {line!r} ({form!r})")
        values = [(shape, value) for shape, value in shapes if value is not None]
        lines.append((at, FORMS[form], values, line))
        at += 1 + sum(2 if "!" in shape else 1 for shape, _ in values)
    data = bytearray()
    for at, opcode, values, line in lines:
        if opcode is None:
            for value in values:
                data += value_of(value, names).to_bytes(2, "little")
            continue
        data.append(opcode)
        # a direct page place's two operands are the other way round in the program
        for shape, text in (values if opcode in (0x6E, 0x2E) else reversed(values)):
            value = value_of(text, names)
            if shape == "r":
                step = value - (at + (3 if len(values) == 2 else 2))
                if not -128 <= step <= 127:
                    raise SystemExit(f"spc700: {line!r}: too far ({step})")
                data.append(step & 255)
            elif "!" in shape:
                data += (value & 0xFFFF).to_bytes(2, "little")
            else:
                if not -128 <= value <= 255:
                    raise SystemExit(f"spc700: {line!r}: {value:X} is not a byte")
                data.append(value & 255)
    return bytes(data), names
