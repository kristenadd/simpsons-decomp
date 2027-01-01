"""
Name:        convert.py
Description: the 2 players World version's scenes and characters from the ROM set to the Super Nintendo's formats

Usage: python ports/snes/convert.py OUT_DIR [frames]     (ports/snes/build.py runs it)

With 'frames', the sprites alone: pool.py puts those of all stages in the cartridge, and the rest needs to know where.

Everything written holds game data, so OUT_DIR is under build/ (git-ignored).
The stage is the environment's SNES_STAGE; from the third on stages.py says what it has.
  - A background layer: its map (the scene tables, as tools/extract_assets.py walks them) as columns of 32 tile map
    words, and the tiles each column needs that the columns on the screen have not brought already. A layer keeps
    LAYER_SLOTS tiles in the video RAM; the slots are given out here, once, for a camera that only goes forward (the
    arcade's does), so the console only copies.
  - A character (translate/animations.py's SETS: Homer, Bart, the goons, the hit spark...): all its animations' frames,
    each one's sprites drawn together (they overlap, and a sprite cell drawn over costs the console a sprite), cut again
    a palette at a time in 16 x 16 cells where that takes the fewest, the empty ones left out. Each cell is there once (class
    Cells): build.py puts those the stages share where all of them see them.
  - What the stage puts in: the arcade's list, less its scenery, and the goons that come out of that scenery.
  - The floor: the map blocks' floor pattern (block_tile_flags), a byte an 8 x 8 cell, FF a wall.
"""
import math
import multiprocessing
import pickle
import random
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VERSION = "simpsons2p"
OUT = Path(sys.argv[1])
PHASE = sys.argv[2] if len(sys.argv) > 2 else ""
sys.argv = [sys.argv[0], "--set", VERSION]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "core")]
import data_walk  # noqa: E402
import extract_assets as extract  # noqa: E402
import game_profile  # noqa: E402
import simpsons_graphics as graphics  # noqa: E402
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent / "translate")]
import animations  # noqa: E402
import bonus  # noqa: E402
import krustyland  # noqa: E402
import picks  # noqa: E402
import pool  # noqa: E402
import stages  # noqa: E402
import translate  # noqa: E402
from cells import PENS  # noqa: E402
from konami_cpu import analysis as konami_analysis  # noqa: E402

BANK_64 = 0x10000
# the console's RAM for the data (main.s has less than 5000 of the bank 7E, and 7EC000-F000), and what stays there for all of a stage
CONSOLE = (0x7F, 0, 0xFF00), (0x7E, 0x6800, 0xC000), (0x7E, 0xF000, BANK_64)
BARS = 0x7E, 0x5000, 0x6800
AREA = 0                    # and of a scene's areas there
SCENE = 2                   # of the high tables: scene 82, stage 1's street
# the tiles a layer keeps in the video RAM; B leaves 256 to what hangs over the street
LAYER_SLOTS = {"a": range(512), "b": range(512)}
LAST_SLOTS = {"a": range(512), "b": range(224)}     # (once the camera has come to its last place)
HANGING_SLOT = 224
# layer B is in front (the K053251's priorities, 18 against 28: src/system/boot.c), so it is the console's first
LAYER_TILES = {"b": 0x0000, "a": 0x2000}    # video RAM word addresses (main.s has the same)
MAPS_APART = ""                 # a scene's maps stay in the cartridge, for its RAM is full
RECORDS_APART = ""              # or what its columns bring
SCREEN_COLUMNS = 33         # 256 pixels at any scroll, and main.s asks for the column after them
LAYER_PALETTES = 7          # the layers share 7 of the console's 8, from its second; the first is the status bars'
KEEP_FROM = [1 << 16]       # the tiles of the columns from this one on keep their places (stages.py's keep)
LAST_COLUMN = 173           # the first column the camera's last place shows: there the last of the 7 is the picture's
# that hangs over the street (the boss's lights, the balloon)
MAX_CELLS = 64
# (character, a frame's place): where the part of it begins that the screen ever shows
ABOVE = {}
# Krusty's balloon, where stage 1 ends and stage 2 begins: in a layer, never sprites
IN_LAYERS = {(0x0F, 0x725A)}
OPENING_FRAME = 1796        # of ports/snes/start.txt: stage 1's opening has just begun (the arcade's RAM, build.py)
PLAY_FRAME = 2142           # of tests/controls/simpsons2p/stage1.txt: the play's palettes
BOSS_FRAME, END_FRAME = 7400, 10900     # and the boss's, and the closing scene's
TITLE_FRAMES = range(1606, 1794)        # of start.txt: the title card
TITLE_FROM = ""             # (the folder of its dumps)
STORY_FRAMES, STORY_STEP = range(1494, 1668), 10       # of story_untouched.txt: the story's first shot; an object's bytes
HUD_FRAME = 1998            # and the status bars
TALL_DIGITS = 0x40          # the lives' digits, two tiles each, the lower 10 further on
# who only stands about, of the stage's list 1: the bystanders at the fence. build.py --fewer-npcs
# leaves them out (not the kid in sunglasses, 2A: he opens the video arcade's door); fight.s does not draw the woman in the restaurant then (she works its door). The girl with the food stays
PASSERS_BY = 0x29,
SPAWNS_FROM = 0x65CD        # the stage's list, in the bank 27's window (its RAM's 4873 at the start)
# what is drawn in the layers rather than with sprites (main.s): the police car, which nothing moves, in layer B; the
# fire station's shutter too, so that who is behind them can be drawn between the layers
CAR, SHUTTER, LIGHTS, BALLOON = (0x0F, 0x00), (0x0F, 0x17), (0x0F, 0x11), (0x0F, 0x12)
STREET_SCENERY = (*range(0x06, 0x11), 0x14, 0x15)        # (the doors and fences, animations of the character 0F)
CAR_AT = 975, 226           # on the street, as the stage's list puts it
# the last of the lamp posts, where the boss is: two clouds, it and the bars' faces are a sprite more than a line can have, and
# the clouds would flicker. So its upper part, of which 3 pixels are on the screen, is in the bars' layer (main.s, ask_post)
POST, POST_X, POST_Y, POST_Z, POST_CAMERA = (0x0F, 0x16), 1648, 136, 108, 1391
SHUTTER_COLUMNS, SHUTTER_ROWS = range(130, 150), range(1, 17)
STAGE = translate.STAGE
MIRRORED = STAGE > 4            # a layer's tile and its mirror picture are one; MIRROR: added to a palette's number, it is map_word's bit
MIRROR = 16
BACKWARDS = bytes(int(f"{value:08b}"[::-1], 2) for value in range(256))
LATER = stages.STAGES.get(STAGE)        # (one of the stages that stages.py describes)
FIRST_PICKS = f"picks{LATER.scenes[0].step}" if LATER else "picks"
if STAGE == 2:              # (its cartridge has no drawn screens)
    SCENE, SPAWNS_FROM = krustyland.SCENE, 0x689D
    LAST_SLOTS, LAST_COLUMN, LAYER_PALETTES = krustyland.ARENA_SLOTS, krustyland.ARENA, 6
    RECORDS_APART = "b"
    ABOVE |= krustyland.HEADS_ABOVE
    OPENING_FRAME = picks.KRUSTYLAND
    PASSERS_BY = ()
    TITLE_FRAMES, TITLE_FROM = range(2505, 2693), "stage2_title/"
if LATER:
    LAST_SLOTS, LAST_COLUMN = {"a": range(512), "b": range(512)}, 1 << 30
    TITLE_FRAMES, TITLE_FROM = LATER.title_frames, "title/"
    PASSERS_BY = ()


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


# the arcade's shadow_sprites: the attributes' size, and the artwork
SHADOWS = (0x1, 0x0C10), (0x2, 0x0A38), (0x0, 0x0A87)

class Cartridge:
    """The data a program has besides its code and its sprites (pool.py), and the names main.s knows it by. It is in groups, which
    are unpacked together (unpack.s): the names are places in RAM. What the console reads goes to its own, what the SA-1 reads to
    the cartridge's, behind the animations. The group START is what start_fight needs of all of a stage"""
    START = 1

    def __init__(self, behind_animations):
        self.groups, self.names, self.apart = {self.START: []}, [], []
        self.behind = behind_animations
        self.begin(self.START)

    def begin(self, group, *regions):
        """What is added from here on is the group's: in these regions of RAM, (bank, first address, end), or the SA-1's"""
        self.at = [(0x41, self.behind, BANK_64, bytearray())] if not regions else [(*region, bytearray()) for region in regions]
        self.group = group
        self.groups.setdefault(group, []).extend(self.at)

    def add(self, data):
        for bank, first, end, held in self.at:
            if first + len(held) + len(data) <= end:
                held += data
                return bank, first + len(held) - len(data)
        raise SystemExit(f"the stage's data: no room for {len(data)} bytes in the group {self.group}: "
                         + " ".join(f"{len(held)} of {end - first}" for _, first, end, held in self.at))

    def name(self, name, data):
        bank, address = self.add(data)
        self.names.append(f"{name} = ${bank:02X}{address:04X}")

    def name_apart(self, name, data):
        """As name, but as it is in the cartridge: in the first of its parts, each 64 KB at most, with room. build.py gives each a place"""
        number = next((number for number, part in enumerate(self.apart) if len(part) + len(data) <= BANK_64), len(self.apart))
        if number == len(self.apart):
            self.apart.append(bytearray())
        self.names.append(f"{name} = APART_{number} + ${len(self.apart[number]):04X}")
        self.apart[number] += data

    def write(self):
        (OUT / "apart.pk").write_bytes(pickle.dumps([bytes(part) for part in self.apart]))
        with (OUT / "groups.pk").open("wb") as out:
            pickle.dump({group: [(bank << 16 | first, bytes(held)) for bank, first, _, held in regions if held]
                         for group, regions in self.groups.items()}, out)
        (OUT / "data.inc").write_text("\n".join(self.names) + "\n", encoding="ascii")
        print("data: " + "; ".join(f"{group}: " + ", ".join(f"{len(held) >> 10} of {end - first >> 10} KB" for _, first, end, held in regions)
                                   for group, regions in self.groups.items()))



def floor_columns(scene):
    """The columns of a scene's floor that the arcade ever takes: its screen reaches past the port's, and past the map kept here
    (fight.s has the same)"""
    return (scene.camera_last + 351) // 8 + 1


def layer(walk, image, tiles, which, colours, past=0):
    """[[8 x 8 colours (0: seen through) of a cell] of a column], the floor's columns; past: the strips after the map's that
    the arcade takes too"""
    mem, place_of = walk.mem, extract.place_of
    maps, blocks, modes = (place_of(None, mem.r16(walk.tables_named[name][0] + 2 * SCENE)) + size * AREA
                           for name, size in ((f"map_scenes_{which}_high", 4), (f"block_scenes_{which}_high", 4), ("layer_modes_high", 2)))
    bank = mem.r8(maps + 2) & 0x3F
    table, array = place_of(bank, mem.r16(maps)), place_of(mem.r8(blocks + 2) & 0x3F, mem.r16(blocks))
    banks = (mem.r8(modes) & 15, mem.r8(modes) >> 4, mem.r8(modes + 1) & 15, mem.r8(modes + 1) >> 4)
    flags = walk.tables_named[data_walk.BLOCK_FLAGS][0]
    base = {"b": 80, "a": 64}[which]            # (the K053251's register 10, 2C)
    columns, floor = [], []
    for strip in range(walk.maps[table] + past):
        start = place_of(bank, mem.r16(table + 2 * strip))
        if start is None:
            break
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


def share_palettes(sets, count, last_sets, may_fail=False):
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
    if may_fail:
        return None
    raise SystemExit(f"the tiles' colours do not fit in {count} palettes")


def colours_of(cell):
    return frozenset(colour for row in cell for colour in row if colour)


def console_tile(cell, palette):
    return tile_4bpp([[palette.index(colour) + 1 if colour else 0 for colour in row] for row in cell])


def stream(cartridge, which, columns, also, name="layer"):
    """The layer's map, the records of what each column brings, and their index. also: {column: tiles it brings that its
    map does not show}. The slots given at the end of the street, for what main.s adds there: {tile: slot}"""
    tiles_of = [[tile for tile, _ in column] + also.get(index, []) for index, column in enumerate(columns)]
    following = [{} for _ in columns]       # {tile: the next column from here on that shows it}
    ahead = {}
    for index in range(len(columns) - 1, -1, -1):
        for tile in tiles_of[index]:
            ahead[tile] = index
        following[index] = dict(ahead)
    slots, free = {}, list(LAYER_SLOTS[which])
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
                          if wanted not in low or slot in LAST_SLOTS[which]), None)
            while place is None:
                gone = [tile for tile in slots if last_shown[tile] < min(index - SCREEN_COLUMNS, KEEP_FROM[0])
                        and (wanted not in low or slots[tile] in LAST_SLOTS[which])]
                if not gone:
                    raise SystemExit(f"layer {which}: column {index} needs more than {len(LAYER_SLOTS[which])} tiles")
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
            records += words([LAYER_TILES[which] + 16 * slot, 32 * len(run), address, bank])
        tile_map += words([map_word(which, slots[tile], palette) for tile, palette in column])
        slot_at.append({tile: slots[tile] for tile in tiles_of[index]})
    if LATER:
        # each different column once, after a table of where a column's is (scenes.s: copy_column)
        whole = [bytes(tile_map[at:at + 64]) for at in range(0, len(tile_map), 64)]
        places = {column: 2 * len(whole) + 64 * number for number, column in enumerate(dict.fromkeys(whole))}
        tile_map = words([places[column] for column in whole]) + b"".join(places)
    (cartridge.name_apart if which in MAPS_APART else cartridge.name)(f"{name}_{which}_map", bytes(tile_map))
    (cartridge.name_apart if which in RECORDS_APART else cartridge.name)(f"{name}_{which}_records", bytes(records))
    cartridge.name(f"{name}_{which}_index", words(index_table))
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
    floor = b"".join(floors[which])
    return palettes, floor


def park(cartridge, walk, image, tiles, region):
    """Stage 2's layers (krustyland.py), its night, and the boss's poses: his layer's tiles and maps"""
    seen, floors = {}, {}
    for time, frame in (("day", krustyland.DAY), ("night", krustyland.NIGHTFALL[-1])):
        seen[time] = {}
        for which in "ab":
            seen[time][which], floors[which] = layer(walk, image, tiles, which, palette_ram(f"stage2/{frame}"))
    layers = krustyland.merged(seen["day"], seen["night"])
    sets, last = set(), set()
    for columns in layers.values():
        for index, column in enumerate(columns):
            own = {colours_of(cell) for cell in column}
            sets |= own
    palette_of, palettes = share_palettes(sets, LAYER_PALETTES, last)
    made = {}

    def tile(cell):
        if cell not in made:
            number = palette_of[colours_of(cell)]
            made[cell] = console_tile(cell, palettes[number]), number
        return made[cell]
    for which, columns in layers.items():
        slots = stream(cartridge, which, [[tile(cell) for cell in column] for column in columns], {})
        if which == "b":
            krustyland.opening_free = min(slot for column in slots[:krustyland.OPENING_SCROLLS] for data, slot in column.items() if any(data))
    print(f"the layers' palettes: {[len(palette) for palette in palettes]} colours")
    # layer B has the floor's walls everywhere, the deck's too
    floor = b"".join(floors["b"][:krustyland.COLUMNS])
    return palettes, floor


def boss_poses(image):
    """His frames that are poses, and all his frames' sprites, by place"""
    bank, _, _, frames, _ = animations.read(image, None, krustyland.BOSS, None, None)
    balls = animations.read(image, None, krustyland.BOSS, None, set(krustyland.BALLS))[3]
    return [place for place in sorted(frames) if place not in balls], frames, bank


def boss(cartridge, image, region):
    """The boss's layer: his tiles, a map a pose. How many poses he has"""
    own, frames, bank = boss_poses(image)
    poses = {}
    for place in own:
        (_, poses[place]), = draw_frame(sprites_at(image, bank, place, frames[place]), region).items()
    tiles, maps = krustyland.boss(poses)
    cartridge.name_apart("boss_tiles", b"".join(tile_4bpp(tile) for tile in tiles))
    cartridge.names.append(f"boss_tiles_size = {32 * len(tiles)}")
    # (the layer's last palette, before all but the players who are nearer)
    maps_ = {"boss_blank": bytes(1024)}
    for number, words_ in enumerate(maps.values()):
        # (rows of 32, the map's own: one copy brings them all)
        rows = [words_[at:at + krustyland.BOSS_COLUMNS] for at in range(0, len(words_), krustyland.BOSS_COLUMNS)]
        maps_[f"boss_pose_{number}"] = words([word | LAYER_PALETTES + 1 << 10 | 0x2000 if word else 0 for row in rows
                                             for word in row + [0] * (32 - len(row))])
    overlapped(cartridge, maps_)
    print(f"the boss: {len(tiles)} tiles, {len(maps)} poses")
    return len(maps)


def overlapped(cartridge, pieces):
    """The pieces {name: bytes} in the cartridge one behind the other, each beginning with what ends the one before (empty rows)"""
    def shared(one, other):
        return next((size for size in range(min(len(one), len(other)), 0, -2) if one.endswith(other[:size])), 0)
    left = dict(pieces)
    name = next(iter(left))
    whole, places = bytearray(left.pop(name)), {name: 0}
    while left:
        end = bytes(whole[-2048:])
        sizes = {name: shared(end, data) for name, data in left.items()}
        name = max(sizes, key=sizes.get)
        places[name] = len(whole) - sizes[name]
        whole += left.pop(name)[sizes[name]:]
    cartridge.name_apart("overlapped_maps", bytes(whole))
    cartridge.names += [f"{name} = overlapped_maps + {place}" for name, place in places.items()]
    print(f"the maps: {len(whole)} bytes of {sum(map(len, pieces.values()))}")


def opening_balloon(cartridge, image, region, colours):
    """The opening's balloon, in the boss's layer and palette: its tiles, a map with Smithers in its basket, the rows of the one
    without him. The palette, whose numbers are the arcade's"""
    bank, _, _, frames, _ = animations.read(image, None, krustyland.BALLOON, None, {krustyland.BALLOON_HEAD})
    (head, count), = frames.items()
    palette = [0] + [colour & 0x7FFF for colour in colours[16 * krustyland.BALLOON_PALETTE + 1:16 * krustyland.BALLOON_PALETTE + 16]]

    def drawn(place, count, down):
        # (the object says the palette of all its sprites)
        return {(x, y + down): pen for pixels in draw_frame(sprites_at(image, bank, place, count), region).values() for (x, y), pen in pixels.items()}
    poses = {}
    for number, animation in enumerate(krustyland.BALLOON_BASKETS):
        (place, its), = animations.read(image, None, krustyland.BALLOON, None, {animation})[3].items()
        poses[number] = drawn(head, count, 0) | drawn(place, its, krustyland.BASKET_DOWN)
    tiles, maps = krustyland.boss(poses, krustyland.BALLOON_TOP, krustyland.BALLOON_ROWS)
    if len(tiles) > krustyland.opening_free:
        raise SystemExit(f"the opening's balloon: {len(tiles)} tiles, and {krustyland.opening_free} are free")
    cartridge.name_apart("opening_tiles", b"".join(tile_4bpp(tile) for tile in tiles))
    cartridge.names.append(f"opening_tiles_size = {32 * len(tiles)}")
    full, empty = ([[word | LAYER_PALETTES + 1 << 10 | 0x2000 if word else 0 for word in map_[at:at + krustyland.BOSS_COLUMNS]] + [0] * (32 - krustyland.BOSS_COLUMNS)
                    for at in range(0, len(map_), krustyland.BOSS_COLUMNS)] for map_ in maps.values())
    changed = [row for row in range(krustyland.BALLOON_ROWS) if full[row] != empty[row]]
    first, last = changed[0], changed[-1] + 1
    cartridge.name_apart("opening_map", words([word for row in full for word in row] + [0] * 32 * (32 - len(full))))
    cartridge.name_apart("opening_basket", words([word for row in empty[first:last] for word in row]))
    cartridge.names += [f"opening_basket_size = {64 * (last - first)}", f"opening_basket_row = {first}"]
    print(f"the opening's balloon: {len(tiles)} tiles of {krustyland.opening_free}")
    return palette


def picture(cartridge, name, cells, width, height, first_slot, palette_number, priority, behind=()):
    """A picture of its own (name_tiles, name_map: its rows) from {(column, row): cell}: its palettes' colours. Those of
    behind have no priority"""
    palette_of, palettes = share_palettes({colours_of(cell) for cell in cells.values()}, len(palette_number), set())
    empty = tuple((0,) * 8 for _ in range(8))
    slots, rows = {}, []
    for row in range(height):
        for column in range(width):
            cell = cells.get((column, row), empty)
            palette = palette_of.get(colours_of(cell), 0)
            tile = console_tile(cell, palettes[palette])
            slot = slots.setdefault(tile, len(slots))
            rows.append(first_slot + slot | palette_number[palette] << 10 | (0 if (column, row) in behind else priority))
    add = cartridge.name if LATER else cartridge.name_apart
    add(f"{name}_tiles", b"".join(slots))
    add(f"{name}_map", words(rows))
    cartridge.names.append(f"{name}_tiles_size = {32 * len(slots)}")
    EMPTY_WORD[0] = rows[-1] & 0xDFFF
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


def shadows(cartridge, region, sprites):
    """What an object in the air has on the floor under it (write_shadow_sprite): the block of the three the arcade
    has, and which cells each takes: for main.s a word of how many, then each one's x, y and tile"""
    slot = min(range(5), key=lambda slot: distance(0, sprites[slot, 0][nearest(0, sprites[slot, 0])]))
    pen = nearest(0, sprites[slot, 0])
    unique, lines, names = {}, ["; the shadows (shadow_sprites)"], []
    for number, (size, code) in enumerate(SHADOWS):
        (_, pixels), = draw_frame([(code, 0, size, 0, 0)], region).items()
        # (the arcade draws them again upside down)
        pixels |= {(x, -1 - y): colour for (x, y), colour in pixels.items()}
        # each is symmetrical and no more than 16 lines: its left half's cells, then the same turned
        (left, right), top = (edge(x for x, _ in pixels) for edge in (min, max)), min(y for _, y in pixels)
        cells = []
        for x in range(left, (left + right) // 2 + 1, 16):
            cell = tuple(tuple(pen if (x + i, top + j) in pixels else 0 for i in range(16)) for j in range(16))
            tile = 2 * unique.setdefault(cell, len(unique)) | slot << 9
            cells.append((x, top, tile))
            if right - left > 15:
                cells.append((left + right - 15 - x, top, tile | 0x4000))
        names.append(f"shadow_{number}")
        lines += [f"shadow_{number}:", f"  .word {len(cells)}"] + [
            "  .word " + ", ".join(f"${value & 0xFFFF:04X}" for value in cell) for cell in cells]
    if len(unique) > pool.BLOCK_CELLS:
        raise SystemExit(f"the shadows are {len(unique)} different cells, not {pool.BLOCK_CELLS}")
    tiles = [[tile_4bpp([line[x:x + 8] for line in cell[y:y + 8]]) for y in (0, 8) for x in (0, 8)] for cell in unique]
    data = bytearray(512)
    for index, cell in enumerate(tiles):
        for part, tile in enumerate(cell):
            at = 256 * (part >> 1) + 64 * index + 32 * (part & 1)
            data[at:at + 32] = tile
    cartridge.name("shadow_tiles", bytes(data))
    return lines + ["shadow_cells: .word " + ", ".join(f".loword({name})" for name in names)]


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
    character, own, _ = {**animations.SETS, **animations.SELECT, **animations.STORY, **animations.BONUS}[name]
    found = []
    for place, count in sorted(frames.items()):
        sprites = sprites_at(image, bank, place, count)
        if own:
            sprites = [sprite for sprite in sprites if sprite[1] & 0x1F in own]
        pixels = draw_frame(sprites, region)
        if (character, place) in ABOVE:
            pixels = {palette: {at: pen for at, pen in its.items() if at[1] >= ABOVE[character, place]} for palette, its in pixels.items()}
        if pixels and (max(pixels) > 15 or len(pixels) > stages.FRAME_PALETTES):
            pixels = {}         # (what follows a list of animations, taken for one)
        found.append((place, pixels))
    return found


def cut_frame(pixels):
    """[(the cell's 4 tiles, palette, x, y)] of a frame. Its pens are in the palette's own order (cells.py's PENS)"""
    cells = []
    for palette, own in sorted(pixels.items()):
        order = PENS[palette]
        for left, top in cut(own):
            tiles = tuple(tile_4bpp([[order[own.get((x + i, y + j), 0)] for i in range(8)] for j in range(8)])
                          for y in (top, top + 8) for x in (left, left + 8))
            cells.append((tiles, palette, left, top))
    return cells


def cut_frames(frames):
    return [(place, cut_frame(pixels)) for place, pixels in frames]


FRAME = 18                  # the bytes of a frame before its cells (pool.py)


def zoomed_frames(image):
    """The frames that are there in other sizes: [(character, place, its sprites, the number of its first size here, {its sizes: the
    size to draw it from})]. Stage 2's: those who fall at its end; a later stage's as stages.py has them"""
    zooms = stages.ZOOMS if LATER else krustyland.ZOOMS
    wanted = {}
    for character, own, (low, high) in LATER.zoomed if LATER else [(*fall, (krustyland.ZOOMS[0], 0xFF)) for fall in krustyland.FALLS]:
        for place, count in animations.read(image, None, character, None, range(0x80) if own is None else own)[3].items():
            wanted.setdefault((character, place), (count, set()))[1].update(zoom for zoom in zooms if low <= zoom <= high)
    return zooms, sorted((*key, count, sorted(own)) for key, (count, own) in wanted.items())


def falling_frames(region, image):
    """The frames in other sizes, [(their number, cells, 0)], but for those that are more cells than a frame can have"""
    zooms, wanted = zoomed_frames(image)
    jobs, numbers = [], []
    for index, (character, place, count, own) in enumerate(wanted):
        drawn = draw_frame(sprites_at(image, animations.read(image, None, character, None, ())[0], place, count), region)
        whole = {at: (palette, pen) for palette, pixels in drawn.items() for at, pen in pixels.items()}
        for zoom in own if whole else ():
            pixels = {}
            for at, (palette, pen) in krustyland.shrunk(whole, zoom).items():
                pixels.setdefault(palette, {})[at] = pen
            jobs.append([(zoom, pixels)])
            numbers.append((index * len(zooms) + zooms.index(zoom), f"{character:02X}'s {place:04X} at the zoom {zoom:02X}"))
    with ProcessPoolExecutor(mp_context=multiprocessing.get_context("fork")) as pool_:
        cut_ = [cells for (_, cells), in pool_.map(cut_frames, jobs)]
    found = []
    for (number, name), cells in zip(numbers, cut_):
        unique = pool.different(cells)
        if len(unique) <= MAX_CELLS and all(max(cell[side] for cell in cells) - min(cell[side] for cell in cells) <= 240 for side in (2, 3)):
            found.append((number, sorted(cells, key=lambda cell: unique[cell[0]]), 0))
        else:
            print(f"{name} is left out: {len(unique)} cells")
    return found


def falls(image, places):
    """For fight.s's shrink: a frame's place and bank, then the places of its sizes; and which size is a zoom's, by its eighth"""
    zooms, wanted = zoomed_frames(image)
    count, at = len(zooms), pool_places()[STAGE, "falls"]
    lines, sizes = [f"ZOOM_NONE = {2 * zooms.index(0x40)}", f"SHRUNK_BANK = {at[0]}", f"SHRUNK_ENTRY = {4 + 2 * count}", "shrunk_frames:"], 0
    for index, (character, place, *_) in enumerate(wanted):
        # (one that is not there: the size nearest to it)
        there = [size for size in range(count) if index * count + size in at[1]]
        if there:
            own = [at[1][index * count + min(there, key=lambda other: (abs(other - size), -other))] for size in range(count)]
            lines.append("  .word " + ", ".join(f"${value:04X}" for value in (*places(character, place), *own)))
            sizes += len(there)
    nearest = [min(range(count), key=lambda size: abs(math.log(max(zoom, 1) / zooms[size]))) for zoom in range(4, 260, 8)]
    print(f"in other sizes: {len(wanted)} frames, {sizes} with their sizes")
    return lines + ["  .word 0"] + palette_lines("zoom_sizes", [2 * size for size in nearest])


def ending(cartridge, tiles):
    """Stage 2's end's pictures: the broken deck, for the front layer over the arena; then the cliff and the rock face, a map
    of 32 x 32 each. From the arcade's own maps, less its screen's sides"""
    deck, cliff, rock = (TileScreen(tiles, f"stage2/{frame}") for frame in (krustyland.DECK, krustyland.CLIFF, krustyland.ROCK))
    seen = {(krustyland.ARENA + column) % 64 for column in range(34)}
    cells = {(column % 32, row + column // 32 * 32): deck.cell("b", column, row) for column in seen for row in range(32)}
    colours = picture(cartridge, "deck", cells, 32, 64, 0, (LAYER_PALETTES + 1,), 0x2000)[0]
    # (32 of the arcade's columns are to the left of this screen's, 16 of them never shown)
    cells = {(column, row + 32 * part): screen.cell("a", column + 2, row)
             for part, screen in enumerate((cliff, rock)) for row in range(32) for column in range(32)}
    falling = picture(cartridge, "cliff", cells, 32, 64, 0, (LAYER_PALETTES + 1,), 0x2000)[0]
    return palette_lines("deck_palette", colours) + palette_lines("cliff_palette", falling)


def key_of(name):
    """What pool.py knows a character's frames by, the same in all stages: its number. (Stage 2's heads are its own)"""
    number = name if isinstance(name, int) else {**animations.SETS, **animations.SELECT, **animations.STORY, **animations.BONUS}[name][0]
    return (STAGE if STAGE == 2 and any(number == own for own, _ in krustyland.HEADS_ABOVE) else "character"), number


def characters(region, image, poses=()):
    """The characters' frames, for pool.py (frames.pk).

    A frame (sprites.s's draw_cells): the words of its cells' numbers' place and bank, its blocks and, in the high byte, how many of
    these numbers, its cells, how far left and right it goes, the arcade's palettes it has, how far up and down it goes; then for each
    cell its x and y, bytes from the frame's left and top. 8000 with how many cells: that is all, they are in the order of their
    numbers and have one palette. Or else each has a word more: its tile in its block with its palette of the frame's, 8000 on a
    block's last. Cells that look the same are one in the video RAM. The numbers are in runs: the first, a word, and how many, a
    byte. A character's frames are in one bank"""
    names = [*animations.SETS, *animations.SELECT, *animations.STORY, *animations.BONUS]
    with ProcessPoolExecutor(mp_context=multiprocessing.get_context("fork")) as pool_:
        drawn = dict(zip(names, pool_.map(character_frames, [(name, image, region) for name in names])))
        drawn = dict(zip(names, pool_.map(cut_frames, [drawn[name] for name in names])))
    made = {}
    for name in names:
        frames = []
        in_layer = set()
        if animations.BONUS and name in animations.IN_LAYER:
            character = animations.BONUS[name][0]
            shown, hidden = (set(animations.read(image, None, character, None, wanted)[2].values())
                             for wanted in (animations.BONUS[name][2] - animations.IN_LAYER[name], animations.IN_LAYER[name]))
            in_layer = hidden - shown
        for place, cells in drawn[name]:
            if place in in_layer:
                cells = cells[:1]
            unique = pool.different(cells)
            # (the boss's of stage 2, in a layer: its number, from 1)
            pose = poses.index(place) + 1 if name == "park_9d" and place in poses else 0
            if len(unique) > MAX_CELLS and not pose:
                # one the stage never shows
                print(f"{name}'s frame {place:04X} is left out: {len(unique)} cells")
            if len(unique) > MAX_CELLS or pose or (key_of(name)[1], place) in IN_LAYERS:
                cells = []
            # (a burst that is wider than the screen loses its outermost sparks: a cell's place is a byte)
            while cells and max(cell[2] for cell in cells) - min(cell[2] for cell in cells) > 240:
                outermost = max(abs(cell[2] + 8) for cell in cells)
                cells = [cell for cell in cells if abs(cell[2] + 8) < outermost]
            frames.append((place, sorted(cells, key=lambda cell: unique[cell[0]]), pose))
        made[name] = key_of(name), frames
        print(f"{name}: {len(frames)} frames, {max(len(cells) for _, cells, _ in frames)} cells at most")
    if STAGE == 2 or LATER and LATER.zoomed:
        made["falls"] = (STAGE, "falls"), falling_frames(region, image)
    if animations.BONUS:
        made["eyes"] = (STAGE, "eyes"), bonus.eye_frames(sys.modules[__name__], image, region)[0]
    (OUT / "frames.pk").write_bytes(pickle.dumps(made))


@lru_cache(None)
def pool_of(what):
    return pickle.loads((OUT.parent / "pool.pk").read_bytes())[what]


def pool_places():
    return pool_of("places")


def places(name, place):
    """Where a character's frame is: its address and bank"""
    bank, at = pool_places()[key_of(name)]
    return at[place], bank


def animation_steps(image):
    """window.s: the animations' steps with the frames' places. The bytes they are"""
    text, size = animations.windows(image, lambda name, place: places(name, place)[0], lambda name: pool_places()[key_of(name)][0])
    (OUT / "window.s").write_text(text)
    return size


class TileScreen:
    """A frame's tile layers and palettes (kref --dump), in the arcade's colours"""
    LAYERS = {"text": (0x0000, 32), "a": (0x0800, 64), "b": (0x1000, 80)}

    def __init__(self, tiles, frame):
        self.tiles, self.colours = tiles, palette_ram(frame)
        self.ram = (OUT / f"{frame}_tile_ram.bin").read_bytes()
        low, high = self.ram[0x1D80], self.ram[0x1F00]
        self.banks = (low & 15, low >> 4, high & 15, high >> 4)

    def tile(self, layer, code, colour):
        code = graphics.tile_code(code, colour, self.banks)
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
HUD_TEXTS = {               # (row, column of the third layer's map; nothing for those of the bars: 11 letters)
    "STAGE": (3, "STAGE 1"), "PLACE": (6, "DOWNTOWN SPRINGFIELD"), "CLEAR": (12, "STAGE 1 CLEAR"), "NONE": (None, " " * 11), "START": (None, "PUSH START "),
    "CONTINUE": (None, "CONTINUE #*"), "NO_CREDIT": (None, "INSERT COIN"), "NO_TIME": (None, "GAME OVER  "),
    "PICK": (None, "PICK"), "PICK_SECONDS": (None, " #* ")}      # (* the seconds, # their tens)
if STAGE == 2:
    HUD_TEXTS.update(STAGE=(3, "STAGE 2"), PLACE=(6, "KRUSTYLAND"), CLEAR=(12, "STAGE 2 CLEAR"))
if LATER:
    LETTERS += "'" * any("'" in text for _, _, text in LATER.title)
    del HUD_TEXTS["PLACE"], HUD_TEXTS["STAGE"]
    HUD_TEXTS.update({f"TITLE_{number}": (row, text, column) for number, (row, column, text) in enumerate(LATER.title)},
                     CLEAR=(12, f"STAGE {STAGE} CLEAR"))



# GAME OVER: the attract's game shows it (attract.txt); its place in the arcade's text layer, the first of its two colours,
# a round of their glow, and its row here
OVER_ROWS, OVER_COLUMNS, OVER_LINE = range(14, 17), range(20, 46), 563
OVER_FRAMES, OVER_AT = range(2900, 2980), 12
# when nobody plays any more: CONTINUE? and its seconds, the arcade's pictures of its text layer: their places in its window, how large
# they are, and the first of their tiles, the last of the bars'. All the stages have them, so they are in the cartridge once
BIG_WORD, BIG_DIGITS, BIG_COLOUR, BIG_TILE = 0x77D7, 0x1525, 0xC0, 208


def big_letters(image, tiles):
    """The tiles, then the pictures, a byte a cell (0: nothing): the word, then the digits"""
    banks, made, places = TileScreen(tiles, HUD_FRAME).banks, [], []

    def picture(at):
        width, height, colour = image[at:at + 3]
        if colour != BIG_COLOUR:
            raise SystemExit("CONTINUE? is of another colour")
        for code in image[at + 3:at + 3 + width * height]:
            pens = graphics.tile_pens(tiles, graphics.tile_code(code, colour, banks))
            seen.update(pen for row in pens for pen in row if pen)
            cells.append(pens)
        return width, height
    seen, cells = set(), []
    window = 0x40000 - 0x6000
    sizes = [picture(window + BIG_WORD)]
    for digit in range(10):
        at = 0x40000 + BIG_DIGITS + 2 * digit
        sizes.append(picture(window + (image[at] << 8 | image[at + 1])))
    if sizes != [(26, 3)] + [(8, 8)] * 10 or len(seen) != 2:
        raise SystemExit(f"CONTINUE?'s pictures: {sizes}, pens {seen}")
    # (palette 3's first colour is the outline's, which is the pen at the word's very edge)
    outline = next(pen for row in cells[0] for pen in row if pen)
    for pens in cells:
        data = bytes(part for row in pens for part in (sum((pen == outline) << 7 - x for x, pen in enumerate(row)),
                                                       sum((pen not in (0, outline)) << 7 - x for x, pen in enumerate(row))))
        if any(data) and data not in made:
            made.append(data)
        places.append(BIG_TILE + made.index(data) if any(data) else 0)
    if BIG_TILE + len(made) != 256:
        raise SystemExit(f"CONTINUE? has {len(made)} tiles")
    (OUT / "big.bin").write_bytes(b"".join(made) + bytes(places))


def pen_orders():
    """For sprites.s: by the arcade's palette, the arcade's pen of each of the cells' pens, twice"""
    return ["pen_orders:"] + ["  .byte " + ", ".join(str(2 * order.index(pen)) for pen in range(16)) for order in PENS]


def status_bars(cartridge, tiles, sprites, post=None):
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
        made.append(tile_2bpp(screen.tile("text", number if number < 10 else 0x75 if letter == "'" else 0x11 + number - 10, 0), palettes[0]))
        # (an apostrophe is at 75, for a title that has one)
    made.append(bytes(16))
    blank = 0x2000 | 256 + len(LETTERS)
    rows = [[blank] * 32 for _ in HUD_ROWS]
    # a face's box: the bars are before the sprites, so each character's has a hole where its head is
    left, _, own = HUD_PARTS["bart"]
    mark = max((row, column, y, x) for row in HUD_ROWS for column in range(FACE // 8, 9) for y in range(8) for x in range(8)
               if screen.cell("text", left + column, row)[y][x] == OPAQUE | own)
    boxes, owns = [], []
    for who in range(4):
        alone = TileScreen(tiles, f"{FIRST_PICKS}/{who}{picks.NOBODY}/{picks.HUD}")
        row, column, y, x = mark
        owns.append(alone.cell("text", left + column, row)[y][x] & 0x7FFF)
        boxes.append({(8 * column + x, 8 * (row - HUD_ROWS[0]) + y): colour for row in HUD_ROWS for column in range(FACE // 8)
                      for y, line in enumerate(alone.cell("text", left + column, row)) for x, colour in enumerate(line)})
    # what is not the box's colour nor in all four is the head, and of what is in all four the skin (the box's line is black and white)
    def grey(colour):
        return len({colour >> shift & 0x1F for shift in (0, 5, 10)}) == 1
    heads = [{place: colour & 0x7FFF for place, colour in box.items()
              if colour and colour != OPAQUE | own and (not grey(colour) or any(other[place] != colour for other in boxes))}
             for box, own in zip(boxes, owns)]
    print("in the heads:", ", ".join(f"{len(head)} places" for head in heads))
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
                 and screen.ram[0x2000 + 0x40 * HUD_ROWS[1] + left + column] == TALL_DIGITS + 1)
    digits = []
    for name, palette in (("bart", 0), ("homer", 1)):
        colour = screen.ram[0x40 * HUD_ROWS[1] + HUD_PARTS[name][0] + lives]
        for digit in range(10):
            digits += [word(screen.tile("text", TALL_DIGITS + part + digit, colour), palette) for part in (0, 0x10)]
    lines += palette_lines("hud_lives", digits)
    left, width, _ = HUD_PARTS["credit"]
    row, column = next((row, column) for row in HUD_ROWS for column in range(width)
                       if screen.ram[0x2000 + 0x40 * row + left + column] == 0 and screen.ram[0x40 * row + left + column])
    colour = screen.ram[0x40 * row + left + column]
    lines += palette_lines("hud_credit", [word(screen.tile("text", digit, colour), 3) for digit in range(10)])
    lines += [f"HUD_LIVES_COLUMN = {lives}", "HUD_BAR_COLUMN = 3", f"HUD_CREDIT_ROW = {row - HUD_ROWS[0]}",
              f"HUD_CREDIT_COLUMN = {column}", "texts:"]
    for name, (place, text, *column) in HUD_TEXTS.items():
        lines.append(f"TEXT_{name} = * - texts")
        if place is not None:
            lines.append(f"  .word HUD_MAP + {32 * place + (column[0] if column and column[0] is not None else (32 - len(text)) // 2)}")
        lines.append("  .byte " + ", ".join(str(LETTERS.index(letter) + 1) if letter in LETTERS else
                                            {"*": "$FF", "#": "$FE"}.get(letter, str(len(LETTERS) + 1))
                                            for letter in text)
                     + (", 0" if place is not None else ""))
    if post:
        # the post's two cells, the top one's and the others', in the nearest of the bars' colours or the layers' that this layer has too
        shapes, colours = post
        colours[:16] = [entry for palette in palettes for entry in (0, *palette)]
        seen = sorted({colour for line in shapes for colour in line if colour})
        group = min((0, 1, 4, 5, 6, 7), key=lambda group: sum(min(distance(colour, colours[at]) for at in range(4 * group + 1, 4 * group + 4))
                                                       for colour in seen))
        for name, line in zip(("TOP", "WORD"), shapes):
            made.append(tile_2bpp([line] * 8, colours[4 * group + 1:4 * group + 4]))
            lines.append(f"POST_{name} = ${0x2000 | group << 10 | 256 + len(made) - 1:04X}")
        print("the post:", [(hex(colour), hex(min(colours[4 * group + 1:4 * group + 4], key=lambda own: distance(colour, own)))) for colour in seen])
    if len(made) > BIG_TILE:
        raise SystemExit(f"the status bars: {len(made)} tiles")
    lines.append(f"BIG_TILE = {BIG_TILE}")
    if STAGE == 1:
        # the title screen's digits, in its own letters' colours: the letter, its shade (reel.s)
        digits = [screen.tile("text", digit, 0) for digit in range(10)]
        light = max(colour for row in digits[0] for colour in row)
        lines += ["title_digits:"] + ["  .byte " + ", ".join(
            str(sum((colour == light if plane == 0 else colour not in (0, light)) << 7 - x for x, colour in enumerate(row)))
            for row in cell for plane in range(2)) for cell in digits]
    cartridge.name("hud_tiles", b"".join(made))
    print(f"status bars: {len(made)} tiles")
    return lines + [f"HUD_BLANK = ${blank:04X}", f"HUD_TILES_BYTES = {16 * len(made)}", "FACE_BYTES = 512",
                    f"OVER_WIDTH = {len(OVER_COLUMNS)}", f"OVER_PLACE = HUD_MAP + {32 * OVER_AT + (32 - len(OVER_COLUMNS)) // 2}"]


def title(cartridge, image, tiles, places):
    """The title card: its picture, and what its two objects do, frame by frame"""
    screen = TileScreen(tiles, f"{TITLE_FROM}{TITLE_FRAMES[96]}")
    cells = {(column, row): screen.cell("b", column + 2, row) for column in range(32) for row in range(28)}
    behind = set()
    if LATER:
        # some have a picture in the other layer, before that one but behind the objects; each layer has its scroll
        def scroll(at):
            return screen.ram[at + 0xC], screen.ram[at + 0x200] | screen.ram[at + 0x201] << 8
        down, across = (front - back for front, back in zip(scroll(0x1800), scroll(0x3800)))
        if across % 8 or down % 8:
            raise SystemExit("the title card's picture is between cells")
        for (column, row), below in cells.items():
            above = screen.cell("a", column + 2 + across // 8 & 63, row + down // 8 & 31)
            if row < 27 and any(map(any, above)):      # (below, what was written there before is left, which the arcade does not show)
                cells[column, row] = tuple(tuple(front or back for front, back in zip(*lines)) for lines in zip(above, below))
                behind.add((column, row))
    found = picture(cartridge, "title", cells, 32, 32, 0, (1, 2, 3, 4, 5, 6, 7) if LATER else (1, 2, 3), 0x2000, behind)
    # the map is of 64 x 32: the first screen is the picture
    lines = palette_lines("title_palettes", [entry for palette in found for entry in palette])
    lines += [f"TITLE_PALETTES_BYTES = {32 * len(found)}"]
    lines += sprite_colours("title_colours", screen.colours)
    steps = b""
    for frame in TITLE_FRAMES:
        ram = (OUT / f"{TITLE_FROM}{frame}_work_ram.bin").read_bytes()
        camera = int.from_bytes(ram[0x8AC:0x8AE], "big", signed=True), int.from_bytes(ram[0x8B2:0x8B4], "big")
        found = []
        for at in range(0xA40, 0x16A0, 0x60):
            character = ram[at + 4]
            if ram[at] & 0x80 and character in (0xC2, 0x0F):
                name = f"c{character:02x}" if LATER else "title" if character == 0xC2 else "scenery"
                bank, _, _, _, _ = animations.read(image, name)
                shown = shown_frame(image, bank, character, ram[at + 5] & 0x7F, ram[at + 7])
                x, y, z = (int.from_bytes(ram[at + field:at + field + 2], "big") for field in (0x0C, 0x11, 0x16))
                place, home = places(name, shown)
                found.append(words([place, home | (0x2000 if ram[at + 9] & 0x20 else 0x3000), x - 96 & 0xFFFF,
                                    376 - y - z & 0xFFFF]))
        steps += b"".join((found + [bytes(8)] * 2)[:2])
    cartridge.name("title_steps", steps)
    return lines + [f"TITLE_STEPS = {len(TITLE_FRAMES)}"]


LINE_SPRITES, LINE_SLICES = 32, 34      # what the console shows of the sprites on a line, a slice 8 pixels


def within_limits(made_frames, shown):
    """The objects of a picture, [(depth, frame's place, bank, side, x, y)], with frames that keep to the console's
    limits. Over them it leaves out the first sprites, the nearest: so the cells that are wholly behind others go, and if
    that is not enough those of which least shows. A frame made has the same tiles; it goes behind made_frames"""
    signed = lambda value: value - 0x10000 if value & 0x8000 else value
    low, tiles = pool_of("low"), (OUT.parent / "cells.bin").read_bytes()

    def at_place(bank, address):
        return (bank - 0x20 if bank < 0x40 else bank - 0x60) * pool.BANK + address - pool.BANK

    def read(bank, address):
        place = at_place(bank, address)
        return low[place] | low[place + 1] << 8

    def cell_bytes(count):
        return 2 if count & 0x8000 else 4
    cells, covered = [], set()
    for index in sorted(range(len(shown)), key=lambda index: -shown[index][0]):
        _, place, home, side, left, top = shown[index]
        numbers, count, block = [], read(home, place + 6), 0
        run = at_place(read(home, place + 2), read(home, place))
        while len(numbers) < read(home, place + 4) >> 8:
            first = low[run] | low[run + 1] << 8
            numbers += range(first, first + low[run + 2])
            run += 3
        for number in range(count & 0xFF):
            at = place + FRAME + cell_bytes(count) * number
            x = signed(read(home, place + 8)) + low[at_place(home, at)]
            x = left + (-16 - x if side & 0x40 else x)
            y = top + signed(read(home, place + 14)) + low[at_place(home, at) + 1]
            which = 2 * number & 6 | (number % 4 == 3) << 15 if count & 0x8000 else read(home, at + 2)
            tile = tiles[128 * numbers[4 * block + (which >> 1 & 3)]:][:128]
            block += which >> 15
            pixels = set()
            for row in range(16):
                for half in (0, 1):
                    line = 32 * half + (64 if row > 7 else 0) + 2 * (row & 7)
                    bits = tile[line] | tile[line + 1] | tile[line + 16] | tile[line + 17]
                    pixels |= {(x + (15 - pen if side & 0x40 else pen), y + row)
                               for pen in range(8 * half, 8 * half + 8) if bits >> (7 - pen % 8) & 1}
            pixels = {(px, py) for px, py in pixels if 0 <= px < 256 and 0 <= py < 224}
            cells.append((index, number, x, y, len(pixels - covered)))
            covered |= pixels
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
        depth, place, home, _, _, top = shown[index]
        rest = shown[index][3:]
        start = at_place(home, place)
        count = read(home, place + 6)
        data = bytearray(low[start:start + FRAME + cell_bytes(count) * (count & 0xFF)])
        for cell in away:
            if cell[0] == index:
                below = 240 - top - signed(read(home, place + 14))      # (under the screen)
                if not 0 <= below < 256:
                    raise SystemExit("the story: a cell cannot be put away")
                data[FRAME + cell_bytes(count) * cell[1] + 1] = below
        # (story_made's place is added by story.s: its bank is the program's, 0)
        made[index] = (depth, 0x8000 + len(made_frames), 0, *rest)
        made_frames += data
    return made, sum(cell[4] for cell in away), len(away)


def story(cartridge, region, image, places, hud_tiles):
    """The story's first shot: what each of its objects shows and where, frame by frame; a frame like the last is one"""
    names = {character: name for sets in (animations.SETS, animations.STORY) for name, (character, _, _) in sets.items()}
    rams = [(OUT / f"story/{frame}_work_ram.bin").read_bytes() for frame in STORY_FRAMES]
    objects = [at for at in range(0xA40, 0x16A0, 0x60) if any(ram[at] & 0x80 and ram[at + 4] != 0x0F for ram in rams)]
    post = next(rams[0][at:at + 0x60] for at in range(0xA40, 0x16A0, 0x60) if rams[0][at] & 0x80 and rams[0][at + 4] == 0x0F)
    colours = palette_ram(f"story/{STORY_FRAMES[0]}")
    data, found, frames, kept, lost, left_out, made_frames = b"", {}, [], {}, 0, 0, bytearray()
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
            side = side if side & 0x20 else side | 0x30     # (and in the low digit:)
            if ram[at + 9] & 0x80:          # all its sprites have this palette: story.s's, one more
                side |= (ram[at + 9] & 0xF) + 1
            shown[at] = (376 - y + camera_y, place, home, side, x + camera_x - 64, z)
        wanted = tuple((depth, place, home, side, x, depth - z) for depth, place, home, side, x, z in shown.values())
        if wanted not in kept:
            kept[wanted], pixels, cells = within_limits(made_frames, wanted)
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
    # the lamp post, which does not move and is before all, in the third layer: the sprites are too many on its lines
    bank, _, _, counts, _ = animations.read(image, "scenery")
    shown = shown_frame(image, bank, 0x0F, post[5] & 0x7F, post[7])
    x, y, z = (int.from_bytes(post[field:field + 2], "big") for field in (0x0C, 0x11, 0x16))
    left, top = x - 96, 376 - y - z - HUD_Y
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
    return ["story_made:"] + ["  .byte " + ", ".join(f"${value:02X}" for value in made_frames[at:at + 32]) for at in range(0, len(made_frames), 32)
                              ] + sprite_colours("story_colours", colours) + palette_lines("story_post_palettes", [entry for three in pair for entry in (0, *three)]) + [
        f"STORY_POST_TILES = HUD_TILES + 8 * {256 + hud_tiles}", f"STORY_POST_BYTES = {16 * len(made)}"] + palette_lines(
        "story_frames", frames) + [f"STORY_FRAMES = {len(frames)}", f"STORY_OBJECTS = {len(objects)}",
                                                    f"STORY_STEP = {STORY_STEP}"]


NONE = -1
HUD_Y = 4                   # (main.s)


def shown_frame(image, bank, character, animation, step):
    """Where the sprites of an animation's step are, in its bank's window"""
    entry = 0x7E5F3 + 2 * (character & 0x7F) if character & 0x80 else 0x7E5C9 + 2 * character

    def word(address):
        return image[bank + address - 0x6000] << 8 | image[bank + address - 0x5FFF]
    return word(word(word(0x6000 + image[entry + 1]) + 2 * animation) + 4 * step + 2)


def start(cartridge, image):
    """The arcade's RAM where stage 1's opening begins, for each pick of the players' (picks.py), and the stage's list"""
    lines, camera, height, lists, without = start_of(cartridge, image, SPAWNS_FROM, OPENING_FRAME, "picks", b"\4\3" if STAGE == 2 else b"\2\3")
    return lines + [f"START_CAMERA = {camera}", f"START_HEIGHT = {height}", f"SPAWN_BYTES = {lists}", f"SPAWN_BYTES_FEWER = {without}"]


def start_of(cartridge, image, spawns_from, frame, folder, phase, new_phase=None, prefix=""):
    """start, of a scene: tables.inc's lines, where its camera begins, and the bytes of its list, whole and with fewer"""
    def begin(pick):
        return opening(image, OUT / folder / pick, spawns_from, frame, phase, new_phase)
    ram, spare = begin("21")
    cartridge.name(f"{prefix}arcade_ram", ram)
    cartridge.name(f"{prefix}arcade_spare_ram", spare)
    # the others' as what they have that this has not: where (the arcade's address; the spare RAM is at 3F00), how many
    # bytes, the bytes; 0 the end
    base, table, size = spare + ram, [0] * 50, 0
    for one, two in picks.PICKS:
        own, other = begin(f"{one}{two}")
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
        bank, address = cartridge.add(data + bytes(2))
        size += len(data)
        table[10 * one + 2 * two:10 * one + 2 * two + 2] = address, bank
    print(f"the picks: {size} bytes")
    at = end = 27 * 0x2000 + spawns_from - 0x6000
    while spawns_from and image[end] != 0xFF:
        end += 8
    lists = image[at:end + 1] if spawns_from else b"\xFF"
    without = b"".join(lists[entry:entry + 8] for entry in range(0, len(lists) - 1, 8)
                       if not (lists[entry + 4] == 4 and lists[entry + 7] in PASSERS_BY)) + lists[-1:]
    cartridge.name(f"{prefix}spawn_list", bytes(lists))
    if not LATER:
        cartridge.name("spawn_list_fewer", without)
    print(f"the stage puts in {(len(lists) - 1) // 8} objects")

    def word(address):
        return ram[address - 0x4000] << 8 | ram[address - 0x3FFF]
    return palette_lines(f"{prefix}pick_rams", table), word(0x48AC) + 32 & 0xFFFF, word(0x48B2), len(lists), len(without)


def opening(image, folder, spawns_from, frame, phase, new_phase):
    """The arcade's RAM (8 KB) and the 256 bytes of its tiles' RAM that it uses as such"""
    ram = bytearray((folder / f"{frame}_work_ram.bin").read_bytes())
    spare = (folder / f"{frame}_tile_ram.bin").read_bytes()[0x1800:0x1900]
    if ram[0x803:0x805] != phase or ram[0x873] << 8 | ram[0x874] != spawns_from:
        raise SystemExit(f"the arcade's RAM of {folder.name} is not at the opening: {ram[0x803:0x805].hex()} {ram[0x873:0x875].hex()}")
    if new_phase is not None:
        ram[0x804] = new_phase
    # what an object's own tables are, where this console's window has them
    for at in range(0xA40, 0x16A0, 0x60):
        if ram[at] < 2:
            continue
        banks = [31]            # (the actors' scripts)
        if at >= 0xD40:
            banks.append(image[(0x7F596 if at < 0xF80 else 0x7F3D1 if at < 0x1280 else 0x7F4FA) + (ram[at + 1] ^ 0x80) - 0x80])   # (types from 80 on: before the table)
        for field in (0x2A, 0x2E, 0x48):
            value = ram[at + field] << 8 | ram[at + field + 1]
            # (its place in a script is only ever in the scripts' bank; an enemy's behaviour is in its own, where the scripts'
            # bank can have something too)
            for bank in banks[:1] if field == 0x2E else banks[1:] if field == 0x2A and 0xF80 <= at < 0x1280 else banks:
                moved = translate.in_window(bank << 13, value)
                if moved != value:
                    ram[at + field:at + field + 2] = moved.to_bytes(2, "big")
                    break
    return bytes(ram), spare


def select_screen(cartridge, tiles, places, image):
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


def held(colours):
    """What the console's palettes hold that are always there, for the bars' faces and the shadows: {(slot, 0): its colours}"""
    return {(slot, 0): colours[16 * number:16 * number + 16] for slot in range(8) for number in (stages.SHARED_PALETTES[min(slot, 1)],)}


def sprite_colours(name, *shown):
    """The arcade's 16 palettes of the sprites as they are where the stage shows them: a frame's, then {palette: another frame's}.
    A palette's last colour is the arcade's shadow, whatever its RAM has there: here black"""
    colours, others = shown[0], shown[1] if len(shown) > 1 else {}
    return palette_lines(name, [0 if pen == 15 else others.get(number, colours)[16 * number + pen] for number in range(16) for pen in range(16)])


def krustyland_data(cartridge, walk, image, tiles, region):
    """Stage 2's (main), without the players' choice and the story"""
    layers, floor = park(cartridge, walk, image, tiles, region)
    poses = boss(cartridge, image, region)
    day, opening_ = palette_ram(f"stage2/{krustyland.DAY}"), palette_ram("stage2/2600")
    balloon = opening_balloon(cartridge, image, region, opening_)
    sprites = held(day)
    night, end = (palette_ram(f"stage2/{frame}") for frame in (14000, 17100))
    hud = pen_orders() + shadows(cartridge, region, sprites) + status_bars(cartridge, tiles, sprites) + title(cartridge, image, tiles, places)
    big_letters(image, tiles)
    hud += ending(cartridge, tiles) + falls(image, places)
    (OUT / "hud.inc").write_text("\n".join(hud) + "\n", encoding="ascii")

    def layer_colours(which):
        return [0] * 16 + [entry for palette in layers for entry in
                           [0] + [colour >> which & 0x7FFF if colour >> 16 else colour & 0x7FFF for colour in palette]
                           + [0] * (15 - len(palette))]
    boss_colours = night[16 * krustyland.BOSS_PALETTE:16 * krustyland.BOSS_PALETTE + 16]
    lines = palette_lines("palettes", layer_colours(0) + balloon
                          + [entry for slot in range(8) for entry in sprites[slot, 0]])
    # the night, from the day a step at a time (the arcade's takes as many)
    light, dark, steps = layer_colours(0)[16:], layer_colours(16)[16:], len(krustyland.NIGHTFALL) - 1
    lines.append("night_palettes:")
    for step in range(1, steps + 1):
        lines += palette_lines(f"night_{step}", [
            sum(round((a >> shift & 31) + ((b >> shift & 31) - (a >> shift & 31)) * step / steps) << shift for shift in (0, 5, 10))
            for a, b in zip(light, dark)])
    lines.append(f"NIGHT_STEPS = {steps}")
    lines += palette_lines("boss_palette", [0] + boss_colours[1:])
    lines += ["boss_poses:"] + [f"  .faraddr boss_pose_{number}" for number in range(poses)]
    # the opening's 3 and the night's 12; who falls at the end has other colours
    lines += sprite_colours("street_colours", day, {3: opening_, 12: night}) + sprite_colours("falling_colours", end)
    cartridge.begin(cartridge.START)
    cartridge.name("floor_map", floor)
    lines += [f"BOSS_POSES = {poses}"] + start(cartridge, image)
    (OUT / "tables.inc").write_text("\n".join(lines) + "\n", encoding="ascii")
    cartridge.write()


YELLOW_FREE = 14             # the colours a palette may have for one more to fit


def furnish(layers, image, region, objects, colours, front):
    """Objects painted in a scene's layers, behind what the front one has: in the front one where that has nothing (front), or in the
    back one where they hide it, or else in the other"""
    own = {}
    for character, animation, left, top in objects:
        for palette, pixels in animation_frame(image, region, character, animation).items():
            for (x, y), pen in pixels.items():
                own.setdefault((x + left >> 3, y + top >> 3), {})[x + left & 7, y + top & 7] = OPAQUE | colours[16 * palette + pen]
    for (column, row), pixels in own.items():
        before, behind = layers["b"][column][row], layers["a"][column][row]
        if all(map(all, before)):
            continue
        clear = not colours_of(before)
        which = "b" if clear and (front or len(pixels) < 64) else "a"
        under = layers[which][column][row]
        if which == "a" and len(pixels) < 64 and colours_of(behind):
            raise SystemExit(f"the furniture: both layers have something at {column}, {row}")
        layers[which][column][row] = tuple(tuple(pixels.get((x, y), under[y][x]) for x in range(8)) for y in range(8))


def rooms(layers, image, region, scene, colours):
    """The scene's layers with its furniture as it is at first, then as the counter sinks and at last without the shelves"""
    made = []
    for up, shelves in [(up, scene.shelves) for up in range(stages.COUNTER_UP, -1, -stages.COUNTER_STEP)] + [(0, ())]:
        made.append({which: [list(column) for column in columns] for which, columns in layers.items()})
        furnish(made[-1], image, region, shelves, colours, False)
        furnish(made[-1], image, region, [(*own, left, top - up) for *own, left, top in scene.counter], colours, True)
    return made


def doors(layers, image, region, scene, colours):
    """The scene's layers with its doors shut, open, and shut again: they cover what both layers have there"""
    shut, own = {which: [list(column) for column in columns] for which, columns in layers.items()}, {}
    for character, animation, left, top in scene.doors:
        for palette, pixels in animation_frame(image, region, character, animation).items():
            for (x, y), pen in pixels.items():
                own.setdefault((x + left >> 3, y + top >> 3), {})[x + left & 7, y + top & 7] = OPAQUE | colours[16 * palette + pen]
    for (column, row), pixels in own.items():
        under = shut["b"][column][row]
        shut["b"][column][row] = tuple(tuple(pixels.get((x, y), under[y][x]) for x in range(8)) for y in range(8))
    return [shut, layers, shut]


def curtain(layers, image, region, scene, colours):
    """The closing scene's curtain drawn, over the front layer with the doors shut: (its first column, its first row, [its columns' cells]).
    Its folds are as wide as the screen: all but the first are the layer's as it comes (scenes.s)"""
    folds, last, width, count = scene.curtain
    own, columns = {}, layers["b"]
    for number in reversed(range(count)):
        for character, animation, top in folds:
            for palette, pixels in animation_frame(image, region, character, animation).items():
                for (x, y), pen in pixels.items():
                    x, y = x + last - number * width, y + top
                    own.setdefault((x >> 3, y >> 3), {})[x & 7, y & 7] = OPAQUE | colours[16 * palette + pen]
    first = scene.camera_last + 24 >> 3
    own = {place: pixels for place, pixels in own.items() if place[0] >= first and 0 <= place[1] < 32}
    top, end, right = min(row for _, row in own), max(row for _, row in own) + 1, max(column for column, _ in own) + 1
    cells = [[tuple(tuple(own.get((column, row), {}).get((x, y), columns[column][row][y][x]) for x in range(8)) for y in range(8))
              for row in range(top, end)] for column in range(first, right)]
    print(f"the curtain: the columns {first}-{right - 1}, the rows {top}-{end - 1}")
    return first, top, cells


def curtain_records(cartridge, name, entry, slots, drawn, before):
    """The curtain's columns, behind the furniture's records (which take 'before' bytes): one record each"""
    first, top, columns = drawn
    lines = []
    for number, column in enumerate(columns):
        cartridge.name(f"{name}_curtain_{number}", words([map_word("b", slots["b"][entry(cell)[0]], entry(cell)[1]) for cell in column]))
        at = first + number
        lines.append(f"  .word {0x8000 | 0x6000 | (at & 32) << 5 | top << 5 | at & 31}, .loword({name}_curtain_{number}), ^{name}_curtain_{number}, {2 * len(column)}")
    return lines, [f"CURTAIN_RECORDS = {before}", f"CURTAIN_FIRST = {first}", f"CURTAIN_COLUMNS = {len(columns)}"]


def furnished(scene):
    """The columns in which the furniture is"""
    if scene.doors:
        return range(min(left for _, _, left, _ in scene.doors) - 48 >> 3, scene.camera_last + 32 + 264 >> 3)
    return range(scene.camera_last + 32 >> 3, (scene.camera_last + 32 >> 3) + SCREEN_COLUMNS)


def patches(cartridge, name, made, entry, slots, scene, drawn=None):
    """What the maps change from one of the rooms to the next: main.s's patch_records, and where each room's end"""
    lines, ends, seen = [], [0], furnished(scene)
    whole = max(range(seen[0] & ~31, seen[-1] + 1, 32), key=lambda first: len({*range(first, first + 32)} & {*seen}))   # (the map's screen that has most)
    for number, (old, new) in enumerate(zip(made, made[1:])):
        for which in "ab":
            changed = [(column, row) for column in seen for row in range(32) if old[which][column][row] != new[which][column][row]]
            if not changed:
                continue
            first, last = min(row for _, row in changed), max(row for _, row in changed)
            columns = sorted({column for column, _ in changed})
            base = 0x6000 if which == "b" else 0x6800
            word = lambda column, row: map_word(which, slots[which][entry(new[which][column][row])[0]], entry(new[which][column][row])[1])
            for column in columns:
                if not whole <= column < whole + 32:
                    cartridge.name(f"{name}_patch_{len(lines)}", words([word(column, row) for row in range(first, last + 1)]))
                    lines.append(f"  .word {0x8000 | base | (column & 32) << 5 | first << 5 | column & 31}, .loword({name}_patch_{len(lines)}), "
                                 f"^{name}_patch_{len(lines)}, {2 * (last + 1 - first)}")
            cartridge.name(f"{name}_patch_{len(lines)}", words([word(column, row) if column in seen else 0
                                                                for row in range(first, last + 1) for column in range(whole, whole + 32)]))
            lines.append(f"  .word {base | (whole & 32) << 5 | first << 5}, .loword({name}_patch_{len(lines)}), ^{name}_patch_{len(lines)}, "
                         f"{64 * (last + 1 - first)}")
        ends.append(8 * len(lines))
    print(f"scene {name}: the furniture moves in {ends} bytes of records")
    if scene.doors:
        more, own = curtain_records(cartridge, name, entry, slots, drawn, 8 * len(lines))
        return ["patch_records:"] + lines + more + ["patch_ends: .word " + ", ".join(map(str, ends))] + own
    return ["patch_records:"] + lines + ["patch_ends: .word " + ", ".join(map(str, ends)), f"SINKS = {len(ends) - 2}",
                                         f"COUNTER_STEP = {stages.COUNTER_STEP}"]


PATCHES, LATER_ON = [], []     # (their data goes behind the scene's floor)


def late_palette(cartridge, name, plain, everything, near):
    """The scene's palettes when there is none left for the furniture: it gets the one that the columns stop having the soonest, once
    those are gone (main.s's ask_late). The cells' palettes, the palettes"""
    def cells(columns):
        return [(index, frozenset(near[colour] for colour in colours_of(cell))) for index, column in enumerate(columns) for cell in column]
    before = [own for which in "ab" for own in cells(plain[which])]
    found = share_palettes({own for _, own in before}, LAYER_PALETTES, set(), True)
    if not found:
        return None
    palette_of, palettes = found
    late = {own for columns in everything for _, own in cells(columns)} - set(palette_of)
    first = min(index for columns in everything for index, own in cells(columns) if own in late)
    wanted = sorted(set().union(*late))
    last = {number: max((index for index, own in before if own and palette_of[own] == number), default=0) for number in range(LAYER_PALETTES)}
    number = min(last, key=last.get)
    if len(wanted) > 15 or last[number] + SCREEN_COLUMNS + 1 >= first:
        return None
    cartridge.name(f"{name}_late_colours", words([0] + [colour & 0x7FFF for colour in wanted] + [0] * (15 - len(wanted))))
    LATE[name] = f"  .word {8 * last[number] + 16}, {16 * number + 16}, .loword({name}_late_colours), ^{name}_late_colours"
    print(f"scene {name}: the furniture has the palette {number} from the column {last[number] + 2} on")
    # (a tile's palette is a list's index: the furniture's comes after the others)
    palette_of.update(dict.fromkeys(late, LAYER_PALETTES))
    return palette_of, palettes + [wanted, number]


LATE = {}                       # {a scene's name: its record in main.s's late_records}


def marked(colours, frames):
    """The palettes with a colour of its own for each place whose colour changes in these frames (their palettes), and the places:
    {the colour: its values}. What has the same values has the same colour"""
    going = {}
    for place in range(64 * 16, 128 * 16):
        values = tuple(frame[place] for frame in frames)
        if len(set(values)) > 1:
            going.setdefault(values, []).append(place)
    colours, taken, marks = list(colours), {colour for frame in (colours, *frames) for colour in frame}, {}
    for values, places in going.items():
        own = next(colour for colour in range(1, 0x8000) if colour not in taken)
        taken.add(own)
        marks[OPAQUE | own] = values
        for place in places:
            colours[place] = own
    return colours, marks


def cycle_table(name, marks, palettes, first, frames):
    """For scenes.s's copy_cycle: each step's frames (from the list) and colours, each of these with its place; 0 at the end. The marks
    in the palettes get their first values"""
    places = {(first + slot << 4) + index + 1: marks[colour] for slot, palette in enumerate(palettes) for index, colour in enumerate(palette)
              if colour in marks}
    for palette in palettes:
        palette[:] = [OPAQUE | marks[colour][0] if colour in marks else colour for colour in palette]
    if not places:
        raise SystemExit("no layer has the colours that go round")
    count, lines = len(next(iter(places.values()))), [f"{name}:"]
    for step in range(count):
        now = [(place, values[step]) for place, values in places.items() if values[step] != values[step - 1]] or [
            (place, values[step]) for place, values in list(places.items())[:1]]
        lines += [f"  .word {frames[step]}, {len(now)}", "  .byte " + ", ".join(f"{place}, ${colour & 255:02X}, ${colour >> 8:02X}" for place, colour in now)]
    print(f"{name}: {len(places)} colours go round in {count} steps")
    return lines + ["  .word 0"]


def scene_layers(cartridge, walk, image, tiles, region, scene, name):
    """A later stage's scene: both layers, and their palettes. With a bolt of lightning, the first palette's first colour is the
    bolt's: the third layer has its fifth palette there"""
    global SCENE, AREA, MAPS_APART
    SCENE, AREA, MAPS_APART, KEEP_FROM[0] = scene.map, scene.area, scene.maps_apart, scene.keep or 1 << 16
    # (the front layer's tiles go on into the back one's room)
    LAYER_SLOTS.update(b=range(scene.front_tiles), a=range(max(scene.front_tiles - 512, 0), 512))
    layers, floors, colours, marks = {}, {}, palette_ram(f"stage/{scene.colours}"), {}
    if scene.cycle:
        colours, marks = marked(colours, [palette_ram(f"stage/{frame}") for frame in range(*stages.cycle_of(scene))])
    for which in "ab":
        layers[which], floors[which] = layer(walk, image, tiles, which, colours, past=1)
        layers[which] = layers[which][:scene.columns]
    if scene.sky:
        screen = TileScreen(tiles, f"stage/{scene.sky}")
        screen.colours = colours
        sky = [[screen.cell("a", column, row) for row in range(32)] for column in range(64)]
        layers["a"] = [list(sky[column % 64]) for column in range(scene.columns)]
        # each line's place: the arcade shows its layers from their column 0 on when the register has 406; the console shows a layer's line
        # 1 first
        rows = [(int.from_bytes(screen.ram[0x1A00 + 2 * line:][:2], "little") - 390) % 512 for line in range(15, 239)]
        PATCHES.append("\n".join(["sky_rows:"] + [f"  .byte ${0x80 | 112:02X}\n  .word " + ", ".join(map(str, rows[at:at + 112])) for at in (0, 112)] + ["  .byte 0"]))
    plain, views, drawn = layers, [], None
    if scene.shelves:
        views = rooms(layers, image, region, scene, colours)
        layers = views[0]
    if scene.doors:
        views = doors(layers, image, region, scene, colours)
        layers = views[0]
        drawn = curtain(layers, image, region, scene, colours)
    # colours that cannot be told apart are one, and those nearly so if the palettes have too few places
    everything = [columns for own in views or [layers] for columns in own.values()] + ([drawn[2]] if drawn else [])
    used = sorted({colour for columns in everything for column in columns for cell in column for colour in colours_of(cell)})
    for alike in (3, 4, 5, 6, 8):
        near = {0: 0}
        for colour in used:
            near[colour] = colour if colour in marks else next(
                (other for other in list(near.values())[1:] if other not in marks and distance(colour, other) <= alike), colour)
        sets = {frozenset(near[colour] for colour in colours_of(cell)) for columns in everything for column in columns for cell in column}
        found = share_palettes(sets, LAYER_PALETTES, set(), alike < 8 or bool(views))
        if not found and views:
            found = late_palette(cartridge, name, plain, everything, near)
        if found:
            break
    palette_of, palettes = found
    late = palettes[LAYER_PALETTES:]
    shown_as = dict(enumerate(range(LAYER_PALETTES))) | ({LAYER_PALETTES: late[1]} if late else {})
    palettes = palettes[:LAYER_PALETTES]
    for columns in everything:
        for column in columns:
            column[:] = [tuple(tuple(near[colour] for colour in row) for row in cell) for cell in column]
    if scene.bolt:
        free = min(range(LAYER_PALETTES), key=lambda number: len(palettes[number]))
        if len(palettes[free]) > YELLOW_FREE:
            raise SystemExit("the lightning's colour has no place in the layers' palettes")
        palettes[free].insert(0, 0)
        palettes.insert(0, palettes.pop(free))
        palette_of = {own: 0 if number == free else number + (number < free) for own, number in palette_of.items()}
    made = {}

    def tile(cell):
        if cell not in made:
            number = palette_of[colours_of(cell)]
            data, number = console_tile(cell, palettes[number] if number < LAYER_PALETTES else late[0]), shown_as[number]
            if MIRRORED:        # (one and its mirror picture are one)
                other = data.translate(BACKWARDS)
                data, number = (other, number | MIRROR) if other < data else (data, number)
            made[cell] = data, number
        return made[cell]
    entries = {which: [[tile(cell) for cell in column] for column in columns] for which, columns in layers.items()}
    also, whole = {}, entries["a"]
    if scene.sky:
        everywhere = list(dict.fromkeys(own for column in entries["a"][:64] for own, _ in column))
        also = {column: everywhere for column in range(scene.columns)}
    if scene.lift:
        # the back layer is higher than the console's map: its last rows are the map, and those before it come a row at a time, for
        # which all its tiles are there from the start
        shaft = [row for first, last, offset in scene.lift for row in range(first + offset, last + offset)]
        entries["a"] = [column[shaft[-1] - 31:shaft[-1] + 1] for column in whole]
        also = {0: list(dict.fromkeys(own for column in whole for own, _ in (column[row] for row in shaft)))}
    extra = {"a": also, "b": {}}
    blank = tile(next(cell for column in layers["b"] for cell in column if not any(map(any, cell))))[0] if scene.rises or scene.hole else None
    if scene.rises:
        extra["b"] = {column: [blank] for column in range(scene.camera_last + 32 >> 3, scene.columns)}
    if scene.hole:
        extra["b"] = {column: [blank] for column in range(scene.hole[0], sum(scene.hole[:2]))}
    if views:
        # all the tiles that the furniture's other places have come with it, and stay
        seen = furnished(scene)
        extra = {which: extra[which] | {seen[-1]: list(dict.fromkeys(tile(cell)[0] for own in views for column in seen for cell in own[which][column]))}
                 | {column: [tile(cell)[0] for own in views for cell in own[which][column]] for column in seen[:-1]} for which in "ab"}
    if drawn:
        # (its tiles come with the furniture's, and stay until its last column has come)
        cells = list(dict.fromkeys(tile(cell)[0] for column in drawn[2] for cell in column))
        for column in range(seen[-1], max(seen[-1], drawn[0] + len(drawn[2])) + 1):
            extra["b"][column] = list(dict.fromkeys([*extra["b"].get(column, []), *cells]))
    slots = {which: stream(cartridge, which, columns, extra[which], f"{name}_layer") for which, columns in entries.items()}
    if scene.rises:
        PATCHES.append(f"RISE_EMPTY = {map_word('b', slots['b'][scene.columns - 1][blank], 0)}")
    if scene.hole:
        first, columns, top, rows = scene.hole
        PATCHES.extend([f"HOLE_EMPTY = {map_word('b', slots['b'][first][blank], 0)}", f"HOLE_FIRST = {first}", f"HOLE_COLUMNS = {columns}",
                        f"HOLE_TOP = {top}", f"HOLE_ROWS = {rows}"])
        if len({slots["b"][column][blank] for column in range(first, first + columns)}) > 1:
            raise SystemExit("the hole: its empty tile moves")
    if scene.sky:
        shaft = range(32)
    if scene.lift or scene.sky:
        slot = slots["a"][0]
        cartridge.name(f"{name}_rows", words([map_word("a", slot[whole[column][row][0]], whole[column][row][1])
                                              for row in shaft for column in range(64)]))
    if views:
        LATER_ON.append(lambda: PATCHES.extend(patches(cartridge, name, views, tile, {which: own[seen[-1]] for which, own in slots.items()}, scene, drawn)))
    which = max(floors, key=lambda which: len(set(b"".join(floors[which][:scene.columns]))))
    print(f"scene {name}: the floor is layer {which}'s; the layers' palettes: {[len(palette) for palette in palettes]} colours")
    if marks:
        PATCHES.extend(cycle_table("cycle_steps", marks, palettes, 1, [scene.cycle[1]] * scene.cycle[2]))
    taken = floor_columns(scene)
    floors[which] += [b"\xFF" * 32] * (taken - len(floors[which]))     # (stage 3's first map: the arcade reads past its table, and its RAM has walls there)
    return palettes, b"".join(own[:32] for own in floors[which][:taken])


BOLT_ROWS, BOLT_AT, BOLT_TILES = range(6, 30), 4, 128    # the arcade's text layer's rows, the map's here, the most tiles


def bolt(cartridge, tiles, scene, palettes):
    """The lightning, a picture of one colour in the third layer: its tiles before the bars', its rows; its colour in the layers' palettes"""
    screen = TileScreen(tiles, f"stage/{scene.bolt}")
    (colour, _), = Counter(colour for row in BOLT_ROWS for column in range(16, 48) for line in screen.cell("text", column, row)
                           for colour in line if colour).most_common(1)
    palettes[0][0] = colour
    made, rows = {bytes(16): 0}, []
    for row in BOLT_ROWS:
        for column in range(32):
            cell = screen.cell("text", column + 16, row)
            data = tile_2bpp([[own == colour and own for own in line] for line in cell], [colour, 0, 0])
            rows.append(0x3000 | made.setdefault(data, len(made)))
    if len(made) > BOLT_TILES:
        raise SystemExit(f"the lightning: {len(made)} tiles")
    cartridge.name("bolt_tiles", b"".join(made))
    cartridge.name("bolt_map", words(rows))
    cartridge.name("no_bolt", words([0x3000] * len(rows)))
    print(f"the lightning: {len(made)} tiles, its colour {colour & 0x7FFF:04X}")
    return [f"BOLT_BYTES = {16 * len(made)}", f"BOLT_ROWS = {len(BOLT_ROWS)}", f"BOLT_AT = {BOLT_AT}"]


def picture_of(cartridge, tiles, name, frame, steps, darker=(), layers="ab", rows=28, second=0):
    """A picture of the end's: both layers' tiles and palettes together (or the back one's alone), the colours that go round, the arcade's
    of the sprites. With frames where it is darker, both for each of them (name_dark, and the sprites'; FFFF: a colour that goes round).
    With a second frame the front layer has that one's picture too, beside the first: what the arcade shows from its column 40 on, from
    column 34 on (power.s's SWITCH_X)"""
    screen, other = TileScreen(tiles, f"pictures/{frame}"), TileScreen(tiles, f"pictures/{second}") if second else None
    going = steps[:-1] or steps
    darks = [palette_ram(f"roll/{own}") for own in darker]
    screen.colours, marks = marked(screen.colours, [palette_ram(f"pictures/{step}") for step in going] + darks)
    if second:
        other.colours = screen.colours
    cells = {(column % 32, row + 32 * (2 * part + column // 32)): screen.cell(which, column, row)
             if not second or which == "a" or 2 <= column < 34 else other.cell(which, (column + 6) % 64, row)
             for part, which in enumerate(layers) for row in range(rows) for column in range(64)}
    back = {at for at in cells if at[1] < 64}
    found = [[OPAQUE | colour for colour in palette[1:]]
             for palette in picture(cartridge, name, cells, 32, 64 * len(layers), 0, range(1, 1 + LAYER_PALETTES), 0x2000, back)]
    lines, still = [], {colour: values for colour, values in marks.items() if len(set(values[:len(going)])) == 1}
    round_ = {colour: values[:len(going)] for colour, values in marks.items() if colour not in still}
    for step in range(len(darks)):
        shown = [entry for palette in found for entry in [0] + [
            0xFFFF if colour in round_ else (still[colour][len(going) + step] if colour in still else colour & 0x7FFF) for colour in palette]
            + [0] * (15 - len(palette))]
        cartridge.name(f"{name}_dark_{step}", words(shown + [0xFFFF] * (16 * LAYER_PALETTES - len(shown))))
        cartridge.name(f"{name}_dark_colours_{step}", words([0 if at % 16 == 15 else colour for at, colour in enumerate(darks[step][:16 * 16])]))
    for palette in found:
        palette[:] = [OPAQUE | still[colour][0] if colour in still else colour for colour in palette]
    if len(steps) > 1:
        lines += cycle_table(f"{name}_steps", round_, found, 1, [after - before for before, after in zip(steps, steps[1:])])
    shown = [entry for palette in found for entry in [0] + [colour & 0x7FFF for colour in palette] + [0] * (15 - len(palette))]
    colours = [0 if at % 16 == 15 else colour for at, colour in enumerate(palette_ram(f"pictures/{frame}")[:16 * 16])]
    if LATER.roll:              # (with the picture: they need not be in the program)
        cartridge.name(f"{name}_palettes", words(shown))
        cartridge.name(f"{name}_colours", words(colours))
    else:
        lines += palette_lines(f"{name}_palettes", shown) + palette_lines(f"{name}_colours", colours)
    return lines + [f"{name.upper()}_PALETTES_BYTES = {2 * len(shown)}", f"{name.upper()}_BACK = ${palette_ram(f'pictures/{frame}')[BACKDROP]:04X}"]


def views(cartridge, image, tiles):
    """Stage 8's end's pictures (power.s), a group each; with the last the staff's names and what the family does under them"""
    lines = []
    for number, (name, frame, steps) in enumerate(LATER.pictures):
        cartridge.begin(2 + len(LATER.scenes) + number, *CONSOLE)
        if name == "reunion":       # (the street's back layer, as it was)
            lines += picture_of(cartridge, tiles, name, frame, steps, layers="a", rows=32)
        else:
            lines += picture_of(cartridge, tiles, name, frame, steps, DARKER if name == "night" else (), second=0 if number else LATER.second)
    first, last = LATER.roll
    # the names: the arcade's text layer in the third, from its column 16 and its row 2 on: these rows of it; the letters' colours, the emblem's
    threes, made, cards, before = ([OPAQUE | colour for colour in (0x01B7, 0x27FF, 0)], [OPAQUE | colour for colour in (0x01FF, 0x2C1D, 0x4E74)]), {bytes(16): 0}, [], None
    for frame in range(first, last, 2):
        ram = (OUT / f"roll/{frame}_tile_ram.bin").read_bytes()
        now = b"".join(ram[half + 64 * row + 16:][:32] for half in (0, 0x2000) for row in CARD_ROWS)
        if now == before:
            continue
        before, screen, card = now, TileScreen(tiles, f"roll/{frame}"), []
        for row in CARD_ROWS:
            for column in range(16, 48):
                cell = screen.cell("text", column, row)
                used = {colour for line in cell for colour in line if colour and frame > first}
                which = next(which for which, three in enumerate(threes) if used <= {*three, OPAQUE})
                data = tile_2bpp(cell, threes[which]) if used - {OPAQUE} else bytes(16)
                card.append(0x2100 | 2 + which << 10 | made.setdefault(data, len(made)))
        cartridge.name(f"card_{len(cards)}", words(card))
        cards.append((frame - first, len(cards)))
    if len(made) > 256:
        raise SystemExit(f"the staff's names: {len(made)} tiles")
    cartridge.name("card_tiles", b"".join(made))
    print(f"the staff's names: {len(cards)} cards, {len(made)} tiles")
    lines += ["roll_cards:"] + [f"  .word {at}, .loword(card_{number}), ^card_{number}" for at, number in cards] + ["  .word $FFFF"]
    lines += palette_lines("card_palettes", [entry & 0x7FFF for three in threes for entry in (0, *three)])
    lines += [f"CARD_TILES_BYTES = {16 * len(made)}", f"CARD_BYTES = {64 * len(CARD_ROWS)}", f"CARD_ROW = {CARD_ROWS[0] - 2}"]
    # and those who go home, as story.s has it: what each shows, how it is turned, where; the size nearest to the arcade's
    zooms, wanted = zoomed_frames(image)
    number_of = {(character, place): index for index, (character, place, *_) in enumerate(wanted)}
    sized_bank, sized = pool_places()[STAGE, "falls"]
    found, data, events = {}, b"", []
    for frame in range(first, last, 2):
        ram, step = (OUT / f"roll/{frame}_work_ram.bin").read_bytes(), []
        for at in range(0xD40, 0xF80, 0x60):
            if not ram[at] & 0x80 or ram[at + 4] != 0x14:
                continue
            bank = animations.read(image, None, 0x14, None, ())[0]
            shown = shown_frame(image, bank, 0x14, ram[at + 5] & 0x7F, ram[at + 7])
            place, home = places(0x14, shown)
            zoom, own = ram[at + 0x0B], number_of.get((0x14, shown))
            if zoom and own is not None:
                there = [size for size in range(len(zooms)) if own * len(zooms) + size in sized] + [zooms.index(0x40)]
                size = min(there, key=lambda size: abs(math.log(zoom / zooms[size])))
                if zooms[size] != 0x40:
                    place, home = sized[own * len(zooms) + size], sized_bank
            x, y, z = (int.from_bytes(ram[at + field:at + field + 2], "big") for field in (0x0C, 0x11, 0x16))
            side = ram[at + 9] & 0x60
            step.append((place, home | (side if side & 0x20 else side | 0x30) << 8, x - 16 - 64 & 0xFFFF, 376 - y & 0xFFFF, z))
        step = words([entry for own in (step + [(0,) * 5] * ROLL_OBJECTS)[:ROLL_OBJECTS] for entry in own])
        if step not in found:
            found[step] = len(data)
            data += step
        if not events or events[-1][1] != found[step]:
            events.append((frame - first, found[step]))
    cartridge.name("roll_steps", data)
    cartridge.name("roll_events", words([entry for event in events for entry in event] + [0xFFFF]))
    print(f"those under them: {len(events)} events, {len(found)} steps")
    lines += [f"ROLL_FRAMES = {last - first}", f"ROLL_OBJECTS = {ROLL_OBJECTS}", f"ROLL_STEP = {STORY_STEP}",
              "roll_dark: .word " + ", ".join(str(frame - first) for frame in DARKER) + ", $FFFF",
              *(f"roll_dark_{kind}: .dword " + ", ".join(f"night_dark{'_colours' * (kind == 'colours')}_{step}" for step in range(len(DARKER)))
                for kind in ("layers", "colours"))]
    return lines


DARKER = 33526, 33542, 33558, 33574     # the recording's frames where all but the lights is a step darker
CARD_ROWS = range(6, 16)
ROLL_OBJECTS = 3


def gorge(cartridge, image, tiles):
    """The pictures of the ends of stages 5 to 7 (gorge.s): both layers of each, their tiles and palettes together; the colours that go round; the
    places of those who lie on the bank; the wave"""
    lines = []
    for name, frame, steps in LATER.pictures:
        lines += picture_of(cartridge, tiles, name, frame, steps)
    # who lies where: in the layer's memory, 64 cells a row; and an empty cell's word
    wide, high = image[LYING_AT], image[LYING_AT + 1]
    places_ = [int.from_bytes(image[at:at + 2]) - 0x3000 for at in range(LYING_AT + 4, LYING_AT + 12, 2)]
    lines += ["lying: .word " + ", ".join(f"LAYER_B_MAP + {place // 64 * 32 + place % 64}" for place in places_),
              f"LYING_COLUMNS = {wide}", f"LYING_ROWS = {high}", f"BANK_EMPTY = {EMPTY_WORD[0]}"]
    quarter = image[WAVE_AT:WAVE_AT + 64]
    (OUT / "wave.bin").write_bytes(bytes([0] + [quarter[64 - own] if own <= 64 else quarter[own - 65] for own in range(2, 128, 2)]))
    return lines


BACKDROP = 0x600                # the arcade's colour where no layer has any
LYING_AT, WAVE_AT = 0x2597E, 0x259A4    # absent_player_blanks' first (its cells across and down, tile, colour, places), wave_cosines
EMPTY_WORD = [0]
SCENE_WORDS = 6                 # of a scene's record (main.s's SC_): these, then the long addresses


def yard(cartridge, walk, image, tiles, scene, name):
    """A scene that is a picture (power.s): the back layer is a screen's, the front one as wide and 64 rows high. Its palettes, and a floor of nothing"""
    global SCENE, AREA
    SCENE, AREA = scene.map, scene.area
    colours = palette_ram(f"stage/{scene.colours}")
    back, front = (layer(walk, image, tiles, which, colours)[0] for which in "ab")
    # (the screen begins at the layers' column 2, and has 32 of them)
    cells = {(column % 32, row + 32 * (column // 32)): back[column][row] for column in range(64) for row in range(32)}
    behind = set(cells)
    cells |= {(column % 32, 64 + row): front[column][row] for column in range(2, 34) for row in range(64)}
    palettes = [[OPAQUE | colour for colour in palette[1:]] for palette in picture(cartridge, name, cells, 32, 128, 0, range(1, 1 + LAYER_PALETTES), 0x2000, behind)]
    # (what the record of a scene has of its layers)
    cartridge.names += [f"{name}_layer_{which}_{own} = 0" for which in "ab" for own in ("map", "records", "index")]
    return palettes, bytes(32 * floor_columns(scene))


def later_data(cartridge, walk, image, tiles, region):
    """A later stage's (stages.py)"""
    # the status bars' and the shadows stay for the whole stage; the title card gives way to the first scene
    cartridge.begin(0, BARS, CONSOLE[0])
    sprites = held(palette_ram(f"stage/{LATER.scenes[0].colours}"))
    hud = pen_orders() + shadows(cartridge, region, sprites) + status_bars(cartridge, tiles, sprites) + title(cartridge, image, tiles, places)
    big_letters(image, tiles)
    if LATER.zoomed:
        hud += falls(image, places)
    (OUT / "hud.inc").write_text("\n".join(hud) + "\n", encoding="ascii")
    lines, records = [f"SCENES = {len(LATER.scenes)}", f"CLOSING_LAST = {max(scene.closing_last for scene in LATER.scenes) + 32}"], []
    for number, scene in enumerate(LATER.scenes):
        name = f"s{number}"
        cartridge.begin(2 + number, *CONSOLE)
        palettes, floor = yard(cartridge, walk, image, tiles, scene, name) if scene.yard else scene_layers(cartridge, walk, image, tiles, region, scene, name)
        if scene.bolt:
            lines += bolt(cartridge, tiles, scene, palettes)
        colours = palette_ram(f"stage/{scene.colours}")
        lines += palette_lines(f"{name}_palettes", [0] * 16 + [entry for palette in palettes for entry in
                                                               [0] + [colour & 0x7FFF for colour in palette] + [0] * (15 - len(palette))]
                               + [entry for slot in range(8) for entry in [0] + held(colours)[slot, 0][1:15] + [0]])
        lines += sprite_colours(f"{name}_colours", colours)
        cartridge.begin(2 + number)
        cartridge.name(f"{name}_floor", floor)
        while LATER_ON:
            LATER_ON.pop()()
        begin, camera, height, count, _ = start_of(cartridge, image, scene.spawns, scene.opening, f"picks{scene.step}",
                                                   bytes((scene.step, scene.phase[0])), scene.phase[1], f"{name}_")
        lines += begin
        flags = scene.ring * 1 | (scene.lift != ()) * 2 | (scene.bolt > 0) * 4 | (scene.sky > 0) * 8
        records += [f"  .word {scene.columns}, {scene.camera_last + 32}, {scene.camera_low}, {camera}, {height}, {count}",
                    "  .dword " + ", ".join(f"{name}_{own}" for own in (
                        "layer_a_map", "layer_a_records", "layer_a_index", "layer_b_map", "layer_b_records", "layer_b_index", "floor",
                        "spawn_list", "arcade_ram", "arcade_spare_ram", "pick_rams", "colours", "palettes"))
                    + f", {name + '_rows' if scene.lift or scene.sky else 0}",
                    "  .word " + ", ".join(f"${song:04X}" for song in (scene.songs * 4 if len(scene.songs) == 1 else scene.songs + scene.songs[-1:] * 3)[:4]) + f", {flags}, {number}"]
    if LATER.pictures:
        lines.append(f"GORGE_GROUP = {2 + len(LATER.scenes)}")
        if LATER.roll:
            lines += views(cartridge, image, tiles)
        else:
            cartridge.begin(2 + len(LATER.scenes), *CONSOLE)
            lines += gorge(cartridge, image, tiles)
        if not any(scene.cycle for scene in LATER.scenes) and any(len(steps) > 1 for _, _, steps in LATER.pictures):
            lines += ["cycle_steps:", "  .word 255, 1", "  .byte 0, 0, 0", "  .word 0"]     # (the backdrop stays black)
    if LATER.bonus:
        lines += bonus.data(sys.modules[__name__], cartridge, image, tiles, region, 2 + len(LATER.scenes))
    (OUT / "tables.inc").write_text("\n".join(lines + ["scene_records:"] + records + ["late_records:"]
                                                  + [LATE.get(f"s{number}", "  .word $FFFF, 0, 0, 0") for number in range(len(LATER.scenes))] + PATCHES) + "\n", encoding="ascii")
    cartridge.write()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    found = game_profile.rom.load_set(game_profile.ROM)
    image = game_profile.rom.build_program(found)
    analysis = konami_analysis.Analysis(image, konami_analysis.load_symbols(game_profile.SYMBOLS))
    analysis.run()
    walk = data_walk.Walk(analysis)
    walk.run()
    tiles, region = game_profile.rom.build_tiles(found), game_profile.rom.build_sprites(found)
    if PHASE == "frames":
        return characters(region, image, boss_poses(image)[0] if STAGE == 2 else ())
    cartridge = Cartridge(animation_steps(image))
    if LATER:
        return later_data(cartridge, walk, image, tiles, region)
    cartridge.begin(0, *CONSOLE, BARS)
    if STAGE == 2:
        return krustyland_data(cartridge, walk, image, tiles, region)
    colours = palette_ram(PLAY_FRAME)
    layers, floor = street(cartridge, walk, image, tiles, region, colours)
    lights = hanging(cartridge, "lights", image, region, LIGHTS, palette_ram(BOSS_FRAME), 129, 96)
    balloon = hanging(cartridge, "balloon", image, region, BALLOON, palette_ram(END_FRAME), 128, 128)
    sprites = held(colours)
    (own, pixels), = animation_frame(image, region, *POST).items()
    post = [[pixels.get((POST_CAMERA + 248 + x - POST_X, y - POST_Y + POST_Z)) for x in range(8)] for y in range(HUD_Y, HUD_Y + 48)]
    if any(line != post[8 * (y > 7)] for y, line in enumerate(post)):
        raise SystemExit("the lamp post's upper part is not of two cells")
    post = [[0 if pen is None else colours[16 * own + pen] & 0x7FFF for pen in post[at]] for at in (0, 8)], [0] * 16 + [
        entry & 0x7FFF for palette in layers for entry in [0, *palette, *[0] * (15 - len(palette))]]
    cartridge.names += [f"POST_X = {POST_X}", f"POST_Y = {POST_Y}"]
    hud = pen_orders() + shadows(cartridge, region, sprites) + status_bars(cartridge, tiles, sprites, post) + title(cartridge, image, tiles, places)
    big_letters(image, tiles)
    count = next(int(line.split()[2]) // 16 for line in hud if line.startswith("HUD_TILES_BYTES"))
    cartridge.begin(2, (0x41, 0, BANK_64))          # (the select screen's and the story's, until the stage's animations come)
    hud += story(cartridge, region, image, places, count)
    (OUT / "hud.inc").write_text("\n".join(hud) + "\n", encoding="ascii")
    lines = palette_lines("palettes", [0] * 16 + [entry for palette in layers
                                                  for entry in [0] + [colour & 0x7FFF for colour in palette]
                                                  + [0] * (15 - len(palette))]
                          + [entry for slot in range(8) for entry in sprites[slot, 0]])
    lines += palette_lines("lights_palette", lights) + palette_lines("balloon_palette", balloon)
    lines += sprite_colours("street_colours", colours, {12: palette_ram(BOSS_FRAME)}) + [f"HANGING_SLOT = {HANGING_SLOT}"]
    lines += select_screen(cartridge, tiles, places, image)
    cartridge.begin(cartridge.START)
    cartridge.name("floor_map", floor)
    lines += start(cartridge, image)
    (OUT / "tables.inc").write_text("\n".join(lines) + "\n", encoding="ascii")
    cartridge.write()


if __name__ == "__main__":
    main()
