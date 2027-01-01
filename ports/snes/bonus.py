"""
Name:        bonus.py
Description: the two bonus rounds' pictures for convert.py: the balloons (after stage 1) and the slaps (after stage 6), in stage 4's program

Both begin with the television and its sign; then four seats, each with a large head. The arcade draws the heads as sprites, larger
than this console's lines allow, so here they are the first layer: a seat is 64 pixels wide (the arcade's 72), and each goes up and
down by itself (bonus.s: mode 2's offsets). The second layer has what is behind them and, before them, the results' boxes.
  - The first round's heads grow in two directions, each at its own pace. Their pixels are here as they are, two bytes each, and the
    SA-1 makes the size that is asked for (bonus.s).
  - The second's shake from side to side by less than a tile, are squashed, and stay a little squashed after that: all of it is made here,
    a picture each. Its tiles are in blocks, of which the video RAM has two for a seat.
"""
import math
from functools import lru_cache

try:
    import simpsons_graphics as graphics        # (convert.py has found tools/ for it)
except ImportError:
    graphics = None             # (build.py needs the frames' numbers alone)

MARGE, HOMER, BART, LISA, KRUSTY = range(5)
WIDE = 64                       # a seat
HEADS = {MARGE: 0x0A, HOMER: 0x0B, BART: 0x0C, LISA: 0x0D, KRUSTY: 0x0E}        # their characters
BALLOON, KRUSTY_BALLOON = 6, 0x2C       # the first round's animations
FACE, ROCKS, END_POSE = 8, 9, 0x0A      # and the second's
# bonus 1's sizes: 40 is as it is, 20 twice as large (the arcade's table)
ZOOMS = (0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x29, 0x2A, 0x2B, 0x2C, 0x2D, 0x2E, 0x2F, 0x30, 0x31, 0x32, 0x33, 0x34, 0x35,
         0x37, 0x38, 0x39, 0x3B, 0x3D, 0x3E, 0x40, 0x42, 0x44, 0x46, 0x48, 0x4B, 0x4D, 0x50, 0x53, 0x56, 0x5A, 0x5D, 0x61, 0x66, 0x6B, 0x70, 0x76,
         0x7D, 0x85, 0x8D, 0x97, 0xA2, 0xB0)
WIDTHS = ZOOMS[ZOOMS.index(0x40):]      # no head is wider than it is
MOST_ROWS = 200                 # of a head's lines: 25 tiles, of which the video RAM has five times 8
# bonus 2's: how far to the side, and the squashes, across and down; the one that stays is BIG
SHIFTS = (0, -3, 3, 6)
PLAIN, BIG = (0x40, 0x40), (0x36, 0x4E)
SQUASHES = (0x2E, 0x70), (0x4E, 0x36), (0x68, 0x24)
STATES = 24                     # a head's pictures: PLAIN's shifts, BIG's, the squashes, the pose of the end in both, ROCKS's steps
BLOCK_TILES = 127
EYES = (*range(0x11, 0x17), 0x0B)       # the animations of the second round's eyes, which are sprites; those wide open are never squashed
SQUASHED_EYES = range(0x14, 0x17)
# the recordings' frames (build.py), of tests/controls/simpsons2p/bonus1.txt and bonus2.txt: the television, the seats, the results, the road
TELEVISION, SEATS, RESULTS, ROAD, ROAD_ABOVE = 2640, 3000, {1: 3900, 2: 3700}, 3880, 4190
FRAMES = {1: (TELEVISION, SEATS, RESULTS[1]), 2: (SEATS, RESULTS[2])}
ROAD_BEGINS = 3871              # where the road's scene looks who plays (players_present)
STEPS = {1: 3, 2: 12}           # the arcade's steps of the game,
BEGINS = 2502                   # and the frame of a pick's game, sent there at 2500, where its first phase has begun
LEFT = 2                        # the first of the arcade's columns that this screen shows
TEXT_ROWS, TEXT_COLUMNS = range(11, 18), range(15, 23)          # of the arcade's text layer: a box of the results, the first seat's
INSIDE, OUTSIDE = 0x41, 0x10    # its tiles without a letter
NO_POINTS = {18: 0x1E, 19: 0x1F}        # and what a box says of no points at all: NO in the place of PLAYER
PINK, BLUE = 0xB2, 0xF2         # the tiles' attributes: a player's box, the computer's
OPAQUE = 0x8000                 # (convert.py's)


def scaled(pixels, across, down):
    """A frame {(x, y): what} as the arcade draws it with these two zooms, from its place"""
    def edges(side, zoom):
        return round(min(at[side] for at in pixels) * 64 / zoom), round((max(at[side] for at in pixels) + 1) * 64 / zoom)
    (left, right), (top, bottom) = edges(0, across), edges(1, down)
    found = {}
    for y in range(top, bottom + 1):
        for x in range(left, right + 1):
            pen = pixels.get((math.floor((x + 0.5) * across / 64), math.floor((y + 0.5) * down / 64)))
            if pen:
                found[x, y] = pen
    return found


def narrowed(pixels):
    """As much narrower as it takes to be in a seat, and moved into it"""
    left, right = min(x for x, _ in pixels), max(x for x, _ in pixels) + 1
    if right - left > WIDE:
        zoom = 64 * (right - left) / WIDE
        pixels = scaled(pixels, zoom + 0.01, 64)
        left, right = min(x for x, _ in pixels), max(x for x, _ in pixels) + 1
    move = max(0, -WIDE // 2 - left) - max(0, right - WIDE // 2)
    return {(x + move, y): pen for (x, y), pen in pixels.items() if -WIDE // 2 <= x + move < WIDE // 2}


class Heads:
    """The heads' frames in the arcade's colours, and their palettes here"""

    def __init__(self, kit, image, region):
        self.kit, self.image, self.region = kit, image, region
        colours = {1: kit.palette_ram(f"bonus1/{SEATS}"), 2: kit.palette_ram(f"bonus2/{SEATS}")}
        self.palettes = {}
        for who, character in HEADS.items():
            balloon = self.colours_in(self.frames(character, KRUSTY_BALLOON if who == KRUSTY else BALLOON)[0], colours[1])
            others = set()
            for animation in (FACE, ROCKS, END_POSE) if who != KRUSTY else ():
                for frame in self.frames(character, animation):
                    others |= self.colours_in(frame, colours[2])
            if len(balloon) > 7:
                raise SystemExit(f"the balloon {who} has {len(balloon)} colours")
            self.palettes[who] = sorted(balloon) + sorted(others - balloon)
            if len(self.palettes[who]) > 15:
                raise SystemExit(f"the head {who} has {len(self.palettes[who])} colours")
        self.colours = colours

    @lru_cache(None)
    def frames(self, character, animation):
        """The frames of an animation's steps: {palette: {(x, y): pen}}, in their order"""
        kit = self.kit
        bank, _, steps, _, _ = kit.animations.read(self.image, None, character, None, {animation})
        counts = kit.animations.read(self.image, None, character, None, range(0x80))[3]
        return [kit.draw_frame(kit.sprites_at(self.image, bank, place, counts[place]), self.region) for _, place in sorted(steps.items())]

    def colours_in(self, frame, colours):
        return {self.colour(colours, palette, pen) for palette, pixels in frame.items() for pen in pixels.values()}

    @staticmethod
    def colour(colours, palette, pen):
        return OPAQUE | (0 if pen == 15 else colours[16 * palette + pen])

    def pixels(self, who, animation, step, round_):
        """A frame's pixels, by the pens of the head's palette here"""
        frame = self.frames(HEADS[who], animation)[step]
        return {at: 1 + self.palettes[who].index(self.colour(self.colours[round_], palette, pen))
                for palette, pixels in frame.items() for at, pen in pixels.items()}


def balloon(heads, who):
    """What the SA-1 makes a head of the first round of, for any place in its bank (bonus.s's head_): words, where its parts are from
    here on; then its tables and pixels. A pixel is two bytes, its planes 0 and 2 in the low one (1 and 10), 1 and 3 in the high"""
    pixels = heads.pixels(who, KRUSTY_BALLOON if who == KRUSTY else BALLOON, 0, 1)
    left, right = min(x for x, _ in pixels), max(x for x, _ in pixels) + 1
    top, bottom = min(y for _, y in pixels), max(y for _, y in pixels) + 1
    wide = right - left
    spread = [(pen & 1) | (pen >> 2 & 1) << 4 | (pen >> 1 & 1) << 8 | (pen >> 3) << 12 for pen in range(16)]
    source = b"".join(spread[pixels.get((x, y), 0)].to_bytes(2, "little") for y in range(top, bottom) for x in range(left, right + 1))
    # by the size across: the first tile of the eight, how many, then for each of the 64 pixels the one it shows, in bytes from its
    # line's first (the last one is empty)
    across = []
    for zoom in WIDTHS:
        begins, ends = left * 64 / zoom, right * 64 / zoom
        shrink = max(1.0, (ends - begins) / WIDE)
        begins, ends = begins / shrink, ends / shrink
        move = max(0.0, -WIDE / 2 - begins) - max(0.0, ends - WIDE / 2)
        shown = []
        for x in range(WIDE):
            own = math.floor((x - WIDE / 2 + 0.5 - move) * shrink * zoom / 64) - left
            shown.append(own if 0 <= own < wide else wide)
        used = [x // 8 for x, own in enumerate(shown) if own != wide]
        across.append([used[0], used[-1] + 1 - used[0]] + [2 * own for own in shown])
    # by the size down: how many lines, the first one's place from the object's, the line it shows, in 64ths, and the size
    down = []
    for zoom in ZOOMS:
        begins, ends = round(top * 64 / zoom), round(bottom * 64 / zoom)
        lines = min(ends - begins, MOST_ROWS)
        cut = ends - begins - lines             # (what is too tall loses its top)
        down.append([lines, begins + cut & 0xFFFF, cut * zoom + zoom // 2, zoom])
    words = heads.kit.words
    parts = [words([entry for row in down for entry in row]), words([entry for row in across for entry in row]), source]
    at, places = 8, []
    for part in parts:
        places.append(at)
        at += len(part)
    print(f"the balloon {who}: {wide} x {bottom - top}, {len(heads.palettes[who])} colours, {at} bytes")
    return words(places + [2 * (wide + 1)]) + b"".join(parts)


def mirrored(tile, way):
    rows = tile[::-1] if way & 0x8000 else tile
    return tuple(row[::-1] for row in rows) if way & 0x4000 else rows


@lru_cache(None)
def turned(tile):
    """The one of a tile's four ways that stands for all of them, and the way from it to the tile"""
    plain = min(mirrored(tile, way) for way in (0, 0x4000, 0x8000, 0xC000))
    return plain, next(way for way in (0, 0x4000, 0x8000, 0xC000) if mirrored(plain, way) == tile)


def tiles_of(pixels, top):
    """The pixels in a seat's tiles from a line on: {(column, row): tile}"""
    found = {}
    for (x, y), pen in pixels.items():
        found.setdefault(((x + WIDE // 2) // 8, (y - top) // 8), {})[(y - top) % 8, (x + WIDE // 2) % 8] = pen
    return {at: tuple(tuple(own.get((row, column), 0) for column in range(8)) for row in range(8)) for at, own in found.items()}


class Blocks:
    """The second round's pictures, by blocks of tiles that are in the video RAM together"""

    def __init__(self, kit, cartridge):
        self.kit, self.cartridge, self.count, self.tiles = kit, cartridge, 0, 0

    def add(self, pictures):
        """Pictures with one block: where each one's record is"""
        slots, made, self.count = {}, [], self.count + 1
        for pixels in pictures:
            # (from a line that gives the fewest tiles)
            top = min(y for _, y in pixels)
            best = None
            for first in range(top - 7, top + 1):
                own = tiles_of(pixels, first)
                score = len({turned(tile)[0] for tile in own.values()} - set(slots)), -first
                if best is None or score < best[0]:
                    best = score, first, own
            _, first, own = best
            rows = 1 + max(row for _, row in own)
            entries = [0] * (8 * rows)
            for (column, row), tile in sorted(own.items()):
                plain, way = turned(tile)
                entries[8 * row + column] = 1 + slots.setdefault(plain, len(slots)) | way
            made.append((first, rows, entries))
        if len(slots) > BLOCK_TILES:
            raise SystemExit(f"a block of the heads: {len(slots)} tiles")
        self.tiles += len(slots)
        data = b"".join(self.kit.tile_4bpp(tile) for tile in slots)
        bank, address = self.cartridge.add(data)
        found = []
        for first, rows, entries in made:
            at_bank, at = self.cartridge.add(self.kit.words([address, bank, len(data), self.count, first & 0xFFFF, rows] + entries))
            found.append((at, at_bank))
        return found


def slapped(kit, cartridge, heads):
    """The second round's heads: bonus_pictures, each one's STATES records"""
    blocks, table = Blocks(kit, cartridge), []
    for who in range(4):
        states = [(0, 0)] * STATES

        def put(numbers, pictures):
            for number, place in zip(numbers, blocks.add(pictures)):
                states[number] = place

        def shifted(pixels, by):
            return {(x + by, y): pen for (x, y), pen in pixels.items() if x + by < WIDE // 2 and x + by >= -WIDE // 2}
        face, pose = heads.pixels(who, FACE, 0, 2), heads.pixels(who, END_POSE, 0, 2)
        plain, big = narrowed(face), narrowed(scaled(face, *BIG))
        for first, own in ((0, plain), (4, big)):
            for pair in ((0, 1), (2, 3)):
                put([first + number for number in pair], [shifted(own, SHIFTS[number]) for number in pair])
        for number, squash in enumerate(SQUASHES):
            own = narrowed(scaled(face, *squash))
            # (what would be above the screen is left out)
            put([8 + number], [{at: pen for at, pen in own.items() if at[1] >= -176}])
        put([11], [narrowed(pose)])
        put([12], [narrowed(scaled(pose, *BIG))])
        steps = heads.frames(HEADS[who], ROCKS)
        for step in range(len(steps)):
            put([13 + step], [narrowed(heads.pixels(who, ROCKS, step, 2))])
        for step in range(len(steps), STATES - 13):
            states[13 + step] = states[13]
        table += states
    cartridge.name("bonus_pictures", kit.words([entry for place in table for entry in place]))
    print(f"the slapped heads: {blocks.count} blocks, {blocks.tiles} tiles")


def eye_frames(kit, image, region):
    """The eyes of the second round as the squashes have them, for pool.py: [(the number, cells, 0)], and by an animation's frame
    {(character, its place): the number of its first size}; the sizes are BIG and the SQUASHES"""
    sizes, jobs, numbers, firsts = (BIG, *SQUASHES), [], [], {}
    for who in range(4):
        character = HEADS[who]
        for animation in EYES:
            bank, _, steps, _, _ = kit.animations.read(image, None, character, None, {animation})
            counts = kit.animations.read(image, None, character, None, range(0x80))[3]
            for _, place in sorted(steps.items()):
                if (character, place) in firsts:
                    continue
                first = firsts[character, place] = len(sizes) * len(firsts)
                drawn = kit.draw_frame(kit.sprites_at(image, bank, place, counts[place]), region)
                whole = {at: (palette, pen) for palette, pixels in drawn.items() for at, pen in pixels.items()}
                for index, size in enumerate(sizes if animation in SQUASHED_EYES else sizes[:1]):
                    pixels = {}
                    for at, (palette, pen) in scaled(whole, *size).items():
                        pixels.setdefault(palette, {})[at] = pen
                    jobs.append([(0, pixels)])
                    numbers.append(first + index)
    return [(number, kit.cut_frames(job)[0][1], 0) for number, job in zip(numbers, jobs)], firsts


def eye_table(kit, image, region, firsts):
    """For fight.s: a frame of the eyes and its bank, then its sizes' (one that is not there: the first's)"""
    bank, at = kit.pool_places()[kit.STAGE, "eyes"]
    lines = [f"EYES_BANK = {bank}", "bonus_eyes:"]
    for (character, place), first in firsts.items():
        own = [at.get(first + size, at[first]) for size in range(1 + len(SQUASHES))]
        lines.append("  .word " + ", ".join(f"${value:04X}" for value in (*kit.places(character, place), *own)))
    return lines + ["  .word 0"]


def palette_entries(palettes):
    """{number: colours} as the console's 8 palettes of the layers"""
    found = [0] * 128
    for number, colours in palettes.items():
        for pen, colour in enumerate(colours, 1):
            found[16 * number + pen] = colour & 0x7FFF
    return found


def backgrounds(kit, cartridge, tiles, round_, heads):
    """The round's pictures: the television with its sign, which slides in and then stays in the second layer before the heads; what is
    behind the seats; the results' boxes. The colours of both"""
    def layer(screen, which):
        return {(column, row): screen.cell(which, column + LEFT, row) for column in range(32) for row in range(28)}

    def tiled(cells, palettes, priority=lambda at: 0, slots=None):
        """The tiles and the map's words of cells, each in the first of the palettes {number: colours} that has its colours"""
        slots, map_ = {((0,) * 8,) * 8: 0} if slots is None else slots, {}
        for at, cell in sorted(cells.items(), key=lambda own: own[0][::-1]):
            used = kit.colours_of(cell)
            number = next(number for number, colours in palettes.items() if used <= set(colours))
            pens = tuple(tuple(palettes[number].index(colour) + 1 if colour else 0 for colour in row) for row in cell)
            map_[at] = slots.setdefault(pens, len(slots)) | number << 10 | priority(at)
        return slots, map_

    def rows_of(map_, rows):
        return kit.words([map_[column, row] for row in rows for column in range(32)])

    def data_of(slots):
        return b"".join(kit.tile_4bpp(tile) for tile in slots)
    lines = []
    # the television; its screen is black, which here is nothing at all: the heads are behind this layer's tiles that have priority
    screen = kit.TileScreen(tiles, f"bonus1/{TELEVISION}")
    television, sign = (layer(screen, which) for which in "ba")

    def through(cell):
        return tuple(tuple(0 if colour == OPAQUE else colour for colour in row) for row in cell)

    def before(at):             # (the television's frame and the sign are in front of the head)
        return 0x2000
    edge = {at for at, cell in television.items() if any(OPAQUE in row for row in cell) and through(cell) != ((0,) * 8,) * 8}
    television = {at: cell if at in edge else through(cell) for at, cell in television.items()}
    there = {at for at, cell in sign.items() if kit.colours_of(cell)}
    rows = range(min(row for _, row in there), max(row for _, row in there) + 1)
    both = {at: tuple(tuple(front or back for front, back in zip(*line)) for line in zip(sign[at], through(television[at]))) for at in there}
    _, found = kit.share_palettes({kit.colours_of(cell) for cell in (*television.values(), *sign.values(), *both.values())}, 2, set())
    shared = dict(enumerate(found, 1))
    slots, map_ = tiled(television, shared, before)
    slots, late = tiled({at: both.get(at, television[at]) for at in ((column, row) for row in rows for column in range(32))}, shared,
                        before, slots)
    cartridge.begin(cartridge.group, (0x7F, 0, 0x8000))
    cartridge.name("bonus_tv_tiles", data_of(slots))
    cartridge.name("bonus_tv_map", rows_of(map_, range(28)))
    cartridge.name("bonus_tv_late", rows_of(late, rows))
    # (while it slides in it is the first layer, and comes up from behind the television's case)
    own, map_ = tiled({(column, row): sign[column, row] for row in rows for column in range(32)}, shared, lambda at: 0)
    cartridge.name("bonus_sign_tiles", data_of(own))
    cartridge.name("bonus_sign_map", rows_of(map_, rows))
    faces = {3 + who: palette for who, palette in heads.palettes.items()}
    cartridge.name("bonus_tv_palettes", kit.words(palette_entries({**shared, **faces})))
    lines += [f"BONUS_TV_TILES_BYTES = {32 * len(slots)}", f"BONUS_SIGN_TILES_BYTES = {32 * len(own)}", f"BONUS_SIGN_ROW = {rows[0]}",
              f"BONUS_SIGN_ROWS = {len(rows)}"]
    print(f"bonus {round_}: the television {len(slots)} tiles, its sign {len(own)}, rows {rows[0]} to {rows[-1]}")
    # the seats' background
    cartridge.begin(cartridge.group, (0x7E, 0x6800, 0xC000))
    screen = kit.TileScreen(tiles, f"bonus{round_}/{SEATS}")
    front_layer, back_layer = (layer(screen, which) for which in "ba")
    cells = {at: tuple(tuple(front or back for front, back in zip(*line)) for line in zip(front_layer[at], cell)) for at, cell in back_layer.items()}
    behind = sorted(set().union(*(kit.colours_of(cell) for cell in cells.values())))
    slots, map_ = tiled(cells, {1: behind})
    # the results' boxes: a tile here has the lower half of one of the arcade's and the upper half of the one below it, for their edges
    # are in the middle of its tiles. Which ones can come together: as the arcade writes them, a letter after the other
    results = kit.TileScreen(tiles, f"bonus{round_}/{RESULTS[round_]}")
    options = {}
    for frame in {f"bonus{number}/{RESULTS[number]}" for number in (1, 2)}:
        ram = (kit.OUT / f"{frame}_tile_ram.bin").read_bytes()
        for seat in range(3):
            for column in TEXT_COLUMNS:
                for row in TEXT_ROWS:
                    at = 64 * row + column + 9 * seat
                    if ram[at] not in (PINK, BLUE):
                        raise SystemExit(f"{frame}: no box of the results at {column + 9 * seat}, {row}")
                    options.setdefault((column, row), {OUTSIDE}).add(ram[0x2000 + at])
    for column, letter in NO_POINTS.items():
        options[column, 12].add(letter)
    for (column, row), own in options.items():
        if row in (12, 13, 16) and own & {INSIDE, *range(10), *range(0x11, 0x30)}:
            own.add(INSIDE)
        if row == 16 and own & set(range(10)):
            own |= set(range(10))
    codes = sorted(set().union(*options.values()) | {OUTSIDE})
    half = {code: graphics.tile_pens(tiles, graphics.tile_code(code, PINK, results.banks)) for code in codes}
    index_of = {code: number for number, code in enumerate([OUTSIDE] + [code for code in codes if code != OUTSIDE])}
    pairs = bytearray(64 * 64)
    first_box, boxes = len(slots), {}
    for (column, row), uppers in options.items():
        for upper in uppers:
            for lower in options.get((column, row + 1), {OUTSIDE}):
                tile = tuple(tuple(line) for line in (*half[upper][4:], *half[lower][:4]))
                if any(any(line) for line in tile):
                    pairs[64 * index_of[upper] + index_of[lower]] = 1 + boxes.setdefault(tile, len(boxes))
    if len(slots) + len(boxes) > 320 or len(boxes) > 255 or len(codes) > 64:
        raise SystemExit(f"bonus {round_}: {len(slots)} and {len(boxes)} tiles in the second layer, {len(codes)} codes")
    order = bytearray(128)
    for code, number in index_of.items():
        order[code] = number
    cartridge.name("bonus_seat_tiles", data_of(slots) + b"".join(kit.tile_4bpp(tile) for tile in boxes))
    cartridge.name("bonus_seat_map", rows_of(map_, range(28)))
    cartridge.name("bonus_box_codes", bytes(order))
    cartridge.name("bonus_box_pairs", bytes(pairs))
    colours = results.colours
    text = {number: [OPAQUE | colours[16 * (kit.TileScreen.LAYERS["text"][1] + (attribute >> 6)) + pen] for pen in range(1, 16)]
            for number, attribute in ((2, PINK), (0, BLUE))}
    cartridge.name("bonus_seat_palettes", kit.words(palette_entries({1: behind, **text, **faces})))
    # (what the seats' tiles show where a box has no pixel: the first row's colour between its left and its right)
    most = [colour for column in range(8, 24) for line in cells[column, 11] for colour in line]
    back = max(set(most), key=most.count) & 0x7FFF
    lines += [f"BONUS_SEAT_TILES_BYTES = {32 * (len(slots) + len(boxes))}", f"BONUS_FIRST_BOX = {first_box - 1}", f"BONUS_BACK = ${back:04X}"]
    print(f"bonus {round_}: behind the seats {first_box} tiles, {len(behind)} colours; the boxes {len(boxes)} tiles of {len(codes)} of the arcade's")
    return [line.replace("BONUS_", f"BONUS_{round_}_") for line in lines]


def road(kit, cartridge, tiles):
    """The way to the television station after the second round: the road in the second layer, 64 rows, from its line 32 on (bonus.s), the
    family in the first; what each of them leaves empty who does not play"""
    full = kit.TileScreen(tiles, f"bonus2_F/{ROAD}")
    # (the arcade writes the sky while the scene goes up, in the rows above it, of which the last were the road's end until then:
    # here they are four more, the last ones of 64)
    above = kit.TileScreen(tiles, f"bonus2_F/{ROAD_ABOVE}")
    back = {(column, row): (above if row < 4 or row >= 60 else full).cell("a", column + LEFT + ROAD_X, row % 32)
            for column in range(32) for row in (*range(32), *range(60, 64))}
    if above.colours != full.colours:
        raise SystemExit("the road: the scene is over where its sky is taken")
    if all(above.cell("a", column, row) == full.cell("a", column, row) for column in range(64) for row in range(28, 32)):
        raise SystemExit("the road: the sky is not there yet")
    front = {(column, row): full.cell("b", column + LEFT, row) for column in range(32) for row in range(32)}
    cells = {**{(column, row): cell for (column, row), cell in back.items()}, **{(column, row + 64): cell for (column, row), cell in front.items()}}
    palette_of, palettes = kit.share_palettes({kit.colours_of(cell) for cell in cells.values()}, 7, set())
    slots, words_ = {((0,) * 8,) * 8: 0}, []
    for row in range(96):
        for column in range(32):
            cell = cells.get((column, row), ((0,) * 8,) * 8)
            number = palette_of[kit.colours_of(cell)]
            pens = tuple(tuple(palettes[number].index(colour) + 1 if colour else 0 for colour in line) for line in cell)
            words_.append(slots.setdefault(pens, len(slots)) | number + 1 << 10 if any(map(any, pens)) else 0)
    missing = []
    for who in range(4):
        without = kit.TileScreen(tiles, f"bonus2_{15 - (1 << who):X}/{ROAD}")
        missing.append([at for at, (column, row) in enumerate((column, row) for row in range(32) for column in range(32))
                        if without.cell("b", column + LEFT, row) != front[column, row]])
    cartridge.name("bonus_road_tiles", b"".join(kit.tile_4bpp(tile) for tile in slots))
    cartridge.name("bonus_road_map", kit.words(words_))
    data = b"".join(kit.words([2 * at for at in own] + [0xFFFF]) for own in missing)
    cartridge.name("bonus_road_missing", data)
    cartridge.name("bonus_road_palettes", kit.words(palette_entries(dict(enumerate(palettes, 1)))))
    print(f"the road: {len(slots)} tiles, {len([palette for palette in palettes if palette])} palettes; who is missing: {[len(own) for own in missing]} tiles")
    return [f"BONUS_ROAD_TILES_BYTES = {32 * len(slots)}"]


ROAD_X = 4                      # the road's layer is 32 pixels further on than the family's


def data(kit, cartridge, image, tiles, region, group):
    """All of it: the groups from 'group' on (bonus.s's BONUS_ groups), and the lines of tables.inc"""
    heads = Heads(kit, image, region)
    window, size = kit.animations.windows(image, lambda name, place: kit.places(name, place)[0], lambda name: kit.pool_places()[kit.key_of(name)][0],
                                          kit.animations.BONUS)
    (kit.OUT / "bonus_window.s").write_text(window)
    lines = [f"BONUS_GROUP = {group}", f"BONUS_BEHIND = {size}"]
    behind = (0x41, size, kit.BANK_64)
    _, firsts = eye_frames(kit, image, region)
    lines += eye_table(kit, image, region, firsts)
    for round_ in (1, 2):
        cartridge.begin(group + round_, behind)
        names = len(cartridge.names)
        begin, _, height, _, _ = kit.start_of(cartridge, image, 0, BEGINS, f"picks{STEPS[round_]}", bytes((STEPS[round_], 2)), None, f"bonus_{round_}_")
        lines += begin
        lines += backgrounds(kit, cartridge, tiles, round_, heads)
        cartridge.names[names:] = [line.replace("bonus_", f"bonus_{round_}_", 1) if not line.startswith(f"bonus_{round_}_") else line for line in cartridge.names[names:]]
        if height:
            raise SystemExit(f"bonus {round_}: its layers are {height} lines down")
        lines += kit.sprite_colours(f"bonus_{round_}_colours", kit.palette_ram(f"bonus{round_}/{SEATS}"))
    cartridge.begin(group + 3, (0x7F, 0, 0xFF00), (0x7E, 0xA800, 0xC000), (0x7E, 0xF000, kit.BANK_64), behind)
    slapped(kit, cartridge, heads)
    cartridge.begin(group + 4, (0x7F, 0, 0xFF00))
    lines += road(kit, cartridge, tiles)
    lines += kit.sprite_colours("bonus_road_colours", kit.palette_ram(f"bonus2_F/{ROAD}"))
    # the balloons: Krusty's for its place behind the animations; the others', each on its own, for the console to copy there
    places = []
    for who in range(4):
        bank, _, steps, _, _ = kit.animations.read(image, None, HEADS[who], None, {ROCKS})
        places += ([kit.places(HEADS[who], place)[0] for _, place in sorted(steps.items())] + [0] * 8)[:8]
    lines += ["bonus_rocks:", "  .word " + ", ".join(f"${place:04X}" for place in places)]
    sizes = []
    for who in (KRUSTY, MARGE, HOMER, BART, LISA):
        cartridge.begin(group + 5 + (who + 1) % 5, behind if who == KRUSTY else (0x7F, 0, 0xFF00))
        own = balloon(heads, who)
        cartridge.name(f"bonus_head_{who}", own)
        sizes.append(len(own))
    lines += [f"BONUS_HEAD_BYTES = {max(sizes[1:]) + 1 & 0xFFFE}", f"BONUS_KRUSTY_BYTES = {sizes[0]}"]
    if size + sizes[0] + 2 * max(sizes[1:]) > kit.BANK_64:
        raise SystemExit(f"the balloons: {size} + {sizes} bytes")
    index = [min(range(len(ZOOMS)), key=lambda own: abs(ZOOMS[own] - zoom)) for zoom in range(256)]
    return lines + [f"BONUS_FIRST_WIDTH = {len(ZOOMS) - len(WIDTHS)}", "bonus_zooms:"] + [
        "  .byte " + ", ".join(str(value) for value in index[at:at + 32]) for at in range(0, 256, 32)]
