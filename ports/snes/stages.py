"""
Name:        stages.py
Description: the stages from the third on, as data: their scenes, where the arcade's recordings show them, their texts

These stages have one program (main.s, where STAGE is more than 2), which is told what a scene is by its record (scene_records).
A stage has its scenes one after the other: each begins like a street of its own, with what the players bring.

What is new in them against stages 1 and 2: the sprites' palettes. A frame's cells have the arcade's own colours, and the console
gives its 8 palettes to those of the arcade's 16 that are on the screen (main.s's palette_of). So a character's frames are the same
in all these stages.
"""
from dataclasses import dataclass


@dataclass
class Scene:
    """A scene: the arcade's step of the game, its map in the high tables, and what the port has to know of it"""
    step: int
    map: int
    opening: int                # the frame of a pick's game (picks.py), sent to this step at 2500, that has just begun it
    colours: int                # and one of the stage's recording (stageN.txt) with its palettes
    columns: int                # the map's
    camera_last: int            # the camera's last x on the arcade,
    camera_low: int             # and its lowest y
    spawns: int                 # the stage's list, in the bank 27's window (the RAM's 4873 at the start)
    songs: tuple                # by the arcade's stage_part: its song, 0 none; FADES with it: the one before it fades out first
    phase: tuple = (3, 3)       # the arcade's phase and the port's (fight.s's PHASE_OPENING) where it begins
    ring: bool = False          # the arcade's floor as it begins is not the map's
    lift: tuple = ()            # the cemetery's lift: the back layer goes by before the camera moves, (its first row, the last's
                                # next, how far from those the map has them); the last 32 are there when the camera moves
    bolt: int = 0               # a frame of the recording with the lightning
    shelves: tuple = ()         # objects too big for sprites, painted in the back layer: (character, animation, x, y). They rise when the
                                # stage is over, as sprites
    counter: tuple = ()         # and those that come out of a hole of the front layer: they stand COUNTER_UP higher at first, and sink
    doors: tuple = ()           # objects that stand as wide as the screen and only move for a moment, as sprites: painted in the front layer
                                # while they do not
    tunes: tuple = ()           # the short ones it has besides those of every scene
    cycle: tuple = ()           # the layers' colours that go round: (a frame of the recording, the frames between two steps, the steps)
    closing_last: int = 0       # where the camera goes on to in the closing scene, on the arcade
    front_tiles: int = 512      # the tiles of the front layer in the video RAM at once; the two have 1024
    curtain: tuple = ()         # the closing scene's curtain: a fold's (character, animation, y), where the first fold ends, their width, how many
    maps_apart: str = ""        # the layers whose maps stay in the cartridge as they are, for its tiles take the RAM they are unpacked to
    sky: int = 0                # a frame of the recording with the back layer, when that is one screen that goes its own way: each line at
                                # its own place, which stays, and all of it up a line a frame (gorge.s)
    then: tuple = ()            # two of its songs: while the first of them plays, the instruments of the second, which it has not itself,
                                # take the room of the others' (sound.s)
    rises: bool = False         # its front layer rises in the closing scene, and leaves nothing under it (scenes.s's clear_row)
    area: int = 0               # which of the map's areas in the high tables
    keep: int = 0               # from this column on no tile gives its place away: the camera comes back as far as here
    yard: bool = False          # a scene that is a picture, a screen wide: its front layer is twice as high and comes down (power.s)
    hole: tuple = ()            # what somebody breaks out of the front layer: (its first column, the columns, its first row, the rows)
    sounds: tuple = ()          # its effects, when they are not the stage's
    held: tuple = ()            # a sound that goes on and on: (a command that has it, the seconds it repeats after, its levels: (the
                                # arcade's volume, its place from left to right, 1 to 7))


@dataclass
class Stage:
    title: tuple                # (row, column or None for the middle, text) of the title card
    scenes: tuple
    title_frames: range = range(2505, 2693)
    effects: tuple = ()         # its sounds that stage 1 has not, the arcade's commands
    pictures: tuple = ()        # what its end shows in place of the street: (a name, a frame of the recording less its last buttons, the
                                # frames from which its colours go round, the last where the first is again)
    second: int = 0             # and a frame of the recording with the second picture of the first of them, which the arcade writes late
    roll: tuple = ()            # the staff's names over the last picture: the recording's first frame of it, the one after its last
    after: "Scene" = None       # the sounds of the end's pictures, when they are a set of their own: a scene for its songs and tunes
    bonus: "Scene" = None       # the bonus rounds, which this stage's program has (bonus.py): a scene for their songs and effects
    zoomed: tuple = ()          # who the arcade draws larger or smaller: (character, its animations, the zooms from, and to: 40 is as
                                # it is, 20 twice as large, 80 half). The console has a frame for each of the sizes ZOOMS


FADES = 0x100
COUNTER_UP, COUNTER_STEP = 32, 4        # (the pixels the layers move it at a time)
STAGES = {
    8: Stage(((3, None, "STAGE 8"), (6, 5, "SPRINGFIELD"), (8, 8, "NUCLEAR POWER PLANT")), (
        Scene(15, 13, 2694, 2650, 64, 0, 0, 0, (0,), phase=(2, 10), tunes=(0x9600,), yard=True),
        # (the camera goes back from its end to the arcade's 33D when the robot comes)
        Scene(15, 13, 2988, 2903, 170, 975, 31, 0x7EA5, (0xA8, 0x99, 0xAA | FADES, 0xAC), phase=(4, 3), tunes=(0x9600, 0x9800), area=1, keep=106, hole=(108, 32, 2, 16),
              cycle=(2903, 2, 24))),
        # (Burns's and Maggie's faces, the family together, its portrait, and the way home under the staff's names)
        pictures=(("faces", 29030, (29030,)), ("reunion", 29450, (29450,)), ("portrait", 29869, (*range(29869, 29975, 7),)),
                  ("night", 30314, (30314, 30328, 30340, 30354, 30366, 30380, 30392, 30406, 30418, 30432, 30444))),
        second=29070, roll=(30184, 33896), after=Scene(0, 0, 0, 0, 0, 0, 0, 0, (0x8B,), tunes=(0x9600,)),
        zoomed=((0x0E, {0x1F}, (0x11, 0xFB)), (0x14, {0}, (0x41, 0x69)), (0x14, {5}, (0x32, 0x3F)), (0x14, {6, 7}, (0x31, 0x60)), (0xCC, {2}, (0x22, 0x3E))),
        effects=(0x0301, 0x1100, 0x1300, 0x1400, 0x1601, 0x1E00, 0x1F00, 0x2000, 0x3403, 0x3F34, 0x3F35, 0x3F36, 0x3F38, 0x3F39, 0x4700, 0x4C00, 0x4F00,
                 0x5200, 0x5A00, 0x5E00, 0x6500, 0x6A00, 0x6E00, 0x7900, 0x7D00)),
    7: Stage(((3, None, "STAGE 7"), (6, None, "CHANNEL 6")), (
        # (the closing scene goes on to the helicopter, which is in the front layer and rises with it)
        Scene(13, 12, 2696, 2700, 370, 2255, 31, 0x7A5D, (0x93, 0x9B, 0xDD, 0xDC | FADES), tunes=(0x9600, 0x9800, 0x8300, 0x7A00), closing_last=2639, maps_apart="b", rises=True, then=(0xDD, 0xDC),
              doors=((0x12, 7, 2271, 144), (0x12, 8, 2335, 144), (0x12, 7, 2399, 144), (0x12, 8, 2463, 144)),
              curtain=(((0x12, 0x0D, 152), (0x12, 0x0E, 200)), 2536, 96, 4)),),
        pictures=(("plant", 25700, (25700,)),),
        zoomed=((0x05, {0x12}, (0x47, 0xC7)), (0x05, {0x13, 0x15}, (0x4A, 0x4A)), (0x05, {0x14}, (0x55, 0xEB)), (0x09, {0x0A}, (0x20, 0x40)),
                (0x8F, {0x18}, (0xBC, 0xBC)), (0x8F, {0x19}, (0x18, 0xB8)),
                *((who, {what}, zooms) for who, what in ((0xA4, 7), (0, 0x26), (1, 0x26), (2, 0x26), (3, 0x26)) for zooms in ((0x40, 0x64), (0xBC, 0xBC)))),
        effects=(0x0301, 0x0F00, 0x1601, 0x1E00, 0x1F00, 0x2000, 0x2300, 0x2700, 0x2800, 0x3F3B, 0x5300, 0x5E00, 0x6500, 0x6A00, 0x6E00, 0x7600,
                 0x7700)),
    6: Stage(((3, None, "STAGE 6"), (6, None, "DREAMLAND")), (
        Scene(11, 10, 2696, 2600, 288, 1991, 27, 0x7815, (0xA4, 0xA5 | FADES), sky=2600, tunes=(0x9600, 0x9800, 0xAB00)),),
        pictures=(("bank", 24357, (24357, 24366, 24375, 24384, 24393)),),
        zoomed=((0xB7, None, (0x30, 0x30)), (0xB7, {0x12}, (0x38, 0x64)), (0xB8, {0}, (0x4A, 0x88)), (0xBA, {0}, (0x10, 0x38)), (0xBC, {0}, (0x4A, 0x88)),
                (0xC0, {0}, (0x4A, 0x88)), (0xD1, {7}, (0x20, 0x64))),
        effects=(0x0301, 0x0E00, 0x0F00, 0x1000, 0x1601, 0x1E00, 0x1F00, 0x2000, 0x2600, 0x2A01, 0x3800, 0x4B00, 0x4C00, 0x5300, 0x5E00, 0x6500, 0x6A00,
                 0x7100, 0x7600, 0x7700)),
    5: Stage(((3, None, "STAGE 5"), (6, None, "SPRINGFIELD BUTTE")), (
        # (its waterfall comes nearer and goes by: the commands 7F01 to 7F07. The one in the closing scene, 7E00, dies away)
        Scene(9, 9, 2696, 2595, 338, 1983, 31, 0x74D5, (0x86, 0x8E | FADES), tunes=(0x9500, 0x9600, 0x9800, 0x9A00), cycle=(2595, 5, 12), closing_last=2383, front_tiles=640, maps_apart="ab",
              held=(0x7F04, ((0, 4), (0x1F, 7), (0x2F, 6), (0x3F, 5), (0x4F, 4), (0x3F, 3), (0x2F, 2), (0x1F, 1),
                             *((0x2F * left // 8, 4) for left in range(8, 0, -1))))),),
        pictures=(("gorge", 24760, (24720, *sorted({*range(24725, 24990, 5), *range(24729, 24990, 9)}), 24990)), ("bank", 25062, (25042, 25051, 25060, 25069, 25078))),
        zoomed=((0x10, {0x0D, 0x0E, 0x0F, 0x10}, (0x30, 0xFF)), (0x10, {0x18, 0x19, 0x1A, 0x1B, 0x1C}, (0x40, 0x80)), (0xAF, None, (0x20, 0x40)),
                (0x08, {1, 2}, (0x20, 0x40)), (0x09, {8}, (0x20, 0x40)), (0xA0, {4}, (0x18, 0x40)), (0x80, {0x0C, 0x0E}, (0x40, 0x56)),
                (0xA2, {6}, (0x40, 0x67)), (0x81, {0x3B}, (0x64, 0x67))),
        effects=(0x0301, 0x1601, 0x1E00, 0x1F00, 0x2000, 0x3F37, 0x4E00, 0x5E00, 0x5F00, 0x6500, 0x6A00, 0x6E00, 0x7000, 0x7200, 0x7400, 0x7500,
                 0x7600)),
    4: Stage(((3, None, "STAGE 4"), (6, None, "MOE'S TAVERN")), (
        Scene(8, 8, 2696, 2600, 294, 2031, 31, 0x710D, (0x85, 0x8C | FADES, 0x8C),
              shelves=((0x10, 2, 2120, 112), (0x10, 3, 2200, 112)), counter=((0x10, 0, 2080, 136), (0x10, 1, 2160, 136)), tunes=(0x9600, 0x9700, 0x9800)),),
        # (the two bonus rounds', one set: what they begin with, the results, the two contests, the balloons' flight, the way home)
        bonus=Scene(0, 0, 0, 0, 0, 0, 0, 0, (0x87, 0x88, 0x89, 0x8A, 0xAD, 0xA0),
                    sounds=(0x0801, 0x0A01, 0x2900, 0x4900, 0x6C00, 0x3F30, 0x3F31, 0x3F32, 0x3F33)),
        effects=(0x0301, 0x1300, 0x1400, 0x1500, 0x1601, 0x1E00, 0x1F00, 0x2000, 0x2C02, 0x3F3A, 0x5E00, 0x6200, 0x6500, 0x6A00, 0x6D00, 0x6E00,
                 0x6F00, 0x7300, 0x7600)),
    3: Stage(((3, None, "STAGE 3"), (6, 5, "SPRINGFIELD"), (8, 10, "DISCOUNT CEMETERY")), (
        Scene(6, 6, 2696, 2580, 288, 1982, 31, 0x6BA5, (0x84, 0x84, 0x84, 0x84), bolt=12870, tunes=(0x9400,)),
        Scene(7, 7, 2503, 13490, 96, 431, 31, 0x6F1D, (0, 0xA7, 0xA8 | FADES, 0xA8), phase=(2, 3), ring=True, tunes=(0x9600, 0x9800),
              lift=((0, 129, 0), (129, 161, -96), (161, 192, -32)))),
        effects=(0x0301, 0x1601, 0x2000, 0x2C02, 0x2F00, 0x3F35, 0x4700, 0x4C00, 0x4D00, 0x5000, 0x5100, 0x5A00, 0x5B00, 0x6F00, 0x7B00)),
}
ZOOMS = (0x18, 0x20, 0x28, 0x30, 0x38, 0x40, 0x4A, 0x56, 0x64, 0x74, 0x88, 0xA0, 0xBC, 0xDC, 0xFC)
SHARED_PALETTES = (0, 8)        # the arcade's palettes that are always there, the console's first: the faces' and the shadows'
FRAME_PALETTES = 3              # the most a frame has


def cycle_of(scene):
    first, step, count = scene.cycle or (0, 1, 0)
    return first, first + step * count, step


def frames(stage):
    """The frames of the stage's recording that the converter reads"""
    return sorted({frame for scene in STAGES[stage].scenes for frame in (scene.colours, scene.bolt,
                                                                       *range(*cycle_of(scene))) if frame})


def picture_frames(stage):
    return sorted({frame for _, own, steps in STAGES[stage].pictures for frame in (own, *steps[:-1])} | {STAGES[stage].second} - {0})


def sound_scenes(stage):
    """What a stage has a set of sounds for: its scenes, the pictures of its end, and the bonus rounds"""
    own = STAGES[stage]
    return own.scenes + tuple(other for other in (own.after, own.bonus) if other)
