"""
Name:        animations.py
Description: the animations of the scene's characters: their lists and steps, which show this console's frames

A step is 4 bytes: 10 marks a hit, the low digit is how many sprites less one; its time; where its sprites are. One with
80 is the end: where to go on, by the step's number (81) or an animation's (80).
"""
import os

SPRITE = 6
START = 0x0100      # where the steps are to the lists: not 0, which is none
# name: (an object's character (+4), the palettes its own sprites have (a goon that holds a player has the player's too),
# the animations wanted)
SETS = {
    "homer": (0x01, None, None),
    "bart": (0x02, None, None),
    "goon": (0x80, {4}, None),
    "fat_goon": (0x81, {4, 5}, None),
    "fireman": (0x90, {7, 11}, None),
    "spark": (0x0E, None, None),
    "sign": (0xB1, None, None),
    "hurry_up": (0xAE, None, None),
    "marge": (0x00, None, None),
    "lisa": (0x03, None, None),
    # the opening's crowd and the closing scene
    "smithers": (0x9C, None, {0x01, 0x07}),
    "passers_by": (0xC9, None, None),
    "skater": (0xCA, None, None),
    "title": (0xC2, None, {0x00}),
    # what the street has
    "scenery": (0x0F, None, None),
    "things_04": (0x04, None, None),
    "things_05": (0x05, None, None),
    "things_09": (0x09, None, None),
    "bluebird": (0xA0, None, None),
    "things_a5": (0xA5, None, None),
    "bystander": (0xA8, None, None),
    "boy": (0xB5, None, None),
    "woman": (0x87, None, None),
    "kid": (0x93, None, None),
    "mobster": (0xC3, None, None),
    "mobster_2": (0xC4, None, None),
    "wrestler": (0x94, None, None),
}

# stage 2's, Krustyland (SNES_STAGE=2): who is there besides the players and what both stages have. The boss (9D) is drawn
# in a layer (convert.py)
if int(os.environ.get("SNES_STAGE", "1")) == 2:
    SETS = {name: SETS[name] for name in ("homer", "bart", "goon", "fat_goon", "fireman", "spark", "sign", "hurry_up", "marge", "lisa", "title",
                                          "scenery", "things_04", "things_05", "things_09", "bluebird", "things_a5", "mobster",
                                          "mobster_2")}
    SETS.update({f"park_{character:02x}": (character, None, None) for character in (
        0x06, 0x07, 0x08,       # (what a carrier puts down: carried_item_kinds)
        0x0A, 0x0B, 0x0C, 0x0D, 0x10, 0x11, 0x82, 0x84, 0x85, 0x86, 0x88, 0x95, 0x96, 0x98, 0x9C, 0x9D, 0xA2, 0xA7, 0xAB, 0xAC, 0xAD, 0xB2,
        0xC5, 0xCC, 0xCD, 0xCE, 0xD6, 0xD7)})
    SETS["title"] = (0xC2, None, {0x01})
    # those of the opening and the closing scenes, which play the same every time: what they show there
    for character, wanted in (*((face, {0x06, 0x17}) for face in range(0x0A, 0x0E)), (0x10, {*range(0x0D, 0x11), *range(0x18, 0x1C)}), (0x9C, {0x01, 0x02, 0x04, 0x06, 0x0A, 0x0E, 0x1F}),
                              (0xCC, {0x10}), (0xCD, {0x07}), (0xCE, {0x0F, 0x10, 0x11})):
        SETS[f"park_{character:02x}"] = (character, None, wanted)

# the later stages': every character's animations are named alike in all of them ("c80", the goon's), and packed, for a stage
# has more of them than fit with what the arcade has between. Who is there besides everywhere's
STAGE = int(os.environ.get("SNES_STAGE", "1"))
EVERYWHERE = (0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0E, 0x0F, 0x10, 0x80, 0x81, 0x90, 0xA0, 0xAE, 0xB0, 0xB1, 0xC2)
LATER = {
    3: (0x13, 0x82, 0x83, 0x84, 0x87, 0x91, 0x93, 0x97, 0x9A, 0x9B, 0x9C, 0xB6, 0xC3, 0xC4, 0xC6, 0xCF),
    5: (0x11, 0x82, 0x85, 0x89, 0x8B, 0x8D, 0x9C, 0x9F, 0xA2, 0xA4, 0xA6, 0xA9, 0xAF, 0xB6),
    6: (0x12, 0xB7, 0xB8, 0xB9, 0xBA, 0xBB, 0xBC, 0xBD, 0xBE, 0xBF, 0xC0, 0xC1, 0xC7, 0xD0, 0xD1, 0xD7),
    7: (0x12, 0x13, 0x82, 0x83, 0x84, 0x85, 0x8F, 0x9C, 0xA1, 0xA3, 0xA4, 0xAA, 0xB3, 0xCC),
    8: (0x11, 0x13, 0x14, 0x9C, 0xA4, 0xAA, 0xCC, 0xCD, 0xCE, 0xD2, 0xD3, 0xD4),
    4: (0x83, 0x84, 0x85, 0x87, 0x8A, 0x8C, 0x8E, 0x92, 0x9E, 0xAA, 0xB6, 0xCB, 0xD6),
}
# the palettes of a goon's own sprites (one that holds a player has the player's too)
OWN = {0x80: {4}, 0x81: {4, 5}, 0x90: {7, 11}, 0x97: {9}}
if STAGE > 2:
    SETS = {f"c{character:02x}": (character, OWN.get(character), range(0x80)) for character in sorted({*EVERYWHERE, *LATER[STAGE]})}
    if STAGE == 4:
        SETS["c9c"] = (0x9C, None, {0x0A})      # a goon's bomb as it explodes (Smithers', who isn't there)

# the select screen's faces, by character, and the players' hands: the console shows them itself (select.s)
SELECT = {
    "face_marge": (0x0A, None, {0x0A, 0x0B, *range(0x11, 0x17)}),
    "face_homer": (0x0B, None, {0x0A, 0x0B, *range(0x11, 0x17)}),
    "face_bart": (0x0C, None, {0x0A, 0x0B, *range(0x11, 0x17)}),
    "face_lisa": (0x0D, None, {0x0A, 0x0B, *range(0x11, 0x17)}),
    "hands": (0xC8, None, {0, 1}),
}

# what the story's first shot (story.s) has besides: Marge with Maggie, Smithers as he leaves the store, its door
STORY = {
    "marge_maggie": (0x11, None, {0x02}),
    "smithers_story": (0x9C, None, {0x00, 0x0A, 0x0D}),
    "story_door": (0x0E, None, {0x28}),
}

if STAGE > 1:
    SELECT, STORY = {}, {}


# and the bonus rounds', which stage 4's program has: a window of their own in the place of the stage's (../bonus.py)
BONUS = {}
if STAGE == 4:
    BONUS = {f"b{character:02x}": (character, OWN.get(character), wanted) for character, wanted in (
        *((head, {0x01, 0x02, 0x03, 0x05, 0x06, 0x08, 0x09, 0x0A, 0x0B, 0x0F, 0x10, *range(0x11, 0x17)}) for head in range(0x0A, 0x0E)),
        (0x0E, {0x01, 0x02, 0x03, *range(0x06, 0x0F), *range(0x10, 0x15), 0x29, 0x2A, 0x2B, 0x2C, 0x2E, 0x3B, 0x3C, 0x40, 0x41, 0x45, 0x46, 0x47, 0x48}),
        (0x80, {0x0D, 0x0E}), (0x90, {0x13}), (0xA4, {0x08}))}

IN_LAYER = {f"b{head:02x}": {0x08, 0x09} for head in range(0x0A, 0x0E)}         # (their faces there, which a layer shows: of these a frame has a cell alone)


# all of a character's, without what the arcade has between their steps (its sprites' lists): the cartridge's RAM has 64 KB for them
SETS = {name: (character, own, range(0x80) if wanted is None else wanted) for name, (character, own, wanted) in SETS.items()}


# the characters that have animations before their list: packed (range(0x80)), for their part is not in one piece
BEFORE = {0x0A, 0x0B, 0x0C, 0x0D, 0x82, 0x85, *((0xB6, 0xB7) if STAGE > 2 else ()), *((0xBF,) if STAGE == 6 else ())}


def read(image, name, character=None, own=None, wanted=None):
    """(the bank's place, the window's part its list and steps are in, {place of a step's address: the sprites' place in
    the window}, {that place: count}, {a wanted animation: its steps' part}); with animations wanted, theirs alone"""
    if name is not None:
        character, _, wanted = {**SETS, **SELECT, **STORY, **BONUS}[name]
    entry = 0x7E5F3 + 2 * (character & 0x7F) if character & 0x80 else 0x7E5C9 + 2 * character
    bank = image[entry] * 0x2000

    def word(address):
        return image[bank + address - 0x6000] << 8 | image[bank + address - 0x5FFF]
    table = word(0x6000 + image[entry + 1])
    first, last, number = 0x8000, table, 0
    steps, frames, parts = {}, {}, {}
    while table + 2 * number < first and number < 0x80:
        step = word(table + 2 * number)
        if name in SELECT and 0x6000 < step < table:
            pass                            # (another face's)
        elif character in BEFORE and 0x6000 < step < table:
            pass                            # (one of its animations is before its list)
        elif not table < step < 0x8000 or not 0x6000 < word(step + 2) < 0x8000:     # (the list is over: what follows is a step no animation starts at)
            break
        else:
            first = min(first, step)
        start = step
        while not image[bank + step - 0x6000] & 0x80:
            shown = word(step + 2)
            if wanted is None or number in wanted:
                steps[step + 2] = shown
                frames[shown] = max(frames.get(shown, 0), (image[bank + step - 0x6000] & 15) + 1)
            step += 4
        last = max(last, step + 4)
        if wanted and number in wanted:
            parts[number] = range(start, step + 4)
        number += 1
    return bank, range(table, last), steps, frames, parts


def windows(image, place_of, bank_of, sets=None):
    """The assembly of the lists and steps; place_of(name, place) is what a step holds for a frame, bank_of(name) the
    bank it is in. By an object's character: how far its set's places are from the arcade's, its list of animations
    (0: a set that is not here), and the bank. And how many bytes it is"""
    lines, tables = [], {"SET": [0] * 256, "LIST": [0] * 256, "BANK": [0] * 256}
    at = START
    for name, (character, _, _) in (sets or SETS).items():
        bank, part, steps, _, wanted = read(image, name)
        if wanted:
            # a list of its own, where the animations that are not wanted have 0, and the others' steps alone
            list_ = [0] * 0x80
            tables["LIST"][character], tables["BANK"][character] = at, bank_of(name)
            at += 2 * len(list_)
            moved = {}
            for number, own in wanted.items():
                list_[number] = at
                moved.update({step: at + step - own.start for step in own})
                at += len(own)
            lines.append("    .dbyt " + ", ".join(f"${place:04X}" for place in list_))
            for own in wanted.values():
                for step in range(own.start, own.stop, 4):
                    place = bank + step - 0x6000
                    lines.append(f"    .byte ${image[place]:02X}, ${image[place + 1]:02X}")
                    if image[place] & 0x80:
                        lines.append(f"    .dbyt ${moved[image[place + 2] << 8 | image[place + 3]]:04X}")
                    else:
                        lines.append(f"    .word ${place_of(name, steps[step + 2]):04X}")
            continue
        move = at - part.start
        tables["SET"][character] = move & 0xFFFF
        tables["LIST"][character] = at
        tables["BANK"][character] = bank_of(name)
        done = part.start
        for step in sorted(steps):
            if step > done:
                lines.append(f'    .incbin "program.bin", ${bank + done - 0x6000:06X}, ${step - done:04X}')
            lines.append(f"    .word ${place_of(name, steps[step]):04X}")
            done = step + 2
        if part.stop > done:
            lines.append(f'    .incbin "program.bin", ${bank + done - 0x6000:06X}, ${part.stop - done:04X}')
        at += len(part)
    head = [".p816", ".export ANIMATION_WINDOW : far, ANIMATION_SET : far, ANIMATION_LIST : far, ANIMATION_BANK : far", '.segment "ANIMATIONS"']
    for name, values in tables.items():
        head.append(f"ANIMATION_{name}:")
        head += ["    .word " + ", ".join(f"${value:04X}" for value in values[row:row + 8]) for row in range(0, 256, 8)]
    return "\n".join(head + ["ANIMATION_WINDOW:"] + lines) + "\n", 3 * 512 + at - START
