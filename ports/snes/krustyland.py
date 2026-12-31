"""
Name:        krustyland.py
Description: stage 2's layers for convert.py: the park, its last screen by night, and the boss, who has a layer of his own

The last screen's deck and fence (layer B's) are laid over the sky (A's), so that the front layer is free there for the
boss, a balloon too large for sprites. All his poses' tiles stay in the video RAM: a pose is a map.
"""
SCENE = 4                   # of the high tables
COLUMNS = 272               # the map's, less what no camera sees
MERGED = 226                # the first column whose layer B is laid over A: right of the rabbit's house
# the camera's last place shows the columns from here on: there the boss has the front layer's tiles, and the back one's first
ARENA = 237
BOSS_SLOTS = 720
ARENA_SLOTS = {"a": range(BOSS_SLOTS - 512, 512), "b": range(1)}
BOSS = 0x9D
BOSS_PALETTE = 12           # the arcade's
BALLS = range(6, 8)         # his animations that are the balloons he throws: sprites
BOSS_COLUMNS, BOSS_ROWS = 28, 26
BOSS_LEFT, BOSS_TOP = -103, -129        # of his maps, from his place: where his poses share the most tiles
DAY, NIGHTFALL = 13000, range(13750, 13790, 5)      # of stage2.txt: the park by day, and the night's steps
# the end's pictures, of stage2.txt: the broken deck, the cliff, the rock face
DECK, CLIFF, ROCK = 16950, 17060, 17232
# who falls there: characters and their animations. The arcade draws them smaller and smaller (40: as they are, 80: half);
# this console has them in these sizes
FALLS = ((0x9C, (0x06, 0x0E)), (0x10, (0x0D, 0x0E, 0x0F, 0x10, 0x18, 0x19, 0x1A, 0x1B)))
ZOOMS = (0x30, 0x38, 0x40, 0x4A, 0x56, 0x64, 0x74, 0x88, 0xA0, 0xBC, 0xDC, 0xFC)
NIGHT = 1 << 16             # a colour of the merged columns: by day, and by night this many times


def shrunk(pixels, zoom):
    """A frame {(x, y): pen} as the arcade draws it with that zoom, from its place"""
    wide = [round(edge * 64 / zoom) for side in (0, 1) for edge in (min(at[side] for at in pixels), max(at[side] for at in pixels) + 1)]
    found = {}
    for y in range(wide[2], wide[3] + 1):
        for x in range(wide[0], wide[1] + 1):
            pen = pixels.get((int((x + 0.5) * zoom // 64), int((y + 0.5) * zoom // 64)))
            if pen:
                found[x, y] = pen
    return found


def over(front, back):
    return tuple(tuple(a or b for a, b in zip(*rows)) for rows in zip(front, back))


def merged(day, night):
    """The layers with the last screen's in A, its colours by day and by night in one number"""
    empty = ((0,) * 8,) * 8
    layers = {which: [list(column) for column in day[which][:COLUMNS]] for which in "ab"}
    for index in range(MERGED, COLUMNS):
        for row in range(len(layers["a"][index])):
            light, dark = (over(of["b"][index][row], of["a"][index][row]) for of in (day, night))
            layers["a"][index][row] = tuple(tuple(a and a | (b & 0x7FFF) * NIGHT for a, b in zip(*rows)) for rows in zip(light, dark))
            layers["b"][index][row] = empty
    return layers


def flipped(cell, across, down):
    rows = tuple(reversed(cell)) if down else cell
    return tuple(tuple(reversed(row)) for row in rows) if across else rows


def boss(frames):
    """The poses {name: {(x, y): pen}} as (the tiles' pens, the first empty; {name: its map's words, without the palette})"""
    empty = ((0,) * 8,) * 8
    tiles, known, maps = [empty], {empty: 0}, {}
    for name, pixels in frames.items():
        cells = {}
        for (x, y), pen in pixels.items():
            x, y = x - BOSS_LEFT, y - BOSS_TOP
            cells.setdefault((x >> 3, y >> 3), {})[x & 7, y & 7] = pen
        if not all(0 <= x < BOSS_COLUMNS and 0 <= y < BOSS_ROWS for x, y in cells):
            raise SystemExit(f"the boss's pose {name:04X} is larger than his map")
        words = []
        for row in range(BOSS_ROWS):
            for column in range(BOSS_COLUMNS):
                own = cells.get((column, row), {})
                cell = tuple(tuple(own.get((x, y), 0) for x in range(8)) for y in range(8))
                for flips in range(4):
                    if (same := known.get(flipped(cell, flips & 1, flips >> 1))) is not None:
                        words.append(same | flips << 14)
                        break
                else:
                    known[cell] = len(tiles)
                    words.append(len(tiles))
                    tiles.append(cell)
        maps[name] = words
    if len(tiles) > BOSS_SLOTS:
        raise SystemExit(f"the boss's {len(tiles)} tiles do not fit in {BOSS_SLOTS}")
    return tiles, maps
