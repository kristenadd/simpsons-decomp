"""
Name:        animations.py
Description: the animations of the scene's characters: their lists and steps, which show this console's frames

A step is 4 bytes: 10 marks a hit, the low digit is how many sprites less one; its time; where its sprites are. One with
80 is the end: where to go on, by the step's number (81) or an animation's (80).
"""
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


def read(image, name, character=None, own=None, wanted=None):
    """(the bank's place, the window's part its list and steps are in, {place of a step's address: the sprites' place in
    the window}, {that place: count}, {a wanted animation: its steps' part}); with animations wanted, theirs alone"""
    if name is not None:
        character, _, wanted = {**SETS, **SELECT, **STORY}[name]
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
        elif not table < step < 0x8000:     # (the list is over: what follows is a step no animation starts at)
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


def windows(image, place_of, bank_of):
    """The assembly of the lists and steps; place_of(name, place) is what a step holds for a frame, bank_of(name) the
    bank it is in. By an object's character: how far its set's places are from the arcade's, its list of animations
    (0: a set that is not here), and the bank"""
    lines, tables = [], {"SET": [0] * 256, "LIST": [0] * 256, "BANK": [0] * 256}
    at = START
    for name, (character, _, _) in SETS.items():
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
    return "\n".join(head + ["ANIMATION_WINDOW:"] + lines) + "\n"
