; bonus.s: the two bonus rounds, in stage 4's program, included by main.s: the balloons after stage 1, the slaps after stage 6. The
; arcade's own code plays them (translate/bonus.txt); what is here is the screen, which has the four large heads in a layer (bonus.py).
;
; Mode 2: the first layer has the heads, a seat of 64 pixels each, and the offsets give each its own height; the second what is behind
; them, and before them the television's sign and the results' boxes. Video RAM, in words: the heads' tiles 0000, the sprites' 4000, the
; second layer's 6000, its map 7400 (the offsets are in its lines 28 and 29, which the screen does not reach), the first's 7800.
;
; The first round's heads are made by the SA-1 whenever it has nothing else to do (scale_step), a line at a time; what is done goes to
; the one of five places in the video RAM that no head shows, and then the seat changes over to it. The second's are ready (bonus.py's
; Blocks): a seat has room for two blocks.

JOB_BONUS     = 7
BONUS_TILES   = $6000
BONUS_MAP     = $7400
BONUS_OFFSETS = BONUS_MAP + 29 * 32
BONUS_HEADS_MAP = $7800
ROAD_FACES_MAP = $7C00          ; (the road's own has 64 rows)
BONUS_SOUNDS  = SCENES          ; (the set after the scenes')
BONUS_SONG    = $0087
BONUS_ROAD_SONG = $00A0
BONUS_INTRO   = 0               ; bonus_state
BONUS_CONTEST = 1
BONUS_WAIT    = 2
BONUS_ROAD    = 3
BONUS_DONE    = 4
INTRO_FRAMES  = $0180           ; as the arcade's phases have them (bonus_1.c, bonus_2.c, stage_ends.c)
INTRO_SKIPS   = $00D0
WAIT_FRAMES   = 64
ROAD_HOLDS    = $80
ROAD_PANS     = ROAD_HOLDS + $80
ROAD_FRAMES   = ROAD_PANS + $60
ROAD_SKIPS    = $00C0
KRUSTY        = 4
HEAD_ROWS     = 26              ; of a seat's map, those a head can have and one more
SEAT_MAP      = 512             ; its bytes: 8 columns of 32
HEAD_AWAY     = 264             ; an offset that shows none of it
AREA_TILES    = 200             ; the first round: 8 x 25
BONUS_BYTES   = 3072            ; what a vertical blank has time for, with the sprites' cells
QUEUE_MOST    = 8 * 40
PAIR_STATE    = 2               ; the second round: a shift's other block
TEXT_LAYER    = $402000         ; the arcade's tiles of its fixed layer, and their colours
BOX_ROW       = 10              ; (the boxes are four lines higher here: bonus.py)
OUTSIDE       = $10

.segment "SHARED"
bonus_state:    .res 2
bonus_round:    .res 2          ; 1 or 2
bonus_there:    .res 2          ; who is on the road
bonus_y:        .res 2          ; the arcade's front layer's y: the sign's, the road's
bonus_faces_y:  .res 2
scale_state:    .res 2          ; 0 nothing, 1 asked for, 2 at it, 3 done
scale_head:     .res 2          ; which (its place in bank 41), and the numbers of its sizes
scale_across:   .res 2
scale_down:     .res 2
scale_rows:     .res 2          ; the rows of tiles that are done, of so many,
scale_total:    .res 2
scale_first:    .res 2          ; their first tile and how many they have
scale_wide:     .res 2
scale_top:      .res 2          ; and the first line's place, from the object's
.segment "SA1RAM"
bonus_time:     .res 2
road_back:      .res 2          ; 8.8
road_front:     .res 2

.zeropage
b_record:       .res 4
b_codes:        .res 4
b_pairs:        .res 4
b_behind:       .res 4
.bss
bonus_on:       .res 2
bonus_shown:    .res 2          ; the state the screen is at
bonus_back:     .res 2          ; the backdrop
bonus_x:        .res 2          ; the layers' places
bonus_heads_y:  .res 2
bonus_back_y:   .res 2
bonus_hides:    .res 2          ; the frames until the heads are there, at most
sign_there:     .res 2
offsets:        .res 64
head_on:        .res 8          ; by seat, twice its number: 0, 1 the head is in the layer, 2 it soon will be
head_who:       .res 8
head_y:         .res 8          ; where the object is on the screen
head_across:    .res 8          ; what it is to look like: the first round's two sizes, or the second's state
head_down:      .res 8
shown_who:      .res 8          ; and what the video RAM has: FFFF nothing
shown_across:   .res 8
shown_down:     .res 8
shown_top:      .res 8
shown_state:    .res 8
head_area:      .res 8          ; the first round: the seat's tiles, 0 to 4,
spare_area:     .res 2          ; and the one that is free
scale_seat:     .res 2
scale_who:      .res 2
scale_sent:     .res 2
head_places:    .res 10         ; by who, in bank 41
half_block:     .res 16         ; the second round: the blocks that a seat has (4 bytes a seat), 0 none
half_shown:     .res 8          ; the one that is on the screen: 0 or 2
come_block:     .res 8          ; what is coming, or 0,
come_half:      .res 8          ; to which,
come_from:      .res 8
come_bank:      .res 8
come_left:      .res 8
come_to:        .res 8
come_turn:      .res 2
wanted_record:  .res 2
bytes_left:     .res 2
box_seat:       .res 2
box_first:      .res 2
box_shown:      .res 8
box_sum:        .res 8
box_rows:       .res 128
box_uppers:     .res 16
seat_dirty:     .res 8
seat_maps:      .res 4 * SEAT_MAP

.code
; the whole round, CARRY_BONUS; then on to the stage after it
bonus_rounds:
    .a16
    .i16
    stz scene_number
    jsr scene_begin             ; (stage 4's first scene's record, for what the bonus has not)
    lda #$0000
    sta SC_START
    sta SC_HEIGHT
    lda #1
    sta SC_SPAWNS
    lda #.loword(bonus_1_spawn_list)
    sta SC_LIST
    lda #.loword(bonus_1_arcade_ram)
    sta SC_RAM
    lda #.loword(bonus_1_arcade_spare_ram)
    sta SC_SPARE
    lda #^bonus_1_arcade_ram
    sta SC_LIST + 2
    sta SC_RAM + 2
    sta SC_SPARE + 2
    ldx #.loword(bonus_1_pick_rams)
    lda f:CARRY + CARRY_BONUS
    cmp #1
    beq :+
    ldx #.loword(bonus_2_pick_rams)
:   stx SC_PICKS
    lda #^bonus_1_pick_rams
    sta SC_PICKS + 2
    lda #HAS_RING
    sta SC_FLAGS
    jsr screen_dark
    lda #START_GROUP
    jsr unpack_group
    lda #BONUS_GROUP            ; (the animations, in place of the stage's)
    jsr unpack_group
    lda f:CARRY + CARRY_BONUS
    clc
    adc #BONUS_GROUP
    jsr unpack_group
    lda #JOB_START
    sta SA1_JOB
    jsr wait_code               ; (it clears what the CPUs share)
    lda f:CARRY + CARRY_BONUS
    sta bonus_round
    jsr bonus_screen
    ; the television, whose tiles have the place in RAM that the heads get
    BYTE_A
    COPY_TO_VIDEO BONUS_TILES, bonus_1_tv_tiles, BONUS_1_TV_TILES_BYTES
    COPY_TO_VIDEO BONUS_MAP, bonus_1_tv_map, 1792
    COPY_TO_VIDEO 0, bonus_1_sign_tiles, BONUS_1_SIGN_TILES_BYTES
    COPY_TO_VIDEO BONUS_HEADS_MAP + 32 * BONUS_1_SIGN_ROW, bonus_1_sign_map, 64 * BONUS_1_SIGN_ROWS
    COPY_COLOURS 0, bonus_1_tv_palettes, 256
    WORD_A
    ldx #64 * BONUS_1_SIGN_ROWS - 2
:   lda f:bonus_1_tv_late,x     ; (for the moment when the sign is there)
    sta seat_maps + SEAT_MAP,x
    dex
    dex
    bpl :-
    stz bonus_back
    lda bonus_round
    cmp #2
    beq @slaps
    lda #BONUS_GROUP + 5
    jsr unpack_group
    lda #.loword(bonus_head_4)
    sta head_places + 2 * KRUSTY
    ldx PICK                    ; who shows the game: the first who plays
    cpx #NOBODY
    bne :+
    ldx PICK + 2
:
    lda #BONUS_BEHIND + BONUS_KRUSTY_BYTES
    jsr bring_head
    bra @ready
@slaps:
    lda #BONUS_GROUP + 3
    jsr unpack_group
@ready:
    lda #BONUS_SONG
    jsr play_sound
    stz bonus_shown
    jsr screen_on
@frame:
    jsr bonus_frame
    lda bonus_state
    cmp bonus_shown
    beq @frame
    sta bonus_shown
    cmp #BONUS_CONTEST
    bne :+
    jsr contest_begin
    bra @frame
:   cmp #BONUS_ROAD
    bne :+
    jsr road_begin
    bra @frame
:   cmp #BONUS_DONE
    bne @frame
    ; the players go on as they came (the points are of the round alone)
    jsr scale_ends
    jsr screen_dark
    jsr players_out
    lda #$0000
    sta f:CARRY + CARRY_BONUS
    lda bonus_round
    cmp #2
    beq :+
    ldx #BLOCKS_EF(2)
    lda #BLOCKS_CD(2)
    jmp leave
:   ldx #BLOCKS_EF(7)
    lda #BLOCKS_CD(7)
    jmp leave

; the screen off, and the layers as both the television and the seats have them, with nothing in the first
bonus_screen:
    .a16
    jsr screen_off
    jsr clear_slots
    stz bonus_x
    lda #$FFFF                  ; (the console shows a layer's line 1 first)
    sta bonus_back_y
    stz sign_there
    stz come_turn
    stz box_seat
    stz bonus_hides
    lda #HEAD_AWAY
    sta bonus_heads_y
    ldx #62
:   stz offsets,x
    dex
    dex
    bpl :-
    ldx #6
:   stz head_on,x
    stz come_block,x
    stz half_shown,x
    stz half_block,x
    stz half_block + 8,x
    stz seat_dirty,x
    stz box_shown,x
    stz box_sum,x
    lda #$FFFF
    sta shown_who,x
    sta shown_state,x
    txa
    lsr
    sta head_area,x
    dex
    dex
    bpl :-
    lda #4
    sta spare_area
    ldx #4 * SEAT_MAP - 2
:   stz seat_maps,x
    dex
    dex
    bpl :-
    BYTE_A
    lda #$02
    sta $2105
    lda #(BONUS_HEADS_MAP >> 8) | 2
    sta $2107
    lda #BONUS_MAP >> 8
    sta $2108
    sta $2109
    lda #BONUS_TILES >> 8
    sta $210B
    stz $2111
    stz $2111
    lda #224
    sta $2112
    stz $2112
    stz $2131
    lda #$80
    sta $2115
    ldx #$1801
    stx $4300
    WORD_A
    ldx #$0000                  ; (the first tile is empty)
    stx $2116
    ldx #16
:   stz $2118
    dex
    bne :-
    ldx #BONUS_MAP
    stx $2116
    ldx #$0C00                  ; (both maps)
:   stz $2118
    dex
    bne :-
    lda bonus_round
    cmp #2
    beq :+
    lda #.loword(bonus_1_colours)
    ldx #^bonus_1_colours
    bra :++
:   lda #.loword(bonus_2_colours)
    ldx #^bonus_2_colours
:   jsr kept_palettes
    stz camera_x
    stz camera_y
    stz layer_a_down
    lda #$0013
    sta layers_shown
    lda #1
    sta bonus_on
    rts

; palettes_begin, and the two that are always there, which it takes for loaded (the screen is off)
kept_palettes:
    .a16
    jsr palettes_begin
    BYTE_A
    lda #128
    sta $2121
    ldx #0                      ; the arcade's 0,
:   lda f:arcade_colours,x
    sta $2122
    inx
    cpx #32
    bne :-
    ldx #8 * 32                 ; and 8
:   lda f:arcade_colours,x
    sta $2122
    inx
    cpx #9 * 32
    bne :-
    WORD_A
    rts

; the head of X, unpacked and brought to A in bank 41
bring_head:
    .a16
    pha
    txa
    asl
    tay
    lda 1,s
    sta head_places,y
    txa
    clc
    adc #BONUS_GROUP + 6
    jsr unpack_group
    ply
    ldx #$0000
    lda #BONUS_HEAD_BYTES - 1
    phb
    mvn #$7F, #$41
    plb
    rts

; no head is being made
scale_ends:
    .a16
:   lda scale_state
    beq :+
    cmp #3
    bne :-
    stz scale_state
:   rts

; the seats
contest_begin:
    .a16
    jsr scale_ends
    jsr screen_dark
    lda #SOUND_SILENCE
    jsr play_sound
    jsr bonus_screen
    lda bonus_round
    cmp #2
    bne @near361
    jmp @slaps
@near361:
    BYTE_A
    COPY_TO_VIDEO BONUS_TILES, bonus_1_seat_tiles, BONUS_1_SEAT_TILES_BYTES
    COPY_TO_VIDEO BONUS_MAP, bonus_1_seat_map, 1792
    COPY_COLOURS 0, bonus_1_seat_palettes, 256
    WORD_A
    lda f:first_boxes
    sta box_first
    lda #BONUS_1_BACK
    sta bonus_back
    lda #.loword(bonus_1_box_codes)
    sta b_codes
    lda #.loword(bonus_1_box_pairs)
    sta b_pairs
    lda #.loword(bonus_1_seat_map)
    sta b_behind
    ; the players' heads
    ldx PICK
    cpx #NOBODY
    beq :+
    lda #BONUS_BEHIND + BONUS_KRUSTY_BYTES
    jsr bring_head
:   ldx PICK + 2
    cpx #NOBODY
    beq :+
    lda #BONUS_BEHIND + BONUS_KRUSTY_BYTES + BONUS_HEAD_BYTES
    jsr bring_head
:   bra @both
@slaps:
    BYTE_A
    COPY_TO_VIDEO BONUS_TILES, bonus_2_seat_tiles, BONUS_2_SEAT_TILES_BYTES
    COPY_TO_VIDEO BONUS_MAP, bonus_2_seat_map, 1792
    COPY_COLOURS 0, bonus_2_seat_palettes, 256
    WORD_A
    lda f:first_boxes + 2
    sta box_first
    lda #BONUS_2_BACK
    sta bonus_back
    lda #.loword(bonus_2_box_codes)
    sta b_codes
    lda #.loword(bonus_2_box_pairs)
    sta b_pairs
    lda #.loword(bonus_2_seat_map)
    sta b_behind
@both:
    lda #^bonus_1_seat_map
    sta b_codes + 2
    sta b_pairs + 2
    sta b_behind + 2
    ldx #7 * 64 - 2             ; no box yet
    lda #OUTSIDE * $0101
:   sta f:TEXT_LAYER + 64 * 11,x
    dex
    dex
    bpl :-
    lda #20
    sta bonus_hides
    jmp screen_on

; the way to the television station
road_begin:
    .a16
    jsr screen_dark
    lda #BONUS_GROUP + 4
    jsr unpack_group
    jsr bonus_screen
    BYTE_A
    lda #$01
    sta $2105
    lda #ROAD_FACES_MAP >> 8
    sta $2107
    lda #(BONUS_MAP >> 8) | 2
    sta $2108
    stz $210B
    COPY_TO_VIDEO 0, bonus_road_tiles, BONUS_ROAD_TILES_BYTES
    COPY_TO_VIDEO BONUS_MAP, bonus_road_map, 4096
    COPY_TO_VIDEO ROAD_FACES_MAP, (bonus_road_map + 4096), 2048
    COPY_COLOURS 0, bonus_road_palettes, 256
    WORD_A
    stz bonus_back
    ; who does not play is not there
    ldx #$0000
    ldy #$0001
@who:
    tya
    and bonus_there
    sta work
@tile:
    lda f:bonus_road_missing,x
    inx
    inx
    cmp #$FFFF
    beq @next
    pha
    lda work
    bne :+
    lda 1,s
    lsr
    clc
    adc #ROAD_FACES_MAP
    sta $2116
    stz $2118
:   pla
    bra @tile
@next:
    tya
    asl
    tay
    cpy #16
    bne @who
    lda #.loword(bonus_road_colours)
    ldx #^bonus_road_colours
    jsr kept_palettes
    lda #BONUS_ROAD_SONG
    jsr play_sound
    jmp screen_on

bonus_frame:
    .a16
    jsr read_pads
    lda pads
    sta sa1_pads
    lda pads + 2
    sta sa1_pads + 2
    stz sa1_camera_x
    stz sa1_camera_y
    lda #JOB_BONUS
    sta SA1_JOB
    jsr wait_and_sound
    lda bonus_state
    cmp bonus_shown
    beq :+
    cmp #BONUS_WAIT             ; (that one looks as the contest's end)
    beq :+
    rts
:   lda bonus_shown
    cmp #BONUS_ROAD
    beq @road
    jsr bonus_look
    jsr choose_cells
    jsr bonus_loads
    lda bonus_shown
    beq @drawn
    jsr bonus_box
    bra @drawn
@road:
    lda bonus_y
    dec a
    sta bonus_back_y
    lda bonus_faces_y
    sta bonus_heads_y
    dec bonus_heads_y
    jsr choose_cells
@drawn:
    jsr draw_objects
    jsr turns_begin
    ; its sounds (street_sound without the stage's song)
    ldy #$0000
:   cpy sound_count
    bcs :+
    phy
    lda sound_commands,y
    jsr play_sound
    ply
    iny
    iny
    bra :-
:   stz sound_count
    jsr sound_frame
    jmp end_frame

; where the SA-1 has left the objects: the seats are nearer to each other here, and the heads are not sprites
bonus_look:
    .a16
    .i16
    lda bonus_shown
    bne @seats
    ; the sign slides in, as the first layer, and is the second's from then on
    lda sign_there
    bne @heads
    lda bonus_y
    dec a
    sta bonus_heads_y
    inc a
    bne @heads
    lda #1
    sta sign_there
    stz seat_dirty
    bra @heads
@seats:
    ldy #2 * SLOTS - 2
@slot:
    lda slot_depth,y
    beq @next
    lda slot_x,y
    cpy #2 * 30                 ; (READY and GO, between the seats)
    bne :+
    sec
    sbc #4
    bra @put
:   lda slot_x,y
    bmi @first
    cmp #60
    bcc @first
    cmp #132
    bcc @next
    cmp #204
    bcc @third
    sbc #16
    bra @put
@third:
    sec
    sbc #8
    bra @put
@first:
    clc
    adc #8
@put:
    sta slot_x,y
@next:
    dey
    dey
    bpl @slot
    ldy #2
:   lda slot_flip,y             ; what the heads' own second sprites are is before them, behind the boxes
    and #$CFFF
    ora #$1000
    sta slot_flip,y
    tya
    clc
    adc #4
    tay
    cpy #18
    bne :-
@heads:
    stz head_on
    stz head_on + 2
    stz head_on + 4
    stz head_on + 6
    ldx #0
@head:
    phx
    jsr look_at_head
    plx
    inx
    inx
    cpx #8
    bne @head
    lda bonus_shown
    bne bonus_offsets
    lda sign_there
    beq :+
    jsr intro_seat
    txa                         ; 64 pixels a seat
    asl
    tay
    asl
    asl
    asl
    asl
    clc
    adc #32
    sec
    sbc slot_x,y
    sta bonus_x
    jsr bonus_places
    ; until the layer has the head, its eyes and hand wait too (the plates with them)
    jsr intro_seat
    txa
    bmi :+
    lda shown_who,x
    bpl :+
    ldy #2 * SLOTS - 2
@wait:
    lda #$0000
    sta slot_depth,y
    dey
    dey
    bpl @wait
:   rts

; where the layer's columns are
bonus_offsets:
    .a16
    ldx #0
    jsr head_offset
    sta bonus_heads_y
    ldx #6
@column:
    jsr head_offset
    ora #$2000
    pha
    txa                         ; its eight columns; a column's entry is the one before its own number
    asl
    asl
    asl
    tay
    pla
    sta offsets - 2 + 2,y
    sta offsets - 2 + 4,y
    sta offsets - 2 + 6,y
    sta offsets - 2 + 8,y
    sta offsets - 2 + 10,y
    sta offsets - 2 + 12,y
    sta offsets - 2 + 14,y
    cpx #0
    beq :+
    sta offsets - 2,y
:   dex
    dex
    bpl @column
    rts

; the offset of the seat X
head_offset:
    .a16
    lda head_on,x
    cmp #1
    bne :+
    lda shown_who,x
    cmp head_who,x
    bne :+
    lda head_y,x
    clc
    adc shown_top,x
    cmp #256
    bcc @on
    cmp #.loword(-8 * HEAD_ROWS)
    bcc :+                      ; (so far above the screen that the map, which goes round, would show it below)
@on:
    eor #$FFFF                  ; (the console shows a layer's line 1 first)
    and #$01FF
    rts
:   lda #HEAD_AWAY
    rts

; the player's object X: is it a head that the layer has? Its seat is where it stands: the second round's are by character
look_at_head:
    .a16
    txa
    asl
    tay                         ; its slot, two of them a player
    lda slot_depth,y
    bne :+
    rts
:   phx
    lda f:player_objects,x
    tax
    lda f:$40000A,x
    sta work_2                  ; its two zooms
    lda f:$400004,x
    plx
    and #$7FFF
    sta work
    lda bonus_shown
    beq @here                   ; (the one who shows the game: intro_seat)
    lda slot_x,y
    bpl :+
    lda #0
:   cmp #256
    bcc :+
    lda #255
:   lsr
    lsr
    lsr
    lsr
    lsr
    and #$0006
    tax
@here:
    lda slot_y,y
    sec
    sbc slot_z,y
    sta head_y,x
    lda work
    and #$00FF
    sec
    sbc #$000A
    cmp #5
    bcs @sprite
    sta head_who,x
    lda work
    xba
    and #$00FF
    sta work
    lda bonus_round
    cmp #2
    beq @slapped
    ; a balloon: its two sizes
    lda head_who,x
    cmp #KRUSTY
    bne @family
    lda work
    cmp #$002C
    beq @balloon
@sprite:
    rts
@family:
    lda work
    cmp #$0005                  ; (the small face is a sprite still)
    beq @soon
    cmp #$0006
    bne @sprite
@balloon:
    lda #1
    bra :+
@soon:
    lda #$B0B0
    sta work_2
    lda #2
:   sta head_on,x
    phx
    lda work_2
    and #$00FF
    tax
    lda f:bonus_zooms,x
    and #$00FF
    sec
    sbc #BONUS_FIRST_WIDTH
    bcs :+
    lda #0
:   pha
    lda work_2
    xba
    and #$00FF
    tax
    lda f:bonus_zooms,x
    and #$00FF
    sta work_2
    pla
    plx
    sta head_across,x
    lda work_2
    sta head_down,x
    lda head_on,x
    cmp #1
    bne @near746
    jmp hide_head
@near746:
    rts

@slapped:
    lda head_who,x
    cmp #KRUSTY
    beq @sprite
    lda work
    cmp #$0008
    beq @face
    cmp #$000A
    beq @pose
    cmp #$0009
    bne @sprite
    ; which of the steps it is at
    lda head_who,x
    asl
    asl
    asl
    asl
    phx
    tax
    lda #13
    sta work
:   lda f:bonus_rocks,x
    beq @step                   ; (not one of them: the first)
    cmp slot_wanted,y
    beq @found
    inx
    inx
    inc work
    bra :-
@step:
    lda #13
    sta work
@found:
    plx
    lda work
    bra @state
@pose:
    lda work_2
    beq :+
    cmp #$4040
    beq :+
    lda #12
    bra @state
:   lda #11
    bra @state
@face:
    lda work_2
    xba                         ; across, down
    cmp #$2E70
    beq @narrow
    cmp #$4E36
    beq @wide
    cmp #$6824
    beq @flat
    and #$FF00
    cmp #$3600
    beq :+
    lda #0
    bra :++
:   lda #4
:   sta work
    ; and how far to the side
    lda bonus_shown
    beq @shift                  ; (the one who shows it is where the layer is)
    txa
    asl
    asl
    asl
    asl
    asl
    eor #$FFFF
    sec
    adc slot_x,y
    sec
    sbc #32
    beq @shift
    bmi @left
    cmp #5
    bcs :+
    lda #2
    bra @by
:   lda #3
    bra @by
@left:
    lda #1
@by:
    clc
    adc work
    bra @state
@shift:
    lda work
    bra @state
@narrow:
    lda #8
    bra @state
@wide:
    lda #9
    bra @state
@flat:
    lda #10
@state:
    sta head_across,x
    lda #1
    sta head_on,x
    jsr squash_eyes
hide_head:
    lda #$0000
    sta slot_wanted,y
    sta slot_depth,y
    rts

; the eyes of the seat X, whose head's slot is Y: in the size that the head has on the screen
squash_eyes:
    .a16
    phx
    phy
    lda shown_state,x
    bmi @done
    tax
    lda f:state_sizes,x
    and #$00FF
    beq @done
    asl
    sta work
    lda slot_wanted + 2,y
    beq @done
    sta work_2
    ldx #$0000
@look:
    lda f:bonus_eyes,x
    beq @done
    cmp work_2
    bne @next
    lda f:bonus_eyes + 2,x
    cmp slot_wanted_bank + 2,y
    beq @found
@next:
    txa
    clc
    adc #12
    tax
    bra @look
@found:
    txa
    clc
    adc work
    tax
    lda f:bonus_eyes + 2,x
    sta slot_wanted + 2,y
    lda #EYES_BANK
    sta slot_wanted_bank + 2,y
@done:
    ply
    plx
    rts

; what the vertical blank copies besides the sprites' cells
bonus_loads:
    .a16
    lda sign_there
    cmp #1
    bne @heads
    lda late_from
    bne @heads                  ; (with the next)
    ; the sign: in the second layer, and no more in the first
    inc sign_there
    ldx queued
    lda #BONUS_MAP + 32 * BONUS_1_SIGN_ROW
    sta cells_queue,x
    lda #.loword(seat_maps + SEAT_MAP)
    sta cells_queue + 2,x
    lda #BONUS_HEADS_MAP + 32 * BONUS_1_SIGN_ROW
    sta cells_queue + 8,x
    lda #.loword(seat_maps + 2 * SEAT_MAP)      ; (nothing)
    sta cells_queue + 10,x
    lda #$007E
    sta cells_queue + 4,x
    sta cells_queue + 12,x
    lda #64 * BONUS_1_SIGN_ROWS
    sta cells_queue + 6,x
    sta cells_queue + 14,x
    txa
    clc
    adc #16
    sta queued
    rts
@heads:
    lda bonus_shown
    bne :+
    lda sign_there              ; (until then the layer is the sign's)
    beq @none
:   lda late_from
    bne @none
    ; the bytes that are left
    lda #BONUS_BYTES
    ldx #0
:   cpx queued
    bcs :+
    sec
    sbc cells_queue + 6,x
    inx
    inx
    inx
    inx
    inx
    inx
    inx
    inx
    bra :-
:   sta bytes_left
    lda bonus_round
    cmp #2
    beq @blocks
    jsr scaled_heads
    bra @hides
@blocks:
    jsr load_heads
@hides:
    ; the seats are shown when all the heads are there
    lda bonus_hides
    beq @none
    dec bonus_hides
    beq @none
    ldx #6
:   lda head_on,x
    beq :+
    lda shown_who,x
    cmp head_who,x
    bne @none
:   dex
    dex
    bpl :--
    lda bonus_hides
    cmp #18                     ; (the arcade's code has put them there)
    bcs @none
    stz bonus_hides
@none:
    rts

; A bytes from bank Y to the video RAM's X: one more for the queue. From 'work'
queue_bytes:
    .a16
    phx
    ldx queued
    sta cells_queue + 6,x
    eor #$FFFF
    sec
    adc bytes_left
    sta bytes_left
    lda work
    sta cells_queue + 2,x
    tya
    sta cells_queue + 4,x
    pla
    sta cells_queue,x
    txa
    clc
    adc #8
    sta queued
    rts

; ---- the first round ----
scaled_heads:
    .a16
@again:
    lda scale_state
    bne @near1015
    jmp @ask
@near1015:
    cmp #1
    bne :+
    rts
:   ; the rows that are done
    lda scale_sent
    cmp scale_rows
    bcs @sent
    lda scale_wide
    asl
    asl
    asl
    asl
    asl
    cmp bytes_left
    bcs @full
    pha
    lda queued
    cmp #QUEUE_MOST
    pla
    bcs @full
    pha
    lda scale_sent
    asl
    tax
    lda scale_first
    asl
    asl
    asl
    asl
    asl
    clc
    adc f:scale_places,x
    sta work
    lda scale_sent              ; 128 words a row
    xba
    lsr
    pha
    lda spare_area
    jsr area_place
    sta work_2
    lda scale_first
    clc
    adc work_2
    asl
    asl
    asl
    asl
    clc
    adc 1,s
    plx
    tax
    ldy #$0040
    pla
    jsr queue_bytes
    inc scale_sent
    bra :-
@full:
    rts
@sent:
    lda scale_state
    cmp #3
    bne @full
    lda scale_sent
    cmp scale_total
    bcc @full
    ; all of it is there: the seat changes over
    stz scale_state
    ldx scale_seat
    lda scale_who
    sta shown_who,x
    lda scale_across
    sta shown_across,x
    lda scale_down
    sta shown_down,x
    lda scale_top
    sta shown_top,x
    lda head_area,x
    ldy spare_area
    sta spare_area
    tya
    sta head_area,x
    jsr scaled_map
    jmp bonus_places            ; (the next one in the next frame: the rows are copied in between, and it has the same place for them)
@ask:
    ; the next seat that looks different from what it should
    ldy #4
    ldx scale_seat
@seat:
    inx
    inx
    txa
    and #$0006
    tax
    lda head_on,x
    beq @next
    lda head_who,x
    cmp shown_who,x
    bne @make
    lda head_across,x
    cmp shown_across,x
    bne @make
    lda head_down,x
    cmp shown_down,x
    bne @make
@next:
    dey
    bne @seat
    rts
@make:
    stx scale_seat
    lda head_who,x
    sta scale_who
    lda head_across,x
    sta scale_across
    lda head_down,x
    sta scale_down
    lda head_who,x
    asl
    tay
    lda head_places,y
    sta scale_head
    stz scale_sent
    stz scale_rows
    lda #1
    sta scale_state
    rts

; the offsets again, once a seat has changed over
bonus_places:
    .a16
    lda bonus_shown
    beq :+
    jmp bonus_offsets
:   jsr intro_seat
    jsr head_offset
    sta bonus_heads_y
    rts

; the seat of the one who shows the game, or the first
intro_seat:
    .a16
    ldx #6
:   lda head_on,x
    bne :+
    dex
    dex
    bne :-
:   rts

; the first tile of the area A
area_place:
    .a16
    sta work_2
    asl
    clc
    adc work_2
    asl
    asl
    asl
    clc
    adc work_2
    asl
    asl
    asl
    clc
    adc #8
    rts

; the map of the seat X, whose area has just come
scaled_map:
    .a16
    lda head_area,x
    jsr area_place
    sta work
    lda shown_who,x
    clc
    adc #3
    xba
    asl
    asl
    ora work
    sta work                    ; its first tile's word
    lda #1
    sta seat_dirty,x
    txa
    xba                         ; 512 bytes a seat
    tax
    ldy #0
@column:
    phx
    cpy scale_first
    bcc @empty
    tya
    sec
    sbc scale_first
    cmp scale_wide
    bcs @empty
    lda scale_total
    sta work_2
    tya
    clc
    adc work
:   sta seat_maps,x
    clc
    adc #8
    inx
    inx
    dec work_2
    bne :-
    lda scale_total
    bra @rest
@empty:
    lda #0
@rest:
    cmp #HEAD_ROWS
    bcs @next
    stz seat_maps,x
    inx
    inx
    inc a
    bra @rest
@next:
    pla
    clc
    adc #64
    tax
    iny
    cpy #8
    bne @column
    rts

; ---- the second round ----
load_heads:
    .a16
    lda come_turn
    inc a
    inc a
    and #$0006
    sta come_turn
    tax
    ldy #4
@seat:
    phy
    phx
    jsr load_head
    plx
    ply
    inx
    inx
    txa
    and #$0006
    tax
    dey
    bne @seat
    jmp bonus_places

load_head:
    .a16
    lda head_on,x
    bne :+
@none:
    rts
:   lda head_who,x
    cmp shown_who,x
    bne @other
    lda head_across,x
    cmp shown_state,x
    beq @there
@other:
    lda head_across,x
    jsr find_record
    jsr block_there
    bcc @load
    jsr show_state_map
@there:
    ; as it should be: the other shifts' block, if nothing else is coming
    lda come_block,x
    bne @load_on
    lda shown_state,x
    cmp #8
    bcs @none
    eor #PAIR_STATE
    jsr find_record
    jsr block_there
    bcs @none
    bra @begin
@load:
    lda come_block,x
    bne @load_on
@begin:
    jsr come_begin
@load_on:
    ; as much of it as there is time for
    lda bytes_left
    bmi @none
    and #$FFE0
    beq @none
    cmp come_left,x
    bcc :+
    lda come_left,x
:   pha
    lda queued
    cmp #QUEUE_MOST
    pla
    bcs @none
    pha
    lda come_from,x
    sta work
    clc
    adc 1,s
    sta come_from,x
    lda come_left,x
    sec
    sbc 1,s
    sta come_left,x
    lda come_to,x
    sta work_2
    lda 1,s
    lsr
    clc
    adc come_to,x
    sta come_to,x
    ldy come_bank,x
    pla
    phx
    ldx work_2
    jsr queue_bytes
    plx
    lda come_left,x
    bne @later
    ; it is there, with this frame
    txa
    asl
    clc
    adc come_half,x
    tay
    lda come_block,x
    sta half_block,y
    stz come_block,x
    lda head_across,x
    cmp shown_state,x
    bne :+
    lda head_who,x
    cmp shown_who,x
    beq @later
:   lda head_across,x
    jsr find_record
    jsr block_there
    bcc @later
    jmp show_state_map
@later:
    rts

; b_record: the picture of the seat X's head in the state A
find_record:
    .a16
    phx
    pha
    lda head_who,x
    asl
    clc
    adc head_who,x
    asl
    asl
    asl                         ; 24 states
    clc
    adc 1,s
    asl
    asl
    tax
    pla
    lda f:bonus_pictures,x
    sta b_record
    lda f:bonus_pictures + 2,x
    sta b_record + 2
    plx
    rts

; has the seat X its block? C set: in the half Y, 0 or 2
block_there:
    .a16
    ldy #6
    lda [b_record],y
    sta work
    txa
    asl
    tay
    lda half_block,y
    cmp work
    bne :+
    ldy #0
    sec
    rts
:   lda half_block + 2,y
    cmp work
    bne :+
    ldy #2
    sec
    rts
:   clc
    rts

; the block of b_record to the half of the seat X that is not on the screen
come_begin:
    .a16
    lda half_shown,x
    eor #2
    sta come_half,x
    txa
    asl
    clc
    adc come_half,x
    tay
    lda #0
    sta half_block,y
    tya                         ; 128 tiles, of which the first is none
    xba
    asl
    asl
    clc
    adc #16
    sta come_to,x
    lda [b_record]
    sta come_from,x
    ldy #2
    lda [b_record],y
    sta come_bank,x
    ldy #4
    lda [b_record],y
    sta come_left,x
    ldy #6
    lda [b_record],y
    sta come_block,x
    rts

; the seat X shows b_record, which it has in its half Y
show_state_map:
    .a16
    tya
    sta half_shown,x
    lda head_across,x
    sta shown_state,x
    lda head_who,x
    sta shown_who,x
    lda #1
    sta seat_dirty,x
    ldy #8
    lda [b_record],y
    sta shown_top,x
    ldy #10
    lda [b_record],y
    sta work_2
    ; its first tile, and the palette
    txa
    asl
    clc
    adc half_shown,x            ; 64 tiles each
    xba
    lsr
    lsr
    sta work
    lda shown_who,x
    clc
    adc #3
    xba
    asl
    asl
    ora work
    sta work
    phx
    txa
    xba
    tax                         ; the map, a column after the other; the record has row after row
    phb
    ldy b_record
    BYTE_A
    lda b_record + 2
    pha
    plb
    WORD_A
    lda #HEAD_ROWS
    sta b_record
@row:
    clc
.repeat 8, N
    lda a:12 + 2 * N,y
    beq :+
    adc work
:   sta f:$7E0000 + seat_maps + 64 * N,x
.endrepeat
    inx
    inx
    dec b_record
    tya
    clc
    adc #16
    tay
    dec work_2
    bne @row
    lda #0
@empty:
    ldy b_record
    beq @done
    bmi @done
.repeat 8, N
    sta f:$7E0000 + seat_maps + 64 * N,x
.endrepeat
    inx
    inx
    dec b_record
    bra @empty
@done:
    plb
    plx
    rts

; ---- the results ----
; a seat's box a frame: from the arcade's tiles to the second layer's
bonus_box:
    .a16
    lda late_from
    ora bonus_hides
    beq :+
@none:
    rts
:   lda queued
    cmp #QUEUE_MOST
    bcs @none
    lda box_seat
    inc a
    inc a
    and #$0006
    sta box_seat
    lsr                         ; 9 of the arcade's columns a seat
    sta work
    asl
    asl
    asl
    adc work
    adc #64 * 11 + 15
    tax
    lda f:TEXT_LAYER,x
    and #$00FF
    cmp #OUTSIDE
    bne :+
    ldy box_seat
    lda box_shown,y
    beq @none
:   ; is it another than the one that is shown? (a sum of its letters, for the whole takes half a frame)
    phx
    ldy #7
    lda #0
@sum:
.repeat 4, N
    asl
    adc f:TEXT_LAYER + 2 * N,x
.endrepeat
    pha
    txa
    clc
    adc #64
    tax
    pla
    dey
    bne @sum
    plx
    ldy box_seat
    cmp box_sum,y
    bne :+
    rts
:   sta box_sum,y
    lda #1
    sta box_shown,y
    ; the colours
    lda f:TEXT_LAYER + $0800,x
    and #$00FF
    ldy #$2000
    cmp #$00B2
    bne :+
    ldy #$2000 | 2 << 10
:   sty work_2
    ldy #14
    lda #0
:   sta box_uppers,y
    dey
    dey
    bpl :-
    ldy #0
@cell:                          ; X in the arcade's map, Y in box_rows
    phy
    lda #0
    cpy #7 * 16
    bcs :+
    lda f:TEXT_LAYER,x
    and #$007F
    tay
    lda [b_codes],y
    and #$003F
:   sta work
    lda 1,s
    and #$000E
    tay
    lda box_uppers,y
    xba
    lsr
    lsr                         ; 64 a code
    ora work
    pha
    lda work
    sta box_uppers,y
    ply
    lda [b_pairs],y
    and #$00FF
    beq @behind
    clc
    adc box_first
    ora work_2
    bra @put
@behind:
    ; (what is there without a box)
    lda 1,s
    and #$000E
    sta work
    lda 1,s
    and #$0070
    asl
    asl
    ora work
    sta work
    lda box_seat
    asl
    asl
    asl
    adc work
    adc #64 * BOX_ROW
    tay
    lda [b_behind],y
@put:
    ply
    sta box_rows,y
    inx
    iny
    iny
    tya
    and #$000F
    bne :+
    txa
    clc
    adc #64 - 8
    tax
:   cpy #128
    bne @cell
    ; its rows
    lda #.loword(box_rows)
    sta work
    lda box_seat
    asl
    asl
    clc
    adc #BONUS_MAP + 32 * BOX_ROW
    tax
    ldy #$007E
:   lda #16
    phx
    jsr queue_bytes
    lda work
    clc
    adc #16
    sta work
    pla
    clc
    adc #32
    tax
    lda work
    cmp #.loword(box_rows) + 128
    bne :-
    rts

; ---- the vertical blank, in place of nmi_fast's own from the scrolls on ----
bonus_vblank:
    .a16
    jsr copy_cells
    BYTE_A
    ldx #$1801
    stx $4300
    lda #$7E
    sta $4304
    lda #$81                    ; the seats' maps, by column
    sta $2115
    ldx #0
@seat:
    lda seat_dirty,x
    bne @near1676
    jmp @next
@near1676:
    stz seat_dirty,x
    WORD_A
    txa
    xba
    clc
    adc #.loword(seat_maps)
    tay
    txa
    asl
    asl
    clc
    adc #BONUS_HEADS_MAP
    BYTE_A
.repeat 8, N
    WORD_A
    sta $2116
    sty $4302
    inc a
    pha
    lda #2 * HEAD_ROWS
    sta $4305
    tya
    clc
    adc #64
    tay
    BYTE_A
    lda #$01
    sta $420B
    WORD_A
    pla
    BYTE_A
.endrepeat
@next:
    inx
    inx
    cpx #8
    beq @near1713
    jmp @seat
@near1713:
    lda #$80
    sta $2115
    lda bonus_shown
    cmp #BONUS_ROAD
    beq :+
    ldx #BONUS_OFFSETS
    stx $2116
    ldx #.loword(offsets)
    stx $4302
    ldx #62
    stx $4305
    lda #$01
    sta $420B
:   lda bonus_x
    sta $210D
    lda bonus_x + 1
    sta $210D
    lda bonus_heads_y
    sta $210E
    lda bonus_heads_y + 1
    sta $210E
    stz $210F
    stz $210F
    lda bonus_back_y
    sta $2110
    lda bonus_back_y + 1
    sta $2110
    stz $2121
    lda bonus_hides
    beq :+
    stz $2122
    stz $2122
    stz $212C
    bra :++
:   lda bonus_back
    sta $2122
    lda bonus_back + 1
    sta $2122
:   lda #$0F
    sta $2100
    WORD_A
    stz frame_ready
    inc frame_count
    jmp nmi_done

; ---- the SA-1's: a frame of the round (JOB_BONUS) ----
update_bonus:
    .a16
    .i16
    jsr frame_begins
    lda a:bonus_state - ON_SA1
    beq @intro
    cmp #BONUS_CONTEST
    beq @contest
    cmp #BONUS_WAIT
    bne :+
    jmp @wait
:   jmp @road
@intro:
    lda a:bonus_time
    inc a
    sta a:bonus_time
    cmp #INTRO_FRAMES
    bcs @begins
    cmp #INTRO_SKIPS
    bcc :+
    jsr bonus_pressed
    bne @begins
:   BYTE_A
    lda a:bonus_round - ON_SA1
    dec a
    jsl bonus_intro_far
    WORD_A
    jmp @moved
@begins:                        ; the contest, from the next frame on
    jsr no_objects
    BYTE_A
    lda a:bonus_round - ON_SA1
    cmp #1
    bne :+
    stz a:SCENE_STATE
:   lda #3
    sta <PHASE
    WORD_A
    lda #BONUS_CONTEST
    jmp @now
@contest:
    BYTE_A
    lda a:bonus_round - ON_SA1
    dec a
    jsl bonus_contest_far
    WORD_A
    lda <PHASE
    and #$00FF
    cmp #3
    beq @moved
    stz a:bonus_time
    lda a:bonus_round - ON_SA1
    cmp #2
    beq :+
    lda #BONUS_DONE
    bra @now
:   lda #BONUS_WAIT
    bra @now
@wait:
    inc a:bonus_time
    lda a:bonus_time
    cmp #WAIT_FRAMES
    bcc @moved
    stz a:bonus_time
    jsr no_objects
    lda <PLAYING
    and #$000F
    sta a:bonus_there - ON_SA1
    ; the sign of the television station is an object (placement 13)
    ldx #road_object_end - road_object - 2
:   lda f:road_object,x
    sta a:OBJECTS + 8 * $60,x
    dex
    dex
    bpl :-
    lda #$2000
    sta a:road_back
    stz a:road_front
    lda #BONUS_ROAD
@now:
    sta a:bonus_state - ON_SA1
@moved:
    lda <$AC                    ; the camera stands still
    sta <$AF
    lda <$B2
    sta <$B5
    stz <$DE
    BYTE_A
    stz <$92
    jsl objects_move_far
    WORD_A
    lda <$C5
    xba
    sta a:bonus_y - ON_SA1
    lda a:bonus_state - ON_SA1
    cmp #BONUS_ROAD
    bne :+
    lda a:road_back
    xba
    and #$00FF
    cmp #$0080                  ; (at last it is above the map's beginning)
    bcc @above
    ora #$FF00
@above:
    sta a:bonus_y - ON_SA1
    lda a:road_front
    xba
    and #$00FF
    sta a:bonus_faces_y - ON_SA1
:   jsr show_objects
    jmp show_state
@road:
    inc a:bonus_time
    lda a:bonus_time
    cmp #ROAD_FRAMES
    bcs @done
    cmp #ROAD_SKIPS
    bcc :+
    jsr bonus_pressed
    bne @done
    lda a:bonus_time
:   ldx #$0000
    cmp #ROAD_HOLDS
    bcc :+
    cmp #ROAD_PANS
    bcs :+
    lda a:road_back
    sec
    sbc #$0080
    sta a:road_back
    lda a:road_front
    clc
    adc #$0040
    sta a:road_front
    ldx #$80FF                  ; (its y's speed, high byte first)
:   stx a:OBJECTS + 8 * $60 + $14
    jmp @moved
@done:
    lda #BONUS_DONE
    jmp @now

; a button that has just gone down
bonus_pressed:
    .a16
    lda <CONTROLS + 2
    ora <CONTROLS + 6
    ora <CONTROLS + 10
    ora <CONTROLS + 14
    and #$0030
    rts

no_objects:
    .a16
    ldx #SLOTS * $60 - 2
:   stz a:OBJECTS,x
    dex
    dex
    bpl :-
    rts

; ---- and what it does between its jobs: a line of a head, from scale_head's pixels to tiles (bonus.py's balloon) ----
SCALE_PAGE  = $0610             ; its direct page for it
SL_ROW      = $00               ; the pixels' line, in bank 41,
SL_BYTES    = $02               ; and how far it is to the next
SL_OUT      = $04               ; the tiles' line
SL_BEFORE   = $08               ; the one before it
SL_AT       = $0C               ; how far down the pixels this is, in 64ths; what a line adds
SL_ZOOM     = $0E
SL_SHOWN    = $10               ; the pixels' line that the last one showed
SL_LINES    = $12               ; the lines to come
SL_IN_TILE  = $14
SL_TABLE    = $16
SL_LEFT     = $18
SL_ONE      = $1A
SL_TWO      = $1C
SL_LINE     = $1E
scale_step:
    .a16
    .i16
    lda a:scale_state - ON_SA1
    beq @none
    cmp #3
    bne :+
@none:
    rts
:   phd
    pea SCALE_PAGE
    pld
    cmp #1
    beq @new
    jmp @line
@new:
    lda a:scale_down - ON_SA1
    asl
    asl
    asl
    ldx a:scale_head - ON_SA1
    clc
    adc f:$410000,x
    clc
    adc a:scale_head - ON_SA1
    tay                         ; its height
    lda a:scale_across - ON_SA1     ; 132 bytes a width
    xba
    lsr
    sta z:SL_ONE
    lda a:scale_across - ON_SA1
    asl
    asl
    adc z:SL_ONE
    adc f:$410002,x
    adc a:scale_head - ON_SA1
    sta z:SL_TABLE
    lda f:$410004,x
    clc
    adc a:scale_head - ON_SA1
    sta z:SL_ROW
    lda f:$410006,x
    sta z:SL_BYTES
    tyx
    lda f:$410000,x
    sta z:SL_LINES
    clc
    adc #7
    lsr
    lsr
    lsr
    sta a:scale_total - ON_SA1
    lda f:$410002,x
    sta a:scale_top - ON_SA1
    lda f:$410004,x
    sta z:SL_AT
    lda f:$410006,x
    sta z:SL_ZOOM
    ldx z:SL_TABLE
    lda f:$410000,x
    sta a:scale_first - ON_SA1
    asl
    asl
    asl
    asl
    adc #4
    adc z:SL_TABLE
    sta z:SL_TABLE
    lda f:$410002,x
    sta a:scale_wide - ON_SA1
    stz z:SL_SHOWN
    stz z:SL_IN_TILE
    lda #$FFFF                  ; (nothing to copy yet)
    sta z:SL_LINE
    lda #$0040
    sta z:SL_OUT + 2
    sta z:SL_BEFORE + 2
    lda #2
    sta a:scale_state - ON_SA1
    pld
    rts
@line:
    ; where it goes
    lda a:scale_rows - ON_SA1
    asl
    tax
    lda a:scale_first - ON_SA1
    asl
    asl
    asl
    asl
    asl
    clc
    adc f:scale_places,x
    clc
    adc z:SL_IN_TILE
    sta z:SL_OUT
    lda a:scale_wide - ON_SA1
    sta z:SL_LEFT
    lda z:SL_LINES
    bne :+
    jmp @empty
:   dec z:SL_LINES
    ; down to its line of the pixels
    lda z:SL_AT
    lsr
    lsr
    lsr
    lsr
    lsr
    lsr
    tay
:   cpy z:SL_SHOWN
    beq :+
    lda z:SL_ROW
    clc
    adc z:SL_BYTES
    sta z:SL_ROW
    inc z:SL_SHOWN
    bra :-
:   lda z:SL_AT
    clc
    adc z:SL_ZOOM
    sta z:SL_AT
    cpy z:SL_LINE
    beq @again
    sty z:SL_LINE
    phb
    pea $4141
    plb
    plb
    ldx z:SL_TABLE
@tile:
    ldy a:0,x
    lda (SL_ROW),y
    asl
    ldy a:2,x
    ora (SL_ROW),y
    asl
    ldy a:4,x
    ora (SL_ROW),y
    asl
    ldy a:6,x
    ora (SL_ROW),y
    sta z:SL_ONE
    ldy a:8,x
    lda (SL_ROW),y
    asl
    ldy a:10,x
    ora (SL_ROW),y
    asl
    ldy a:12,x
    ora (SL_ROW),y
    asl
    ldy a:14,x
    ora (SL_ROW),y
    sta z:SL_TWO
    and #$0F0F
    pha
    lda z:SL_ONE
    and #$0F0F
    asl
    asl
    asl
    asl
    ora 1,s
    sta [SL_OUT]
    lda z:SL_TWO
    and #$F0F0
    lsr
    lsr
    lsr
    lsr
    sta 1,s
    lda z:SL_ONE
    and #$F0F0
    ora 1,s
    ldy #16
    sta [SL_OUT],y
    pla
    lda z:SL_OUT
    clc
    adc #32
    sta z:SL_OUT
    txa
    clc
    adc #16
    tax
    dec z:SL_LEFT
    bne @tile
    plb
    bra @next
@again:
    ; the same as the line before, which can be in the row before
    lda z:SL_IN_TILE
    beq :+
    lda z:SL_OUT
    dec a
    dec a
    bra :++
:   lda z:SL_OUT
    sec
    sbc f:scale_places,x
    clc
    adc f:scale_places - 2,x
    adc #14
:   sta z:SL_BEFORE
    ldy #0
:   lda [SL_BEFORE],y
    sta [SL_OUT],y
    tya
    clc
    adc #16
    tay
    lda [SL_BEFORE],y
    sta [SL_OUT],y
    tya
    clc
    adc #16
    tay
    dec z:SL_LEFT
    bne :-
    bra @next
@empty:                         ; the last tiles' rest
    ldy #0
:   lda #0
    sta [SL_OUT],y
    tya
    clc
    adc #16
    tay
    lda #0
    sta [SL_OUT],y
    tya
    clc
    adc #16
    tay
    dec z:SL_LEFT
    bne :-
@next:
    lda z:SL_IN_TILE
    inc a
    inc a
    sta z:SL_IN_TILE
    cmp #16
    bne @on
    stz z:SL_IN_TILE
    lda a:scale_rows - ON_SA1
    inc a
    sta a:scale_rows - ON_SA1
    lda z:SL_LINES
    bne @on
    lda #3
    sta a:scale_state - ON_SA1
@on:
    pld
    rts

.rodata
; where the made tiles' rows are in the cartridge's RAM: around the arcade's tiles of the results and their colours
scale_places:
    .word $2000, $2100, $2500, $2600, $2700, $2800, $2900
.repeat 18, N
    .word $2C80 + $0100 * N
.endrepeat
state_sizes:    .byte 0, 0, 0, 0, 1, 1, 1, 1, 2, 3, 4, 0, 1
.res 11, 0                      ; (by the state of a slapped head: which of the eyes' sizes, 0 the plain one)
road_object:    .byte $80, 0, 0, 0, $A4, $08, 0, 0, 9, 0, 0, 0, 0, $E0, 0, 0, 0, 0, $80, 0, 0, 0, 1, $10
road_object_end:
first_boxes:    .word BONUS_1_FIRST_BOX, BONUS_2_FIRST_BOX
.assert .loword(bonus_1_tv_tiles) = .loword(bonus_2_tv_tiles) && .loword(bonus_1_tv_map) = .loword(bonus_2_tv_map), error, "the television"
.assert .loword(bonus_1_sign_map) = .loword(bonus_2_sign_map) && .loword(bonus_1_tv_palettes) = .loword(bonus_2_tv_palettes), error, "the sign"
.assert .loword(bonus_1_arcade_ram) = .loword(bonus_2_arcade_ram) && .loword(bonus_1_spawn_list) = .loword(bonus_2_spawn_list), error, "the rounds' RAM"
.code
