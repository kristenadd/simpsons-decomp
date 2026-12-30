; Name:        main.s
; Description: the Super Nintendo port: the attract mode (reel.s), the select screen (select.s), how it began (story.s) and
;              stage 1, from its title card to the balloon that takes Maggie away
;
; What is the game's: the maps, tiles, palettes, floor and animations (convert.py's docstring); everything that moves is
; the 053248's own code, translated (fight.s). What is written here in place of the arcade's routines: the scroll, the
; sprite list, the status bars and the scenes' order.
;
; The cartridge has 8 MB, of which C0-FF show four at a time: C0-DF and F0-FF stay as they are, E0-EF have
; the attract mode's screens or what the players' choice needs (reel_banks, stage_banks).
;
; The arcade shows 304 pixels across and this 256: the camera keeps the players nearer to each other.
;
; A frame: the main loop reads the pads, moves and draws into RAM, and sets frame_ready; the NMI copies what it left
; to the video RAM (the new frames' cells, at most 4 KB, and a column a layer, some 1.2 KB) and shows it.
;
; The sprites' 512 tiles are 32 blocks of 4 cells of 16 x 16, the first two the faces of the status bars. An object keeps
; the blocks its frame needs, wherever they are; a new frame's are copied in the vertical blank that first shows it, as
; many as fit in one, the rest wait.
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
SCENE_COLUMNS = 224
SCREEN_AHEAD  = 33          ; the columns past the camera's own that have to be there
HANG_MAP      = $7000       ; what hangs over the street, a map of 32 x 32,
HUD_MAP       = $7400       ; the status bars', the same,
HUD_TILES     = $7000       ; and their tiles, from the 256th on (7800)
HANG_TILES    = 16 * HANGING_SLOT
WALL_TOP      = 96          ; the first layer has nothing above it on the street's last screen
CAMERA_LAST   = 1391        ; the camera's last x: the arcade's 1359 and the 32 that this screen is narrower on its left
CAMERA_LOW    = 31          ; and its lowest y, the arcade's
SIDE          = 16          ; how near to the screen's sides a player may go
; what is drawn: every object of the arcade's lists (fight.s's OBJECTS)
SLOTS         = 33
FACES         = 2           ; the blocks the status bars' faces have
SLOT_BLOCKS   = 12          ; the most blocks an object's frame takes
BLOCKS        = 32          ; of the sprites' tiles, 4 cells each
BLOCKS_A_FRAME = 8          ; how many the vertical blank has the time to copy,
BLOCKS_WITH_COLUMN = 5      ; and with a column of the street
HUD_Y         = 4           ; the status bars' first line
FACES_OAM     = 4 * 8       ; the sprites' list, the faces' part
SHUTTER_ROWS  = 16
CAR_REACH     = 80          ; how far from its middle an object goes, at most
SHUTTER_BOTTOM = 136        ; where the fire station's shutter ends on the street, closed
; what the SA-1 is asked for
JOB_FRAME     = 1
JOB_START     = 2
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
cells_left:     .res 2
block_at:       .res 2
late_end:       .res 2      ; where the blocks that come a frame later begin (slot_tiles), or FFFF
late_from:      .res 2      ; the queue's entries of those
text_at:        .res 2
camera_y_low:   .res 2      ; the camera's y in 256ths, in the closing scene
palette_next:   .res 2      ; the next of palette_changes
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
oam:            .res 544
; the objects drawn, an entry (2 bytes) each
slot_frame:     .res 2 * SLOTS      ; the frame its cells in the video RAM are of
slot_frame_bank: .res 2 * SLOTS
slot_blocks:    .res 2 * SLOTS      ; how many blocks it has,
slot_tiles:     .res 2 * SLOT_BLOCKS * SLOTS ; and their first tiles
slot_order:     .res 2 * SLOTS      ; the objects, the nearest to the screen first
free_blocks:    .res 2 * BLOCKS     ; the first tiles of those free
; what the NMI copies: the video RAM's place, the cartridge's (address, bank), bytes
cells_queue:    .res 8 * 2 * (BLOCKS_A_FRAME + SLOT_BLOCKS) + 8
hud_map:        .res 64 * 6         ; the status bars' rows of the map
hang_table:     .res 16             ; the HDMA's: how the first layer scrolls, down the screen,
hang_maps:      .res 8              ; and its map
over_table:     .res 22             ; the HDMA's: palette 3's first two colours, the credits' and below them GAME OVER's
wait_code:      .res 16             ; wait_for_sa1, here so that it leaves the cartridge's ROM to the SA-1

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
slot_depth:     .res 2 * SLOTS      ; how near it is, 0 not on the screen
sa1_pads:       .res 4              ; this frame's pads and camera
sa1_camera_x:   .res 2
sa1_camera_y:   .res 2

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
    ; the cartridge's first 4 MB are at 00-3F and 80-BF whatever these say; C0-EF: the next 3, the reels, F0-FF: the 4th
    ldx #$0504
    stx $2220
    ldx #$0306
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
    jsr sound_boot
.ifdef DEMO
    inc demo_on
    jsr demo_begin
.endif
again:
.ifdef PICKED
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
.endif
    jsr stage_banks
    jsr select_screen
    jsr stage_banks             ; (its reel is before E0)
    jsr story
.endif
    jsr stage_banks
    lda #JOB_START
    sta SA1_JOB                 ; the stage from its beginning, while the title card shows
    jsr title_card
    jsr wait_code               ; (start_fight)
    jsr begin_street
street_loop:
    jsr street_frame
    lda stage_phase
    cmp #PHASE_ENDING + 1
    bcc street_loop
    jsr last_words
    jmp again

; E0-EF: the attract mode's screens, or what the players' choice needs
reel_banks:
    .a16
    lda #$0306
    bra :+
stage_banks:
    lda #$0307
:   sta $2222
    rts

street_frame:
    .a16
    jsr read_pads
    jsr move_camera
    jsr ask_column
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
    jsr choose_cells
    jsr ask_faces
    jsr ask_palette
    jsr ask_hanging
    jsr ask_shutter
    jsr light
    jsr status_bars
    jsr draw_objects
    jsr street_sound            ; and on to end_frame

; the frame is done: it is shown in the next vertical blank
end_frame:
    .a16
.ifdef METER
    BYTE_A
    lda #$05
    sta $2100               ; the screen is dark from the line where the frame's work ends
    WORD_A
.endif
    lda #$0001
    sta frame_ready
    bra frame_wait
:   jsr sound_pump              ; the sound, while it waits
frame_wait:                     ; (play.c: the frame's work ends here)
    lda frame_ready
    bne :-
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
    COPY_COLOURS 0, palettes, 512
    COPY_COLOURS 0, hud_palettes, 32
    WORD_A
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
    stz fade_job
    stz light_level
    stz light_layers
    lda #$FFFF
    sta shutter_job
    sta column_job
    sta late_end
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
    adc #2 * FACES
    lsr
    and #$001E                  ; two blocks a row of 16 tiles, and the row after
    asl
    asl
    asl
    asl
    sta work
    txa
    and #$0002
    asl
    asl
    ora work
    sta free_blocks,x
    inx
    inx
    cpx #2 * (BLOCKS - FACES)
    bne :-
    lda #BLOCKS - FACES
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
    BYTE_A
    COPY_TO_VIDEO 0, title_tiles, title_tiles_size
    COPY_TO_VIDEO LAYER_B_MAP, title_map, 2048
    COPY_COLOURS 16, title_palettes, 96
    COPY_COLOURS 128 + 16 * TITLE_SPRITES_AT, title_sprites_palette, 32
    WORD_A
    stz camera_x
    stz camera_y
    ldx #TEXT_STAGE
    jsr write_text
    ldx #TEXT_PLACE
    jsr write_text
    BYTE_A
    lda #$15
    sta $212C                   ; (the second layer: none)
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
    lda title_at
    cmp #30
    bcc :+
    lda pads
    ora pads + 2
    and #$1000
    bne @done                   ; start: on with it
:   ldx title_at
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
    dex
    dex
    bpl :-
    rts

; the street as the camera first sees it
begin_street:
    .a16
    jsr screen_off
    jsr street_layers
    stz palette_next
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
    jsr copy_cells
:   BYTE_A
    lda #$17
    sta $212C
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
    lda next_column
    cmp #START_CAMERA / 8 + SCREEN_AHEAD + 1
    bne :-
    lda #$FFFF
    sta column_job
    ; the layers' empty parts of the title's map are written over by the columns that come
    lda #START_CAMERA
    sta camera_x
    lda #START_HEIGHT
    sta camera_y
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
    lda #4                      ; the frames' cells still on their way
    sta title_at
:   jsr choose_cells
    jsr draw_objects
    jsr word_frame
    bne :-
    ldx #64 * 6 - 2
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
    rts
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
    cmp #CAMERA_LAST + 1
    bcc :+
    lda #CAMERA_LAST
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
    sbc #200
    bpl :+
    lda #$0000
:   cmp #CAMERA_LOW + 1
    bcc :+
    lda #CAMERA_LOW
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
    cmp #SCENE_COLUMNS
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
    tya
    lsr
    lsr
    lsr
    lsr
    sta work
    lda #BLOCKS_A_FRAME
    ldx column_job
    bmi :+
    lda #BLOCKS_WITH_COLUMN
:   sec
    sbc work
    sta budget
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
    rts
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
    asl
    asl
    sta work
    asl
    adc work                    ; (24 bytes an object)
    adc #2 * BLOCKS_A_FRAME
    sta late_end
    lda #$0000
:   sta budget
    lda [frame_at]
    sta source                  ; its tiles
    ldy #$0002
    lda [frame_at],y
    sta source + 2
    phx
    txa
    asl
    asl
    sta block_at
    asl
    adc block_at
    sta block_at                ; 24 bytes an object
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
    plx
    jmp @next

; the object X's blocks to the free ones
give_back:
    ldy slot_blocks,x
    beq @none
    phx
    phy
    txa
    asl
    asl
    sta block_at
    asl
    adc block_at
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
:   lda camera_x
    cmp #CAMERA_LAST - 256      ; (the clouds begin there)
    bcc :+
    jsr spare_the_faces
:   rts

; where a line has more than 17 of these sprites the console leaves out the first ones: with the boss, the clouds and the
; faces it would be a face. So the farthest go from the lines of the bars, once there are 13 besides the faces. What each
; adds to the eight lines looked at is a digit of line_counts' words, from the row 15 above the screen on
spare_the_faces:
    .a16
    lda faces_shown
    beq @done
    lda #$2222                  ; 13 more are F
    sta work
    sta drawn
    ldx #FACES_OAM
@cell:
    cpx oam_at
    bcs @done
    lda oam,x
    cmp #(HUD_Y + 24) * 256     ; (most are below the bars)
    bcc :+
    cmp #$F100
    bcs :+
    inx
    inx
    inx
    inx
    bra @cell
:   xba
    clc
    adc #15
    and #$00FF
    cmp #HUD_Y + 24 + 15
    bcs @next
    asl
    tay
    lda line_counts,y
    clc
    adc work
    bcs @away
    sta work_2
    eor line_counts,y
    eor work
    and #$1110
    bne @away
    lda line_counts_2,y
    clc
    adc drawn
    bcs @away
    sta cells_left
    eor line_counts_2,y
    eor drawn
    and #$1110
    bne @away
    lda work_2
    sta work
    lda cells_left
    sta drawn
@next:
    inx
    inx
    inx
    inx
    bra @cell
@away:
    lda #$F0F0
    sta oam,x
    bra @next
@done:
    rts
.macro LINE_COUNTS first, second, third, fourth     ; (a sprite is shown a line below its place)
.repeat HUD_Y + 24 + 15, ROW
    .word (ROW - 14 <= first && ROW > first) | (ROW - 14 <= second && ROW > second) << 4 | (ROW - 14 <= third && ROW > third) << 8 | (ROW - 14 <= fourth && ROW > fourth) << 12
.endrepeat
.endmacro
line_counts:
    LINE_COUNTS HUD_Y, HUD_Y + 4, HUD_Y + 7, HUD_Y + 10
line_counts_2:
    LINE_COUNTS HUD_Y + 13, HUD_Y + 16, HUD_Y + 20, HUD_Y + 24

; the cells of the object X's frame (convert.py's characters: tiles, bank, blocks, cells, then x, flipped x, y, tile and
; palette)
.macro CELLS across
    .local cell, on_screen, edge, off, down, high, next_block, last_of_block, late, past, away, back, done
cell:
    lda $0000 + across,y
    clc
    adc draw_x
    cmp #$00F1
    bcs edge                    ; (over a side, or past it)
on_screen:
    sta work
    lda $0004,y
    clc
    adc draw_y
    cmp #224
    bcs high
down:
    xba
    and #$FF00
    ora work
    sta oam,x
    lda $0006,y
    bmi last_of_block
    adc tile_base               ; (C is clear)
    sta oam + 2,x
    inx
    inx
    inx
    inx
off:
    lda $0006,y
    bmi next_block
    tya
    clc
    adc #$0008
    tay
    dec cells_left
    bne cell
    jmp done
last_of_block:                  ; (8000 with its tile)
    clc
    adc tile_base
    and #$7FFF
    sta oam + 2,x
    inx
    inx
    inx
    inx
next_block:
    tya
    clc
    adc #$0008
    tay
    dec cells_left
    beq done
    stx work
    ldx block_at
    cpx late_end
    beq late
    lda slot_tiles,x
    inx
    inx
    stx block_at
    ora draw_attributes
    sta tile_base
    ldx work
    jmp cell
late:
    ldx work
    bra done
high:
    cmp #.loword(-15)
    bcc away
    clc
    jmp down
away:
    jmp off
back:
    jmp on_screen
edge:
    cmp #$0100
    bcc back
    cmp #.loword(-15)
    bcc away
    and #$00FF
    sta work
    lda $0004,y
    clc
    adc draw_y
    cmp #224
    bcc past
    cmp #.loword(-15)
    bcc away
past:
    jsr ninth_bit
    lda $0004,y
    clc
    adc draw_y
    clc
    jmp down
done:
.endmacro

.zeropage
draw_attributes: .res 2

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
    lda slot_y,x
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
:   lda slot_flip,x
    sta draw_attributes
    phx
    txa
    asl
    asl
    sta block_at
    asl
    adc block_at
    tax
    lda slot_tiles,x
    ora draw_attributes
    sta tile_base
    inx
    inx
    stx block_at
    plx
    phb
    lda slot_frame_bank,x
    BYTE_A
    pha
    plb
    WORD_A
    ; its cells, as many as there are sprites left
    lda #$0200
    sec
    sbc oam_at
    lsr
    lsr
    bne :+
    jmp object_done
:
    cmp $0006,y
    bcc :+
    lda $0006,y
:   sta cells_left
    tya
    clc
    adc #12                     ; (convert.py's FRAME)
    tay
    lda draw_attributes
    ldx oam_at
    bit #$4000
    beq :+
    jmp object_flipped
:   CELLS 0
    jmp object_end
object_flipped:
    CELLS 2
object_end:
    stx oam_at
object_done:
    plb
    lda behind_car
    bpl behind_the_car
    rts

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

; the sprites' palettes that change: the next of the table once the camera is there, or at the closing scene
ask_palette:
    .a16
    lda palette_job
    bne @done
    ldx palette_next
    cpx #PALETTE_CHANGES_BYTES
    bcs @done
    lda f:palette_changes,x
    cmp #$FFFF
    beq @last
    clc
    adc #32                     ; (the arcade's camera)
    cmp camera_x
    beq @change
    bcs @done
@change:
    lda f:palette_changes + 2,x
    sta palette_to
    txa
    clc
    adc #.loword(palette_changes) + 4
    sta palette_job
    txa
    clc
    adc #36
    sta palette_next
@done:
    rts
@last:
    lda stage_phase
    cmp #PHASE_ENDING
    bcc @done
    bra @change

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

; the same at once, with the screen off
load_faces:
    .a16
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
    cmp #PHASE_PLAY
    bcs :+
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
    ; an empty seat's words, under its bar: 10 letters
    ldx #TEXT_NONE
    lda seat_state,y
    beq @words
    ldx #TEXT_NO_CREDIT
    lda seat_credits
    beq @words
    ldx #TEXT_START
    lda frame_count
    and #$0020
    beq @words
    lda seat_state,y
    cmp #$0002
    bne @words
    ldx #TEXT_CONTINUE
@words:
    lda text_at
    clc
    adc #64 * 3 - 2 * (HUD_BAR_COLUMN + 4)
    sta text_at                 ; (its fifth row's first column)
    lda #$000A
    ; falls through

; A letters of the table 'texts' at X, on the bars' map at text_at. Y: the seat
put_words:
    sta work
@each:
    lda f:texts,x
    and #$00FF
    cmp #$00FE
    bcc @letter
    beq @tens
    lda seat_seconds,y          ; the seconds it has
    inc a
    cmp #10
    bcc :+
    lda #$0000
:   inc a
    bra @letter
@tens:
    lda seat_seconds,y
    cmp #$0009
    bne :+
    lda #$0002
    bra @letter
:   lda #HUD_BLANK - $20FF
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
    lda reel_on
    beq :+
    jmp reel_nmi
:   lda trapped_at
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
    jsr copy_cells
    jsr copy_column
    jsr copy_others
    ; the scroll: the console shows a layer's line 1 first
    BYTE_A
    lda camera_x
    sta $210D
    lda camera_x + 1
    sta $210D
    lda camera_x
    sta $210F
    lda camera_x + 1
    sta $210F
    WORD_A
    lda camera_y
    dec a
    BYTE_A
    sta $210E
    xba
    sta $210E
    xba
    sta $2110
    xba
    sta $2110
    ; what hangs over the street
    lda light_level
    ora #$E0
    sta $2132
    lda light_layers
    sta $2131
    lda over_on
    beq :+
    lda #$20
:   ldy hang_shown
    beq :+
    ora #$C0
    sta $420C
    bra :++
:   sta $420C
    lda #(LAYER_B_MAP >> 8) | 1
    sta $2107
:   lda #$0F
    sta $2100
    WORD_A
    stz frame_ready
    inc frame_count
@late:
nmi_done:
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
    bne @run
    ldx late_from
    bne @none                   ; (the rest in the next)
    stz queued
@none:
    rts

; GAME OVER's glow, the colours' fade, a palette: before all, while no line's HDMA can come between a colour's writes
copy_colours:
    .a16
    lda over_on
    beq @colours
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
    lda #^palettes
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
    rts

; the map's column column_job of both layers: the tiles it brings, then its 32 map words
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
    xba
    lsr
    lsr                     ; x 64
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
copy_column:
    lda column_job
    bpl :+
    rts
:   lda #$1801
    sta $4300
    COPY_LAYER layer_a_map, layer_a_records, layer_a_index, LAYER_A_MAP
    COPY_LAYER layer_b_map, layer_b_records, layer_b_index, LAYER_B_MAP
    rts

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
    beq @job
    cmp #JOB_FRAME
    beq :+
    jsr start_fight
    bra @done
:   jsr update_fight
@done:
    lda #$0000
    sta f:SA1_JOB
    bra @job

.assert WAIT_CODE_BYTES <= 16, error, "wait_code"
.include "fight.s"
.include "sound.s"
.include "reel.s"
.include "select.s"
.include "story.s"

.rodata
zero:       .byte 0
ninth_bits: .byte $01, $04, $10, $40
; the pad's right 1, left 2, down 4, up 8 to the arcade's left 1, right 2, up 4, down 8
joystick:   .word 0, 2, 1, 0,  8, 10, 9, 8,  4, 6, 5, 4,  0, 2, 1, 0
demo_script:
.ifdef PADS
.include "pads.inc"
.else
.include "demo.inc"
.endif
.include "tables.inc"
.include "hud.inc"

.segment "HEADER"
    .byte "  ", "    ", 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    .byte "SIMPSONS ARCADE 2P   "
    .byte $23                       ; LoROM with an SA-1
    .byte $34                       ; ROM, SA-1, RAM
    .byte ROM_SIZE
    .byte $06, $01, $00, $00        ; 64 KB of RAM; North America
    .word $FFFF, $0000              ; build.py writes the checksum
    .word 0, 0
    .word .loword(nothing), .loword(nothing), .loword(nothing), .loword(nmi), 0, .loword(nothing)
    .word 0, 0
    .word .loword(nothing), 0, .loword(nothing), .loword(nothing), .loword(reset), .loword(nothing)

.include "banks.inc"
