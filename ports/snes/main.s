; Name:        main.s
; Description: the Super Nintendo port: the attract mode (reel.s), the select screen (select.s), how it began (story.s) and
;              stage 1, from its title card to the balloon that takes Maggie away
;
; What is the game's: the maps, tiles, palettes, floor and animations (convert.py's docstring); everything that moves is
; the 053248's own code, translated (fight.s). What is written here in place of the arcade's routines: the scroll, the
; sprite list, the status bars and the scenes' order.
;
; The cartridge has 8 MB, and a program like this for each stage (BLOCKS_CD). Stage 1's has the attract mode, the select
; screen and the story too, and is there when the console goes on; the players go from one to the next with 'leave'.
;
; The arcade shows 304 pixels across and this 256: the camera keeps the players nearer to each other.
;
; A frame: the main loop reads the pads, moves and draws into RAM, and sets frame_ready; the NMI copies what it left
; to the video RAM (the new frames' cells, at most 4 KB, and a column a layer, some 1.2 KB) and shows it.
;
; The sprites' 512 tiles are 32 blocks of 4 cells of 16 x 16, the first two the faces of the status bars. An object keeps
; the blocks its frame needs, wherever they are; a new frame's are copied in the vertical blank that first shows it, as
; many as fit in one, the rest wait. The SA-1 has brought its cells together in RAM (GATHERED) while this CPU draws.
;
; The stages from the third on have several scenes and are told what each is: scenes.s.
;
; The layers: the first is the arcade's B, in front; the second its A; the third, of 4 colours, the status bars. What hangs
; over the street at its end, too large for sprites (the boss's lights, the balloon), is in a map of its own that the
; first layer shows above the wall's top, where it has nothing: an HDMA gives it its place.

.p816
.smart -
.include "data.inc"

LAYER_B_MAP   = $6000       ; video RAM, in words: the tiles of B, in front, are at 0000, A's at 2000 (convert.py's
LAYER_A_MAP   = $6800       ; LAYER_TILES)
SPRITE_TILES  = $4000
PICTURES = STAGE = 5 || STAGE = 6 || STAGE = 7 || STAGE = 8       ; (their ends are gorge.s's; stage 8's, power.s's)
LATER = STAGE > 2               ; (what they have in place of these is a scene's record, scenes.s)
.if LATER
HANGING_SLOT  = 0
.elseif STAGE = 2
SCENE_COLUMNS = 272
CAMERA_LAST   = 1903            ; the arcade's 1871 and the 32 that this screen is narrower on its left
HANGING_SLOT  = 0
.else
SCENE_COLUMNS = 224
CAMERA_LAST   = 1391        ; the camera's last x: the arcade's 1359 and the 32 that this screen is narrower on its left
.endif
SCREEN_AHEAD  = 33          ; the columns past the camera's own that have to be there
HANG_MAP      = $7000       ; what hangs over the street, a map of 32 x 32,
HUD_MAP       = $7400       ; the status bars', the same,
HUD_TILES     = $7000       ; and their tiles, from the 256th on (7800)
HANG_TILES    = 16 * HANGING_SLOT
WALL_TOP      = 96          ; the first layer has nothing above it on the street's last screen
CAMERA_LOW    = 31          ; and its lowest y, the arcade's
SIDE          = 16          ; how near to the screen's sides a player may go
; what is drawn: every object of the arcade's lists (fight.s's OBJECTS)
SLOTS         = 33
FACES         = 2           ; the blocks the status bars' faces have
SHADOWS       = 1           ; and the shadows after them,
SHADOW_KINDS  = 3
SLOT_BLOCKS   = 16          ; the most blocks an object's frame takes (Krusty's helicopter: 63 cells)
; from a slot (twice its number, in A) to the place of its blocks' tiles
.macro SLOT_PLACE
    asl
    asl
    asl
    asl
.endmacro
BLOCKS        = 32          ; of the sprites' tiles, 4 cells each
POSE_BLOCKS = 4                 ; as many as the time for the map of stage 2's boss takes (park.s)
BLOCKS_A_FRAME = 8          ; how many the vertical blank has the time to copy,
BLOCKS_WITH_COLUMN = 5      ; and with a column of the street
HUD_Y         = 4           ; the status bars' first line
FACES_OAM     = 4 * 8       ; the sprites' list, the faces' part
SHUTTER_ROWS  = 16
CAR_REACH     = 80          ; how far from its middle an object goes, at most
SHUTTER_BOTTOM = 144        ; where the fire station's shutter ends on the street, closed
; what the SA-1 is asked for
JOB_FRAME     = 1
JOB_START     = 2
JOB_GATHER    = 3
JOB_REEL      = 4
JOB_UNPACK    = 5
JOB_TURNS     = 6
; The cartridge's blocks of a megabyte (pool.py): a stage's program is the first 32 KB of its own, which is at 00-1F and again at
; C0-CF; the blocks 1 to 3 are at 20-3F and 80-BF for all of them, and 4 to 6 at D0-FF. 2220 and 2222 say so: 80 and a block
; changes what is at 00-1F too
; and the stage's block, its number less one. Whoever has one of 4 to 6 sees the last in that one's other place (pool.py's seen)
.define BLOCKS_CD(stage) ($0080 | (stage) - 1 | $0400 + $0300 * ((stage) = 5))
.define BLOCKS_EF(stage) ($0605 + $0002 * ((stage) = 6) + $0100 * ((stage) = 7))    ; (stage 8's own block is the last)
; what the players take along from one stage's program to the next, in the console's RAM, and in the SA-1's for start_fight:
CARRY         = $7FFF00         ; words by seat: the character, or NOBODY,
CARRY_LIVES   = 4               ; its lives,
CARRY_VITALITY = 8
CARRY_POINTS  = 12              ; BCD
CARRY_CREDITS = 16              ; and the credits left
CARRY_BONUS   = 18              ; which bonus round stage 4's program is to play, or 0 (bonus.s)
CARRY_BYTES   = 20
CARRY_KEPT    = 20              ; CREDITS_KEPT: the credits are for stage 1's program too
CREDITS_KEPT  = $C01D
SELECT_BUTTON = $2000
COIN_SOUND    = $0240
SECOND_SOUND  = $0105
MOST_CREDITS  = 9
; CONTINUE? and its seconds: build.py's piece, where the street begins; its pictures, a byte a cell, and a picture as the map has it
BIG_MAPS      = $7EFC00
BIG_BUFFER    = $7EFED0
BIG_TILES_BYTES = 16 * (256 - BIG_TILE)
BIG_WIDTH     = 26
BIG_MAPS_BYTES = 3 * BIG_WIDTH + 10 * 64
BIG_OUTLINE   = $03A0           ; its two colours,
BIG_LETTER    = $719F
BIG_WORD_AT   = HUD_MAP + 32 * 6 + 3        ; and where they are
BIG_DIGITS_AT = HUD_MAP + 32 * 14 + 8
CARRIED       = $3770           ; (not 0: there is something)
FULL_VITALITY = $28
NOBODY        = 4               ; an empty seat's character
TITLE_SOUND   = 162         ; the title card's frame with its second sound

.zeropage
frame_ready:    .res 2
frame_count:    .res 2
camera_x:       .res 2
camera_y:       .res 2
next_column:    .res 2      ; the first column of the map not in the video RAM
column_job:     .res 2      ; the column the NMI copies, or FFFF
pointer:        .res 4
source:         .res 4
work:           .res 2
work_2:         .res 2
oam_at:         .res 2
sort_last:      .res 2
post_on:        .res 2      ; the last lamp post's upper part is in the bars' layer
post_seen:      .res 2
post_top:       .res 2
post_at:        .res 2      ; its first place in oam, or FFFF
behind_car:     .res 2      ; the object's first place in oam if it is behind the police car, or FFFF
car_left:       .res 2      ; where a cell begins to touch the car, on the screen
car_top:        .res 2
drawn:          .res 2
high_bits:      .res 2
pads:           .res 4
frame_at:       .res 4      ; a frame of convert.py's
budget:         .res 2      ; the blocks that can still be copied this frame
skipped:        .res 2      ; the first object whose new frame has to wait, or FFFF
cells_turn:     .res 2      ; the object looked at first
free_count:     .res 2
queued:         .res 2      ; the bytes of cells_queue in use
oam_last:       .res 2      ; the end of the last frame's sprites
draw_x:         .res 2
draw_y:         .res 2
tile_base:      .res 2
draw_attributes: .res 2
; sprites.s's
draw_count:     .res 2          ; the frames drawn, for slot_used
frame_palettes: .res 2
remap:          .res 6          ; the palettes a frame's cells have by their number in it, when they are more than one
remap_from:     .res 2
draw_corner:    .res 2          ; the frame's left and top on the screen, as oam has them
draw_wide:      .res 2          ; from its left to its last cell's
cells_left:     .res 2
block_at:       .res 2
late_end:       .res 2      ; where the blocks that come a frame later begin (slot_tiles), or FFFF
late_from:      .res 2      ; the queue's entries of those
layers_shown:   .res 1      ; what the console shows (212C), and a byte of nothing
                .res 1
gathers:        .res 2      ; the bytes of GATHERS in use: the new frames' cells to gather
gather_to:      .res 2      ; where the next frame's go, in 'gathered'
gather_bank:    .res 2      ; the SA-1's 'gathered', or this CPU's
gathering:      .res 2      ; the SA-1 is at it
turns_asked:    .res 2      ; this frame's turns_begin has been
turning:        .res 2      ; the SA-1 is at the turns
text_at:        .res 2
camera_x_low:   .res 2      ; (and its x: stage 5)
camera_y_low:   .res 2      ; the camera's y in 256ths, in the closing scene
palette_job:    .res 2      ; the colours the NMI copies: their place in this bank, or 0,
palette_to:     .res 2      ; and the first of the 256
hang_loaded:    .res 2      ; which of the two is in the video RAM, or on its way: 1 the lights, 2 the balloon
hang_left:      .res 2      ; the bytes still to come
hang_from:      .res 2      ; where the next are
hang_to:        .res 2
hang_shown:     .res 2      ; the lines the HDMA gives it, or 0
shutter_open:   .res 2      ; the shutter's rows that are open
shutter_seen:   .res 2
shutter_job:    .res 2      ; the row the NMI copies, or FFFF
hud_dirty:      .res 2
light_level:    .res 2      ; what the colours of the layers lose while the light is off,
light_layers:   .res 2      ; and the layers it is off on (2131)
copied:         .res 2      ; (the NMI's)
title_at:       .res 2
faces_shown:    .res 2
faces_of:       .res 4      ; the seats' characters whose faces are in the video RAM
seat_colours:   .res 4
demo_at:        .res 2
demo_time:      .res 2
over_on:        .res 2      ; GAME OVER is on the screen:
over_step:      .res 2      ; where its glow is, 4 bytes a step,
over_wait:      .res 2      ; and the frames until the next
fade_job:       .res 2      ; the NMI: 1 reads the layers' and the sprites' colours to 'faded', 2 writes them

.bss
big_shown:      .res 2      ; the seconds on the screen, + 1, or 0 (2 in over_on: no glow, but CONTINUE?'s colours)
big_step:       .res 2      ; 1 the word is there; from 2 on it goes
big_to:         .res 2      ; rows for the NMI: the video RAM's place,
big_from:       .res 2      ; where they are, how far apart, their bytes
big_bank:       .res 2
big_apart:      .res 2
big_bytes:      .res 2
coin_read:      .res 4      ; the NMI: the pads' select on the last frame, and down for two
coin_down:      .res 2
coin_count:     .res 2      ; the coins that fell, for take_coins
coin_fell:      .res 2      ; one was taken
.ifdef DEMO
script_down:    .res 2
.endif
; the objects drawn, an entry (2 bytes) each
slot_frame:     .res 2 * SLOTS      ; the frame its cells in the video RAM are of
slot_frame_bank: .res 2 * SLOTS
slot_blocks:    .res 2 * SLOTS      ; how many blocks it has,
slot_tiles:     .res 2 * SLOT_BLOCKS * SLOTS ; and their first tiles
; a frame of more blocks than one vertical blank copies: its first come while the object still shows the one
; before; the rest take that one's place in the vertical blank that shows it
half_tiles:     .res 2 * BLOCKS_A_FRAME     ; the first tiles of those that came (as if after slot_tiles)
half_slot:      .res 2      ; whose it is, FFFF none,
half_frame:     .res 4      ; the frame, its bank,
half_came:      .res 2      ; how many blocks came, how many are still to come
half_left:      .res 2
half_source:    .res 4      ; and from where
slot_order:     .res 2 * SLOTS      ; the objects, the nearest to the screen first
free_blocks:    .res 2 * BLOCKS     ; the first tiles of those free
; what the NMI copies: the video RAM's place, the cartridge's (address, bank), bytes
cells_queue:    .res 8 * 2 * (BLOCKS_A_FRAME + SLOT_BLOCKS) + 8
hud_map:        .res 64 * 6         ; the status bars' rows of the map
hang_table:     .res 16             ; the HDMA's: how the first layer scrolls, down the screen,
hang_maps:      .res 8              ; and its map
over_table:     .res 22             ; the HDMA's: palette 3's first two colours, the credits' and below them GAME OVER's
wait_code:      .res 16             ; wait_for_sa1, here so that it leaves the cartridge's ROM to the SA-1

; The sprites' cells are in the cartridge once each, whatever frames they are in: a frame has their numbers (convert.py's
; Cells), and those of the frames that change are brought together in RAM, as the video RAM has them, for the NMI
GATHERED = $40C000              ; in the cartridge's RAM, where the arcade's fixed program has no table (play.c looks for it), by
GATHERED_HERE = $7EC000         ; the SA-1; or in the console's. The frames one after the other, round and round: a large one's
GATHERED_BYTES = 512 * 24       ; blocks that come late are never written over by the next frame's
GATHERS = $3710                 ; in the SA-1's RAM, the frames: their numbers' place, bank, how many, and where the cells go
GATHER_BYTES = $3706            ; the bytes of those

; what unpack_gathers has in the direct page, at UNPACK_PAGE for both CPUs (cells.py's PAGE is the unpacker's own: 90-97)
UNPACK_PAGE = $3700
GATHER_FROM = $98               ; the frame's next run of numbers
GATHER_LEFT = $9C               ; its cells still to come
GATHER_TO = $9E
GATHER_NEXT = $A0
GATHER_NUMBER = $A2             ; the next cell, and how many of its run
GATHER_RUN = $A4
; from a cell's place in its block to the next's. (Unnamed labels: a named one would end the reach of a routine's own)
.macro NEXT_CELL
    clc
    adc #$0040
    bit #$0100
    beq :+
    adc #$0100
:
.endmacro

; what the two CPUs hand each other, in the cartridge's RAM. The console has it at 6000, the SA-1 at 40:0000: its code
; (fight.s) writes slot_x - ON_SA1
.segment "SHARED"
ON_SA1 = $6000
slot_x:         .res 2 * SLOTS      ; on the street
slot_y:         .res 2 * SLOTS
slot_z:         .res 2 * SLOTS      ; above the floor
slot_flip:      .res 2 * SLOTS      ; the sprite's flip, 4000 when facing left, and its priority over the layers
slot_wanted:    .res 2 * SLOTS      ; the frame the arcade's code shows, 0 none, and its bank
slot_wanted_bank: .res 2 * SLOTS
slot_shadow:    .res 2 * SLOTS      ; its shadow's kind, from 1, when it is in the air; the line of the floor under it;
slot_floor:     .res 2 * SLOTS
slot_shadow_flip: .res 2 * SLOTS    ; and its priority
slot_palette:   .res 2 * SLOTS      ; the arcade's palette all its sprites have, twice, or FFFF: their own
slot_depth:     .res 2 * SLOTS      ; how near it is, 0 not on the screen
sa1_pads:       .res 4              ; this frame's pads and camera
sa1_camera_x:   .res 2
sa1_camera_y:   .res 2
oam:            .res 544            ; the sprites' list, as the console has it
turns_end:      .res 2              ; take_turns's: the end of the sprites in it, and those that stay as they are, the faces
turns_from:     .res 2
turn_end:       .res 2
turn_step:      .res 2              ; (its low byte: how far down the list this picture's begins, in 256ths; its high one: the lines)
turn_left:      .res 256 + 16       ; how many more a line can have: the first 16, and in every other picture those at 256
bar_lines       = turn_left + 32    ; and the lines of the faces, each, from 14 above the screen on: 128 is full

.macro WIDE
    rep #$30
    .a16
    .i16
.endmacro
.macro BYTE_A
    sep #$20
    .a8
.endmacro
.macro WORD_A
    rep #$20
    .a16
.endmacro

.code
reset:
    sei
    clc
    xce
    jml f:fast
fast:
    WIDE
    ldx #$1FFF
    txs
    lda #$0000
    tcd
    BYTE_A
    phk
    plb
    lda #$80
    sta $2100               ; the screen off
    stz $4200
    stz $420C
    stz $420D               ; (the SA-1's cartridge has no fast ROM for the console)
    ; every video register to 0, twice for those written twice
    ldx #$0001
:   stz $2100,x
    stz $2100,x
    inx
    cpx #$0034
    bne :-
    lda #$80
    sta $2100
    stz $2121
    stz $2130               ; the colour maths, on the layers 2131 says: the sprites never
    lda #$E0
    sta $2132
    ; the RAM
    WORD_A
    ldx #$1DFE
:   stz $0000,x
    dex
    dex
    bpl :-
    ; the video RAM, by a DMA from a byte that is 0
    stz $2116
    BYTE_A
    lda #$80
    sta $2115
    ldx #$1809
    stx $4300
    ldx #.loword(zero)
    stx $4302
    lda #^zero
    sta $4304
    ldx #$0000
    stx $4305
    lda #$01
    sta $420B
    ; mode 1, the third layer before all; 64 x 32 maps, its own 32 x 32; 16 and 32 pixel sprites
    lda #$09
    sta $2105
    lda #(LAYER_B_MAP >> 8) | 1
    sta $2107
    lda #(LAYER_A_MAP >> 8) | 1
    sta $2108
    lda #HUD_MAP >> 8
    sta $2109
    lda #$20
    sta $210B
    lda #HUD_TILES >> 12
    sta $210C
    lda #$60 | (SPRITE_TILES >> 13)
    sta $2101
    lda #<(-HUD_Y - 1)
    sta $2112
    lda #>(-HUD_Y - 1)
    sta $2112
    ; the HDMA: 6 the first layer's map, 7 its scroll
    stz $4360
    lda #$07
    sta $4361
    ldx #hang_maps
    stx $4362
    stz $4364
    lda #$03
    sta $4370
    lda #$0D
    sta $4371
    ldx #hang_table
    stx $4372
    stz $4374
    lda #$03                    ; and 5 GAME OVER's glow, to the colours
    sta $4350
    lda #$21
    sta $4351
    ldx #over_table
    stx $4352
    stz $4354
    WIDE
    ldx #OVER_TABLE_BYTES - 2
:   lda f:over_table_start,x
    sta over_table,x
    dex
    dex
    bpl :-
    ; the SA-1: the cartridge, its RAM, and where it starts
    ldx #WAIT_CODE_BYTES - 2
:   lda f:wait_for_sa1,x
    sta wait_code,x
    dex
    dex
    bpl :-
    BYTE_A
    lda #$20
    sta $2200                   ; it waits
    ldx #BLOCKS_CD(STAGE)
    stx $2220
    ldx #BLOCKS_EF(STAGE)
    stx $2222
    stz $2224
    lda #$80
    sta $2226                   ; its RAM can be written, all of it, by both
    stz $2228
    lda #$FF
    sta $2229
    ldx #.loword(sa1_reset)
    stx $2203
    WORD_A
    ; its RAM and the SA-1's: what they hold when the console goes on is not known, and trapped_at is looked at from now on
    lda #$0000
    sta f:$400000
    ldx #$0000
    ldy #$0001
    lda #$FFFE
    phb
    mvn #$40, #$40
    plb
    ldx #$07FE
:   stz $3000,x
    dex
    dex
    bpl :-
    stz SA1_JOB
    BYTE_A
    stz $2200
    WIDE
    cli
.if STAGE = 4
    lda f:CARRY + CARRY_BONUS
    beq :+
    lda #BONUS_SOUNDS
    sta scene_number
:
.endif
    ; the credits there were, if another stage's program gave way to this one
.if STAGE = 1
    lda f:CARRY + CARRY_KEPT
    cmp #CREDITS_KEPT
    bne :+
    lda f:CARRY + CARRY_CREDITS
    sta seat_credits
:
.endif
    lda #$0000
    sta f:CARRY + CARRY_KEPT
    jsr sound_boot
    lda #$0000
    jsr unpack_group
.ifdef DEMO
    inc demo_on
    jsr demo_begin
.endif
again:
.if STAGE >= 2
    jsr players_in              ; the players come from the stage before
.if STAGE = 4
    lda f:CARRY + CARRY_BONUS
    beq :+
    jmp bonus_rounds
:
.endif
.elseif .defined(START_AT)
    ; build.py --stage=N: that stage at once, with new players
    ldx #CARRY_BYTES - 2
:   lda f:new_players,x
    sta f:CARRY,x
    dex
    dex
    bpl :-
    ldx #BLOCKS_EF(START_AT)
    lda #BLOCKS_CD(START_AT)
    jmp leave
new_players:
.ifndef START_LIVES
START_LIVES = LIVES
.endif
    .word PICKED / 10, PICKED .MOD 10, START_LIVES, START_LIVES, FULL_VITALITY, FULL_VITALITY, 0, 0, CREDITS
.ifdef START_BONUS
    .word START_BONUS           ; (build.py --bonus=N)
.else
    .word 0
.endif
.elseif .defined(PICKED)
    lda #PICKED / 10            ; build.py --picked=AB: straight to the stage with these two
    sta PICK
    lda #PICKED .MOD 10
    sta PICK + 2
.else
.ifndef DEMO
    jsr attract
.else
    lda #$0001                  ; (the select screen, with the first pad's start)
    sta start_pressed
    lda #$0003
    sta seat_credits
.endif
    jsr select_screen
    jsr story
.endif
.if LATER
    stz scene_number
    jsr scene_begin
    lda #START_GROUP            ; what all its scenes have, while the title card shows
    sta UNPACK_GROUP
    lda #JOB_UNPACK
    sta SA1_JOB
    jsr title_card
    jsr start_scene
.else
    lda #JOB_START
    sta SA1_JOB                 ; the stage from its beginning, while the title card shows
    jsr title_card
    jsr wait_code               ; (start_fight)
    jsr begin_street
.endif
street_loop:
    jsr street_frame
    lda stage_phase
.if STAGE = 8
    cmp #PHASE_DONE
.elseif PICTURES
    cmp #PHASE_ENDING + 2       ; (its end's pictures come after the closing scene)
.else
    cmp #PHASE_ENDING + 1
.endif
    bcc street_loop
.if LATER
    cmp #$00FF
    beq :+
    inc scene_number
    lda scene_number
    cmp #SCENES
    beq :+
    ; the next scene, with what the players have
    jsr players_out
    jsr players_in
    jsr screen_off
    jsr sound_leave
    jsr scene_begin
    jsr sound_boot
    stz music_part
    jsr start_scene
    bra street_loop
:
.endif
    lda stage_phase
    cmp #$00FF
    beq @over
.ifdef NEXT_STAGE
    jsr players_out             ; on to the next stage, or to the bonus round before it, which is in stage 4's program
.if STAGE = 1 || STAGE = 6
    lda #1 + (STAGE = 6)
    sta f:CARRY + CARRY_BONUS
    ldx #BLOCKS_EF(4)
    lda #BLOCKS_CD(4)
.else
    lda #$0000
    sta f:CARRY + CARRY_BONUS
    ldx #BLOCKS_EF(STAGE + 1)
    lda #BLOCKS_CD(STAGE + 1)
.endif
    jmp leave
.endif
.if STAGE = 8
    jsr staff_roll              ; the whole game is done, and the attract mode follows
    bra @away
.endif
@over:                          ; (or the last there is, done)
    jsr last_words
@away:
.if STAGE = 1
    jmp again
.else
    ldx #BLOCKS_EF(1)
    lda #BLOCKS_CD(1)
    jmp leave
.endif

.if LATER
; the scene scene_number, from its beginning
start_scene:
    .a16
    jsr screen_dark
    lda scene_number
    clc
    adc #START_GROUP + 1
    jsr unpack_group
    lda #JOB_START
    sta SA1_JOB
    jsr wait_code               ; (start_fight)
.if STAGE = 8
    lda scene_number
    bne :+
    jmp yard_begin
:
.endif
    jmp begin_street
.endif

; the players as they are, to CARRY: each seat's character, its lives, vitality and points
players_out:
    .a16
    ldx #$0002
@seat:
    lda seat_who,x
    ldy seat_state,x
    beq :+
    lda #NOBODY
:   sta f:CARRY,x
    lda seat_lives,x
    sta f:CARRY + CARRY_LIVES,x
    lda seat_kept,x
    bne :+
    lda #FULL_VITALITY
:   sta f:CARRY + CARRY_VITALITY,x
    lda seat_points,x
    sta f:CARRY + CARRY_POINTS,x
    dex
    dex
    bpl @seat
    lda seat_credits
    sta f:CARRY + CARRY_CREDITS
    rts

.if STAGE >= 2
; and from there to the SA-1
players_in:
    .a16
    lda #$0001
    sta CARRIED
    ldx #CARRY_BYTES - 2
:   lda f:CARRY,x
    sta CARRIED + 2,x
    dex
    dex
    bpl :-
    lda CARRIED + 2
    sta PICK
    lda CARRIED + 4
    sta PICK + 2
    lda f:CARRY + CARRY_CREDITS
    sta seat_credits
    rts
.endif

; to another stage's program, which begins as if the console had been switched on: A 2220's word, X 2222's
leave:
    .a16
    pha
    phx
    lda seat_credits
    sta f:CARRY + CARRY_CREDITS
    lda #CREDITS_KEPT
    sta f:CARRY + CARRY_KEPT
    sei
    BYTE_A
    stz $4200
    lda #$80
    sta $2100
    stz $420C
    WORD_A
    jsr wait_code               ; (the SA-1 has done what it was asked)
    BYTE_A
    lda #$20
    sta $2200                   ; and waits
    WORD_A
    jsr sound_leave
    ldx #LEAVE_CODE_BYTES - 2
:   lda f:leave_code,x
    sta cells_queue,x       ; (in the console's own RAM)
    dex
    dex
    bpl :-
    plx
    pla
    jmp cells_queue
leave_code:
    sta $2220
    stx $2222
    jmp ($FFFC)
    nop
LEAVE_CODE_BYTES = * - leave_code

street_frame:
    .a16
    jsr read_pads
.if STAGE = 6
    jsr bob_out
.endif
    jsr move_camera
    jsr ask_column
.if STAGE = 4 || STAGE = 7
    jsr ask_furniture
.endif
    ; the arcade's frame, on the SA-1
    lda pads
    sta sa1_pads
    lda pads + 2
    sta sa1_pads + 2
    lda camera_x
    sta sa1_camera_x
    lda camera_y
    sta sa1_camera_y
    lda #JOB_FRAME
    sta SA1_JOB
    jsr wait_and_sound
.if STAGE = 6
    jsr bob_in
.endif
.if PICTURES
    jsr ask_gorge
.endif
    jsr choose_cells
    jsr ask_faces
.if LATER
    jsr ask_row
    jsr ask_bolt
    jsr ask_late
.else
.if STAGE = 2
    jsr ask_ending
    jsr ask_boss
    jsr night
.else
    jsr ask_hanging
    jsr ask_shutter
    jsr light
.endif
.endif
    jsr draw_objects
    jsr turns_begin             ; (the SA-1 does it during what needs no sprites)
.if STAGE = 1
    jsr ask_post
.endif
    jsr big_words
    jsr status_bars
    jsr street_sound            ; and on to end_frame

; the frame is done: it is shown in the next vertical blank
end_frame:
    .a16
    lda turns_asked
    bne :+
    jsr turns_begin
:   stz turns_asked
    lda turning
    beq :+
    jsr wait_code
    stz turning
:
.ifdef METER
    BYTE_A
    lda #$05
    sta $2100               ; the screen is dark from the line where the frame's work ends
    WORD_A
.endif
    lda #$0001
    sta frame_ready
    bra frame_wait
:   jsr notes_ahead             ; the sound, while it waits
    jsr sound_pump
frame_wait:                     ; (play.c: the frame's work ends here)
    lda frame_ready
    bne :-
    rts

; the sprites that are too many on a line take turns: the SA-1 begins with it, when the cells are unpacked
turns_begin:
    .a16
    inc turns_asked
    lda gathering
    beq :+
    jsr wait_code
    stz gathering
:   lda oam_at
    cmp #4 * TURN_MOST + 1
    bcc @none
    sta turns_end
    lda SA1_JOB
    bne @none                   ; (it begins the stage meanwhile, behind the title card)
    lda faces_shown
    beq :+
    lda #FACES_OAM
:   sta turns_from
    lda #JOB_TURNS
    sta SA1_JOB
    sta turning
@none:
    rts

; ---- the scenes ----

; a DMA of 'bytes' of the cartridge to the video RAM, with the screen off
.macro COPY_TO_VIDEO place, from, bytes
    ldx #place
    stx $2116
    ldx #.loword(from)
    stx $4302
    lda #^from
    sta $4304
    ldx #bytes
    stx $4305
    lda #$01
    sta $420B
.endmacro
; the same to the colours
.macro COPY_COLOURS first, from, bytes
    lda #first
    sta $2121
    ldx #$2200
    stx $4300
    ldx #.loword(from)
    stx $4302
    lda #^from
    sta $4304
    ldx #bytes
    stx $4305
    lda #$01
    sta $420B
    ldx #$1801
    stx $4300
.endmacro

; the screen dark, without a vertical blank's work, and no HDMA
screen_dark:
    BYTE_A
    stz $4200
    lda #$80
    sta $2100
    stz $420C
    WORD_A
    rts

; the screen off, no sprites, nothing hanging, the bars' rows empty
screen_off:
    BYTE_A
    stz $4200
    lda #$80
    sta $2100
    stz $420C
    WORD_A
    jsr reel_end
    BYTE_A
    lda #$80
    sta $2115
    ldx #$1801
    stx $4300
    COPY_TO_VIDEO HUD_TILES + 8 * 256, hud_tiles, HUD_TILES_BYTES
.if LATER
    jsr scene_colours
.else
    COPY_COLOURS 0, palettes, 512
.endif
    COPY_COLOURS 0, hud_palettes, 32
    WORD_A
.if LATER
    lda #$FFFF
    sta row_job
    stz bolt_shown
    stz back_white
.endif
    stz queued
    stz late_from
    stz cells_turn
    stz oam_last
    stz palette_job
    stz hang_left
    stz hang_loaded
    stz hang_shown
    stz shutter_open
    stz shutter_seen
    stz faces_shown
    stz over_on
    stz post_on
    stz post_seen
    stz fade_job
    stz light_level
    stz light_layers
    lda #$FFFF
    sta shutter_job
    sta column_job
    sta late_end
    sta half_slot
    ldx #64 * 6 - 2
    lda #HUD_BLANK
:   sta hud_map,x
    dex
    dex
    bpl :-
    ; the third layer's map
    ldx #HUD_MAP
    stx $2116
    ldx #$0400
    lda #HUD_BLANK
:   sta $2118
    dex
    bne :-
    ; every block free, every object in its place in the order
    ldx #$0000
:   txa
    clc
    adc #2 * (FACES + SHADOWS)
    lsr
    and #$001E                  ; two blocks a row of 16 tiles, and the row after
    asl
    asl
    asl
    asl
    sta work
    txa
    eor #2 * (FACES + SHADOWS)
    and #$0002
    asl
    asl
    ora work
    sta free_blocks,x
    inx
    inx
    cpx #2 * (BLOCKS - FACES - SHADOWS)
    bne :-
    lda #BLOCKS - FACES - SHADOWS
    sta free_count
    ldx #2 * SLOTS - 2
:   txa
    sta slot_order,x
    stz slot_frame,x
    stz slot_frame_bank,x
    stz slot_blocks,x
    dex
    dex
    bpl :-
    ; every sprite below the screen
    ldx #$01FE
    lda #$F0F0
:   sta oam,x
    dex
    dex
    bpl :-
    rts

screen_on:
    .a16
    BYTE_A
    lda $4210
    lda #$81
    sta $4200                   ; the NMI and the pads' reading
    WORD_A
    rts

; text of the table 'texts' at X, on the third layer's map: its place, then tiles + 1, 0 the end. With the screen off
write_text:
    .a16
    lda f:texts,x
    sta $2116
    inx
    inx
:   lda f:texts,x
    and #$00FF
    beq :+
    clc
    adc #$20FF            ; (tile 256 is the first letter's; before all)
    sta $2118
    inx
    bra :-
:   rts

; the stage's title card: the television, what the arcade's two objects do in front of it frame by frame (title_steps)
title_card:
    .a16
    jsr screen_off
.if STAGE = 4 || STAGE = 7
    lda #$FFFF
    sta patch_job               ; (nothing for the vertical blank yet)
.endif
.if STAGE = 8
    jsr gorge_begin             ; (the front layer's map)
.endif
    BYTE_A
    COPY_TO_VIDEO 0, title_tiles, title_tiles_size
    COPY_TO_VIDEO LAYER_B_MAP, title_map, 2048
    COPY_COLOURS 16, title_palettes, TITLE_PALETTES_BYTES
    WORD_A
    lda #.loword(title_colours)
    ldx #^title_colours
    jsr palettes_begin
    stz camera_x
    stz camera_y
.if STAGE = 2
    stz ending_shown
    stz balloon_on
    stz park_side
    lda #(LAYER_B_MAP >> 8) | 1
    sta park_map
.endif
.if LATER
    ldx #TEXT_TITLE_0
    jsr write_text
    ldx #TEXT_TITLE_1
    jsr write_text
.if TITLES > 2
    ldx #TEXT_TITLE_2
    jsr write_text
.endif
.else
    ldx #TEXT_STAGE
    jsr write_text
    ldx #TEXT_PLACE
    jsr write_text
.endif
    BYTE_A
    lda #$15
    sta $212C                   ; (the second layer: none)
.if STAGE >= 2
    sta layers_shown
.endif
    WORD_A
    jsr clear_slots
    stz title_at
    stz music_part              ; (no song of the stage's yet)
    lda #SOUND_SILENCE
    jsr play_sound
    lda #SOUND_START
    jsr play_sound
    jsr screen_on
@frame:
    jsr read_pads
    ldx title_at                ; (it can't be cut short, as the arcade's)
    ; the two objects' frames and places
    txa
    asl
    asl
    asl
    asl                         ; 16 bytes a frame
    tax
    ldy #$0000
:   lda f:title_steps,x
    sta slot_wanted,y
    sta slot_depth,y
    lda f:title_steps + 2,x
    sta slot_wanted_bank,y
    lda f:title_steps + 4,x
    sta slot_x,y
    lda f:title_steps + 6,x
    sta slot_y,y
    lda f:title_steps + 2,x
    and #$FF00                  ; (its place between the layers)
    sta slot_flip,y
    lda #$FFFF
    sta slot_palette,y          ; (each frame: the SA-1 begins the stage meanwhile, and clears it)
    txa
    clc
    adc #$0008
    tax
    iny
    iny
    cpy #$0004
    bne :-
    jsr choose_cells
    jsr draw_objects
    lda title_at
    cmp #TITLE_SOUND
    bne :+
    lda #SOUND_OPENING
    jsr play_sound
:   jsr sound_frame
    jsr end_frame
    inc title_at
    lda title_at
    cmp #TITLE_STEPS
    bne @frame
@done:
    rts

clear_slots:
    .a16
    ldx #2 * SLOTS - 2
:   stz slot_wanted,x
    stz slot_depth,x
    stz slot_z,x
    lda #$FFFF
    sta slot_palette,x
    dex
    dex
    bpl :-
.if STAGE = 2
    stz boss_pose
    stz balloon_pose
.endif
    rts

; the street as the camera first sees it
begin_street:
    .a16
    jsr screen_off
.if STAGE = 8
    BYTE_A
    lda #$20                    ; (the yard's layers have their tiles together)
    sta $210B
    WORD_A
.endif
    jsr street_layers
    jsr big_begin
.if STAGE = 2
    jsr park_begin
.endif
.if LATER
    jsr scene_street
.else
    lda #.loword(street_colours)
    ldx #^street_colours
    jsr palettes_begin
.endif
    ; the status bars as they are at first
    ldx #64 * 4 - 2
:   lda f:hud_start,x
    sta hud_map,x
    dex
    dex
    bpl :-
    jsr load_faces
    inc faces_shown
    lda attract_on
    beq :+
    jsr show_over               ; (over the attract's game)
    stz over_on                 ; (its glow not yet: in the middle of a screen its table would be read from where the last round left it)
    jsr copy_cells
    inc over_on
:   BYTE_A
    lda #$17
    sta $212C
.if STAGE >= 2
    sta layers_shown
.endif
    WORD_A
    jmp screen_on

; the street's layers where its camera begins, with the screen off
street_layers:
    .a16
    stz next_column
:   lda next_column
    sta column_job
    jsr copy_column
    inc next_column
.if LATER
    lda SC_START
    lsr
    lsr
    lsr
    clc
    adc #SCREEN_AHEAD + 1
    cmp next_column
.else
    lda next_column
    cmp #START_CAMERA / 8 + SCREEN_AHEAD + 1
.endif
    bne :-
    lda #$FFFF
    sta column_job
    ; the layers' empty parts of the title's map are written over by the columns that come
.if LATER
    lda SC_START
    sta camera_x
    lda SC_HEIGHT
    sta camera_y
.else
    lda #START_CAMERA
    sta camera_x
    lda #START_HEIGHT
    sta camera_y
.endif
    stz camera_y_low
    rts

; the stage is done: what it says, for some seconds or until start
last_words:
    .a16
    lda stage_phase
    cmp #$00FF
    beq game_over
    jsr screen_off
    ldx #TEXT_CLEAR
    jsr write_text              ; (its tune is the arcade's own)
    BYTE_A
    lda #$04
    sta $212C
.if STAGE >= 2
    sta layers_shown
.endif
    WORD_A
    jsr screen_on
    lda #420
    sta title_at
:   jsr word_frame
    beq @done
    lda title_at
    cmp #240
    bcs :-
    lda pads
    ora pads + 2
    and #$1000
    beq :-
@done:
    rts

word_frame:
    .a16
    jsr read_pads
    jsr sound_frame
    jsr end_frame
    dec title_at
    rts

; the game is over: the street stays as it is and grows dark behind the arcade's words, without the bars
OVER_FRAMES = 384
FADES = 8                       ; each takes 2 of 31 off, 16 frames apart
game_over:
    .a16
    lda #SONG_OVER
    jsr play_sound
    stz post_on                 ; (the bars' rows are emptied)
    lda #4                      ; the frames' cells still on their way
    sta title_at
:   jsr choose_cells
    jsr draw_objects
    jsr word_frame
    bne :-
:   jsr big_words               ; (CONTINUE? goes)
    lda over_on
    beq :+
    jsr word_frame
    bra :-
:   ldx #64 * 6 - 2
    lda #HUD_BLANK
:   sta hud_map,x
    dex
    dex
    bpl :-
    inc hud_dirty
    ldx #FACES_OAM - 2
    lda #$F0F0
:   sta oam,x
    dex
    dex
    bpl :-
    jsr show_over
    lda #$0001
    sta fade_job
    lda #OVER_FRAMES
    sta title_at
@frame:
    jsr word_frame
    beq @done
    lda #OVER_FRAMES - 6
    sec
    sbc title_at
    bmi @frame
    bit #$000F
    bne @lit
    cmp #16 * FADES
    bcs @lit
    jsr fade
@lit:
    lda title_at
    cmp #OVER_FRAMES - 180
    bcs @frame
    lda pads
    ora pads + 2
    and #$1000
    beq @frame
@done:
    rts

; the arcade's step to the dark: 2 off each part of a colour that has them
faded = $7E2000                 ; the colours from the 17th on
FADED_BYTES = 480
fade:
    .a16
    ldx #FADED_BYTES - 2
@colour:
    lda f:faded,x
    and #$7FFF                  ; (the console's last bit is anything)
    sta work
    and #$001F
    cmp #$0002
    bcc :+
    dec work
    dec work
:   lda work
    and #$03E0
    cmp #$0040
    bcc :+
    lda work
    sbc #$0040
    sta work
:   lda work
    cmp #$0800
    bcc :+
    sbc #$0800
:   sta f:faded,x
    dex
    dex
    bpl @colour
    lda #$0002
    sta fade_job
    rts

; GAME OVER, the arcade's own letters, in the third layer: its three rows with the next frame's cells, and its glow
show_over:
    .a16
    ldx #$0000
    ldy #$0000
:   lda f:over_rows,x
    sta cells_queue,y
    inx
    inx
    iny
    iny
    cpy #24
    bne :-
    sty queued
    stz late_from
    stz over_step
    lda #OVER_STEP
    sta over_wait
    inc over_on
    rts
over_rows:
.repeat 3, row
    .word OVER_PLACE + 32 * row, .loword(over_map) + 2 * OVER_WIDTH * row, ^over_map, 2 * OVER_WIDTH
.endrepeat
OVER_STEP = 5                   ; frames

; CONTINUE?'s tiles to the video RAM, its pictures to where they stay. With the screen off
big_begin:
    .a16
    lda #BIG_GROUP
    jsr unpack_group
    lda #$1801
    sta $4300
    BYTE_A
    lda #$80                    ; (the street's columns go down)
    sta $2115
    COPY_TO_VIDEO HUD_TILES + 8 * (256 + BIG_TILE), BIG_TO, BIG_TILES_BYTES
    WORD_A
    ldx #BIG_MAPS_BYTES - 2
:   lda f:BIG_TO + BIG_TILES_BYTES,x
    sta f:BIG_MAPS,x
    dex
    dex
    bpl :-
    stz big_shown
    stz big_step
    rts

; nobody plays: CONTINUE? and the seconds left (fight.s's big_count), a step a frame when the NMI has no cells to copy
big_words:
    .a16
    lda attract_on
    bne @done
    lda big_step
    cmp #$0002
    bcs @goes
    lda big_count
    beq @ends
    cmp big_shown
    beq @done
    lda queued
    ora late_from
    bne @done
    lda over_on
    bne @here
    ; its colours, from before its first line on
    lda #BIG_OUTLINE
    ldx #BIG_LETTER
    jsr big_colours
    BYTE_A
    lda #HUD_Y + 44
    sta over_table + 5
    WORD_A
    lda #$0002
    sta over_on
@done:
    rts
@here:
    lda big_step
    bne @seconds
    inc big_step
    jmp big_word
@seconds:
    lda big_count
    sta big_shown
    jsr big_digits
    lda #SECOND_SOUND
    jmp play_sound

@ends:
    lda over_on
    cmp #$0002
    bne @done
@goes:
    lda queued
    ora late_from
    bne @done
    lda big_step
    inc big_step
    cmp #$0002
    bcs :+
    ldx #$0002
    stx big_step
    stz big_shown
    jmp big_blank
:   bne :+
    lda f:hud_palettes + 2 * 13 ; the bars' colours on every line,
    ldx hud_palettes + 2 * 14
    jmp big_colours
:   cmp #$0004                  ; for a screen, then no more
    bcc @done
    stz big_step
    stz over_on
    BYTE_A
    lda #HUD_Y + 60
    sta over_table + 5
    WORD_A
    rts

; the HDMA's colours below the bars: A, X, and the bars' above
big_colours:
    .a16
    sta over_table + 13
    stx over_table + 18
    lda f:hud_palettes + 2 * 13
    sta over_table + 3
    lda f:hud_palettes + 2 * 14
    sta over_table + 8
    rts

big_word:
    .a16
    ldx #$0000
    txy
    lda #3 * BIG_WIDTH
    jsr big_cells
    lda #BIG_WORD_AT
    sta big_to
    lda #2 * BIG_WIDTH
    sta big_bytes
    sta big_apart
    ldx #$0003
    bra big_rows_here

; the seconds A - 1, two digits
big_digits:
    .a16
    dec a
    stz big_from                ; (the tens)
:   cmp #10
    bcc :+
    sbc #10
    inc big_from
    bra :-
:   ldy #2 * 8
    jsr big_digit
    lda big_from
    bne :+
    lda #$FFFF                  ; (none)
:   ldy #$0000
    jsr big_digit
    lda #BIG_DIGITS_AT
    sta big_to
    lda #2 * 16
    sta big_bytes
    sta big_apart
    ldx #$0008
big_rows_here:
    lda #.loword(BIG_BUFFER)
    sta big_from
    lda #^BIG_BUFFER
    sta big_bank
    ; falls through

; X rows for the next vertical blank
big_rows:
    .a16
    stx work
    ldy queued
@row:
    lda big_to
    sta cells_queue,y
    clc
    adc #32
    sta big_to
    lda big_from
    sta cells_queue + 2,y
    clc
    adc big_apart
    sta big_from
    lda big_bank
    sta cells_queue + 4,y
    lda big_bytes
    sta cells_queue + 6,y
    tya
    clc
    adc #$0008
    tay
    dec work
    bne @row
    sty queued
    rts

big_blank:
    .a16
    lda #^big_nothing
    sta big_bank
    stz big_apart
    lda #.loword(big_nothing)
    sta big_from
    lda #BIG_WORD_AT
    sta big_to
    lda #2 * BIG_WIDTH
    sta big_bytes
    ldx #$0003
    jsr big_rows
    lda #BIG_DIGITS_AT
    sta big_to
    lda #2 * 16
    sta big_bytes
    ldx #$0008
    bra big_rows
big_nothing:
.repeat BIG_WIDTH
    .word HUD_BLANK
.endrepeat

; the digit A (FFFF none), 8 rows of 8 cells, to the buffer's place Y
big_digit:
    .a16
    ldx #$0008
    stx drawn
    cmp #$FFFF
    bne :+
    lda #$0000
    dec drawn                   ; (7: nothing but blanks)
:   xba
    lsr
    lsr
    clc
    adc #3 * BIG_WIDTH
    tax
    lda #$0008
    sta work_2
@row:
    lda drawn
    lsr
    lda #$0008
    bcs @none
    jsr big_cells
@next:
    tya
    clc
    adc #2 * 8
    tay
    dec work_2
    bne @row
    rts
@none:
    sta work
    phx
    tyx
:   lda #HUD_BLANK
    sta f:BIG_BUFFER,x
    inx
    inx
    dec work
    bne :-
    txy
    plx
    bra @next

; A cells of the pictures from X on, as the map has them, to the buffer from Y on
big_cells:
    .a16
    sta work
@cell:
    lda f:BIG_MAPS,x
    and #$00FF
    beq :+
    ora #$2D00
    bra :++
:   lda #HUD_BLANK
:   phx
    tyx
    sta f:BIG_BUFFER,x
    plx
    inx
    iny
    iny
    dec work
    bne @cell
    rts
; lines, twice the colour's number, the colour
over_table_start:
    .byte 1, 13, 13
    .word 0
    .byte HUD_Y + 60, 14, 14
    .word 0
    .byte 1, 13, 13
    .word 0
    .byte 1, 14, 14
    .word 0
    .byte 0, 0
OVER_TABLE_BYTES = * - over_table_start
.assert OVER_TABLE_BYTES = 22, error, "over_table"

; ---- the pads ----

read_pads:
    .a16
    .i16
    lda demo_on
    beq @real
    ; frames, pad 1, pad 2; 0 frames: stay at the end
    dec demo_time
    bne :+
    lda demo_at
    clc
    adc #6
    tax
    lda f:demo_script,x
    beq @stay
    stx demo_at
    sta demo_time
    bra :+
@stay:
    lda #$0001
    sta demo_time
:   ldx demo_at
    lda f:demo_script + 2,x
    sta pads
    lda f:demo_script + 4,x
    sta pads + 2
.ifdef DEMO
    ; (its select is a coin too)
    ora pads
    and #SELECT_BUTTON
    pha
    eor script_down
    and 1,s
    beq :+
    inc coin_count
:   pla
    sta script_down
.endif
    bra take_coins
@real:
    BYTE_A
:   lda $4212
    lsr
    bcs :-                  ; the console still reads them
    WORD_A
    lda $4218
    sta pads
    lda $421A
    sta pads + 2
    ; falls through

; a coin that fell: a credit more, and its sound. X and Y stay
take_coins:
    .a16
    lda coin_count
    beq @none
    dec coin_count
    lda seat_credits
    cmp #MOST_CREDITS
    bcs @none
    inc seat_credits
    lda #$0001
    sta coin_fell
    phx
    phy
    lda #COIN_SOUND
    jsr play_sound
    ply
    plx
@none:
    rts

demo_begin:
    .a16
    stz demo_at
    lda f:demo_script
    sta demo_time
    rts

; ---- the camera ----

; it follows the player ahead, never back, and never leaves the one behind; it waits while the arcade holds the scroll
; (too many goons, or a wave to beat). Only in the play: it stands still in the opening and at the end, but for what the
; closing scene asks
move_camera:                    ; (a player's slot: 4 times its character)
    lda stage_phase
    cmp #PHASE_PLAY
    beq @plays
.if STAGE = 8
    ; wherever the actors have it go, both ways: the opening, the robot's coming, the closing scene
    cmp #PHASE_ENDING + 2
    bcs :+
    lda camera_push_x
    clc
    adc camera_x_low
    sta camera_x_low
    xba
    and #$00FF
    cmp #$0080
    bcc :++
    ora #$FF00
    bra :++
:   rts
:   clc
    adc camera_x
    cmp #32
    bcs :+
    lda #32
:   cmp SC_LAST
    bcc :+
    lda SC_LAST
:   sta camera_x
    lda camera_x_low
    and #$00FF
    sta camera_x_low
    ; up the screen is less, and no less than the street's top
    lda camera_y_low
    sec
    sbc camera_push
    bpl :+
    lda #$0000
:   sta camera_y_low
    xba
    and #$00FF
    cmp scene_low
    bcc :+
    lda scene_low
:   sta camera_y
    rts
.elseif STAGE = 5 || STAGE = 7
    cmp #PHASE_ENDING
    bne :+
    ; to the river and the waterfall behind it; to the helicopter
    lda camera_push_x
    clc
    adc camera_x_low
    sta camera_x_low
    xba
    and #$00FF
    beq :++
    clc
    adc camera_x
    cmp #CLOSING_LAST
    bcc :+++
    lda #CLOSING_LAST
    bra :+++
:   rts
:   lda camera_x
:   sta camera_x
    lda camera_x_low
    and #$00FF
    sta camera_x_low
    lda camera_push             ; (up the screen is less)
    eor #$FFFF
    inc a
    clc
    adc camera_y_low
    sta camera_y_low
    xba
    and #$00FF
    cmp scene_low
    bcc :+
    lda scene_low
:   sta camera_y
    rts
.elseif STAGE >= 2
    rts                         ; (it stays: the end's pictures are layers of their own, park.s)
.endif
    cmp #PHASE_ENDING
    bne :+
    lda camera_push             ; (up the screen is less)
    eor #$FFFF
    inc a
    clc
    adc camera_y_low
    bpl :++
    stz camera_y_low
    stz camera_y
:   rts
:   sta camera_y_low
    xba
    and #$00FF
    cmp #CAMERA_LOW + 1
    bcs :--
    sta camera_y
    rts
@plays:
    lda camera_y
    xba
    sta camera_y_low
    ; only those who play count
    lda seat_who
    asl
    asl
    tay
    lda seat_who + 2
    asl
    asl
    tax
    lda seat_state
    beq :+
    txy
:   lda seat_state + 2
    beq :+
    tyx
:
    lda $3000 + $A7             ; (the arcade's page, in the SA-1's own RAM)
    and #$00FF
    bne @height
    lda slot_x,x
    cmp slot_x,y
    bcs :+
    lda slot_x,y
:   sec
    sbc #144
    bmi @height
.if LATER
    cmp scene_last
    bcc :+
    lda scene_last
.else
    cmp #CAMERA_LAST + 1
    bcc :+
    lda #CAMERA_LAST
.endif
:   sta work                ; where it would be
    lda slot_x,x
    cmp slot_x,y
    bcc :+
    lda slot_x,y
:   sec
    sbc #SIDE
    cmp work
    bcs :+
    sta work
:   lda work
    cmp camera_x
    beq @height
    bcc @height
    lda camera_x
    clc
    adc #4                  ; at most 4 pixels a frame, so that a column a frame is enough
    cmp work
    bcc :+
    lda work
:   sta camera_x
@height:
    lda slot_y,x            ; the lower player's: neither goes under the screen
    cmp slot_y,y
    bcs :+
    lda slot_y,y
:   sec
    sbc #208
    bpl :+
    lda #$0000
:
.if LATER
    cmp scene_low
    bcc :+
    lda scene_low
.else
    cmp #CAMERA_LOW + 1
    bcc :+
    lda #CAMERA_LOW
.endif
:   cmp camera_y
    beq @done
    bcc @higher
    inc camera_y
    rts
@higher:
    dec camera_y
@done:
    rts

; the map's next column when the camera comes near it
ask_column:
    lda #$FFFF
    sta column_job
    lda camera_x
    lsr
    lsr
    lsr
    clc
    adc #SCREEN_AHEAD
    cmp next_column
    bcc @done
    lda next_column
.if LATER
    cmp SC_COLUMNS
.else
    cmp #SCENE_COLUMNS
.endif
    bcs @done
    sta column_job
    inc next_column
@done:
    rts

; ---- the sprites ----

; the blocks for the frames that change, and their cells in the NMI's queue: from cells_turn on, those that still fit in
; this vertical blank. The first that does not is the first looked at in the next frame
choose_cells:
    lda #$FFFF
    sta late_end
    stz gathers
    lda #^GATHERED
    ldx SA1_JOB
    beq :+
    lda #^GATHERED_HERE         ; (it begins the stage meanwhile, behind the title card)
:   sta gather_bank
    ; the blocks of a large frame that did not fit in the last vertical blank come first
    ldy #$0000
    ldx late_from
    beq @all_came
:   lda cells_queue,x
    sta cells_queue,y
    inx
    inx
    iny
    iny
    cpx queued
    bcc :-
    stz late_from
@all_came:
    sty queued
    ldx half_slot
    bmi :+
    jsr other_half
:   lda queued
    lsr
    lsr
    lsr
    lsr
    sta work
    lda #BLOCKS_A_FRAME
.if STAGE = 4
    ldx patch_job
    bpl @with
.endif
    ldx column_job
    bmi :+
@with:
    lda #BLOCKS_WITH_COLUMN
:   sec
    sbc work
    bcs :+
    lda #$0000
:   sta budget
.if STAGE = 2
    lda boss_left_tiles
    bne :+
    lda boss_pose
    beq :+
    cmp boss_map_shown
    beq :+
    lda budget
    sec
    sbc #POSE_BLOCKS
    bcs :++
    lda #$0000
    bra :++
:   lda budget
:   sta budget
.endif
    lda #$FFFF
    sta skipped
    lda #SLOTS
    sta work
    ldx cells_turn
@slot:
    lda slot_wanted,x
    cmp slot_frame,x
    bne @changed
    lda slot_wanted_bank,x
    cmp slot_frame_bank,x
    bne @changed
@next:
    inx
    inx
    cpx #2 * SLOTS
    bne :+
    ldx #$0000
:   dec work
    bne @slot
    lda skipped
    bpl :+
    lda #$0000
:   sta cells_turn
    jmp gather
@changed:
    lda slot_wanted,x
    bne :+
    jsr give_back               ; it has gone
    stz slot_frame,x
    bra @next
:   sta frame_at
    lda slot_wanted_bank,x
    sta frame_at + 2
    ldy #$0004
    lda [frame_at],y
    and #$00FF
    sta work_2                  ; the blocks it needs
    cmp budget
    beq :+
    bcc :+
    cmp #BLOCKS_A_FRAME + 1     ; one that never fits: what is over comes a frame later
    bcc @wait
    lda budget
    cmp #BLOCKS_A_FRAME
    bne @wait
:   lda free_count
    clc
    adc slot_blocks,x
    cmp work_2
    bcs @there_is
@wait:
    lda skipped
    bpl @next
    stx skipped
    bra @next
@there_is:
    lda budget
    cmp work_2
    bcc @halves
@at_once:
    jsr give_back
    lda frame_at
    sta slot_frame,x
    lda frame_at + 2
    sta slot_frame_bank,x
    lda work_2
    sta slot_blocks,x
    beq @next                   ; an empty frame
    lda budget
    sec
    sbc work_2
    bcs :+
    lda #16 * BLOCKS_A_FRAME
    sta late_from
    txa
    SLOT_PLACE
    clc
    adc #2 * BLOCKS_A_FRAME
    sta late_end
    lda #$0000
:   sta budget
    phx
    jsr ask_gather
    txa
    SLOT_PLACE
    sta block_at
    jsr queue_blocks
    plx
    jmp @next
@halves:
    lda free_count
    cmp #BLOCKS_A_FRAME
    bcc :+
    lda #BLOCKS_A_FRAME
:   sta half_came
    lda work_2
    sec
    sbc half_came
    sta half_left
    cmp #BLOCKS_A_FRAME + 1
    bcs @at_once                ; (no room for both)
    jsr first_half
    jmp @next

; work_2 free blocks for the cells at 'source': their first tiles to slot_tiles + block_at, their copies to the queue
queue_blocks:
    .a16
    .i16
@block:
    dec free_count
    lda free_count
    asl
    tay
    lda free_blocks,y
    ldx block_at
    sta slot_tiles,x
    inx
    inx
    stx block_at
    asl
    asl
    asl
    asl                         ; 16 words a tile
    clc
    adc #SPRITE_TILES
    ldx queued
    sta cells_queue,x
    adc #$0100                  ; the row of tiles below
    sta cells_queue + 8,x
    lda source
    sta cells_queue + 2,x
    clc
    adc #$0100
    sta cells_queue + 10,x
    adc #$0100
    sta source
    lda source + 2
    sta cells_queue + 4,x
    sta cells_queue + 12,x
    lda #$0100
    sta cells_queue + 6,x
    sta cells_queue + 14,x
    txa
    clc
    adc #$0010
    sta queued
    dec work_2
    bne @block
    rts

; the object X's frame frame_at, work_2 blocks: the first half_came
first_half:
    .a16
    .i16
    stx half_slot
    lda frame_at
    sta half_frame
    lda frame_at + 2
    sta half_frame + 2
    jsr ask_gather
    lda half_came
    sta work_2
    phx
    lda #half_tiles - slot_tiles
    sta block_at
    jsr queue_blocks
    plx
    lda source
    sta half_source
    lda source + 2
    sta half_source + 2
    stz budget
    rts

; and the rest, of the object X: it shows the frame from now on
other_half:
    .a16
    .i16
    jsr give_back
    lda half_frame
    sta slot_frame,x
    lda half_frame + 2
    sta slot_frame_bank,x
    lda half_left
    sta work_2
    clc
    adc half_came
    sta slot_blocks,x
    lda half_source
    sta source
    lda half_source + 2
    sta source + 2
    txa
    SLOT_PLACE
    tax
    ldy #$0000
:   lda half_tiles,y
    sta slot_tiles,x
    inx
    inx
    iny
    iny
    dec half_came
    bne :-
    stx block_at
    jsr queue_blocks
    lda #$FFFF
    sta half_slot
    rts

; the cells of the frame frame_at, work_2 blocks, for the next place in 'gathered': source, that place
ask_gather:
    .a16
    .i16
    phx
    lda work_2
    xba
    asl                         ; 512 bytes a block
    sta source
    clc
    adc gather_to
    cmp #GATHERED_BYTES + 1     ; (a frame's are one after the other)
    bcc :+
    stz gather_to
:   ldx gathers
    lda [frame_at]
    sta GATHERS,x
    ldy #$0002
    lda [frame_at],y
    sta GATHERS + 2,x
    ldy #$0004
    lda [frame_at],y
    xba
    and #$00FF
    sta GATHERS + 4,x
    lda gather_to
    clc
    adc #.loword(GATHERED)
    sta GATHERS + 6,x
    tay
    txa
    clc
    adc #$0008
    sta gathers
    lda gather_to
    clc
    adc source
    sta gather_to
    sty source
    lda gather_bank
    sta source + 2
    plx
    rts

; the cells asked for: the SA-1 brings them together while this CPU draws (end_frame waits for it), or when it is busy this
; CPU does, by a DMA to its own RAM. That is before any HDMA is on: the title card
gather:
    .a16
    ldx gathers
    beq @none
    lda gather_bank
    cmp #^GATHERED
    bne @here
    stx GATHER_BYTES
    lda #JOB_GATHER
    sta SA1_JOB
    sta gathering
@none:
    rts
@here:
    stx GATHER_BYTES            ; (the SA-1 begins the stage, and has no use for the page)
    phb
    phd
    BYTE_A
    lda #^GATHERED_HERE
    pha
    plb
    WORD_A
    jsr unpack_gathers
    pld
    plb
    rts

; the frames of GATHERS unpacked, to the data bank's RAM. For both CPUs: by the SA-1, or this one when it is busy
unpack_gathers:
    .a16
    .i16
    lda #UNPACK_PAGE
    tcd
    lda #$0000
@frame:
    sta <GATHER_NEXT
    tax
    lda f:GATHERS,x
    sta <GATHER_FROM
    lda f:GATHERS + 2,x
    sta <GATHER_FROM + 2
    lda f:GATHERS + 4,x
    sta <GATHER_LEFT
    lda f:GATHERS + 6,x
    sta <GATHER_TO
@run:
    lda [GATHER_FROM]
    sta <GATHER_NUMBER
    inc <GATHER_FROM
    inc <GATHER_FROM
    lda [GATHER_FROM]
    and #$00FF
    sta <GATHER_RUN
    inc <GATHER_FROM
@cell:
    ldx <GATHER_TO
    lda <GATHER_NUMBER
    inc <GATHER_NUMBER
    jsl CELL_UNPACK
    lda <GATHER_TO
    NEXT_CELL
    sta <GATHER_TO
    dec <GATHER_LEFT
    beq @done
    dec <GATHER_RUN
    bne @cell
    bra @run
@done:
    lda <GATHER_NEXT
    clc
    adc #$0008
    cmp f:GATHER_BYTES
    bne @frame
    rts

; the object X's blocks to the free ones
give_back:
    ldy slot_blocks,x
    beq @none
    phx
    phy
    txa
    SLOT_PLACE
    tax
    lda free_count
    asl
    tay
:   lda slot_tiles,x
    sta free_blocks,y
    inx
    inx
    iny
    iny
    lda 1,s
    dec a
    sta 1,s
    bne :-
    tya
    lsr
    sta free_count
    ply
    plx
    stz slot_blocks,x
@none:
    rts

draw_objects:
    inc draw_count
    ; the ninth bits of the sprites' places
    ldx #$001E
:   stz oam + $200,x
    dex
    dex
    bpl :-
    ; the nearest to the screen first, for the console draws the first on top. The order is the last frame's, so few
    ; change places; the objects that are not there (0) come last
    ldy slot_order
    lda slot_depth,y
    sta sort_last
    ldx #$0002
@sort:
    ldy slot_order,x
    lda slot_depth,y
    cmp sort_last
    beq @next
    bcs @out                    ; nearer than the one before it
    sta sort_last
@next:
    inx
    inx
    cpx #2 * SLOTS
    bne @sort
    bra @sorted
@out:
    sty work
    stx work_2
@move:
    ldy slot_order - 2,x
    cmp slot_depth,y
    bcc @here
    beq @here
    pha
    tya
    sta slot_order,x
    pla
    dex
    dex
    bne @move
@here:
    lda work
    sta slot_order,x
    ldx work_2                  ; (the last there is the one that was before it)
    bra @next
@sorted:

    ; the status bars' faces, before all
    lda #$0000
    ldy faces_shown
    beq @faces                  ; (the title card)
    ldx #FACES_OAM - 2
:   lda f:face_sprites,x
    sta oam,x
    dex
    dex
    bpl :-
    ; their tiles are the seats', their palettes the characters'
    lda seat_who
    asl
    tax
    ldy #$0000
@face:
    lda f:face_attributes,x
    ora oam + 2,y
    sta oam + 2,y
    iny
    iny
    iny
    iny
    cpy #FACES_OAM
    beq @faces_done
    cpy #FACES_OAM / 2
    bne @face
    lda seat_who + 2
    asl
    tax
    bra @face
@faces_done:
    tya
@faces:
    sta oam_at
.if LATER
    lda back_white
    beq :+
    jmp @drawn_all              ; (nothing else before the white)
:
.endif
    ldx #$0000
@object:
    stx work_2
    ldy slot_order,x
    lda slot_depth,y
    beq @drawn                  ; (nor the ones after it)
    tyx
    jsr draw_object
    ldx work_2
    inx
    inx
    cpx #2 * SLOTS
    bne @object
@drawn:
    jsr draw_shadows
@drawn_all:
    ; the sprites the last frame had and this has not: below the screen
    lda oam_at
    tax
    ldy oam_last
    sta oam_last
    sty work
    lda #$F0F0
:   cpx work
    bcs :+
    sta oam,x
    inx
    inx
    inx
    inx
    bra :-
:   rts

; the shadows of those in the air, on the floor under them, after all the sprites
draw_shadows:
    .a16
    ldx #2 * SLOTS - 2
@object:
    lda slot_shadow,x
    beq @next
    dec a
    asl
    tay
    lda shadow_cells,y
    tay
    lda slot_x,x
    sec
    sbc camera_x
    sta draw_x
    lda slot_floor,x
    sec
    sbc camera_y
    sta draw_y
    lda slot_shadow_flip,x
    ora #2 * 16                 ; (their block)
    sta draw_attributes
    lda a:$0000,y
    sta cells_left
    phx
    ldx oam_at
@cell:
    cpx #$0200
    bcs @full
    lda a:$0002,y
    clc
    adc draw_x
    cmp #$00F1                  ; (over a side: it goes, a shadow can)
    bcs @skip
    sta work
    lda a:$0004,y
    clc
    adc draw_y
    dec a                       ; (a sprite is shown a line below its place)
    cmp #$00E0
    bcs @skip
    xba
    ora work
    sta oam,x
    lda a:$0006,y
    ora draw_attributes
    sta oam + 2,x
    inx
    inx
    inx
    inx
@skip:
    tya
    clc
    adc #$0006
    tay
    dec cells_left
    bne @cell
@full:
    stx oam_at
    plx
@next:
    dex
    dex
    bpl @object
    rts


.code
draw_object:
    ldy slot_frame,x
    bne :+
@none:
    rts
:   lda slot_wanted,x
    beq @none                   ; it has gone
    lda slot_blocks,x
    beq @none
    lda slot_x,x
    sec
    sbc camera_x
    sta draw_x
    lda slot_y,x
    sec
    sbc slot_z,x
    sec
    sbc camera_y
    sta draw_y
    lda #$FFFF
    sta behind_car
.if STAGE = 1
    sta post_at
    lda slot_x,x
    cmp #POST_X
    bne :+
    lda slot_y,x
    cmp #POST_Y
    bne :+
    inc post_seen               ; (it is not always there)
    lda post_on
    beq :+
    lda oam_at
    sta post_at
:   lda slot_y,x
    cmp #CAR_Y
    bcs :+
    cmp #CAR_TOP - 15           ; (farther than that its feet are above the car)
    bcc :+
    lda slot_x,x
    sec
    sbc #CAR_LEFT - CAR_REACH
    cmp #CAR_WIDTH + 2 * CAR_REACH
    bcs :+
    lda oam_at
    sta behind_car
:
.endif
    lda slot_flip,x
    sta draw_attributes
    phb
    lda slot_frame_bank,x
    BYTE_A
    pha
    plb
    WORD_A
    jsr frame_attributes
    ldy slot_frame,x
    phx
    txa
    SLOT_PLACE
    tax
    lda slot_tiles,x
    ora draw_attributes
    sta tile_base
    inx
    inx
    stx block_at
    plx
    ; its cells, as many as there are sprites left
    lda #$0200
    sec
    sbc oam_at
    lsr
    lsr
    bne :+
    jmp object_done
:
    sta cells_left
    lda $0006,y
    and #$00FF
    cmp cells_left
    bcs :+
    sta cells_left
:
    ldx oam_at
    jsr draw_cells
object_end:
    stx oam_at
object_done:
    plb
    lda remap_from
    beq :+
    jsr remap_sprites
:
.if STAGE = 1
    lda post_at
    bmi :+
    jsr post_cells
:   lda behind_car
    bpl behind_the_car
.endif
    rts

.if STAGE = 1
; the police car is in layer B, the street under it in A: the cells of who stands farther than it that touch it go
; between the two layers. The others stay before both, for the walls above are in B too
behind_the_car:
    .a16
    tax
    lda #CAR_LEFT - 15 - 1      ; (C is clear where it is used)
    sec
    sbc camera_x
    sta car_left
    lda #CAR_TOP - 15
    sec
    sbc camera_y
    xba
    sta car_top                 ; (as oam has it, in the high byte)
    cpx oam_at
    bcs @done
@cell:
    lda oam,x
    cmp car_top
    bcc @next
    cmp #$F000                  ; (over the top of the screen)
    bcs @next
    and #$00FF
    sbc car_left
    cmp #CAR_WIDTH + 15
    bcc @behind
    bit car_left                ; over the left side, as the car?
    bpl @next
    sbc #$0100
    cmp #CAR_WIDTH + 15
    bcs @next
@behind:
    lda oam + 2,x
    and #$EFFF
    sta oam + 2,x
@next:
    inx
    inx
    inx
    inx
    cpx oam_at
    bcc @cell
@done:
    rts

.endif

; the ninth bit of the x of the sprite X (its place in oam)
ninth_bit:
    phx
    phy
    txa
    lsr
    lsr
    pha
    lsr
    lsr
    tay                         ; its byte of the second table
    pla
    and #$0003
    tax
    BYTE_A
    lda f:ninth_bits,x
    ora oam + $200,y
    sta oam + $200,y
    WORD_A
    ply
    plx
    rts

; ---- what the street changes on its way ----

.if STAGE = 1
; what hangs over the street: its tiles, map and palette on their way as the vertical blanks have the time, then the
; HDMA's tables. The lights from the camera's last place on, the balloon after the boss
ask_hanging:
    .a16
    stz hang_shown
    lda camera_x
    cmp #CAMERA_LAST
    beq :+
    rts
:   ldy #$0001
    lda stage_phase
    cmp #PHASE_OVER
    bcc :+
    lda hang_kind
    cmp #$0001
    beq :+
    iny
:   cpy hang_loaded
    beq @coming
    ; the other: from its first tile on
    sty hang_loaded
    lda #lights_tiles_size + 2048
    ldx #.loword(lights_tiles)
    cpy #$0001
    beq :+
    lda #balloon_tiles_size + 2048
    ldx #.loword(balloon_tiles)
:   sta hang_left
    stx hang_from
    lda #HANG_TILES
    sta hang_to
@coming:
    lda hang_left
    bne :+
    jmp @there
:   ; 1 KB at a time, when 2 blocks fewer than the most are on their way
    lda late_from
    bne @busy
    lda queued
    cmp #16 * (BLOCKS_A_FRAME - 2)
    bcc :+
@busy:
    rts
:   tax
    lda hang_left
    cmp #2048 + 1
    bcs @tiles
    ; the map, in two parts
    cmp #2048
    bne :+
    lda #HANG_MAP
    sta hang_to
    lda #.loword(lights_map)
    ldy hang_loaded
    cpy #$0001
    beq @from
    lda #.loword(balloon_map)
@from:
    sta hang_from
:   lda #^lights_map
    ldy hang_loaded
    cpy #$0001
    beq :+
    lda #^balloon_map
:   sta cells_queue + 4,x
    lda #1024
    bra @queue
@tiles:
    lda #^lights_tiles
    ldy hang_loaded
    cpy #$0001
    beq :+
    lda #^balloon_tiles
:   sta cells_queue + 4,x
    lda hang_left
    sec
    sbc #2048
    cmp #1024
    bcc @queue
    lda #1024
@queue:
    sta cells_queue + 6,x
    sta work
    lda hang_from
    sta cells_queue + 2,x
    clc
    adc work
    sta hang_from
    lda hang_to
    sta cells_queue,x
    lda work
    lsr
    clc
    adc hang_to
    sta hang_to
    lda hang_left
    sec
    sbc work
    sta hang_left
    txa
    clc
    adc #$0008
    sta queued
    lda hang_left
    bne @done
    ; its colours, the layers' last palette
    lda #.loword(lights_palette)
    ldy hang_loaded
    cpy #$0001
    beq :+
    lda #.loword(balloon_palette)
:   sta palette_job
    lda #16 * 7
    sta palette_to
@done:
    rts
@there:
    lda palette_job
    bne @done
    lda hang_kind
    cmp hang_loaded
    bne @done
    lda hang_y
    clc
    adc #17
    bmi @done
    cmp #224 + 17
    bcs @done
    ; lines of it, then the wall's
    lda #WALL_TOP
    sec
    sbc camera_y
    sta hang_shown
    BYTE_A
    sta hang_table
    sta hang_maps
    lda #HANG_MAP >> 8
    sta hang_maps + 1
    lda #$01
    sta hang_table + 5
    sta hang_maps + 2
    lda #(LAYER_B_MAP >> 8) | 1
    sta hang_maps + 3
    stz hang_maps + 4
    stz hang_table + 10
    WORD_A
    stz hang_table + 1
    lda #96 - 1                 ; (convert.py's rows of their places)
    ldy hang_loaded
    cpy #$0001
    beq :+
    lda #128 - 1
:   sec
    sbc hang_y
    sta hang_table + 3
    lda camera_x
    sta hang_table + 6
    lda camera_y
    dec a
    sta hang_table + 8
    rts

; the fire station's shutter: a row more of what is behind it for every 8 pixels it is up
ask_shutter:
    .a16
    lda shutter_job
    bpl @done
    lda shutter_y
    beq @gone
    sta shutter_seen
    lda #SHUTTER_BOTTOM
    sec
    sbc shutter_y
    bmi @done
    lsr
    lsr
    lsr
    bra :+
@gone:
    lda shutter_seen
    beq @done
    lda #SHUTTER_ROWS
:   cmp #SHUTTER_ROWS + 1
    bcc :+
    lda #SHUTTER_ROWS
:   cmp shutter_open
    beq @done
    bcc @done
    inc shutter_open
    lda #SHUTTER_ROWS
    sec
    sbc shutter_open
    sta shutter_job
@done:
    rts
.endif

.if .not LATER

.if STAGE = 1
; the last lamp post's upper part, at the screen's right side once the camera has come to its end, in the bars' layer: a line of the
; bars' faces, two clouds and the post has more sprites than the console shows (convert.py)
POST_ROWS = 6
ask_post:
    .a16
    lda post_on
    bne @done
    lda post_seen
    beq @done
    lda camera_x
    cmp #CAMERA_LAST
    bne @done
    lda late_from
    ora queued
    bne @done
    lda #POST_TOP
    sta post_top
    sta hud_map + 62
    lda #POST_WORD
.repeat POST_ROWS - 1, row
    sta hud_map + 64 * (row + 1) + 62
.endrepeat
    inc hud_dirty
    ; and the 4 lines above the bars: the map's last row
    lda #HUD_MAP + 32 * 31 + 31
    sta cells_queue
    lda #post_top
    sta cells_queue + 2
    stz cells_queue + 4
    lda #$0002
    sta cells_queue + 6
    lda #$0008
    sta queued
    inc post_on
@done:
    rts

; the post's sprites that this is instead of, from post_at on: below the screen
post_cells:
    .a16
    tax
    BYTE_A
@cell:
    cpx oam_at
    bcs @done
    lda oam + 1,x
    cmp #HUD_Y + 8 * POST_ROWS - 16
    bcc :+
    cmp #$F0
    bcc @next
:   lda #$F0
    sta oam + 1,x
@next:
    inx
    inx
    inx
    inx
    bra @cell
@done:
    WORD_A
    rts
.endif

; the light: off when the boss comes, on the street until it lands and on the sky until it is beaten
light:
    .a16
    lda light_off
    beq @on
    ldx #$0008                  ; (the street loses less than the sky)
    ldy #$0083                  ; to subtract, from both
    cmp #$0003
    beq :+
    ldx #$000C
    ldy #$0082                  ; from the second, the sky
:   sty light_layers
    stx work
    lda light_level
    cmp work
    bcs @done
    inc light_level
@done:
    rts
@on:
    lda light_level
    beq @done
    dec light_level
    rts
.endif

; ---- the status bars ----

; the seats' faces and their bars' colours when a character has changed: with the frames' cells in the vertical blank,
; once those leave the time for it
ask_faces:
    .a16
    lda seat_who
    cmp faces_of
    bne :+
    lda seat_who + 2
    cmp faces_of + 2
    beq @done
:   lda late_from
    bne @done
    lda queued
    cmp #16 * (BLOCKS_WITH_COLUMN - 1) + 1
    bcs @done
    ldx #$0000
    jsr @face
    ldx #$0002
@face:
    jsr put_box
    ; its two rows of 8 tiles
    lda seat_who,x
    sta faces_of,x
    xba
    asl                         ; 512 bytes a character
    clc
    adc #.loword(face_tiles)
    ldy queued
    sta cells_queue + 2,y
    clc
    adc #$0100
    sta cells_queue + 10,y
    txa
    beq :+
    lda #$0080
:   clc
    adc #SPRITE_TILES
    sta cells_queue,y
    clc
    adc #$0100
    sta cells_queue + 8,y
    lda #^face_tiles
    sta cells_queue + 4,y
    sta cells_queue + 12,y
    lda #$0100
    sta cells_queue + 6,y
    sta cells_queue + 14,y
    tya
    clc
    adc #$0010
    sta queued
@done:
    rts

; the box of the seat X (0 or 2) on the bars' map: its character's, with a hole for the head, which is behind the layer
put_box:
    .a16
    phx
    ldy #BART_BAR
    txa
    beq :+
    ldy #HOMER_BAR
    lda #24
:   sta work
    lda seat_who,x
    asl
    asl
    asl
    asl
    sta work_2
    asl
    adc work_2
    adc work
    tax                         ; 24 bytes a box
    lda #$0004
    sta work
@row:
.repeat 3, column
    lda f:face_boxes + 2 * column,x
    sta hud_map + 2 * column,y
.endrepeat
    txa
    clc
    adc #$0006
    tax
    tya
    clc
    adc #64
    tay
    dec work
    bne @row
    inc hud_dirty
    plx
    rts

.macro LOAD_ROW tiles, place
    ldx #place
    stx $2116
    ldx #$1801
    stx $4300
    ldx #.loword(tiles)
    stx $4302
    ldx #$0100
    stx $4305
    BYTE_A
    lda #$80
    sta $2115
    lda #^(tiles)
    sta $4304
    lda #$01
    sta $420B
    WORD_A
.endmacro

; the same at once, with the screen off
load_faces:
    .a16
    ; (and the shadows)
    LOAD_ROW shadow_tiles, SPRITE_TILES + $0200
    LOAD_ROW shadow_tiles + $0100, SPRITE_TILES + $0300
    ldx #$0002
@face:
    phx
    jsr put_box
    ldy #SPRITE_TILES
    txa
    beq :+
    ldy #SPRITE_TILES + $0080
:   sty $2116
    lda seat_who,x
    sta faces_of,x
    xba
    asl
    clc
    adc #.loword(face_tiles)
    sta $4302
    pha
    lda #$1801
    sta $4300
    BYTE_A
    lda #$80
    sta $2115
    lda #^face_tiles
    sta $4304
    ldx #$0100
    stx $4305
    lda #$01
    sta $420B
    WORD_A
    tya
    clc
    adc #$0100
    sta $2116
    pla
    clc
    adc #$0100
    sta $4302
    lda #$0100
    sta $4305
    BYTE_A
    lda #$01
    sta $420B
    WORD_A
    plx
    dex
    dex
    bpl @face
    rts

; what of them has changed, a part a frame: the players' lives, points and vitality, the credits, what an empty seat says
BART_BAR = 2 * 1                ; their columns in the map, 2 bytes each
CREDIT_BAR = 2 * 12
HOMER_BAR = 2 * 22
status_bars:
    .a16
    lda seat_who
    asl
    tax
    lda f:bar_colours,x
    sta seat_colours
    lda seat_who + 2
    asl
    tax
    lda f:bar_colours,x
    sta seat_colours + 2
    ; one a frame, in turn
    lda frame_count
    lsr
    ldy #$0000
    lda #BART_BAR
    bcc :+
    ldy #$0002
    lda #HOMER_BAR
:   sta text_at
    jsr status_bar
    lda seat_credits
    asl
    tax
    lda f:hud_credit,x
    ldx #64 * HUD_CREDIT_ROW + CREDIT_BAR + 2 * HUD_CREDIT_COLUMN
    ; falls through

; the map's word at X: A, and the bars to copy if it is new
put:
    cmp hud_map,x
    beq :+
    sta hud_map,x
    inc hud_dirty
:   rts

status_bar:
    ; the points, two digits (none before the first)
    lda seat_points,y
    and #$000F
    clc
    adc #$2000 + 256
    pha
    lda text_at
    clc
    adc #2 * 8
    tax
    pla
    jsr put
    lda seat_points,y
    lsr
    lsr
    lsr
    lsr
    and #$000F
    bne :+
    lda #HUD_BLANK - $2000 - 256
:   clc
    adc #$2000 + 256
    dex
    dex
    jsr put
    ; the lives left after this one
    lda seat_lives,y
    beq :+
    dec a
:   cmp #10
    bcc :+
    lda #9
:   asl
    asl
    sta work
    tya
    beq :+
    lda #40
:   adc work
    tax
    lda f:hud_lives,x
    pha
    lda f:hud_lives + 2,x
    pha
    lda text_at
    clc
    adc #64 * 2 + 2 * HUD_LIVES_COLUMN
    tax
    pla
    jsr put
    txa
    sec
    sbc #64
    tax
    pla
    jsr put
    ; the vitality, 28 the whole: 4 pieces of 8 pixels, in two rows
    lda stage_phase
.if STAGE = 8
    cmp #PHASE_OPENING          ; (it has phases before this one, between its two fights)
    bne :+
.else
    cmp #PHASE_PLAY
    bcs :+
.endif
    lda #40                     ; (the players come after the opening)
    bra :++
:   lda seat_vitality,y
:   cmp #41
    bcc :+
    lda #40
:   asl
    asl
    sta f:$004204               ; x 4 / 5
    BYTE_A
    lda #5
    sta f:$004206
    WORD_A
    lda text_at
    clc
    adc #64 + 2 * HUD_BAR_COLUMN
    sta text_at
    lda seat_state,y
    cmp #$0006
    bne :+
    ; one that chooses its character (select.s): the time it has, in the bar
    ldx #TEXT_PICK
    lda #$0004
    jsr put_words
    lda text_at
    clc
    adc #64 - 8
    sta text_at
    ldx #TEXT_PICK_SECONDS
    lda #$0004
    jsr put_words
    lda text_at
    sec
    sbc #64
    sta text_at
    ldx #TEXT_NONE
    bra @words
:   stz work_2                  ; the piece
    lda f:$004214
    sta work
@piece:
    lda work
    cmp #9
    bcc :+
    lda #8
:   sta drawn
    lda work
    sec
    sbc drawn
    sta work
    lda work_2
    asl
    asl
    asl
    adc work_2
    adc drawn
    asl
    tax                         ; 9 of each piece
    lda f:hud_fills + 72,x
    pha
    lda f:hud_fills,x
    ldx text_at
    jsr put
    txa
    clc
    adc #64
    tax
    pla
    jsr put
    inc text_at
    inc text_at
    inc work_2
    lda work_2
    cmp #$0004
    bne @piece
    ; an empty seat's words, under its bar: 11 letters
    ldx #TEXT_NONE
    lda seat_state,y
    beq @words
    ldx #TEXT_NO_CREDIT
    lda seat_credits
    bne @start
    lda seat_state,y
    cmp #$0004
    beq @words
    ldx #TEXT_CONTINUE
    cmp #$0002
    beq @words
    ldx #TEXT_NO_TIME
    bra @words
@start:
    ldx #TEXT_START
    lda frame_count
    and #$0020
    beq @words
    ldx #TEXT_NONE
@words:
    lda text_at
    clc
    adc #64 * 3 - 2 * (HUD_BAR_COLUMN + 4)
    sta text_at                 ; (its fifth row's first column,
    tya
    beq :+
    dec text_at                 ; the second seat's one before: there are 11 to the side)
    dec text_at
:
    lda #$000B
    ; falls through

; A letters of the table 'texts' at X, on the bars' map at text_at. Y: the seat
put_words:
    sta work
@each:
    lda f:texts,x
    and #$00FF
    cmp #$00FE
    bcc @letter
    ; FE the tens, FF the ones of the seconds it has
    pha
    lda seat_seconds,y
    inc a
    bpl :+
    lda #$0000
:   stz drawn
:   cmp #10
    bcc :+
    sbc #10
    inc drawn
    bra :-
:   sta work_2
    pla
    lsr
    lda work_2
    bcs @digit
    lda drawn
    bne @digit
    lda #HUD_BLANK - $20FF
    bra @letter
@digit:
    inc a
@letter:
    clc
    adc #$20FF
    phx
    ldx text_at
    jsr put
    plx
    inx
    inc text_at
    inc text_at
    dec work
    bne @each
    rts

; ---- the vertical blank ----

nmi:
    jml f:nmi_fast
nmi_fast:
    WIDE
    pha
    phx
    phy
    phd
    phb
    lda #$0000
    tcd
    BYTE_A
    lda #$00
    pha
    plb
    lda $4210
    WORD_A
.if STAGE = 1
    lda reel_on
    beq :+
    jmp reel_nmi
:
.endif
    lda trapped_at
    beq :+
    BYTE_A                  ; the arcade's code came to some that is not translated: the back turns red (fight.s)
    lda #$80
    sta $2100
    stz $2121
    lda #$1F
    sta $2122
    stz $2122
    stz $212C
    lda #$0F
    sta $2100
    WORD_A
:   lda frame_ready
    bne :+
    jmp @late               ; the frame is not done: the last one stays
:
    BYTE_A
    lda #$80
    sta $2100
    ; the sprites
    ldx #$0000
    stx $2102
    ldx #$0400
    stx $4300
    ldx #.loword(oam)
    stx $4302
    stz $4304
    ldx #$0220
    stx $4305
    lda #$01
    sta $420B
    WORD_A
    jsr copy_colours
.if LATER
.ifdef CYCLES
    jsr copy_cycle
.endif
    jsr copy_scene_palettes
.if STAGE = 4
    lda bonus_on
    beq :+
    jmp bonus_vblank
:
.endif
.else
    jsr copy_sprite_palettes
.endif
.if STAGE = 2
    jsr boss_lines
.elseif PICTURES
    jsr wave_nmi
.endif
    ; the scroll: the console shows a layer's line 1 first. (Before the copies, which can take longer
    ; than the vertical blank)
.if STAGE = 2
    lda ending_shown
    cmp #CLIFF_SHOWN
    bcc :+
    jsr ending_scroll
    bra @scrolled
:
.endif
    BYTE_A
.if STAGE = 8
    WORD_A
    lda camera_x
    clc
    adc front_x
    BYTE_A
    sta $210D
    xba
    sta $210D
    WORD_A
    lda camera_x
    clc
    adc back_x
    BYTE_A
    sta $210F
    xba
    sta $210F
.else
    lda camera_x
    sta $210D
    lda camera_x + 1
    sta $210D
    lda camera_x
    sta $210F
    lda camera_x + 1
    sta $210F
.endif
    WORD_A
    lda camera_y
.if STAGE = 7 || STAGE = 8
    clc
    adc front_lift              ; (the helicopter, in the front layer)
.endif
    dec a
    BYTE_A
    sta $210E
    xba
    sta $210E
.if LATER
    WORD_A
    lda layer_a_down
    dec a
    BYTE_A
    sta $2110
    xba
    sta $2110
.else
    xba
    sta $2110
    xba
    sta $2110
.endif
    WORD_A
.if STAGE = 2
@scrolled:
.endif
    jsr copy_cells
    jsr copy_column
.if LATER
    jsr copy_row
.if STAGE = 7
    jsr clear_row
.endif
.if STAGE = 4 || STAGE = 7
    jsr copy_patch
.endif
.endif
    jsr copy_others
.if STAGE = 2
    jsr park_nmi
.endif
    BYTE_A
    ; what hangs over the street
    lda light_level
    ora #$E0
    sta $2132
    lda light_layers
    sta $2131
    lda over_on
    beq :+
    lda #$20
:
.if STAGE = 2 || PICTURES
.if STAGE = 2
    ldy boss_shown
.else
    ldy wave_on
.endif
    beq :+
    ora #$80                    ; the front layer's lines: the boss's; the back one's: the wave's
:
.endif
    ldy hang_shown
    beq :+
    ora #$C0
    sta $420C
    bra :++
:   sta $420C
.if STAGE = 8
    lda front_map
.elseif STAGE = 2
    lda park_map
.else
    lda #(LAYER_B_MAP >> 8) | 1
.endif
    sta $2107
:   lda #$0F
    sta $2100
    WORD_A
    stz frame_ready
    inc frame_count
@late:
nmi_done:
    ; the coins: each pad's select, when it is down for two frames
    BYTE_A
:   lda $4212
    lsr
    bcs :-
    WORD_A
    lda $421A
    and #SELECT_BUTTON
    lsr
    sta coin_read + 2
    lda $4218
    and #SELECT_BUTTON
    ora coin_read + 2
    tax
    and coin_read
    stx coin_read
    pha
    eor coin_down
    and 1,s
    beq @no_coin
    bit #SELECT_BUTTON
    beq :+
    inc coin_count
:   bit #SELECT_BUTTON / 2
    beq @no_coin
    inc coin_count
@no_coin:
    pla
    sta coin_down
    plb
    pld
    ply
    plx
    pla
    rti

; the cells of the frames that change, each to its blocks
copy_cells:
    .a16
    .i16
    lda late_from
    bne :+
    lda queued
:   sta copied
    cmp #$0000
    beq @none
    lda #$0080
    sta $2115                   ; (2116's low byte is written below)
    lda #$1801
    sta $4300
    ldx #$0000
    ; (420C with it: none but the glow's, which must not begin in the middle of a screen when the copies take longer than
    ; the vertical blank: its table would be read from where the last screen left it)
    ldy #$0001
    lda over_on
    beq @run
    ldy #$2001
@run:
.if .not LATER
    lda hang_shown              ; (and those of what hangs over the street, which has its tables too)
    beq :+
    tya
    ora #$C000
    tay
:
.endif
.if STAGE = 2 || PICTURES
.if STAGE = 2
    lda boss_shown              ; (and the boss's, whose table boss_lines has given)
.else
    lda wave_on                 ; (and the wave's and the sky's: wave_nmi has)
.endif
    beq :+
    tya
    ora #$8000
    tay
:
.endif
@next:
    lda cells_queue,x
    sta $2116
    lda cells_queue + 2,x
    sta $4302
    lda cells_queue + 4,x
    sta $4304                   ; (4305 too, written again)
    lda cells_queue + 6,x
    sta $4305
    sty $420B
    txa
    clc
    adc #$0008
    tax
    cpx copied
    bne @next
    ldx late_from
    bne @none                   ; (the rest in the next)
    stz queued
@none:
    rts

; GAME OVER's glow, the colours' fade, a palette: before all, while no line's HDMA can come between a colour's writes
copy_colours:
    .a16
    lda over_on
    beq @fading
    cmp #$0002
    beq @fading                 ; (CONTINUE?'s: big_words)
    dec over_wait
    bne :+
    lda #OVER_STEP
    sta over_wait
    lda over_step
    clc
    adc #$0004
    and #$003F
    sta over_step
:   ldx over_step
    lda f:over_glow,x
    sta over_table + 13
    lda f:over_glow + 2,x
    sta over_table + 18
    lda f:hud_palettes + 2 * 13
    sta over_table + 3
    lda f:hud_palettes + 2 * 14
    sta over_table + 8
@fading:
    lda fade_job
    beq @colours
    ldy #$2200                  ; from 'faded' to the colours,
    cmp #$0001
    bne :+
    ldy #$3B80                  ; or back
:   sty $4300
    lda #.loword(faded)
    sta $4302
    lda #FADED_BYTES
    sta $4305
    BYTE_A
    lda #^faded
    sta $4304
    lda #16
    sta $2121
    lda #$01
    sta $420B
    WORD_A
    stz fade_job
@colours:
    lda palette_job
    beq @done
    sta $4302
    lda palette_to
    BYTE_A
    sta $2121
.if LATER
    lda #$00                    ; (none: scenes.s's)
.else
    lda #^palettes
.endif
    sta $4304
    ldx #$2200
    stx $4300
    ldx #$0020
    stx $4305
    lda #$01
    sta $420B
    WORD_A
    stz palette_job
@done:
    rts

; the status bars, a row of the shutter
copy_others:
    .a16
    ; the two bars' colours, their characters' (the first of the palettes 0 and 1)
    ldx seat_colours
    ldy seat_colours + 2
    BYTE_A
    lda #1
    sta $2121
    txa
    sta $2122
    WORD_A
    txa
    xba
    BYTE_A
    sta $2122
    lda #5
    sta $2121
    tya
    sta $2122
    WORD_A
    tya
    xba
    BYTE_A
    sta $2122
    WORD_A
    lda #$1801
    sta $4300
    lda #$0080
    sta $2115
    lda hud_dirty
    beq @shutter
    stz hud_dirty
    lda #HUD_MAP
    sta $2116
    lda #hud_map
    sta $4302
    lda #64 * 6
    sta $4305
    BYTE_A
    stz $4304
    lda #$01
    sta $420B
    WORD_A
@shutter:
.if STAGE = 1
    lda shutter_job
    bmi @done
    ; the row's 20 words of what is behind it
    asl
    asl
    asl
    sta copied
    asl
    asl
    adc copied
    adc #.loword(shutter_behind)
    sta $4302
    lda shutter_job
    inc a
    asl
    asl
    asl
    asl
    asl
    adc #LAYER_B_MAP + 2
    sta $2116
    lda #40
    sta $4305
    BYTE_A
    lda #^shutter_behind
    sta $4304
    lda #$01
    sta $420B
    WORD_A
    lda #$FFFF
    sta shutter_job
@done:
.endif
    rts

; the map's column column_job of both layers: the tiles it brings, then its 32 map words (a later stage's: scenes.s)
.macro COPY_LAYER map, records, index, place
    .local run, no_runs
    lda column_job
    asl
    tax
    lda f:index,x
    tax
    BYTE_A
    lda #$80
    sta $2115
    WORD_A
    lda f:records,x
    beq no_runs
    sta work_2_nmi
    inx
    inx
run:
    lda f:records,x
    sta $2116
    lda f:records + 2,x
    sta $4305
    lda f:records + 4,x
    sta $4302
    BYTE_A
    lda f:records + 6,x
    sta $4304
    lda #$01
    sta $420B
    WORD_A
    txa
    clc
    adc #8
    tax
    dec work_2_nmi
    bne run
no_runs:
    BYTE_A
    lda #$81                ; a column down
    sta $2115
    WORD_A
    lda column_job
    and #$0020              ; the map's second screen, 400 words on
    xba
    lsr
    lsr
    lsr
    sta work_2_nmi
    lda column_job
    and #$001F
    ora work_2_nmi
    ora #place
    sta $2116
    lda column_job
    asl
    asl
    asl
    asl
    asl
    asl                     ; x 64 (a stage can have more than 256 columns)
    clc
    adc #.loword(map)
    sta $4302
    lda #64
    sta $4305
    BYTE_A
    lda #^map
    sta $4304
    lda #$01
    sta $420B
    WORD_A
.endmacro

.zeropage
work_2_nmi:     .res 2

.code
.if .not LATER
copy_column:
    lda column_job
    bpl :+
    rts
:   lda #$1801
    sta $4300
    COPY_LAYER layer_a_map, layer_a_records, layer_a_index, LAYER_A_MAP
    COPY_LAYER layer_b_map, layer_b_records, layer_b_index, LAYER_B_MAP
    rts
.endif

nothing:
    rti

; until the SA-1 has done what SA1_JOB asks for
SA1_JOB = $3700                 ; in its own RAM: 0 when it has
PICK = $3702                    ; and for start_fight the seats' characters: 0 Marge, 1 Homer, 2 Bart, 3 Lisa, 4 nobody
wait_for_sa1:
    lda SA1_JOB
    bne wait_for_sa1
    rts
WAIT_CODE_BYTES = 6
.assert * - wait_for_sa1 = WAIT_CODE_BYTES, error, "wait_for_sa1"

; the SA-1's program: the arcade's memory, then a frame of it whenever the console asks. Its direct page is the arcade's
sa1_reset:
    sei
    clc
    xce
    jml f:sa1_start
sa1_start:
    WIDE
    ldx #$02FF
    txs
    lda #$0000
    tcd
    BYTE_A
    stz $2225
    lda #$80
    sta $2227
    lda #$FF
    sta $222A
    lda #$00
    sta $2250
    lda #$40
    pha
    plb
    WORD_A
@job:
    lda f:SA1_JOB
.if STAGE = 4
    bne :+
    jsr scale_step              ; (a bonus round's heads)
    bra @job
:   cmp #JOB_BONUS
    bne :+
    jsr update_bonus
    bra @done
:
.else
    beq @job
.endif
    cmp #JOB_FRAME
    beq :+
    cmp #JOB_GATHER
    beq @gather
.if STAGE = 1
    cmp #JOB_REEL
    beq @reel
.endif
    cmp #JOB_UNPACK
    beq @unpack
    cmp #JOB_TURNS
    beq @turns
    jsr start_fight
    bra @done
@gather:
    jsr gather_cells
    bra @done
@unpack:
    lda f:UNPACK_GROUP
    jsr bring_group
    bra @done
.if STAGE = 1
@reel:
    jsr unpack_reel
    bra @done
.endif
@turns:
    jsr take_turns
    bra @done
:   jsr update_fight
@done:
    lda #$0000
    sta f:SA1_JOB
    bra @job

.assert WAIT_CODE_BYTES <= 16, error, "wait_code"
.assert .loword(GATHERED) + GATHERED_BYTES <= $F000 && .loword(GATHERED) = .loword(GATHERED_HERE), error, "gathered"

gather_cells:
    .a16
    .i16
    phd
    jsr unpack_gathers
    pld
    rts

; where a line has more than 17 sprites the console leaves out the first ones, and that would be the same ones as long as nobody moves.
; So those that are too many are taken out here, from another one on in each picture: they take turns. A line in 16 is looked at, so
; that each sprite is on one of them; in every other picture the lines halfway between those. The lines of the faces, which are the
; first sprites of all, are counted one by one: none of them may have more than 13 besides
TURN_MOST     = 17
FACE_SPRITES  = 4               ; on a line, the two together
FACE_LINES    = 24
take_turns:
    .a16
    .i16
    lda a:turn_step - ON_SA1
    clc
    adc #98                     ; (as far from all the ones before as it can be: 0.382)
    eor #$0100
    and #$01FF
    sta a:turn_step - ON_SA1
    and #$0100
    tax
    lda #TURN_MOST * $0101
.repeat 8, N
    sta a:turn_left + 2 * N - ON_SA1,x
.endrepeat
    ldx #14 + HUD_Y + FACE_LINES + 16 - 2
:   stz a:bar_lines - ON_SA1,x
    dex
    dex
    bpl :-
    lda a:turns_from - ON_SA1
    beq :+                      ; (no faces)
    lda #(128 - TURN_MOST + FACE_SPRITES) * $0101
.repeat FACE_LINES / 2, N
    sta a:bar_lines + 14 + HUD_Y + 2 * N - ON_SA1
.endrepeat
:   ; the first: this many 256ths of them on
    lda a:turns_end - ON_SA1
    sta a:turn_end - ON_SA1
    sec
    sbc a:turns_from - ON_SA1
    lsr
    lsr
    sta f:$2251                 ; (the SA-1's own multiplier: 2250 is 0)
    lda a:turn_step - ON_SA1
    and #$00FF
    sta f:$2253
    nop
    nop
    lda f:$2307
    and #$00FF
    asl
    asl
    clc
    adc a:turns_from - ON_SA1
    pha
    tax
    jsr @some
    pla
    sta a:turn_end - ON_SA1
    ldx a:turns_from - ON_SA1
@some:                          ; those from X to turn_end
    phb
    phk
    plb
    lda a:turn_step
    BYTE_A
    cpx a:turn_end
    bcs @done
@one:
    lda a:oam + 1,x
    cmp #HUD_Y + FACE_LINES - 1 ; (a sprite is shown a line below its place)
    bcc @bars
    cmp #<(HUD_Y - 16)
    bcs @bars
@fits:
    tay
    lda a:turn_rows,y
    tay
    lda a:turn_left,y
    beq @away
    dec a
    sta a:turn_left,y
    inx
    inx
    inx
    inx
    cpx a:turn_end
    bcc @one
@done:
    WORD_A
    plb
    rts
    .a8
@away:
    lda #$F0
    sta a:oam + 1,x
    inx
    inx
    inx
    inx
    cpx a:turn_end
    bcc @one
    bra @done
@bars:                          ; its 16 lines, if none is full
    WORD_A
    clc
    adc #15
    and #$00FF
    tay
    lda a:bar_lines,y
.repeat 7, N
    ora a:bar_lines + 2 * N + 2,y
.endrepeat
    and #$8080
    bne @full
.repeat 8, N
    lda a:bar_lines + 2 * N,y
    adc #$0101                  ; (none carries)
    sta a:bar_lines + 2 * N,y
.endrepeat
    lda a:turn_step             ; (its high byte stays in A's)
    BYTE_A
    lda a:oam + 1,x
    jmp @fits
@full:
    .a16
    lda a:turn_step
    BYTE_A
    jmp @away
; by a sprite's y: which of the lines it is on (those above the screen: the first)
    .a16
turn_rows:
.repeat 2, HALF
.repeat 256, Y_
    .byte (Y_ <= $F0 && Y_ > 8 * HALF) * ((Y_ - 8 * HALF + 15) / 16)
.endrepeat
.endrepeat
.include "fight.s"
.include "sound.s"
.include "reel.s"
.include "unpack.s"
.include "sprites.s"
.if LATER
.include "scenes.s"
.if PICTURES
.if STAGE = 8
.include "power.s"
.else
.include "gorge.s"
.endif
.endif
.if STAGE = 4
.include "bonus.s"
.endif
.elseif STAGE = 2
.include "park.s"
.else
.include "select.s"
.include "story.s"
.endif

.rodata
zero:       .byte 0
ninth_bits: .byte $01, $04, $10, $40
; the pad's right 1, left 2, down 4, up 8 to the arcade's left 1, right 2, up 4, down 8
joystick:   .word 0, 2, 1, 0,  8, 10, 9, 8,  4, 6, 5, 4,  0, 2, 1, 0
demo_script = DEMO_SCRIPT
.include "tables.inc"
.include "hud.inc"

.segment "HEADER"
    .byte "  ", "    ", 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte "SIMPSONS ARCADE 2P   "
    .byte $23                       ; LoROM with an SA-1
    .byte $34                       ; ROM, SA-1, RAM
    .byte ROM_SIZE
    .byte $07, $01, $00, $00        ; 128 KB of RAM; North America
    .word $FFFF, $0000              ; build.py writes the checksum
    .word 0, 0
    .word .loword(nothing), .loword(nothing), .loword(nothing), .loword(nmi), 0, .loword(nothing)
    .word 0, 0
    .word .loword(nothing), 0, .loword(nothing), .loword(nothing), .loword(reset), .loword(nothing)
