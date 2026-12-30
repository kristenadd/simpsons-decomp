"""
Name:        convert.py
Description: the 2 players World version's scenes and characters from the ROM set to the Super Nintendo's formats

Usage: python ports/snes/convert.py OUT_DIR      (ports/snes/build.py runs it)

Everything written holds game data, so OUT_DIR is under build/ (git-ignored).
  - A background layer: its map (the scene tables, as tools/extract_assets.py walks them) as columns of 32 tile map
    words, and the tiles each column needs that the columns on the screen have not brought already. A layer keeps
    LAYER_SLOTS tiles in the video RAM; the slots are given out here, once, for a camera that only goes forward (the
    arcade's does), so the console only copies.
  - A character (translate/animations.py's SETS: Homer, Bart, the goons, the hit spark...): all its animations' frames,
    each one's sprites drawn together (they overlap, and a sprite cell drawn over costs the console a sprite), cut again
    a palette at a time in 16 x 16 cells where that takes the fewest, the empty ones left out.
  - Marge's and Lisa's tiles, the select screen and the RAM that differs by who plays go to the cartridge's last megabyte
    (class Upper).
  - What the stage puts in: the arcade's list, less its scenery, and the goons that come out of that scenery.
  - The floor: the map blocks' floor pattern (block_tile_flags), a byte an 8 x 8 cell, FF a wall.
"""
import multiprocessing
import random
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VERSION = "simpsons2p"
OUT = Path(sys.argv[1])
sys.argv = [sys.argv[0], "--set", VERSION]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "core")]
import data_walk  # noqa: E402
import extract_assets as extract  # noqa: E402
import game_profile  # noqa: E402
import simpsons_graphics as graphics  # noqa: E402
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent / "translate")]
import animations  # noqa: E402
import picks  # noqa: E402
import translate  # noqa: E402
from konami_cpu import analysis as konami_analysis  # noqa: E402

BANK = 0x8000
SCENE = 2                   # of the high tables: scene 82, stage 1's street
# the tiles a layer keeps in the video RAM; B leaves 256 to what hangs over the street
LAYER_SLOTS = {"a": 512, "b": 512}
LAST_SLOTS = {"a": 512, "b": 224}       # (once the camera has come to its last place)
HANGING_SLOT = 224
# layer B is in front (the K053251's priorities, 18 against 28: src/system/boot.c), so it is the console's first
LAYER_TILES = {"b": 0x0000, "a": 0x2000}    # video RAM word addresses (main.s has the same)
SCREEN_COLUMNS = 33         # 256 pixels at any scroll, and main.s asks for the column after them
LAYER_PALETTES = 7          # the layers share 7 of the console's 8, from its second; the first is the status bars'
LAST_COLUMN = 173           # the first column the camera's last place shows: there the last of the 7 is the picture's
# that hangs over the street (the boss's lights, the balloon)
MAX_CELLS = 48
BLOCK_CELLS = 4             # the video RAM is given to frames in blocks of 4 cells (main.s)
# the sprites' 8 palettes: what each holds from an arcade camera's x on (the arcade's palettes, two that share one
# joined), as the stage's characters need them. The last changes wait for the end's scenes (main.s: camera FFFF)
SPRITE_PALETTES = (((0, (0,)),), ((0, (1,)),), ((0, (4,)),), ((0, (7,)),), ((0, (8,)),),
                   ((0, (3,)), (1, (9,)), (346, (5,))),
                   ((0, (13,)), (425, (11,)), (1250, (12,))),
                   ((0, (14, 15)), (1020, (2,)), (0xFFFF, (15,))))
# the story's first shot has its own; those the stage's characters are in are where the stage has them. Smithers at the
# door is shown in the palette his object says (its +9: 88), not in his sprites'
STORY_PALETTES = tuple(((0, (number,)),) for number in (0, 1, 4, 7, 8, 3, 10))
STORY_SAID = {9: 8}
OPENING_FRAME = 1796        # of ports/snes/start.txt: stage 1's opening has just begun (the arcade's RAM, build.py)
PLAY_FRAME = 2142           # of tests/controls/simpsons2p/stage1.txt: the play's palettes
BOSS_FRAME, END_FRAME = 7400, 10900     # and the boss's, and the closing scene's
TITLE_FRAMES = range(1606, 1794)        # of start.txt: the title card
STORY_FRAMES, STORY_STEP = range(1494, 1668), 10       # of story_untouched.txt: the story's first shot; an object's bytes
HUD_FRAME = 1998            # and the status bars
# who only stands about, of the stage's list 1: the bystanders at the fence. build.py --fewer-npcs
# leaves them out (not the kid in sunglasses, 2A: he opens the video arcade's door); fight.s does not draw the woman in the restaurant then (she works its door). The girl with the food stays
PASSERS_BY = 0x29,
SPAWNS_FROM = 0x65CD        # the stage's list, in the bank 27's window (its RAM's 4873 at the start)
# what is drawn in the layers rather than with sprites (main.s): the police car, which nothing moves, in layer B; the
# fire station's shutter too, so that who is behind them can be drawn between the layers
CAR, SHUTTER, LIGHTS, BALLOON = (0x0F, 0x00), (0x0F, 0x17), (0x0F, 0x11), (0x0F, 0x12)
STREET_SCENERY = (*range(0x06, 0x11), 0x14, 0x15)        # (the doors and fences, animations of the character 0F)
CAR_AT = 975, 218           # on the street, as the stage's list puts it
SHUTTER_COLUMNS, SHUTTER_ROWS = range(130, 150), range(1, 17)


def words(values):
    return b"".join(value.to_bytes(2, "little") for value in values)


@lru_cache(None)
def sprite_pens(region, cell):
    return graphics.sprite_pens(region, cell)


@lru_cache(None)
def sprite_cells(code, size):
    return tuple(graphics.sprite_cells(code, size))


def tile_4bpp(rows):
    """8 rows of 8 pens as the console's 32 bytes: planes 0-1 a row, then planes 2-3"""
    out = bytearray(32)
    for y, row in enumerate(rows):
        for x, pen in enumerate(row):
            for plane in range(4):
                if pen >> plane & 1:
                    out[(plane >> 1) * 16 + 2 * y + (plane & 1)] |= 0x80 >> x
    return bytes(out)


class Cartridge:
    """The data's banks (from bank 1) and the names main.s knows them by"""

    def __init__(self):
        self.banks = [bytearray()]
        self.names = []

    def add(self, data):
        if len(data) > BANK:
            raise SystemExit(f"a piece of {len(data)} bytes, past a bank")
        if len(self.banks[-1]) + len(data) > BANK:
            self.banks.append(bytearray())
        place = (len(self.banks), BANK + len(self.banks[-1]))
        self.banks[-1] += data
        return place

    @staticmethod
    def home(bank):
        """The console's bank"""
        return translate.home(bank)

    def patch(self, bank, address, data):
        self.banks[bank - 1][address - BANK:address - BANK + len(data)] = data

    def name(self, name, data):
        bank, address = self.add(data)
        self.names.append(f"{name} = ${self.home(bank):02X}{address:04X}")

    def write(self):
        for index, bank in enumerate(self.banks, 1):
            (OUT / f"bank{index:02}.bin").write_bytes(bytes(bank).ljust(BANK, b"\xFF"))
        lines = [f"DATA_BANKS = {len(self.banks)}"] + self.names
        (OUT / "data.inc").write_text("\n".join(lines) + "\n", encoding="ascii")
        body = [f'.segment "BANK{index:02}"\n.incbin "bank{index:02}.bin"' for index in range(1, len(self.banks) + 1)]
        (OUT / "banks.inc").write_text("\n".join(body) + "\n", encoding="ascii")


class Upper(Cartridge):
    """The cartridge's last megabyte, in banks of 64 KB from E0 on while the select screen and the street show (main.s):
    what is only there for the players' choice"""
    FIRST, BANKS = 0xE0, 14     # (the story's tune has the last two: build.py)

    def __init__(self):
        super().__init__()
        self.banks = [bytearray()]

    def add(self, data):
        if len(self.banks[-1]) + len(data) > 0x10000:
            self.banks.append(bytearray())
        if len(data) > 0x10000 or len(self.banks) > self.BANKS:
            raise SystemExit("the cartridge's last megabyte is full")
        place = (self.FIRST + len(self.banks) - 1, len(self.banks[-1]))
        self.banks[-1] += data
        return place

    @staticmethod
    def home(bank):
        return bank

    def patch(self, bank, address, data):
        self.banks[bank - self.FIRST][address:address + len(data)] = data

    def write(self):
        (OUT / "upper.bin").write_bytes(b"".join(bytes(bank).ljust(0x10000, b"\xFF") for bank in self.banks))
        with (OUT / "data.inc").open("a", encoding="ascii") as names:
            names.write("\n".join(self.names) + "\n")
        print(f"the players' choice: {sum(map(len, self.banks)) >> 10} KB of {self.BANKS * 64}")


def layer(walk, image, tiles, which, colours):
    """[[8 x 8 colours (0: seen through) of a cell] of a column], the floor's columns"""
    mem, place_of = walk.mem, extract.place_of
    maps, blocks, modes = (place_of(None, mem.r16(walk.tables_named[name][0] + 2 * SCENE))
                           for name in (f"map_scenes_{which}_high", f"block_scenes_{which}_high", "layer_modes_high"))
    bank = mem.r8(maps + 2) & 0x3F
    table, array = place_of(bank, mem.r16(maps)), place_of(mem.r8(blocks + 2) & 0x3F, mem.r16(blocks))
    banks = (mem.r8(modes) & 15, mem.r8(modes) >> 4, mem.r8(modes + 1) & 15, mem.r8(modes + 1) >> 4)
    flags = walk.tables_named[data_walk.BLOCK_FLAGS][0]
    base = {"b": 80, "a": 64}[which]            # (the K053251's register 10, 2C)
    columns, floor = [], []
    for strip in range(walk.maps[table]):
        start = place_of(bank, mem.r16(table + 2 * strip))
        for block_column in range(8):
            for column in range(4):
                cells, walls = [], []
                for row in range(walk.map_heights[table] // data_walk.STRIP_ROW):
                    cell = mem.r16(start + data_walk.STRIP_ROW * row + 2 * block_column) & data_walk.BLOCK_INDEX
                    block = array + data_walk.BLOCK * cell
                    colour = image[block]
                    for tile in range(column, 16, 4):
                        code = graphics.tile_code(image[block + 2 + tile], colour, banks)
                        at = 16 * (base + (colour >> 6))
                        cells.append(tuple(tuple(OPAQUE | colours[at + pen] if pen else 0 for pen in row_)
                                           for row_ in graphics.tile_pens(tiles, code)))
                        walls.append(image[flags + 16 * image[block + 1] + tile])
                columns.append(cells)
                floor.append(bytes(walls))
    return columns, floor


OPAQUE = 0x8000             # marks a colour, so that black is not what is seen through


def paint(columns, pixels, colours, left, top):
    """A sprite frame's pixels (draw_frame's) over a layer's cells"""
    changed = {}
    for palette, own in pixels.items():
        for (x, y), pen in own.items():
            x, y = x + left, y + top
            changed.setdefault((x >> 3, y >> 3), {})[x & 7, y & 7] = OPAQUE | colours[16 * palette + pen]
    for (column, row), own in changed.items():
        if 0 <= column < len(columns) and 0 <= row < len(columns[0]):
            old = columns[column][row]
            columns[column][row] = tuple(tuple(own.get((x, y), old[y][x]) for x in range(8)) for y in range(8))


def share_palettes(sets, count, last_sets):
    """{a tile's colours: its palette}, the palettes: the sets packed in 'count' of 15 colours; last_sets not in the last"""
    widest = [own for own in sets if not any(own < other and (own not in last_sets or other in last_sets) for other in sets)]
    # the way to share one's colours, without the last palette or with it
    for seed in range(20000):
        chance = random.Random(seed)
        order = sorted(widest, key=lambda own: (-len(own) + 3 * chance.random(), sorted(own)))
        found = [set() for _ in range(count)]
        for own in order:
            fits = [(len(own - palette), -len(own & palette), index) for index, palette in enumerate(found)
                    if len(own | palette) <= 15 and not (own in last_sets and index == count - 1)]
            if not fits:
                break
            found[min(fits)[2]] |= own
        else:
            return ({own: next(index for index, palette in enumerate(found)
                               if own <= palette and not (own in last_sets and index == count - 1)) for own in sets},
                    [sorted(palette) for palette in found])
    raise SystemExit(f"the tiles' colours do not fit in {count} palettes")


def colours_of(cell):
    return frozenset(colour for row in cell for colour in row if colour)


def console_tile(cell, palette):
    return tile_4bpp([[palette.index(colour) + 1 if colour else 0 for colour in row] for row in cell])


def stream(cartridge, which, columns, also):
    """The layer's map, the records of what each column brings, and their index. also: {column: tiles it brings that its
    map does not show}. The slots given at the end of the street, for what main.s adds there: {tile: slot}"""
    tiles_of = [[tile for tile, _ in column] + also.get(index, []) for index, column in enumerate(columns)]
    following = [{} for _ in columns]       # {tile: the next column from here on that shows it}
    ahead = {}
    for index in range(len(columns) - 1, -1, -1):
        for tile in tiles_of[index]:
            ahead[tile] = index
        following[index] = dict(ahead)
    slots, free = {}, list(range(LAYER_SLOTS[which]))
    last_shown = {}
    low = {tile for column in tiles_of[LAST_COLUMN:] for tile in column}
    tile_map, records, index_table, most = bytearray(), bytearray(), [], 0
    slot_at = []
    for index, column in enumerate(columns):
        fresh = []
        for tile in tiles_of[index]:
            if tile not in slots and tile not in fresh:
                fresh.append(tile)
            last_shown[tile] = index
        given = []
        for wanted in fresh:
            place = next((slot for slot in (free if wanted in low else reversed(free))
                          if wanted not in low or slot < LAST_SLOTS[which]), None)
            while place is None:
                gone = [tile for tile in slots if last_shown[tile] < index - SCREEN_COLUMNS
                        and (wanted not in low or slots[tile] < LAST_SLOTS[which])]
                if not gone:
                    raise SystemExit(f"layer {which}: column {index} needs more than {LAYER_SLOTS[which]} tiles")
                # the one that comes back last, or never
                tile = max(gone, key=lambda tile: following[index].get(tile, len(columns)))
                free.append(slots.pop(tile))
                place = free[-1]
            free.remove(place)
            free.sort()
            given.append((place, wanted))
        given.sort()
        slots.update({tile: slot for slot, tile in given})
        most = max(most, len(given))
        runs = []
        for slot, tile in given:
            if runs and runs[-1][0] + len(runs[-1][1]) == slot:
                runs[-1][1].append(tile)
            else:
                runs.append((slot, [tile]))
        index_table.append(len(records))
        records += words([len(runs)])
        for slot, run in runs:
            bank, address = cartridge.add(b"".join(run))
            records += words([LAYER_TILES[which] + 16 * slot, 32 * len(run), address, translate.home(bank)])
        tile_map += words([map_word(which, slots[tile], palette) for tile, palette in column])
        slot_at.append({tile: slots[tile] for tile in tiles_of[index]})
    cartridge.name(f"layer_{which}_map", bytes(tile_map))
    cartridge.name(f"layer_{which}_records", bytes(records))
    cartridge.name(f"layer_{which}_index", words(index_table))
    print(f"layer {which}: {len(columns)} columns, {len({t for c in columns for t, _ in c})} tiles, "
          f"{most} at most for a column")
    return slot_at


def map_word(which, slot, palette):
    # the front layer's tiles have the priority, which leaves the sprites a place between the two (fight.s)
    return slot | palette + 1 << 10 | (0x2000 if which == "b" else 0)


def street(cartridge, walk, image, tiles, region, colours):
    """Both layers of the street, what is painted in them, and their palettes"""
    layers, floors = {}, {}
    for which in "ab":
        layers[which], floors[which] = layer(walk, image, tiles, which, colours)
    # nothing else is in layer B there, so who is behind the car is drawn behind the layer (main.s, behind_the_car)
    car = [place for own in animation_frame(image, region, *CAR).values() for place in own]
    left, right = (edge(x for x, _ in car) + CAR_AT[0] for edge in (min, max))
    top, bottom = (edge(y for _, y in car) + CAR_AT[1] for edge in (min, max))
    if any(any(colours_of(cell) for cell in column[(top - 15) // 8:bottom // 8 + 1])
           for column in layers["b"][(left - 15) // 8:(right + 15) // 8 + 1]):
        raise SystemExit("layer B has more than the police car where it is")
    cartridge.names += [f"CAR_LEFT = {left}", f"CAR_WIDTH = {right - left + 1}", f"CAR_TOP = {top}", f"CAR_Y = {CAR_AT[1]}"]
    paint(layers["b"], animation_frame(image, region, *CAR), colours, *CAR_AT)
    # the fire station's shutter: closed in the map, and the layer without it brought too
    behind = [[layers["b"][column][row] for row in SHUTTER_ROWS] for column in SHUTTER_COLUMNS]
    shutter = [[(0,) * 8] * 8 for _ in range(4)]
    own = animation_frame(image, region, *SHUTTER)
    (palette, pixels), = own.items()
    left, top = min(x for x, _ in pixels), min(y for _, y in pixels)
    shutter = [tuple(tuple(OPAQUE | colours[16 * palette + pixels[left + 8 * column + x, top + 8 * row + y]]
                           for x in range(8)) for y in range(8)) for row in range(2) for column in range(2)]
    for column in SHUTTER_COLUMNS:
        for row in SHUTTER_ROWS:
            down = shutter[2 * ((row - SHUTTER_ROWS[0]) & 1) + ((column - SHUTTER_COLUMNS[0]) & 1)]
            layers["b"][column][row] = tuple(tuple(over or under for over, under in zip(*rows))
                                             for rows in zip(layers["b"][column][row], down))
    # colours that cannot be told apart are one
    near = {}
    for colour in sorted({colour for columns in [*layers.values(), behind] for column in columns for cell in column
                          for colour in colours_of(cell)}):
        near[colour] = next((other for other in near.values()
                             if sum(((colour >> shift & 31) - (other >> shift & 31)) ** 2 for shift in (0, 5, 10)) <= 3), colour)
    near[0] = 0
    for columns in [*layers.values(), behind]:
        for column in columns:
            column[:] = [tuple(tuple(near[colour] for colour in row) for row in cell) for cell in column]
    sets, last = set(), set()
    for columns in [*layers.values(), behind]:
        for index, column in enumerate(columns):
            own = {colours_of(cell) for cell in column}
            sets |= own
            if columns is not behind and index >= LAST_COLUMN:
                last |= own
    palette_of, palettes = share_palettes(sets, LAYER_PALETTES, last)
    made = {}

    def tile(cell):
        if cell not in made:
            number = palette_of[colours_of(cell)]
            made[cell] = console_tile(cell, palettes[number]), number
        return made[cell]
    also = {column: [tile(cell)[0] for cell in cells] for column, cells in zip(SHUTTER_COLUMNS, behind)}
    slots = {which: stream(cartridge, which, [[tile(cell) for cell in column] for column in columns],
                           also if which == "b" else {}) for which, columns in layers.items()}
    # the shutter's rows as they are once it has gone up: a row after the other
    cartridge.name("shutter_behind", words([
        map_word("b", slots["b"][column][tile(cells[row])[0]], tile(cells[row])[1])
        for row in range(len(SHUTTER_ROWS)) for column, cells in zip(SHUTTER_COLUMNS, behind)]))
    for which, floor in floors.items():
        (OUT / f"floor_{which}.bin").write_bytes(b"".join(floor))
    # the layer whose blocks have a floor
    which = max(floors, key=lambda name: len(set(b"".join(floors[name]))))
    print(f"floor: layer {which}'s; the layers' palettes: {[len(palette) for palette in palettes]} colours")
    cartridge.name("floor_map", b"".join(floors[which]))
    return palettes


def picture(cartridge, name, cells, width, height, first_slot, palette_number, priority):
    """A picture of its own (name_tiles, name_map: its rows) from {(column, row): cell}: its palettes' colours"""
    palette_of, palettes = share_palettes({colours_of(cell) for cell in cells.values()}, len(palette_number), set())
    empty = tuple((0,) * 8 for _ in range(8))
    slots, rows = {}, []
    for row in range(height):
        for column in range(width):
            cell = cells.get((column, row), empty)
            palette = palette_of.get(colours_of(cell), 0)
            tile = console_tile(cell, palettes[palette])
            slot = slots.setdefault(tile, len(slots))
            rows.append(first_slot + slot | palette_number[palette] << 10 | priority)
    cartridge.name(f"{name}_tiles", b"".join(slots))
    cartridge.name(f"{name}_map", words(rows))
    cartridge.names.append(f"{name}_tiles_size = {32 * len(slots)}")
    print(f"{name}: {len(slots)} tiles, {[len(palette) for palette in palettes]} colours")
    return [[0] + [colour & 0x7FFF for colour in palette] + [0] * (15 - len(palette)) for palette in palettes]


def hanging(cartridge, name, image, region, which, colours, left, top):
    """What hangs over the street in a map of 32 x 32 of its own: its place's column 'left', row 'top' (pixels)"""
    columns = [[tuple((0,) * 8 for _ in range(8))] * 32 for _ in range(32)]
    paint(columns, animation_frame(image, region, *which), colours, left, top)
    cells = {(x, y): cell for x, column in enumerate(columns) for y, cell in enumerate(column)}
    return picture(cartridge, name, cells, 32, 32, HANGING_SLOT, (LAYER_PALETTES,), 0x2000)[0]


def draw_frame(sprites, region):
    """{palette: {(x, y): pen}} from the object's place, y down, the first sprite of the list on top"""
    drawn = {}

    def signed(value):
        return value - 256 if value > 127 else value
    for code, palette, size, x, y in reversed(sprites):
        width, height = 1 << (size & 3), 1 << (size >> 2 & 3)
        for index, cell in enumerate(sprite_cells(code & 0x7FFF, size & 15)):
            pens = sprite_pens(region, cell)
            for row in range(16):
                for column in range(16):
                    if pens[row][column]:
                        across = index % width * 16 + column
                        if code & 0x8000:
                            across = width * 16 - 1 - across
                        drawn[signed(x) - 8 * width + across, -signed(y) - 8 * height + index // width * 16 + row] = (
                            palette & 0x1F, pens[row][column])
    pixels = {}
    for place, (palette, pen) in drawn.items():
        pixels.setdefault(palette, {})[place] = pen
    return pixels


def cut(pixels):
    """The 16 x 16 cells that cover the pixels, from the grid that takes the fewest: [(x, y)]"""
    best = None
    by_x = [{((x - left) // 16, y) for x, y in pixels} for left in range(16)]
    for left in range(16):
        for top in range(16):
            cells = {(x, (y - top) // 16) for x, y in by_x[left]}
            if best is None or len(cells) < len(best):
                best = sorted((16 * x + left, 16 * y + top) for x, y in cells)
    return best


def distance(colour, other):
    return sum(((colour >> shift & 31) - (other >> shift & 31)) ** 2 for shift in (0, 5, 10))


def nearest(colour, palette):
    """The pen of a palette nearest to a colour"""
    return min(range(1, 16), key=lambda pen: distance(colour, palette[pen]))


class SpritePalettes:
    """What the sprites' 8 palettes hold along the street, and which one a cell goes to"""

    def __init__(self, colours, frames, wanted=SPRITE_PALETTES):
        """colours: the arcade's palettes' (16 each) by number; frames: those a joined palette is for, their pixels"""
        self.colours, self.places, used = colours, {}, {}
        for pixels in frames:
            for palette, own in pixels.items():
                used.setdefault(palette, set()).update(own.values())
        self.held = {}
        for slot, contents in enumerate(wanted):
            for camera, joined in contents:
                if len(joined) == 1:
                    own = colours[joined[0]]
                    self.places.setdefault(joined[0], []).append((slot, {pen: pen for pen in range(16)}))
                else:
                    pens = [(palette, pen) for palette in joined for pen in sorted(used[palette])]
                    own = sorted({colours[palette][pen] for palette, pen in pens})
                    while len(own) > 15:        # the two that differ least become one
                        _, gone = min((distance(own[a], own[b]), own[b]) for b in range(len(own)) for a in range(b))
                        own.remove(gone)
                    own = [0] + own + [0] * (15 - len(own))
                    for palette in joined:
                        self.places.setdefault(palette, []).append((slot, {
                            pen: nearest(colours[palette][pen], own) for pen in used[palette]}))
                self.held[slot, camera] = own
        self.strange = {}

    def of(self, palette, pens):
        """(the slot, {pen: its pen there}); a palette that is not here goes to the nearest colours of the five that
        always are"""
        for slot, moves in self.places.get(palette, ()):
            if pens <= moves.keys():
                return slot, moves
        key = palette, frozenset(pens)
        if key not in self.strange:
            best = None
            for slot in range(5):
                own = self.held[slot, 0]
                moves, error = {}, 0
                for pen in pens:
                    moves[pen] = nearest(self.colours[palette][pen], own)
                    error += distance(self.colours[palette][pen], own[moves[pen]])
                if best is None or error < best[0]:
                    best = error, slot, moves
            self.strange[key] = best[1:]
        return self.strange[key]


def place_cells(cartridge, tiles):
    """The cells' tiles (4 of 32 bytes each) as the video RAM has them, in blocks of 4 cells: the 8 tiles of their upper
    halves, then the 8 of the lower ones. In the cartridge: (bank, address)"""
    data = bytearray(512 * -(-len(tiles) // BLOCK_CELLS))
    for index, cell in enumerate(tiles):
        for part, tile in enumerate(cell):
            at = 512 * (index // BLOCK_CELLS) + 256 * (part >> 1) + 64 * (index % BLOCK_CELLS) + 32 * (part & 1)
            data[at:at + 32] = tile
    return cartridge.add(bytes(data))


def sprites_at(image, bank, place, count):
    at = bank + place - 0x6000
    return [(image[a] << 8 | image[a + 1], image[a + 2], image[a + 3], image[a + 4], image[a + 5])
            for a in range(at, at + animations.SPRITE * count, animations.SPRITE)]


def animation_frame(image, region, character, animation):
    """The pixels of an animation's first frame"""
    bank, _, _, frames, _ = animations.read(image, None, character, None, {animation})
    (place, count), = list(frames.items())[:1]
    return draw_frame(sprites_at(image, bank, place, count), region)


def character_frames(job):
    """A character's frames: [(the sprites' place in the window, {palette: pixels})]"""
    name, image, region = job
    bank, _, _, frames, _ = animations.read(image, name)
    own = {**animations.SETS, **animations.SELECT, **animations.STORY}[name][1]
    found = []
    for place, count in sorted(frames.items()):
        sprites = sprites_at(image, bank, place, count)
        if own:
            sprites = [sprite for sprite in sprites if sprite[1] & 0x1F in own]
        found.append((place, draw_frame(sprites, region)))
    return found


def cut_frame(pixels, sprite_palettes):
    """[(the cell's 4 tiles, palette, x, y)] of a frame"""
    cells = []
    for palette, own in sorted(pixels.items()):
        slot, moves = sprite_palettes.of(palette, set(own.values()))
        for left, top in cut(own):
            tiles = tuple(tile_4bpp([[moves[own[x + i, y + j]] if (x + i, y + j) in own else 0 for i in range(8)]
                                     for j in range(8)])
                          for y in (top, top + 8) for x in (left, left + 8))
            cells.append((tiles, slot, left, top))
    return cells


def cut_frames(job):
    frames, sprite_palettes = job
    return [(place, cut_frame(pixels, sprite_palettes)) for place, pixels in frames]


FRAME = 12                  # the bytes of a frame before its cells


UPPER = {"marge", "lisa", "marge_maggie", "smithers_story", *animations.SELECT}      # the characters whose tiles are in Upper. (Not their
                            # frames: main.s's draw_object has their bank as its own, which has to have the console's RAM too)


def characters(cartridge, upper, region, image, colours):
    """The characters' frames, and window.s: their animations' steps with the frames' places.

    A frame (main.s's draw_object): the words of its tiles' place, bank, blocks and cells, how far left and right it
    goes; then for each cell its x, x when flipped, y, and its tile in its block with the palette, 8000 on a block's
    last. Cells that look the same are one in the video RAM. A character's frames are in one bank"""
    names = [*animations.SETS, *animations.SELECT, *animations.STORY]
    home = {name: upper if name in UPPER else cartridge for name in names}
    context = multiprocessing.get_context("fork")
    with ProcessPoolExecutor(mp_context=context) as pool:
        drawn = dict(zip(names, pool.map(character_frames, [(name, image, region) for name in names])))
        doors = [animation_frame(image, region, 0x0F, animation) for animation in STREET_SCENERY]
        sprite_palettes = SpritePalettes(colours, doors)
        own = palette_ram(f"story/{STORY_FRAMES[0]}")
        own_palettes = SpritePalettes({number: own[16 * number:16 * number + 16] for number in range(32)}, (), STORY_PALETTES)
        for palette, said in STORY_SAID.items():
            own_palettes.places[palette] = own_palettes.places[said]
        drawn = dict(zip(names, pool.map(cut_frames, [(drawn[name], own_palettes if name in animations.STORY else sprite_palettes) for name in names])))
    places, start = {}, {}
    made = {}
    for name in names:
        made[name] = []
        for place, cells in drawn[name]:
            unique = {}
            for tiles, *_ in cells:
                unique.setdefault(tiles, len(unique))
            if len(unique) > MAX_CELLS:
                # one the stage never shows
                print(f"{name}'s frame {place:04X} is left out: {len(unique)} cells")
                cells, unique = [], {}
            made[name].append((place, sorted(cells, key=lambda cell: unique[cell[0]]), unique))
        size = sum(FRAME + 8 * len(cells) for _, cells, _ in made[name])
        bank, address = cartridge.add(bytes(size))
        start[name] = bank, address
        for place, cells, _ in made[name]:
            places[name, place] = address
            address += FRAME + 8 * len(cells)
    for name in names:
        data = b""
        for _, cells, unique in made[name]:
            bank, address = place_cells(home[name], unique) if cells else (0, 0)
            data += words([address, home[name].home(bank) if cells else 0, -(-len(unique) // BLOCK_CELLS), len(cells),
                           min([x for _, _, x, _ in cells], default=0) & 0xFFFF,
                           max([x + 16 for _, _, x, _ in cells], default=0) & 0xFFFF])
            for index, (tiles, palette, x, y) in enumerate(cells):
                number = unique[tiles]
                last = index + 1 == len(cells) or unique[cells[index + 1][0]] // BLOCK_CELLS != number // BLOCK_CELLS
                data += words([x & 0xFFFF, (-16 - x) & 0xFFFF, y & 0xFFFF,
                               palette << 9 | 2 * (number % BLOCK_CELLS) | (0x8000 if last else 0)])
        bank, address = start[name]
        cartridge.patch(bank, address, data)
        counts = [len(cells) for _, cells, _ in made[name]]
        print(f"{name}: {len(counts)} frames, {sum(counts)} cells, {max(counts)} at most, "
              f"{max(len(unique) for *_, unique in made[name])} different")
    (OUT / "window.s").write_text(animations.windows(image, lambda name, place: places[name, place],
                                                     lambda name: cartridge.home(start[name][0])))
    return sprite_palettes, lambda name, place: (places[name, place], cartridge.home(start[name][0]))


class TileScreen:
    """A frame's tile layers and palettes (kref --dump), in the arcade's colours"""
    LAYERS = {"text": (0x0000, 32), "a": (0x0800, 64), "b": (0x1000, 80)}

    def __init__(self, tiles, frame):
        self.tiles, self.colours = tiles, palette_ram(frame)
        self.ram = (OUT / f"{frame}_tile_ram.bin").read_bytes()
        low, high = self.ram[0x1D80], self.ram[0x1F00]
        self.banks = (low & 15, low >> 4, high & 15, high >> 4)

    def tile(self, layer, code, colour):
        code = graphics.tile_code(code, colour, (0, 0, 0, 0) if layer == "text" else self.banks)
        at = 16 * (self.LAYERS[layer][1] + (colour >> 6))
        return tuple(tuple(OPAQUE | self.colours[at + pen] if pen else 0 for pen in row)
                     for row in graphics.tile_pens(self.tiles, code))

    def cell(self, layer, column, row):
        at = self.LAYERS[layer][0] + 64 * row + column
        return self.tile(layer, self.ram[0x2000 + at], self.ram[at])


def tile_2bpp(cell, palette):
    """An 8 x 8 cell of colours in a palette of 3, each pixel its nearest"""
    out = bytearray()
    for row in cell:
        pens = [1 + min(range(3), key=lambda pen: distance(colour, palette[pen])) if colour else 0 for colour in row]
        out += bytes(sum((pen >> plane & 1) << 7 - x for x, pen in enumerate(pens)) for plane in range(2))
    return bytes(out)


LETTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
WHITE, BLACK, PINK, BLUE = 0x7FFF, 0x0000, 0x7C1F, 0x5D44
# the status bars' parts: the arcade's columns of its text layer
HUD_PARTS = {"bart": (16, 9, 0x0300), "credit": (28, 8, BLUE), "homer": (39, 9, 0x7E48)}
HUD_ROWS = range(2, 6)
HUD_PLACES = {"bart": 1, "credit": 12, "homer": 22}
FACE = 24                   # pixels
HUD_TEXTS = {               # (row, column of the third layer's map; nothing for those of the bars: 10 letters)
    "STAGE": (3, "STAGE 1"), "PLACE": (6, "DOWNTOWN SPRINGFIELD"), "CLEAR": (12, "STAGE 1 CLEAR"), "NONE": (None, "          "), "START": (None, "PUSH START"),
    "CONTINUE": (None, "CONTINUE *"), "NO_CREDIT": (None, "GAME OVER "),
    "PICK": (None, "PICK"), "PICK_SECONDS": (None, " #* ")}      # (* the seconds, # their tens)


# GAME OVER: the attract's game shows it (attract.txt); its place in the arcade's text layer, the first of its two colours,
# a round of their glow, and its row here
OVER_ROWS, OVER_COLUMNS, OVER_LINE = range(14, 17), range(20, 46), 563
OVER_FRAMES, OVER_AT = range(2900, 2980), 12


def status_bars(cartridge, tiles, sprites):
    """The status bars' tiles of 4 colours, their map at first and its parts that change, their faces' sprites, and the
    letters: hud.inc's lines"""
    screen = TileScreen(tiles, HUD_FRAME)
    palettes = [(HUD_PARTS["bart"][2], WHITE, BLACK), (HUD_PARTS["homer"][2], WHITE, BLACK), (PINK, BLUE, WHITE),
                (BLUE, WHITE, BLACK)]
    made = []

    def word(cell, palette=None):
        if palette is None:
            colours = [colour for row in cell for colour in row if colour]
            palette = min(range(4), key=lambda number: sum(min(distance(colour, own) for own in palettes[number])
                                                           for colour in colours))
        data = tile_2bpp(cell, palettes[palette])
        if data not in made:
            made.append(data)
        return 0x2000 | palette << 10 | 256 + made.index(data)
    for number, letter in enumerate(LETTERS):       # its letters: digits from 0, A at 11, in its first colours
        made.append(tile_2bpp(screen.tile("text", number if number < 10 else 0x11 + number - 10, 0), palettes[0]))
    made.append(bytes(16))
    blank = 0x2000 | 256 + len(LETTERS)
    rows = [[blank] * 32 for _ in HUD_ROWS]
    # a face's box: the bars are before the sprites, so each character's has a hole where its head is
    left, _, own = HUD_PARTS["bart"]
    mark = max((row, column, y, x) for row in HUD_ROWS for column in range(FACE // 8, 9) for y in range(8) for x in range(8)
               if screen.cell("text", left + column, row)[y][x] == OPAQUE | own)
    boxes, owns = [], []
    for who in range(4):
        alone = TileScreen(tiles, f"picks/{who}{picks.NOBODY}/{picks.HUD}")
        row, column, y, x = mark
        owns.append(alone.cell("text", left + column, row)[y][x] & 0x7FFF)
        boxes.append({(8 * column + x, 8 * (row - HUD_ROWS[0]) + y): colour for row in HUD_ROWS for column in range(FACE // 8)
                      for y, line in enumerate(alone.cell("text", left + column, row)) for x, colour in enumerate(line)})
    # what is not the box's colour nor in all four is the head
    heads = [{place: colour & 0x7FFF for place, colour in box.items()
              if colour and colour != OPAQUE | own and any(other[place] != colour for other in boxes)}
             for box, own in zip(boxes, owns)]
    for name, (left, width, own) in HUD_PARTS.items():
        for row in HUD_ROWS:
            for column in range(width):
                cell = screen.cell("text", left + column, row)
                rows[row - HUD_ROWS[0]][HUD_PLACES[name] + column] = word(cell) if any(map(any, cell)) else blank
    face_boxes = []
    for box, head, its in zip(boxes, heads, owns):
        for name in ("bart", "homer"):
            own = HUD_PARTS[name][2]
            for row in range(len(HUD_ROWS)):
                for column in range(FACE // 8):
                    places = [[(8 * column + x, 8 * row + y) for x in range(8)] for y in range(8)]
                    cell = [[0 if place in head else OPAQUE | own if box[place] == OPAQUE | its else box[place]
                             for place in line] for line in places]
                    face_boxes.append(word(cell) if any(map(any, cell)) else blank)
    # the faces: 4 sprites each, in the first blocks of the sprites' tiles; a character's is the first seat's, in the
    # game where it plays alone. And what each has for its bar
    data, attributes = bytearray(), []
    for head in heads:
        slot = min(range(5), key=lambda slot: sum(distance(colour, sprites[slot, 0][nearest(colour, sprites[slot, 0])])
                                                  for colour in head.values()))
        halves = [bytearray(), bytearray()]
        for y in (0, 16):
            for x in (0, 16):
                for m in (0, 8):
                    halves[m >> 3] += b"".join(tile_4bpp([[nearest(head[x + i + k, y + j + m], sprites[slot, 0])
                                                           if (x + i + k, y + j + m) in head else 0 for i in range(8)]
                                                          for j in range(8)]) for k in (0, 8))
        data += halves[0] + halves[1]
        attributes.append(0x30 | slot << 1)
    cartridge.name("face_tiles", bytes(data))
    lines = ["; a face's sprites, the first seat's, then the second's: x, y, tile", "face_sprites:"]
    for seat, name in enumerate(("bart", "homer")):
        for cell, (y, x) in enumerate((y, x) for y in (0, 16) for x in (0, 16)):
            lines.append(f"  .byte {8 * HUD_PLACES[name] + x}, HUD_Y + {y}, {2 * (4 * seat + cell)}, 0")
    lines += ["; by character: its face's palette, and its bar's colour"] + palette_lines("face_attributes", [value << 8 for value in attributes])
    lines += palette_lines("bar_colours", owns)
    lines += ["; and its box: 3 columns of 4 rows, the first seat's, then the second's"] + palette_lines("face_boxes", face_boxes)
    lines += palette_lines("hud_palettes", [entry for palette in palettes for entry in (0, *palette)])
    lines += palette_lines("hud_start", [entry for row in rows for entry in row])
    # GAME OVER, the arcade's picture of two colours, which glow: palette 3's first two, below the bars (main.s)
    over = TileScreen(tiles, OVER_FRAMES[0])
    found = {(column, row): over.cell("text", column, row) for row in OVER_ROWS for column in OVER_COLUMNS}
    outline, letter = (OPAQUE | over.colours[at] for at in (OVER_LINE, OVER_LINE + 1))
    if {colour for cell in found.values() for line in cell for colour in line} != {0, outline, letter}:
        raise SystemExit("GAME OVER is not of its two colours")
    picture_words = []
    for row in OVER_ROWS:
        for column in OVER_COLUMNS:
            data = tile_2bpp([[colour and (OPAQUE | WHITE if colour == letter else OPAQUE | BLUE) for colour in line]
                              for line in found[column, row]], [OPAQUE | colour for colour in palettes[3]])
            if data not in made:
                made.append(data)
            picture_words.append(0x2C00 | 256 + made.index(data))
    lines += palette_lines("over_map", picture_words)
    glow = [[palette_ram(frame)[at] for at in (OVER_LINE, OVER_LINE + 1)] for frame in OVER_FRAMES]
    begin = next(at for at in range(1, 80) if glow[at] == min(glow) and glow[at - 1] != glow[at]) + 5
    lines += palette_lines("over_glow", [colour for step in range(16) for colour in glow[(begin + 5 * step) % 80]])
    # the vitality: each of its 4 pieces, its two rows, 0 to 8 of the 8 pixels left
    fills = []
    for row in (HUD_ROWS[1], HUD_ROWS[2]):
        for piece in range(4):
            cell = screen.cell("text", HUD_PARTS["bart"][0] + 3 + piece, row)
            for left in range(9):
                fills.append(word([[OPAQUE | BLUE if colour == OPAQUE | PINK and x >= left else colour
                                    for x, colour in enumerate(line)] for line in cell], 2))
    lines += palette_lines("hud_fills", fills)
    # the lives, a tall digit in the seat's colour; the credits
    left, width, _ = HUD_PARTS["bart"]
    lives = next(column for column in range(width) if screen.ram[0x40 * HUD_ROWS[1] + left + column] & 0x3F == 1
                 and screen.ram[0x2000 + 0x40 * HUD_ROWS[1] + left + column] == 1)
    digits = []
    for name, palette in (("bart", 0), ("homer", 1)):
        colour = screen.ram[0x40 * HUD_ROWS[1] + HUD_PARTS[name][0] + lives]
        for digit in range(10):
            digits += [word(screen.tile("text", digit, colour), palette), word(screen.tile("text", 0x10 + digit, colour), palette)]
    lines += palette_lines("hud_lives", digits)
    left, width, _ = HUD_PARTS["credit"]
    row, column = next((row, column) for row in HUD_ROWS for column in range(width)
                       if screen.ram[0x2000 + 0x40 * row + left + column] == 0 and screen.ram[0x40 * row + left + column])
    colour = screen.ram[0x40 * row + left + column]
    lines += palette_lines("hud_credit", [word(screen.tile("text", digit, colour), 3) for digit in range(10)])
    lines += [f"HUD_LIVES_COLUMN = {lives}", "HUD_BAR_COLUMN = 3", f"HUD_CREDIT_ROW = {row - HUD_ROWS[0]}",
              f"HUD_CREDIT_COLUMN = {column}", "texts:"]
    for name, (place, text) in HUD_TEXTS.items():
        lines.append(f"TEXT_{name} = * - texts")
        if place is not None:
            lines.append(f"  .word HUD_MAP + {32 * place + (32 - len(text)) // 2}")
        lines.append("  .byte " + ", ".join(str(LETTERS.index(letter) + 1) if letter in LETTERS else
                                            {"*": "$FF", "#": "$FE"}.get(letter, str(len(LETTERS) + 1))
                                            for letter in text)
                     + (", 0" if place is not None else ""))
    if len(made) > 256:
        raise SystemExit(f"the status bars: {len(made)} tiles")
    cartridge.name("hud_tiles", b"".join(made))
    print(f"status bars: {len(made)} tiles")
    return lines + [f"HUD_BLANK = ${blank:04X}", f"HUD_TILES_BYTES = {16 * len(made)}", "FACE_BYTES = 512",
                    f"OVER_WIDTH = {len(OVER_COLUMNS)}", f"OVER_PLACE = HUD_MAP + {32 * OVER_AT + (32 - len(OVER_COLUMNS)) // 2}"]


def title(cartridge, image, tiles, places):
    """The title card: its picture, and what its two objects do, frame by frame"""
    screen = TileScreen(tiles, TITLE_FRAMES[96])
    cells = {(column, row): screen.cell("b", column + 2, row) for column in range(32) for row in range(28)}
    found = picture(cartridge, "title", cells, 32, 32, 0, (1, 2, 3), 0x2000)
    # the map is of 64 x 32: the first screen is the picture
    lines = palette_lines("title_palettes", [entry for palette in found for entry in palette])
    lines += palette_lines("title_sprites_palette", screen.colours[16 * 9:16 * 10])
    steps = b""
    for frame in TITLE_FRAMES:
        ram = (OUT / f"{frame}_work_ram.bin").read_bytes()
        camera = int.from_bytes(ram[0x8AC:0x8AE], "big", signed=True), int.from_bytes(ram[0x8B2:0x8B4], "big")
        found = []
        for at in range(0xA40, 0x16A0, 0x60):
            character = ram[at + 4]
            if ram[at] & 0x80 and character in (0xC2, 0x0F):
                name = "title" if character == 0xC2 else "scenery"
                bank, _, _, _, _ = animations.read(image, name)
                shown = shown_frame(image, bank, character, ram[at + 5] & 0x7F, ram[at + 7])
                x, y, z = (int.from_bytes(ram[at + field:at + field + 2], "big") for field in (0x0C, 0x11, 0x16))
                place, home = places(name, shown)
                found.append(words([place, home | (0x2000 if ram[at + 9] & 0x20 else 0x3000), x - 96 & 0xFFFF,
                                    368 - y - z - TITLE_UP & 0xFFFF]))
        steps += b"".join((found + [bytes(8)] * 2)[:2])
    cartridge.name("title_steps", steps)
    return lines + [f"TITLE_STEPS = {len(TITLE_FRAMES)}", "TITLE_SPRITES_AT = 5"]


LINE_SPRITES, LINE_SLICES = 32, 34      # what the console shows of the sprites on a line, a slice 8 pixels
CELL_AWAY = 0x4000                      # a cell's y with which it is not drawn


def within_limits(cartridge, upper, shown):
    """The objects of a picture, [(depth, frame's place, bank, side, x, y)], with frames that keep to the console's
    limits. Over them it leaves out the first sprites, the nearest: so the cells that are wholly behind others go, and if
    that is not enough those of which least shows. A frame made has the same tiles"""
    signed = lambda value: value - 0x10000 if value & 0x8000 else value
    low = {cartridge.home(bank): data for bank, data in enumerate(cartridge.banks, 1)}

    def read(bank, address):
        data, start = (upper.banks[bank - upper.FIRST], 0) if bank >= upper.FIRST else (low[bank], BANK)
        return data[address - start] | data[address - start + 1] << 8
    cells, covered = [], set()
    for index in sorted(range(len(shown)), key=lambda index: -shown[index][0]):
        _, place, home, side, left, top = shown[index]
        tiles, tiles_bank, block = read(home, place), read(home, place + 2), 0
        for number in range(read(home, place + 6)):
            at = place + FRAME + 8 * number
            x = left + signed(read(home, at + (2 if side & 0x40 else 0)))
            y = top + signed(read(home, at + 4))
            which = read(home, at + 6)
            tile = tiles + 0x200 * block + 16 * (which & 0x1FF)
            pixels = set()
            for row in range(16):
                for half in (0, 1):
                    line = tile + 32 * half + (0x100 if row > 7 else 0) + 2 * (row & 7)
                    bits = read(tiles_bank, line) | read(tiles_bank, line + 16)
                    bits |= bits >> 8
                    pixels |= {(x + (15 - pen if side & 0x40 else pen), y + row)
                               for pen in range(8 * half, 8 * half + 8) if bits >> (7 - pen % 8) & 1}
            pixels = {(px, py) for px, py in pixels if 0 <= px < 256 and 0 <= py < 224}
            cells.append((index, number, x, y, len(pixels - covered)))
            covered |= pixels
            block += which >> 15
    away = set()
    while True:
        sprites, slices = [0] * 256, [0] * 256
        for cell in cells:
            _, _, x, y, _ = cell
            if cell not in away and -16 < x < 256:
                for line in range(max(y, 0), min(y + 16, 224)):
                    sprites[line] += 1
                    slices[line] += sum(-8 < x + half < 256 for half in (0, 8))
        over = {line for line in range(256) if sprites[line] > LINE_SPRITES or slices[line] > LINE_SLICES}
        if not over:
            break
        touching = [cell for cell in cells if cell not in away and -16 < cell[2] < 256 and
                    not over.isdisjoint(range(cell[3], cell[3] + 16))]
        away.add(min(touching, key=lambda cell: cell[4]))
    made = list(shown)
    for index in {cell[0] for cell in away}:
        depth, place, home, *rest = shown[index]
        start = place - BANK
        data = bytearray(low[home][start:start + FRAME + 8 * read(home, place + 6)])
        for cell in away:
            if cell[0] == index:
                data[FRAME + 8 * cell[1] + 4:FRAME + 8 * cell[1] + 6] = words([CELL_AWAY])
        bank, address = cartridge.add(bytes(data))
        made[index] = (depth, address, cartridge.home(bank), *rest)
    return made, sum(cell[4] for cell in away), len(away)


def story(low, cartridge, region, image, places, hud_tiles):
    """The story's first shot: what each of its objects shows and where, frame by frame; a frame like the last is one"""
    names = {character: name for sets in (animations.SETS, animations.STORY) for name, (character, _, _) in sets.items()}
    rams = [(OUT / f"story/{frame}_work_ram.bin").read_bytes() for frame in STORY_FRAMES]
    objects = [at for at in range(0xA40, 0x16A0, 0x60) if any(ram[at] & 0x80 and ram[at + 4] != 0x0F for ram in rams)]
    post = next(rams[0][at:at + 0x60] for at in range(0xA40, 0x16A0, 0x60) if rams[0][at] & 0x80 and rams[0][at + 4] == 0x0F)
    colours = palette_ram(f"story/{STORY_FRAMES[0]}")
    data, found, frames, kept, lost, left_out = b"", {}, [], {}, 0, 0
    for ram in rams:
        shown, step = {}, b""
        for at in objects:
            if not ram[at] & 0x80:
                continue
            name = names[ram[at + 4]]
            bank, _, _, _, _ = animations.read(image, name)
            place, home = places(name, shown_frame(image, bank, ram[at + 4], ram[at + 5] & 0x7F, ram[at + 7]))
            x, y, z = (int.from_bytes(ram[at + field:at + field + 2], "big") for field in (0x0C, 0x11, 0x16))
            camera_x, camera_y = (int.from_bytes(ram[at:at + 2], "big") for at in (0x8AC, 0x8B2))
            side = ram[at + 9] & 0x60       # (as fight.s has it)
            side = side if side & 0x20 else side | 0x30
            shown[at] = (368 - y + camera_y - TITLE_UP, place, home, side, x + camera_x - 64, z)
        wanted = tuple((depth, place, home, side, x, depth - z) for depth, place, home, side, x, z in shown.values())
        if wanted not in kept:
            kept[wanted], pixels, cells = within_limits(low, cartridge, wanted)
            lost, left_out = lost + pixels, left_out + cells
        for at in objects:
            if at not in shown:
                step += bytes(STORY_STEP)
                continue
            depth, *_, x, z = shown[at]
            _, place, home, side, *_ = kept[wanted][list(shown).index(at)]
            step += words([place, home | side << 8, x & 0xFFFF, depth, z])
        if step not in found:
            found[step] = len(data)
            data += step
        frames.append(found[step])
    cartridge.name("story_steps", data)
    print(f"the story's first shot: {left_out} cells left out where a line had too many, {lost} pixels of them to be seen")
    cartridge.name("story_sprites", words([colours[16 * number + pen] for ((_, (number,)),) in STORY_PALETTES for pen in range(16)]))
    # the lamp post, which does not move and is before all, in the third layer: the sprites are too many on its lines
    bank, _, _, counts, _ = animations.read(image, "scenery")
    shown = shown_frame(image, bank, 0x0F, post[5] & 0x7F, post[7])
    x, y, z = (int.from_bytes(post[field:field + 2], "big") for field in (0x0C, 0x11, 0x16))
    left, top = x - 96, 368 - y - z - TITLE_UP - HUD_Y
    pixels = {(left + px, top + py): colours[16 * palette + pen]
              for palette, own in draw_frame(sprites_at(image, bank, shown, counts[shown]), region).items()
              for (px, py), pen in own.items()}
    cells = {(column, row): [[pixels.get((8 * column + i, 8 * row + j), NONE) for i in range(8)] for j in range(8)]
             for column in range(32) for row in range(28)}
    # two palettes of three colours (the first two are the bars', written in each vertical blank): those that miss least
    used = sorted(set(pixels.values()))
    threes = [three for three in combinations(used, 3)]

    def miss(cell, three):
        return sum(min(distance(colour, own) for own in three) for line in cell for colour in line if colour != NONE)
    wanted = [cell for cell in cells.values() if any(colour != NONE for line in cell for colour in line)]
    missed = {three: [miss(cell, three) for cell in wanted] for three in threes}
    pair = min(combinations(threes, 2), key=lambda pair: sum(map(min, missed[pair[0]], missed[pair[1]])))
    print(f"the lamp post: {len(used)} colours, {sum(map(min, missed[pair[0]], missed[pair[1]]))} off")
    made, words_of = [], []
    for row in range(32):
        for column in range(32):
            cell = cells.get((column, row))
            if cell not in wanted:
                words_of.append(0x2000 | 256 + len(LETTERS))        # (the bars' empty tile)
                continue
            which = min((0, 1), key=lambda which: miss(cell, pair[which]))
            data = tile_2bpp([[0 if colour == NONE else OPAQUE | colour for colour in line] for line in cell],
                             [OPAQUE | colour for colour in pair[which]])
            if data not in made:
                made.append(data)
            words_of.append(0x2000 | 2 + which << 10 | 256 + hud_tiles + made.index(data))
    if hud_tiles + len(made) > 256:
        raise SystemExit(f"the lamp post: {len(made)} tiles")
    cartridge.name("story_post_map", words(words_of))
    cartridge.name("story_post_tiles", b"".join(made))
    return palette_lines("story_post_palettes", [entry for three in pair for entry in (0, *three)]) + [
        f"STORY_POST_TILES = HUD_TILES + 8 * {256 + hud_tiles}", f"STORY_POST_BYTES = {16 * len(made)}"] + palette_lines(
        "story_frames", frames) + [f"STORY_FRAMES = {len(frames)}", f"STORY_OBJECTS = {len(objects)}",
                                                    f"STORY_STEP = {STORY_STEP}"]


NONE = -1
HUD_Y = 4                   # (main.s)
TITLE_UP = -8               # the arcade shows its map from its second row on, this from the first


def shown_frame(image, bank, character, animation, step):
    """Where the sprites of an animation's step are, in its bank's window"""
    entry = 0x7E5F3 + 2 * (character & 0x7F) if character & 0x80 else 0x7E5C9 + 2 * character

    def word(address):
        return image[bank + address - 0x6000] << 8 | image[bank + address - 0x5FFF]
    return word(word(word(0x6000 + image[entry + 1]) + 2 * animation) + 4 * step + 2)


def start(cartridge, upper, image):
    """The arcade's RAM where stage 1's opening begins, for each pick of the players' (picks.py), and the stage's list"""
    ram, spare = opening(image, OUT / "picks/21")
    cartridge.name("arcade_ram", ram)
    cartridge.name("arcade_spare_ram", spare)
    # the others' as what they have that this has not: where (the arcade's address; the spare RAM is at 3F00), how many
    # bytes, the bytes; 0 the end
    base, table, size = spare + ram, [0] * 50, 0
    for one, two in picks.PICKS:
        own, other = opening(image, OUT / f"picks/{one}{two}")
        own = other + own
        data, at = b"", 0
        while at < len(own):
            if own[at] == base[at]:
                at += 1
                continue
            end = last = at
            while end < len(own) and end - last < 5:
                last = end if own[end] != base[end] else last
                end += 1
            data += words([0x3F00 + at, last + 1 - at]) + own[at:last + 1]
            at = last + 1
        bank, address = upper.add(data + bytes(2))
        size += len(data)
        table[10 * one + 2 * two:10 * one + 2 * two + 2] = address, upper.home(bank)
    print(f"the picks: {size} bytes")
    at = end = 27 * 0x2000 + SPAWNS_FROM - 0x6000
    while image[end] != 0xFF:
        end += 8
    lists = image[at:end + 1]
    without = b"".join(lists[entry:entry + 8] for entry in range(0, len(lists) - 1, 8)
                       if not (lists[entry + 4] == 4 and lists[entry + 7] in PASSERS_BY)) + lists[-1:]
    cartridge.name("spawn_list", bytes(lists))
    cartridge.name("spawn_list_fewer", without)
    print(f"the stage puts in {(len(lists) - 1) // 8} objects")

    def word(address):
        return ram[address - 0x4000] << 8 | ram[address - 0x3FFF]
    return palette_lines("pick_rams", table) + [
        f"START_CAMERA = {word(0x48AC) + 32}", f"START_HEIGHT = {word(0x48B2)}", f"SPAWN_BYTES = {len(lists)}",
        f"SPAWN_BYTES_FEWER = {len(without)}"]


def opening(image, folder):
    """The arcade's RAM (8 KB) and the 256 bytes of its tiles' RAM that it uses as such"""
    ram = bytearray((folder / f"{OPENING_FRAME}_work_ram.bin").read_bytes())
    spare = (folder / f"{OPENING_FRAME}_tile_ram.bin").read_bytes()[0x1800:0x1900]
    if ram[0x803:0x805] != b"\2\3" or ram[0x873] << 8 | ram[0x874] != SPAWNS_FROM:
        raise SystemExit("the arcade's RAM is not at stage 1's opening")
    # what an object's own tables are, where this console's window has them
    for at in range(0xA40, 0x16A0, 0x60):
        if ram[at] < 2:
            continue
        banks = [31]            # (the actors' scripts)
        if at >= 0xD40:
            banks.append(image[(0x7F596 if at < 0xF80 else 0x7F3D1 if at < 0x1280 else 0x7F4FA) + ram[at + 1]])
        for field in (0x2A, 0x2E, 0x48):
            value = ram[at + field] << 8 | ram[at + field + 1]
            for bank in banks if field != 0x2E else banks[:1]:
                moved = translate.in_window(bank << 13, value)
                if moved != value:
                    ram[at + field:at + field + 2] = moved.to_bytes(2, "big")
                    break
    return bytes(ram), spare


def select_screen(cartridge, upper, tiles, places, image):
    """The select screen: its two layers, each panel 8 pixels narrower than the arcade's, the colours of a panel that is
    picked, and where the faces' frames are"""
    alone = f"picks/0{picks.NOBODY}/{picks.pads((0, picks.NOBODY))[1]}"
    screen = TileScreen(tiles, alone)
    found = {}
    for which, first in (("a", 64), ("b", 80)):
        base, colours = screen.LAYERS[which][0], screen.LAYERS[which][1]
        pens = {}
        for y in range(224):
            for x in range(288):
                at = base + 64 * (y >> 3) + (x >> 3)
                colour = screen.ram[at]
                pen = graphics.tile_pens(tiles, graphics.tile_code(screen.ram[0x2000 + at], colour, screen.banks))[y & 7][x & 7]
                if not pen:
                    continue
                panel, inside = divmod(x, 72)
                # the panels are the same all across; the ribbons lose of their tails
                if which == "a":
                    if 32 <= inside < 40:
                        continue
                    inside -= 8 * (inside >= 40)
                else:
                    if inside in (3, 4, 5, 6, 65, 66, 67, 68):
                        continue
                    inside -= 4 * (inside > 6) + 4 * (inside > 68)
                pens[64 * panel + inside, y] = colours + (colour >> 6), pen
        found[which] = pens
    slots = {"a": {}, "b": {}}
    for which, pens in found.items():
        entries = []
        slots[which][bytes(32)] = 0
        for row in range(32):
            for column in range(32):
                cell = [[pens.get((8 * column + x, 8 * row + y), (None, 0)) for x in range(8)] for y in range(8)]
                own = {palette for line in cell for palette, pen in line if pen} or {64}
                if len(own) > 1:
                    raise SystemExit(f"the select screen's layer {which}: two palettes in a tile")
                palette = own.pop()
                tile = tile_4bpp([[pen for _, pen in line] for line in cell])
                slot = slots[which].setdefault(tile, len(slots[which]))
                number = 6 if palette >= 80 else 2 + (palette + 1) % 4      # (a panel's by its character: 67 is Marge's)
                entries.append(slot | number << 10 | (0x2000 if which == "b" else 0))
        cartridge.name(f"select_{which}_tiles", b"".join(slots[which]))
        cartridge.name(f"select_{which}_map", words(entries))
    ribbon = {palette for palette, _ in found["b"].values()}
    if len(ribbon) != 1:
        raise SystemExit("the select screen's ribbons: more than a palette")
    ribbon = 16 * ribbon.pop()

    def panel(who, colours):
        return [0] + colours[16 * (64 + (who + 3) % 4) + 1:16 * (64 + (who + 3) % 4) + 16]
    lines = palette_lines("select_palettes", [entry for who in range(4) for entry in panel(who, screen.colours)]
                          + [0] + screen.colours[ribbon + 1:ribbon + 16])
    lines += palette_lines("select_sprites_palette", screen.colours[:16])
    # picked: 9 steps of 5 frames, round and round, the first 4 frames after it
    lines.append("glow_palettes:")
    for who in range(4):
        at = picks.pads((who, picks.NOBODY))[1]
        for step in range(9):
            glow = palette_ram(f"picks/{who}{picks.NOBODY}/{at + 6 + 5 * step}")
            lines += palette_lines(f"glow_{who}_{step}", panel(who, glow))
    # the frames: by character, the animations 11 to 16, the blink's 5, the face; then the two hands
    def frame(name, character, animation, step=0):
        bank = animations.read(image, name)[0]
        return places(name, shown_frame(image, bank, character, animation, step))
    table = []
    for name in list(animations.SELECT)[:4]:
        character = animations.SELECT[name][0]
        table += [frame(name, character, animation) for animation in range(0x11, 0x17)]
        table += [frame(name, character, 0x0B, step) for step in range(5)] + [frame(name, character, 0x0A)]
    table += [frame("hands", 0xC8, animation) for animation in (0, 1)]
    if len({bank for _, bank in table}) != 1:
        lines.append("; (in more than a bank)")
    lines += palette_lines("select_frames", [value for place in table for value in place])
    print(f"the select screen: {len(slots['a'])} and {len(slots['b'])} tiles")
    return lines + [f"SELECT_{which.upper()}_BYTES = {32 * len(own)}" for which, own in slots.items()]


def palette_ram(frame):
    data = (OUT / f"{frame}_palette.bin").read_bytes()
    return [(data[at] << 8 | data[at + 1]) & 0x7FFF for at in range(0, len(data), 2)]


def palette_lines(name, entries):
    return [f"{name}:"] + ["  .word " + ", ".join(f"${entry:04X}" for entry in entries[at:at + 16])
                           for at in range(0, len(entries), 16)]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    found = game_profile.rom.load_set(game_profile.ROM)
    image = game_profile.rom.build_program(found)
    analysis = konami_analysis.Analysis(image, konami_analysis.load_symbols(game_profile.SYMBOLS))
    analysis.run()
    walk = data_walk.Walk(analysis)
    walk.run()
    cartridge, upper = Cartridge(), Upper()
    tiles, region = game_profile.rom.build_tiles(found), game_profile.rom.build_sprites(found)
    colours = palette_ram(PLAY_FRAME)
    layers = street(cartridge, walk, image, tiles, region, colours)
    lights = hanging(cartridge, "lights", image, region, LIGHTS, palette_ram(BOSS_FRAME), 129, 96)
    balloon = hanging(cartridge, "balloon", image, region, BALLOON, palette_ram(END_FRAME), 128, 128)
    # a sprite palette's colours where the stage shows it: those of the opening, the boss and the end are loaded for them
    shown = {number: colours for number in range(32)}
    shown.update({3: palette_ram(OPENING_FRAME), 12: palette_ram(BOSS_FRAME)})
    end = palette_ram(END_FRAME)
    sprites = {number: own[16 * number:16 * number + 16] for number, own in shown.items()}
    sprite_palettes, places = characters(cartridge, upper, region, image, sprites)
    hud = status_bars(cartridge, tiles, sprite_palettes.held) + title(cartridge, image, tiles, places)
    count = next(int(line.split()[2]) // 16 for line in hud if line.startswith("HUD_TILES_BYTES"))
    hud += story(cartridge, upper, region, image, places, count)
    (OUT / "hud.inc").write_text("\n".join(hud) + "\n", encoding="ascii")
    sprite_palettes.held[7, 0xFFFF] = end[16 * 15:16 * 16]
    lines = palette_lines("palettes", [0] * 16 + [entry for palette in layers
                                                  for entry in [0] + [colour & 0x7FFF for colour in palette]
                                                  + [0] * (15 - len(palette))]
                          + [entry for slot in range(8) for entry in sprite_palettes.held[slot, 0]])
    lines += palette_lines("lights_palette", lights) + palette_lines("balloon_palette", balloon)
    # the sprites' palettes that change: the arcade's camera, the palette's first colour, its colours
    changes = sorted((camera, slot) for slot, camera in sprite_palettes.held if camera)
    lines.append("palette_changes:")
    for camera, slot in changes:
        lines.append(f"  .word {camera}, {128 + 16 * slot}, " + ", ".join(
            f"${entry:04X}" for entry in sprite_palettes.held[slot, camera]))
    lines += [f"PALETTE_CHANGES_BYTES = {36 * len(changes)}", f"HANGING_SLOT = {HANGING_SLOT}"]
    lines += start(cartridge, upper, image) + select_screen(cartridge, upper, tiles, places, image)
    (OUT / "tables.inc").write_text("\n".join(lines) + "\n", encoding="ascii")
    cartridge.write()
    upper.write()
    print(f"data: {len(cartridge.banks)} banks of 32 KB")


if __name__ == "__main__":
    main()
