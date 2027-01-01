# The Super Nintendo port

The whole game for two players: the attract mode, the select screen with all four characters, the jewelry store, the eight
stages with their goons, scenery, bosses and closing scenes, the two bonus rounds, the end with the staff's names, continue
and game over, with music and effects. The players, the enemies, the scenery, the bosses and the scenes are the arcade's own
code, translated to the 65816; it runs on an SA-1, the coprocessor in the cartridge, while the console draws. It is made from
the 2 players World version (`simpsons2p`). It has run in emulators (mednafen's snes_faust and snes) and in `play.c`, never on
a console.

    python tools/extract_assets.py --set simpsons2p --version-of assets
    python ports/snes/build.py              # build/snes/simpsons.sfc
    python ports/snes/build.py --stage=5    # the same cartridge, but it goes straight to stage 5 (simpsons_stage5.sfc)
    python ports/snes/build.py --bonus=1    # straight to a bonus round: 1 the balloons', 2 the slaps' (simpsons_bonus1.sfc)
    python ports/snes/build.py --picked=03  # straight to the stage: 1P Marge, 2P Lisa (0 Marge, 1 Homer, 2 Bart, 3 Lisa, 4 nobody)
    python ports/snes/build.py --lives=9    # with --picked or --stage: the lives each has
    python ports/snes/build.py --demo       # straight to stage 1, Bart and Homer, with its pads scripted (demo.inc)
    python ports/snes/build.py --pads=FILE  # with FILE's pads (as demo.inc's), from the select screen on or, with --picked, the stage
    python ports/snes/build.py --quick      # the console's program alone is new; the rest as the last build left it
    python ports/snes/build.py --quick --sound  # and all sounds converted again
    python ports/snes/build.py --make=N     # stage N's translated code and data alone, for a --quick build after it
    python ports/snes/build.py --tune       # the music alone, no effects
    python ports/snes/build.py --meter      # the screen goes dark on the line where a frame's work ends
    python ports/snes/build.py --fewer-npcs # without stage 1's passers-by: fewer sprites go missing
    python ports/snes/build.py --msu1       # with the arcade's own music, for an MSU-1 (below; simpsons_msu1.sfc)
    python ports/snes/build.py --hold-goons # an experiment: with 2 goons on the screen (=N: N) the others wait beside it

The options go together. It needs cc65 (`ca65`, `ld65`), a C and a C++ compiler, the ROM sets in `rom/` and the project built
(`build/bin/kref`). The cartridge holds game data, so it stays in `build/`.

## What runs

- The attract mode, round and round: the opening with the family, a game that plays itself (Bart and Homer, demo.inc's
  pads), the title, the ranking. Select on either pad is the coin slot: up to 9 credits, from 0. A coin or Start shows the title
  screen, which says INSERT COIN, or PRESS START and the credits; Start takes a credit and shows the select screen.
- The select screen: 1P begins on Marge, 2P on the next one free, or on Lisa if alone; left and right change, any button (or start) takes.
  The other can come in with start until the first has gone on. After 10 seconds the character shown is taken.
- How it began: Smithers comes out of the jewelry store, the diamond flies into Maggie's mouth, he carries her off. Any
  button goes on to the title card.
- Each stage's phases in the arcade's order: title card, opening, play, stage over, exit, closing scene. Then the next stage;
  after the eighth the end's pictures, the staff's names (start leaves them) and the attract mode.
- The bonus rounds, after stage 1 (pump up a balloon) and after stage 6 (slap yourself awake): how it is played on
  Krusty's television, the contest of all four, the results with their points (the round's alone, as in the arcade: no score gets them) and, after the second, the way home. A button leaves the first and the last of these.
- Pad 1 is 1P and pad 2 is 2P, whoever they took. Y or X attacks, B or A jumps, Select inserts a coin, Start joins or continues with a credit; before
  that, left and right change the character of a seat with nobody in it.
- Who has no lives left has 20 seconds to insert a coin and press Start, counted in that seat's bar. When nobody plays any more
  the arcade's large CONTINUE? and its seconds are there, which Y or X makes shorter; at 0 the game is over. What credits are left stay.
- The goons where a stage's own list puts them, with the camera held until enough are beaten; what they and the players can
  use, open, throw and eat; the bosses with their forms.
- The status bars: faces, vitality, lives, points and credits, "PUSH START", "INSERT COIN" and the continue's countdown.
- GAME OVER in the arcade's letters, over the game that plays itself (which has effects and no music, as the arcade's) and
  when the players are out, with the street going dark. It is in the bars' layer; an HDMA gives its two colours, line by
  line, the arcade's glow.
- The game's own maps, tiles, palettes, floor map, animations with their times, damage and vitality.

`fight.s` runs the arcade's routines in its order each frame, on the SA-1, with the arcade's RAM in the cartridge's. `main.s`
draws what they leave: the camera, the layers, the sprites, the bars. `sprites.s` gives out the palettes, `sound.s` hands the
sound over. From stage 3 on a stage is data (`stages.py`) for one program (`scenes.s`); what one alone has is in a file:

| stage | what it has of its own here |
|---|---|
| 1 | the parked police car and the garage's shutter in the layers, so that they hide who is behind them |
| 2 Krustyland (`park.s`, `krustyland.py`) | the boss, 200 pixels wide, is the front layer: his poses are maps, an HDMA squashes him; the balloon at the start has that layer before him; the night falls in steps of the palettes |
| 3 cemetery | the lift; the lightning; two scenes |
| 4 Moe's tavern | shelves and counter painted in the layers, sprites when they move |
| the bonus rounds (`bonus.s`, `bonus.py`) | in stage 4's program; the four large heads are one layer, a seat of 64 pixels each, and mode 2's offsets give each its own height; the balloons and hands are sprites |
| 5 butte (`gorge.s`) | the waterfall's colours and its held sound; the gorge and the river bank, pictures in both layers, with the arcade's dream wave |
| 6 dreamland (`gorge.s`) | a sky each of whose lines has its own place; the street's rise and fall; all grows white |
| 7 channel 6 | doors as wide as the screen, painted in the front layer while they stand; the curtain; that layer rising with the helicopter |
| 8 power plant (`power.s`) | the yard; the hole the robot breaks in the wall; the end's four pictures and the staff's names |

The attract mode's drawn screens are not run but played: `reel/` takes the project's own game apart picture by picture
(`layers.c`) and writes the copies each vertical blank makes (`reel.cpp`); `reel.s` makes them. `select.s` is the select
screen, written by hand. `picks.py` has the arcade begin a stage with each of the 20 pairs, for `fight.s` to begin with.

Not as the arcade:

- In the bonus rounds, where many sprites meet on a line (an explosion over WINNER or 4TH), parts of them are left out for some frames.
- The picture is 256 pixels wide, not 320. The camera follows the player ahead and never leaves the one behind.
- Over 17 cells on a line the console leaves some out. Which ones changes from frame to frame (`take_turns`, main.s), so with a
  crowd close together all flicker a little and nobody is missing for long.
  `--fewer-npcs` leaves out stage 1's bystanders at the fence and does not draw the woman in the restaurant (she stays, for she
  works its door; so does the kid in sunglasses, who opens the video arcade's). Six bot playthroughs up to the boss, with
  the same hits with and without them: 22.1 % of the frames were past the limit, 15.6 % without, and 53 % fewer lines of
  cells were lost. `--hold-goons` alone showed no gain over three playthroughs. Both are off by default. The faces of the
  status bars never lose theirs.
- A large new pose is there a frame or more late (at most 8 blocks of cells come in a vertical blank); an effect can
  stutter for a moment in a crowd.
- Shadows are solid black, not see-through. A player's portrait does not flash at a hit.
- What the arcade draws larger or smaller is there in up to 15 sizes (`ZOOMS`), for the frames its recordings zoom; four
  of stage 3's are not zoomed (CF:00, CF:02, A0:02, 09:02), and one's squashing in stage 6 (D1:03) is not there.
- Krustyland's boss is not widened as he is squashed, does not flash when hit and does not redden as he weakens. Who falls
  beside the cliff is there in 12 sizes. One flash, of the cups' riders, has no palette, nor has 88's.
- A few palettes of the layers that blink do not: the forest's 64, the cemetery's 66 and 81, the tavern's 82.
- `story.s` is the scene before the title card: its first shot is the street's layers with sprites, frame by frame what the
  arcade's objects do (convert.py's `story`), the rest a reel. The lamp post is in the bars' layer, and where a line would
  have more sprites than the console shows, those wholly behind others are left out (`within_limits`): 51 pixels of the
  shot are lost to it.
- The select screen's panels are 64 pixels wide, not 72, and the time left is in the player's bar (PICK).
- The ranking is the arcade's own, always: a game's score does not get into it.
- The striker and the shovel goon (types 12 and 13) come at the higher levels only (from 4; two players start at 2) and
  are not translated.
- On the boss's screen of stage 1 the part of the last lamp post that is beside the clouds is in the bars' layer, in its nearest two
  colours: a line of two clouds, the post and the bars' faces has a sprite more than the console shows.
- The coin's sound is its first second. Two names picked at nearly the same time sound together; of other voices only one does.
- The top two lines are black for a frame when the words of a seat's bar change. Now and then a picture is shown twice (Speed, below).

## The cartridge

8 MB, the most an SA-1 can take, and some 14 KB of them are free. The SA-1 shows 7 of its 8 blocks of a megabyte at once (`pool.py`):

| block | where a program sees it | what is in it |
|---|---|---|
| 0 | C0-CF, stage 1 | stage 1's own |
| 1 to 3 | 20-3F, 80-BF, in halves of banks | what all stages share |
| 4 to 6 | D0-FF | the same |
| 7 | C0-CF, or the stage's own place | what stages 5 to 8 share |

Stage N's program is the first 32 KB of block N less one, which is the console's bank 0 while the stage runs: the next stage
begins with a write to the SA-1's bank registers and a jump. What makes eight stages fit:

- *Each sprite cell once* (`cells.py`, `pool.py`), whatever frames, characters and stages it is in. A frame is a list of
  their numbers, in runs.
- *Each cell packed by itself*: 64 words in 16 groups of 4, a byte for a group's pattern, then the bytes it needs. The
  unpacker is unrolled, a routine a pattern. A frame's pens are in the order that packs best, one order for each of the
  arcade's palettes (`PENS`); a frame shown in another palette gets that one's colours in its own's order (a `PAIR`, `sprites.s`).
- *All else packed in groups* (`pack.cpp`, `unpack.s`), a group for a scene, a picture or a sound set, unpacked by the SA-1 to
  the cartridge's RAM behind the title card. The sound images are packed over the one before them.
- *The attract mode's screens* packed the same way, 795 KB instead of 2,415.

By stage the groups take 113, 69, 170, 217 (the bonus rounds' among them), 124, 98, 118 and 185 KB; the sounds of all take 2,615 KB.

A new frame's cells are unpacked to the cartridge's RAM by the SA-1 while the console draws, and the vertical blank copies
them from there, 256 bytes a time, 8 blocks of 4 cells at most. A frame of more blocks comes in two parts: the object shows its
old frame until the first is there, and the rest takes the old one's place in the blank that shows the new (`first_half`,
`other_half`). Without the room for both it is shown without its rest for a frame: before that was so, 1,500 to 2,100 frames of
a game of stage 8 had the boss cut off, now 55 to 127.

## The sound

The SPC700 has 64 KB and 8 voices, the arcade an FM chip and 1.25 MB of samples. `sound/` turns one into the other:

- The songs are kept as notes on up to 8 voices, with instruments that stay in audio RAM: the FM patches recorded from the
  project's own YM2151 (an attack and a loop), and the K053260's samples trimmed. `capture.c` logs what the arcade's sound
  program writes to its chips, `convert_sound.py` makes the notes and instruments of it.
- The short tunes (boss beaten, stage over, closing scene, continue, game over) and all effects are recordings of that
  sound board, compressed (BRR), handed over while they play: 13,000 samples a second for the tunes, 10,000 for the effects.
- `driver.py` holds the SPC700's program (`spc700.py` assembles it). It takes 48 bytes at a time into three rings of two halves:
  the music's, and one each for the arcade's PCM and FM effect. The console serves first the ring with nothing in hand.
- 978 notes of the stage's song and 511 of the boss's go to one side of the FM chip only, which the reference emulation leaves
  out: they are played here, at their side.

- A scene has its set of sounds, loaded with it (`sound_scenes`); instruments that only a later song of the scene needs take the
  others' room when it begins (stage 7's boss). The notes are packed (`sound/notes.c`) and unpacked as they are played. One song, 8000, is a
  recording.
- The waterfall of stage 5, a sound the arcade holds and moves nearer and further, is a loop with that sound's levels.
- The next notes are unpacked in the time a frame leaves (`notes_ahead`), for a piece of 48 bytes takes a sixth of a frame.
- Songs that need more than 8 voices leave notes out: stage 2's street 1,171 of 6,223, the end's 239 of 3,653.

Against the arcade's recording stage 1's songs keep within some 2 dB up to 4 kHz; above 5.8 kHz they are 9 to 12 dB weaker.

### The arcade's own music (MSU-1)

`--msu1` makes a cartridge that plays the music from files beside it, for an MSU-1: `simpsons_msu1.sfc`, an empty
`simpsons_msu1.msu` and 41 files `simpsons_msu1-N.pcm` (343 MB; N is the arcade's sound command). `sound/msu.py` takes them down from
the arcade's sound program, in stereo at 44,100 Hz, each alone. A song goes round where the arcade's does: the round's length is when
its notes begin again. Two bosses' songs get faster and faster; 8D does so for 5 minutes, and is that long. The effects stay the
console's. Without the chip, or a tune's file, the cartridge plays its own music. The one without the option is the same as ever.

It has run in mednafen's snes_faust alone, with the SA-1 beside it. Not every flash cartridge has both chips at once. The files are the
game's music: they stay in `build/`.

## What the console allows

The arcade shows 320 x 224 pixels, the console 256 x 224: the port shows 256 of them, not a squeezed picture.

| | arcade | console | here |
|---|---|---|---|
| layers | 2 and a fixed one, 4 bits | 2 of 4 bits and 1 of 2 (mode 1) | the same two; the third kept for the status bars |
| layer palettes | 4 a layer | 8 for both | they fit exactly |
| sprite palettes | up to 7 seen at once in stages 1, 2, 4, 6, 8 | 8 | given out as they are needed |
| sprites a line | no such limit reached | 34 tiles of 8 pixels, some 17 cells of 16 | past it at the worst places |
| sprites at once | | 128 | past it at the worst places |
| sprite zoom | yes | no | frames scaled beforehand |

Stage 1's street has 601 tiles in one layer and 798 in the other. 512 kept a layer are enough, with at most 17 new ones a column;
stage 5's front layer, with 2,733, has 640 of the 1,024.

A 16 x 16 cell of the arcade's sprites on the 256 pixels shown, over frames of the scenarios (median / 90 % / most):

| scenario | cells | cells on the fullest line |
|---|---|---|
| two_players | 84 / 111 / 129 | 15 / 20 / 25 |
| stage1 | 109 / 159 / 178 | 20 / 29 / 34 |
| stage2 | 68 / 130 / 143 | 14 / 21 / 25 |
| stage4 | 96 / 161 / 205 | 17 / 26 / 39 |
| stage6 | 66 / 98 / 138 | 15 / 21 / 46 |
| stage8 | 76 / 93 / 118 | 18 / 27 / 32 |

So the arcade's sprite lists cannot be shown as they are. The converter draws a frame's sprites together and cuts them
again (30 of Homer's and Bart's frames took 250 cells instead of 319). 33 objects share 29 blocks of 4 cells of the video RAM;
an object whose new frame does not fit in what a vertical blank copies keeps the one it has until the next.

## What the arcade's program would cost here

An estimate, made before any of the program was translated (the next section has what one enemy really takes). `study/speed.py` runs the original over nine playthroughs and prices every
instruction it executes in the 65816's clocks (`study/cost_model.py`), as parts of a 60th of a second. Median / 95 %:

| script | instructions | mechanical | tuned | tuned over 1 | game | status bars | sprite list | palette |
|---|---|---|---|---|---|---|---|---|
| stage1 | 8875 / 9927 | 1.13 / 1.28 | 0.91 / 1.01 | 7 % | 0.41 / 0.50 | 0.21 / 0.21 | 0.21 / 0.51 | 0.08 / 0.10 |
| stage2 | 9064 / 10233 | 1.15 / 1.34 | 0.92 / 1.08 | 27 % | 0.37 / 0.48 | 0.21 / 0.21 | 0.21 / 0.41 | 0.08 / 0.10 |
| stage3 | 9361 / 10302 | 1.20 / 1.34 | 0.95 / 1.05 | 21 % | 0.47 / 0.54 | 0.21 / 0.21 | 0.19 / 0.24 | 0.08 / 0.10 |
| stage4 | 8475 / 9976 | 1.06 / 1.28 | 0.86 / 1.01 | 6 % | 0.36 / 0.51 | 0.21 / 0.21 | 0.19 / 0.24 | 0.08 / 0.10 |
| stage5 | 7970 / 9011 | 0.99 / 1.14 | 0.80 / 0.91 | 0 % | 0.35 / 0.43 | 0.21 / 0.21 | 0.16 / 0.22 | 0.08 / 0.10 |
| stage6 | 8003 / 12037 | 0.99 / 1.70 | 0.80 / 1.28 | 19 % | 0.33 / 0.74 | 0.21 / 0.21 | 0.22 / 0.33 | 0.08 / 0.10 |
| stage7 | 8492 / 10070 | 1.07 / 1.33 | 0.86 / 1.03 | 8 % | 0.38 / 0.48 | 0.21 / 0.21 | 0.18 / 0.30 | 0.09 / 0.12 |
| stage8 | 8197 / 9315 | 1.02 / 1.20 | 0.83 / 0.95 | 2 % | 0.36 / 0.43 | 0.21 / 0.21 | 0.17 / 0.25 | 0.08 / 0.10 |
| two_players | 9077 / 10096 | 1.15 / 1.30 | 0.92 / 1.03 | 11 % | 0.44 / 0.52 | 0.21 / 0.21 | 0.19 / 0.25 | 0.08 / 0.10 |
| all | 8619 / 10190 | 1.09 / 1.33 | 0.87 / 1.05 | 11 % | 0.38 / 0.52 | 0.21 / 0.21 | 0.19 / 0.37 | 0.08 / 0.10 |

- *mechanical*: instruction by instruction, the arcade's memory kept as it is (high byte first). *Tuned*: words in the
  console's order, half the reloads and mode changes: hand-written code, or a translator that optimises well.
- The last four columns are the tuned cost's parts. Frames that load a stage (up to some 20 frames of work) are counted.
- 70,561 frames: the last 8,000 of each script's play, the bosses in them (all of `two_players` from frame 2430).

**Checked** with five routines written by hand (`study/kernels.s`), timed in mednafen on the arcade's own RAM: together
0.96 of the tuned price, one by one 0.79 to 1.23. They are 565 instructions of a frame's 8,600, so take the totals as
good to some 20 %. Not timed on a real console.

What a frame would then hold, with the display written for this console:

| | typical | heavy | |
|---|---|---|---|
| game, tuned | 0.38 | 0.52 | the table's |
| palette effects | 0.08 | 0.10 | the table's |
| status bars | 0 | 0 | the arcade draws them again every frame; here only what changes |
| depth sort | 0.05 | 0.05 | its first half measured, 0.025 |
| sprite list | 0.21 | 0.33 | 80 and 128 cells at 895 clocks, `main.s`'s loop measured |
| copies in the vertical blank | 0.14 | 0.14 | all of it: the most they can take |
| together | 0.86 | 1.14 | |

So the game fits at 60 frames a second in a typical frame, with little to spare, and the heaviest would slow down until
the sprite loop and the hit tests are faster. The mechanical translation, some 1.25 times the tuned for game and palette,
gives 0.98 and 1.30: too slow alone. Stage 6's end is the worst (its game part 0.74 at 95 %).

    python ports/snes/study/speed.py            # the table, under a minute
    python ports/snes/study/kernels.py ...      # the hand-written routines (its docstring)

## The translator

`translate/` turns the 053248's code into 65816 code, a routine at a time, from lists each with its bank: `players.txt` (the
players, their second sprites and the collisions), `enemies_N.txt`, `scenery_N.txt`, `stage_N.txt` and `own_N.txt`, what stage N has of
goons, scenery, scenes and what it alone has (without a number, stage 1's). Where the code leads to some that is not
translated the program stops with a red screen, the arcade's place in `TRAPPED`.

- `translate.py`: the arcade's RAM keeps its layout and its high byte first; which registers and flags are read later is
  followed through the whole list, so that only what is used is kept. A form it does not know is reported, not guessed.
- `by_hand.s`, `enemies.s`, `players.s`, `own_N.s`, `stage_N.s`: what is written by hand: `floor_cell_at`, the hottest; `animate_enemy`, whose
  steps give this console's frames; the loop over the enemies.
- `capture.py`, `make.py`, `check.c`: the check. The original's RAM and registers before and after a call are captured,
  the translated routine runs on the first in a small 65816 emulator, and the results are compared.

      python ports/snes/translate/capture.py      # some minutes, gigabytes in build/
      python ports/snes/translate/make.py         # translates and checks stage 1 (SNES_STAGE=N: another)

The captures are the project's own playthroughs, `tests/controls/simpsons2p`:

| stage | captures | calls compared |
|---|---|---|
| 1, with the players and the collisions in all stages | 114 | 144,298 |
| 2 | 18 | 27,085 |
| 3 | 14 | 32,191 |
| 4, with the bonus rounds | 17 | 33,173 |
| 5 | 14 | 22,559 |
| 6 | 14 | 25,456 |
| 7 | 15 | 34,534 |
| 8 | 14 | 34,223 |

All give the same as the arcade's but those `make.py`'s KNOWN counts, a few captures a stage, each with its reason: what the console draws by itself
(palettes, pictures, what clears the screen), animations that are not here, reads of a table's address. The check fails if their number
changes. The compare leaves out the dead stack, the scratch bytes check.c names, what the palette's
effects count with, and enemies that read tables of a bank not here. **What it does not show**: what is drawn, which
is compared by eye with the arcade's pictures; and what the playthroughs do not run.

- `play.c`: runs a whole cartridge without a picture, over a hundred times faster than the console, with buttons pressed
  at random, and stops at a crash, at code not translated or in a vertical blank that takes too long:

      cc -O2 -I ports/snes -o build/snes/play ports/snes/play.c
      build/snes/play build/snes/simpsons.sfc build/snes/simpsons.lbl 150000 1    # frames, seed

  With `BOT=FILE` in the environment the players go for the goons instead, and `FILE` gets what they press (for `--pads`).
  It goes on to the next stage's program if that one's `.lbl` is beside the first.

With the bot, 99 lives, Bart and Homer: eight games from stage 1 on, seven of which got over stage 2 too (the other lost), and eight each of the
stages 3 to 8, to the stage's end and on into the next (stage 8's through the staff's names to the attract mode). None stopped. One of 24 later ones did, on the bomb of a goon
of stage 4, which was not translated: it is now.

**Speed.** In those games the console's part of a frame takes 167,000 to 213,000 clocks on average, of the 295,000 of the
picture; the SA-1's 77,000 to 106,000. Fewer than 2 % of the
frames go past in stages 3, 4, 5, 7 and 8, 2 to 6 % in stages 1 and 6, 8 % in stage 2: then a picture is shown twice. A voice can lose its ring's
next half, some 90 ms, in a frame that is late already.

## What is left

1. A run on a console.
2. What Not as the arcade lists.
