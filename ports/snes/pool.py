"""
Name:        pool.py
Description: the cartridge's 8 MB: who has which part of them, and the sprites that the stages share

The SA-1 shows 7 of the 8 blocks of a megabyte at once. A stage's program begins the block that has its number (less one), for
the console's bank 0 is a block's first 32 KB; whatever stage it is, the blocks 1 to 3 are at 20-3F and 80-BF, in halves of banks,
and 4 to 6 at D0-FF. So what is in those is at the same place for all stages. Block 0 is there for stage 1 alone (at C0-CF), and
block 7 for
stages 5 to 8: a stage from 5 on has its own at C0, and in that one's place the last.

The sprites: a character's frames are in the cartridge once, whatever stages have it, in one bank, and a cell is there once
whatever frames it is in (cells.py).
"""
import pickle

import cells as sprite_cells

BLOCK, BANK = 0x100000, 0x8000
BLOCK_CELLS = 4             # the video RAM is given to frames in blocks of 4 cells (main.s)


LAST = 8                        # the last stage


def words(values):
    return b"".join(value.to_bytes(2, "little") for value in values)


def program_block(stage):
    return stage - 1


def blocks_of(stage):
    """The blocks a stage sees besides those all do, 1 to 3"""
    return range(4, 8) if stage > 4 else (0, 4, 5, 6) if stage == 1 else (4, 5, 6)


def seen(place, stage=None):
    """Where a stage sees a place of the cartridge: its own block at C0. Whoever has one of 4 to 6 has the last in its other place"""
    block, at = divmod(place, BLOCK)
    own = stage and program_block(stage)
    if stage and block > 3:
        block = 0 if block == own else own if block == 7 else block
    if block in (1, 2, 3):
        return (0x20 + (at >> 15) + (0 if block == 1 else 0x40 + 0x20 * (block - 1))) << 16 | 0x8000 | at & 0x7FFF
    return (0xC0 + (0 if block in (0, 7) else 16 * (block - 3)) << 16) + at


class Room:
    """What is free of the cartridge: [place, bytes] that are in one bank each"""

    def __init__(self):
        self.free = []
        self.data = bytearray(b"\xFF" * (8 * BLOCK))
        for block in range(8):
            size = BANK if block in (1, 2, 3) else 2 * BANK
            for at in range(0, BLOCK, size):
                first = max(at, BANK)       # (the program's)
                if at + size > first:
                    self.free.append([block * BLOCK + first, at + size - first])

    def take(self, size, stages, what="", blocks=None):
        """A place for that many bytes, in one bank, that all these stages see: where it fits best. Those of one stage's own block
        first, which are no use to others"""
        there = {1, 2, 3}.union(set.intersection(*[set(blocks_of(stage)) for stage in stages]))
        best = None
        for index, (place, room) in enumerate(self.free):
            block = place // BLOCK
            if room >= size and block in (blocks or there):
                score = block not in (0, 7), room
                if best is None or score < best[0]:
                    best = score, index
        if best is None:
            raise SystemExit(f"the cartridge is full: {size} bytes of {what}; there are {self.left() >> 10} KB, in pieces")
        entry = self.free[best[1]]
        place = entry[0]
        entry[0] += size
        entry[1] -= size
        if not entry[1]:
            del self.free[best[1]]
        return place

    def reserve(self, place, size):
        """That place and no other: free it has to be"""
        for index, (first, room) in enumerate(self.free):
            if first <= place < first + room:
                part = min(size, first + room - place)
                self.free[index:index + 1] = [own for own in ([first, place - first], [place + part, first + room - place - part]) if own[1]]
                if part < size:
                    self.reserve(place + part, size - part)
                return
        raise SystemExit(f"the cartridge's {place:06X} is taken")

    def is_free(self, place, size):
        return any(first <= place and place + size <= first + room for first, room in self.free)

    def put(self, place, data):
        self.data[place:place + len(data)] = data

    def left(self):
        return sum(room for _, room in self.free)

    def banks(self, blocks):
        """The banks of 32 KB of those blocks that are all free"""
        return [place for place, room in sorted(self.free) if place // BLOCK in blocks and room == BANK]


def different(cells):
    """{a cell's tiles: its number in the frame}, in the order they come"""
    unique = {}
    for tiles, *_ in cells:
        unique.setdefault(tiles, len(unique))
    return unique


def plain(cells):
    """Whether a frame's cells are of one palette, each another: they are given in the order of their numbers, without these"""
    return len(different(cells)) == len(cells) and len({palette for _, palette, *_ in cells}) < 2


def runs(cells, number_of):
    """The numbers of the frame's different cells, as runs of consecutive ones: [the first, how many]"""
    found = []
    for tiles in different(cells):
        number = number_of[b"".join(tiles)]
        if found and sum(found[-1]) == number and found[-1][1] < 255:
            found[-1][1] += 1
        else:
            found.append([number, 1])
    return found


def frame_size(cells, number_of):
    return 18 + (2 if plain(cells) else 4) * len(cells) + 3 * len(runs(cells, number_of))


def frame_data(address, bank, cells, pose, number_of):
    """A frame as main.s's draw_object has it (convert.py's characters), for its place in the cartridge: its cells, and behind
    them the list of their numbers"""
    unique = different(cells)
    numbers = b"".join(first.to_bytes(2, "little") + bytes([count]) for first, count in runs(cells, number_of))
    own, simple = address + frame_size(cells, number_of) - len(numbers), plain(cells)
    data = words([own if unique else pose, bank if unique else 0,
                  -(-len(unique) // BLOCK_CELLS) | len(unique) << 8, len(cells) | (0x8000 if simple and cells else 0),
                  min([x for _, _, x, _ in cells], default=0) & 0xFFFF,
                  max([x + 16 for _, _, x, _ in cells], default=0) & 0xFFFF])
    # the arcade's palettes it has, 4 bits each, and in the high ones how many more than one; a cell's is one of these
    own_palettes = sorted({palette for _, palette, _, _ in cells})
    data += words([sum(palette << 4 * at for at, palette in enumerate(own_palettes)) | max(len(own_palettes) - 1, 0) << 12])
    cells = [(tiles, own_palettes.index(palette), x, y) for tiles, palette, x, y in cells]
    # its cells are from its left and top on, a byte each
    left, top = (min([cell[side] for cell in cells], default=0) for side in (2, 3))
    data += words([top & 0xFFFF, max([y + 16 for *_, y in cells], default=0) & 0xFFFF])
    if any(x - left > 240 or y - top > 240 for *_, x, y in cells):
        raise SystemExit("a frame is larger than a screen")
    if simple:
        return data + b"".join(bytes([x - left, y - top]) for *_, x, y in cells) + numbers
    for index, (tiles, palette, x, y) in enumerate(cells):
        number = unique[tiles]
        last = index + 1 == len(cells) or unique[cells[index + 1][0]] // BLOCK_CELLS != number // BLOCK_CELLS
        data += words([x - left | y - top << 8, palette << 9 | 2 * (number % BLOCK_CELLS) | (0x8000 if last else 0)])
    return data + numbers


def fill(room, folders, out):
    """The stages' sprites (convert.py's frames.pk in {stage: its folder}) into the cartridge. out gets cells.bin, the cells as they
    are, cells.at, where they are unpacked (both for play.c), and pool.pk: where each character's frames are, and the banks they are in"""
    groups, users = {}, {}
    for stage, folder in folders.items():
        for name, (key, frames) in pickle.loads((folder / "frames.pk").read_bytes()).items():
            users.setdefault(key, []).append(stage)
            group = groups.setdefault(key, {})
            for place, cells, pose in frames:
                if group.setdefault(place, (cells, pose)) != (cells, pose):
                    raise SystemExit(f"{name}'s frame {place:04X} is not the same in all stages")
    numbers, common = {}, 0
    for key in sorted(groups, key=lambda key: (users[key], str(key))):
        if users[key] != [LAST]:
            common = None       # (those of the last stage alone are the last)
        elif common is None:
            common = len(numbers)
        for cells, _ in groups[key].values():
            for tiles, *_ in cells:
                numbers.setdefault(b"".join(tiles), len(numbers))
    packed = sprite_cells.pack(numbers)
    # (a cell's number does not depend on where its bank is)
    number_of = dict(zip(numbers, sprite_cells.lay_out(packed, [0] * 96)[1]))
    sizes = {key: sum(frame_size(cells, number_of) for cells, _ in group.values()) for key, group in groups.items()}
    at = {key: room.take(sizes[key], users[key], f"the frames of {key}", (1, 2, 3)) for key in sorted(sizes, key=lambda key: -sizes[key])}
    # the banks: those all stages see; the last ones, with cells that only the last stage has, in the blocks it
    # alone needs to see: beside the programs, then from the end (the sounds are from the beginning)
    first, _ = sprite_cells.lay_out(packed[:common], [0] * 96)
    shared, banks = -(-len(first) // BANK), room.banks((1, 2, 3))
    if shared > len(banks):
        raise SystemExit(f"the sprites' cells: {shared} banks of {len(banks)}")
    own = [place for place in (*range(4 * BLOCK + BANK, 8 * BLOCK, BLOCK), *range(8 * BLOCK - BANK, 4 * BLOCK + 2 * BANK, -2 * BANK)) if place // BLOCK in blocks_of(LAST) and room.is_free(place, BANK)]
    homes = [seen(bank) >> 16 for bank in banks[:shared]] + [seen(bank, LAST) >> 16 for bank in own]
    banks = banks[:shared] + own
    data, places = sprite_cells.lay_out(packed, homes)
    print(f"the cells: {shared} banks all stages see, {-(-len(data) // BANK) - shared} of the last's")
    for index in range(0, len(data), BANK):
        piece = data[index:index + BANK].rstrip(b"\xFF")
        room.reserve(banks[index // BANK], len(piece))
        room.put(banks[index // BANK], piece)
    whole = bytearray((max(places) + 1) * 128)
    for cell, place in zip(numbers, places):
        whole[place * 128:(place + 1) * 128] = cell
    found = {}
    for key, group in groups.items():
        place = at[key]
        bank, address = divmod(seen(place), 0x10000)
        found[key] = bank, {}
        for own, (cells, pose) in group.items():
            found[key][1][own] = address
            frame = frame_data(address, bank, cells, pose, number_of)
            room.put(place, frame)
            place, address = place + len(frame), address + len(frame)
    (out / "cells.bin").write_bytes(whole)
    (out / "cells.at").write_text(f"{seen(banks[0]):06X}\n")
    (out / "pool.pk").write_bytes(pickle.dumps({"places": found, "unpack": seen(banks[0]), "low": bytes(room.data[BLOCK:4 * BLOCK])}))
    print(f"the sprites: {sum(len(group) for group in groups.values())} frames, {sum(sizes.values()) >> 10} KB; {len(numbers)} cells, "
          f"{len(data) >> 10} KB packed")
    return found
