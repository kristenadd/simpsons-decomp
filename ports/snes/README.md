# The Super Nintendo port

The attract mode, the select screen with all four characters, and stage 1, whole, for two players: the title card, the opening, the street with its goons and scenery, the boss, the closing
scene, continue and game over, with music and effects. The other stages and the bonus rounds are not here: after the closing
scene the attract mode begins again. The players, the enemies, the scenery, the boss and the scenes are the arcade's own code,
translated to the 65816; it runs on an SA-1, the coprocessor in the cartridge, while the console draws. It is made from the
2 players World version (`simpsons2p`). It has run in an emulator (mednafen's snes_faust) and in `play.c`, not on a console.

    python tools/extract_assets.py --set simpsons2p --version-of assets
    python ports/snes/build.py              # build/snes/simpsons.sfc
    python ports/snes/build.py --demo       # straight to the stage, Bart and Homer, with its pads scripted (demo.inc)
    python ports/snes/build.py --picked=03  # straight to the stage: 1P Marge, 2P Lisa (0 Marge, 1 Homer, 2 Bart, 3 Lisa, 4 nobody)
    python ports/snes/build.py --pads=FILE  # from the select screen on, with FILE's pads (as demo.inc's)
    python ports/snes/build.py --quick      # main.s and fight.s alone are new; the rest as the last build left it
    python ports/snes/build.py --quick --sound  # and the sound converted again
    python ports/snes/build.py --tune       # the music alone, no effects
    python ports/snes/build.py --meter      # the screen goes dark on the line where a frame's work ends
    python ports/snes/build.py --fewer-npcs # without the stage's passers-by: fewer sprites go missing (simpsons_fewer_npcs.sfc)
    python ports/snes/build.py --hold-goons # an experiment: with 2 goons on the screen (=N: N) the others wait beside it

It needs cc65 (`ca65`, `ld65`), the ROM sets in `rom/` and the project built (`build/bin/kref`). The cartridge holds game data, so it stays in `build/`.

## What runs

- The attract mode, round and round: the opening with the family, a game that plays itself (Bart and Homer, demo.inc's
  pads), the title, the ranking. Start shows the title's PRESS START, and start again the select screen.
- The select screen: 1P begins on Marge, 2P on the next one free, or on Lisa if alone; left and right change, any button (or start) takes.
  The other can come in with start until the first has gone on. After 10 seconds the character shown is taken.
- How it began: Smithers comes out of the jewelry store, the diamond flies into Maggie's mouth, he carries her off. Any
  button goes on to the title card.
- The stage's phases in the arcade's order: title card, opening, play, stage over, exit, closing scene.
- Pad 1 is 1P and pad 2 is 2P, whoever they took. Y or X attacks, B or A jumps, Start joins or continues; before that, left
  and right change the character of a seat with nobody in it.
- Stage 1's goons where the stage's own list puts them, with the camera held until enough are beaten; the doors, street
  lamps, police car, fire station's shutter, bystanders, food and weapons; the wrestler, with his stage lights and clouds.
- The status bars: faces, vitality, lives, points and credits, "PUSH START" and the continue's countdown.
- GAME OVER in the arcade's letters, over the game that plays itself (which has effects and no music, as the arcade's) and
  when the players are out, with the street going dark. It is in the bars' layer; an HDMA gives its two colours, line by
  line, the arcade's glow.
- The game's own maps, tiles, palettes, floor map, animations with their times, damage and vitality.
- The stage's and the boss's songs, the short tunes and the effects (below).

`fight.s` runs the arcade's routines in its order each frame, on the SA-1, with the arcade's RAM in the cartridge's. `main.s`
draws what they leave: the camera, the layers, the sprites, the bars. `sound.s` hands the sound over.

The attract mode's drawn screens are not run but played: `reel/` takes the project's own game apart picture by picture
(`layers.c`) and writes the copies each vertical blank makes (`reel.cpp`); `reel.s` makes them. `select.s` is the select
screen, written by hand. `picks.py` has the arcade begin the stage with each of the 20 pairs, for `fight.s` to begin with.

Not as the arcade:

- `story.s` is the scene before the title card: its first shot is the street's layers with sprites, frame by frame what the
  arcade's objects do (convert.py's `story`), the rest a reel. The lamp post is in the bars' layer, and where a line would
  have more sprites than the console shows, those wholly behind others are left out (`within_limits`): 51 pixels of the
  shot are lost to it. A large new pose can be there a few frames late, and the shadows are black, not see-through.
- The select screen's panels are 64 pixels wide, not 72, and the time left is in the player's bar (PICK).
- The ranking is the arcade's own, always: a game's score does not get into it. PRESS START does not show the credits.
- The picture is 256 pixels wide, not 320. The camera follows the player ahead and never leaves the one behind.
- Shadows are solid, and a player's portrait does not flash at a hit.
- Over 17 cells on a line the console leaves some out: with five goons close together, slivers of them go missing.
  `--fewer-npcs` leaves out the bystanders at the fence and does not draw the woman in the restaurant (she stays, for she
  works its door; so does the kid in sunglasses, who opens the video arcade's). Six bot playthroughs up to the boss, with
  the same hits with and without them: 22.1 % of the frames were past the limit, 15.6 % without, and 53 % fewer lines of
  cells were lost. `--hold-goons` alone showed no gain over three playthroughs (17.9 % against 19.4 %, as many lines
  lost); with both flags, 11.5 % of the frames and 22 % fewer lines than `--fewer-npcs` alone, which may be chance, for the
  fights go differently. Both are off by default.
- The parked police car and the garage's shutter are in the layers, not sprites. Sprites of who stands behind the car go
  behind its layer, and the shutter is in the front layer, so that it hides the firefighters until it has risen.
- In a frame where the goon holds a player, the goon alone is taken from the goon's sprites; the player is drawn apart.
- The striker and the shovel goon (types 12 and 13) come at the higher levels only (from 4; two players start at 2) and
  are not translated.
- The credits are fixed at the start of a game: there is no coin slot.
- Now and then a picture is shown twice (Speed, below).

## The sound

The SPC700 has 64 KB and 8 voices, the arcade an FM chip and 1.25 MB of samples. `sound/` turns one into the other:

- The two songs are kept as notes on up to 8 voices, with instruments that stay in audio RAM: the FM patches recorded from the
  project's own YM2151 (an attack and a loop), and the K053260's samples trimmed. `capture.c` logs what the arcade's sound
  program writes to its chips, `convert_sound.py` makes the notes and instruments of it.
- The short tunes (boss beaten, stage over, closing scene, continue, game over) and all effects are recordings of that
  sound board, compressed (BRR), handed over while they play: 13,000 samples a second for the tunes, 10,000 for the effects.
- `driver.py` holds the SPC700's program (`spc700.py` assembles it). It takes 48 bytes at a time into three rings of two halves:
  the music's, and one each for the arcade's PCM and FM effect. The console serves first the ring with nothing in hand.
- 978 notes of the stage's song and 511 of the boss's go to one side of the FM chip only, which the reference emulation leaves
  out: they are played here, at their side.

Against the arcade's recording the songs keep within some 2 dB up to 4 kHz; above 5.8 kHz they are 9 to 12 dB weaker.

## What the console allows

The arcade shows 320 x 224 pixels, the console 256 x 224: the port shows 256 of them, not a squeezed picture.

| | arcade | console | here |
|---|---|---|---|
| layers | 2 and a fixed one, 4 bits | 2 of 4 bits and 1 of 2 (mode 1) | the same two; the third kept for the status bars |
| layer palettes | 4 a layer | 8 for both | they fit exactly |
| sprite palettes | up to 7 seen at once in stages 1, 2, 4, 6, 8 | 8 | they fit |
| sprites a line | no such limit reached | 34 tiles of 8 pixels, some 17 cells of 16 | past it at the worst places |
| sprites at once | | 128 | past it at the worst places |
| sprite zoom | yes | no | frames scaled beforehand, not done |

Stage 1's street has 601 tiles in one layer and 798 in the other. 512 kept a layer are enough, with at most 17 new ones a column.
Stage 5's layer B has 2,733 and has not been tried. This scene uses little of the processor: with two players the work of a
frame was over by line 25 of the picture (`--meter`); with the goon, by line 50 in the middle case; with one
goon to fight, by line 97; with the stage's goons, by line 111 in the middle case, 159 in 95 % and 210 at most, of 224
(4,427 frames, in mednafen).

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
again (30 of Homer's and Bart's frames took 250 cells instead of 319). Homer has 251 frames, 20 cells at most, Bart 282
and 16, the goon 230 and 19, the fat one 175 and 31, the fireman 59 and 27; with them the cartridge is 2 MB. Eighteen objects
share 32 blocks of 4 cells of the video RAM; at most 8 blocks are copied in a vertical blank, and an object whose frame does
not fit in it keeps the one it has until the next. The fullest scenes will still need fewer enemies at
once, or flicker.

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

`translate/` turns the 053248's code into 65816 code, a routine at a time from two lists, each with its bank:
`players.txt`, the players, their second sprites and the collisions (197 routines, 3,466 instructions, all that they can
reach), and `enemies.txt`, stage 1's goons, the stage's list and the moves enemies share (448 routines, 4,906
instructions). From the enemies' 599
places lead to code that is not translated, and the program stops there with a red screen, the arcade's place in `TRAPPED`.

- `translate.py`: the arcade's RAM keeps its layout and its high byte first; which registers and flags are read later is
  followed through the whole list, so that only what is used is kept. A form it does not know is reported, not guessed.
- `by_hand.s`, `enemies.s`, `players.s`: what is written by hand: `floor_cell_at`, the hottest; `animate_enemy`, whose
  steps give this console's frames; the loop over the enemies.
- `capture.py`, `make.py`, `check.c`: the check. The original's RAM and registers before and after a call are captured,
  the translated routine runs on the first in a small 65816 emulator, and the results are compared.

      python ports/snes/translate/capture.py      # some 90 seconds, 1.8 GB in build/
      python ports/snes/translate/make.py         # translates and checks, some 15 seconds

| routine | calls compared | the same |
|---|---|---|
| `player_run_all`, the four players' update | 21,212 | 21,212 |
| `check_collisions` | 20,375 | 20,375 |
| `players_update_second_sprites` | 12,806 | 12,806 |
| `spawn_stage_objects`, every stage's | 12,741 | 12,741 |
| a goon's update | 4,124 | 4,124 |
| a fireman's missile | 1,501 | 1,501 |
| the camera's hold (an event) | 14 | 14 |
| `move_objects` | 1,005 | 1,005 |
| `share_out_attackers` | 794 | 794 |
| `story_stage_1_end`, the closing scene | 801 | 801 |
| `animate_enemy`, the goons', the players' and the second sprites' | 15,401 | 15,376; 13 are animations not here, 12 do not borrow an object's sprites (`make.py`, KNOWN) |
| moves the goons seldom take, each alone, as any enemy calls it | 3,987 | 3,954, the other 33 stop at code not translated |

The players' and collisions' rows are fourteen playthroughs; the seven of stages 2 to 8 were kept out until the
translator passed the others. The compare leaves out the dead stack, the scratch bytes check.c names, what the palette's
effects count with, and enemies that read tables of a bank not here. **What it does not show**: what is drawn, which
is compared by eye with the arcade's pictures; and what the playthroughs do not run: with one goon, 5,149 of the 7,177
instructions the players' unit was then (not counted again since). Of 30 one-bit changes made on purpose then to
constants in code that runs, 24 were caught.

- `play.c`: runs a whole cartridge without a picture, over a hundred times faster than the console, with buttons pressed
  at random, and stops at a crash, at code not translated or in a vertical blank that takes too long:

      cc -O2 -I ports/snes -o build/snes/play ports/snes/play.c
      build/snes/play build/snes/simpsons.sfc build/snes/simpsons.lbl 150000 1    # frames, seed

  It found a goon's move no playthrough had (after 13,000 frames). With `BOT=FILE` in the environment the players go
  for the goons instead, and `FILE` gets what they press (`demo.inc` is one). This cartridge has run 3.4 million frames at
  random and 75,600 of the bot's (14 seeds) without a stop.

**Speed.** With the SA-1 the console's part of a frame takes 198,000 clocks on average over the scripted playthrough of the whole
stage, of the 295,000 of the picture; the SA-1's takes 58,000. 38 of its 8,400 frames go past, so a picture is shown twice. Eighteen runs of random play, 9,000 to 20,000
frames each, had no stop.

With the characters to choose: the bot and random pads have played each of the 20 pairs to the boss, 7,000 frames each, and the
bot 15,000, without a stop; in 19 of the 20 it beat the boss, in the other it lost. Where a frame is late already
(both players, the boss, three sounds at once) a voice can lose its ring's next half, some 90 ms.
A goon's update takes about 9,800 clocks on average and 22,700 at most, 2.8 % and 6.5 % of a frame. The
estimate gave 8,089 tuned and 11,200 mechanical, so the translator is some 1.2 times the tuned price: better than
mechanical, not yet what the table above counts on. `move_objects`, all 32 objects, takes 39,400 (11 %): worth writing by hand.

## What is left

1. The other seven stages and the bonus rounds, character by character: their enemies, bosses and scenes
   through the translator, their maps and frames through the converter.
2. Size: the cartridge has the 8 MB an SA-1 can take. Stage 1 fills most of the first 4; the attract mode has 2.7 of the others,
   Marge's and Lisa's frames and voices most of the rest. The other stages need compression, or a shorter attract mode.
3. The other stages' songs, each with its instruments loaded with the stage.
4. A run on a console.
