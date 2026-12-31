; power.s: stage 8's pictures in the console's program, included by main.s: the yard of the power plant, where the stage begins, and
; the views of its end. Each is a picture in both layers (convert.py's yard and views); the arcade's code moves who is in them, as
; stage_8_scenes.c and stage_ends.c have it. The last view has the staff's names over it, in the bars' layer (staff_roll), and grows dark.
; And the hole that the robot breaks in the wall of the street
YARD_CAMERA   = 16              ; (the arcade shows 288 pixels, from its layers' 0 on)
FRONT_WIDE    = (LAYER_B_MAP >> 8) | 1  ; the front layer's map: 64 x 32,
FRONT_HIGH    = (LAYER_B_MAP >> 8) | 2  ; or 32 x 64

.bss
gorge_shown:    .res 2          ; the view that is there, 0 the street
wave_on:        .res 2          ; (gorge.s's, for the vertical blank: never)
front_map:      .res 2          ; what 2107 gets
front_x:        .res 2          ; how much further than the camera the layers are
back_x:         .res 2
back_y:         .res 2
hole_done:      .res 2          ; the columns of the wall that the robot's hole has taken
.code
gorge_begin:
    .a16
    stz gorge_shown
    stz wave_on
    stz front_x
    stz back_x
    stz back_y
    stz hole_done
    lda #FRONT_WIDE
    sta front_map
    rts

wave_nmi:
    jmp card_nmi

; the yard, in place of begin_street: its layers, no bars and no faces
yard_begin:
    .a16
    .i16
    jsr screen_off
    jsr gorge_begin
    lda #FRONT_HIGH
    sta front_map
    BYTE_A
    stz $210B                   ; (the two layers' tiles are together)
    lda #$80
    sta $2115
    ldx #$1801
    stx $4300
    COPY_TO_VIDEO 0, s0_tiles, s0_tiles_size
    COPY_TO_VIDEO LAYER_A_MAP, s0_map, 4096
    COPY_TO_VIDEO LAYER_B_MAP, (s0_map + 4096), 4096
    lda #$13
    sta $212C
    sta layers_shown
    WORD_A
    lda SC_COLOURS
    ldx SC_COLOURS + 2
    jsr palettes_begin
    stz cycle_wait
    stz row_next
    stz late_done
    lda #YARD_CAMERA
    sta camera_x
    stz camera_y
    stz camera_y_low
    stz camera_x_low
    lda #64
    sta next_column             ; (no column comes)
    stz column_job
    dec column_job
    jmp screen_on

; the end's views (convert.py's views), by the arcade's scene's state (stage_ends.c): the two faces, of which the front layer has a second
; picture beside the first; the family together, in the street's back layer; its portrait. They have sounds of their own
FACES_STATE   = 2
SWITCH_STATE  = 4               ; the second picture of the faces,
LAST_STATE    = 5               ; and the first again
REUNION_STATE = 6
FAMILY_STATE  = 7
VIEW_CAMERA   = 16              ; (the arcade shows 288 pixels, from its layers' 0 on)
SWITCH_X      = 256             ; (beside the first in the layer's map: convert.py's picture_of)
REUNION_X     = $038D + 32 - VIEW_CAMERA        ; where the arcade has the street's layer then
REUNION_Y     = $001F
END_SOUNDS    = SCENES          ; (the set after the scenes')

; a view's layers to the video RAM
.macro SHOW_VIEW name, colours, front
    BYTE_A
    COPY_TO_VIDEO 0, {.ident(.concat(.string(name), "_tiles"))}, {.ident(.concat(.string(name), "_tiles_size"))}
    COPY_TO_VIDEO LAYER_A_MAP, {.ident(.concat(.string(name), "_map"))}, 4096
.if front
    COPY_TO_VIDEO LAYER_B_MAP, {(.ident(.concat(.string(name), "_map")) + 4096)}, 4096
.endif
    COPY_COLOURS 16, {.ident(.concat(.string(name), "_palettes"))}, colours
    WORD_A
.endmacro

ask_gorge:
    .a16
    lda stage_phase
    cmp #PHASE_VIEWS
    bne @done
    lda gorge_state
    ldx gorge_shown
    bne @shown
    cmp #FACES_STATE
    bcs @faces
@done:
    rts
@shown:
    cpx #2
    beq @reunion
    bcs @done
    cmp #REUNION_STATE
    bcc :+
    jmp @together
:   ldy #$0000
    cmp #SWITCH_STATE
    bne :+
    ldy #SWITCH_X
:   sty front_x
    rts
@reunion:
    cmp #FAMILY_STATE
    bcc @done
    jmp @family
@faces:
    ; the sounds first: it is dark, and what the arcade's code asks for in this frame comes after this
    jsr screen_dark
    jsr sound_leave
    lda scene_number
    pha
    lda #END_SOUNDS
    sta scene_number
    jsr sound_boot
    pla
    sta scene_number
    lda #1
    jsr view_begin
    SHOW_VIEW faces, FACES_PALETTES_BYTES, 1
    lda #.loword(faces_colours)
    ldx #^faces_colours
    ldy #$0013
    jmp view_on
@together:
    lda #2
    jsr view_begin
    SHOW_VIEW reunion, REUNION_PALETTES_BYTES, 0
    stz front_x
    lda #REUNION_X
    sta back_x
    lda #REUNION_Y
    sta back_y
    lda #.loword(reunion_colours)
    ldx #^reunion_colours
    ldy #$0012
    jmp view_on
@family:
    lda #3
    jsr view_begin
    SHOW_VIEW portrait, PORTRAIT_PALETTES_BYTES, 1
    stz back_x
    stz back_y
    lda #.loword(portrait_colours)
    ldx #^portrait_colours
    ldy #$0013
    jsr view_on
    lda #.loword(portrait_steps)
    jmp cycle_begin

; the view A: its group, unpacked in the dark, no bars, no faces, no sprite
view_begin:
    .a16
    pha
    jsr screen_dark
    lda 1,s
    clc
    adc #GORGE_GROUP - 1
    jsr unpack_group
    jsr screen_off
    pla
    sta gorge_shown
    stz cycle_wait
    lda #FRONT_WIDE
    sta front_map
    BYTE_A
    stz $210B                   ; (the two layers' tiles are together)
    lda #$80
    sta $2115
    WORD_A
    lda #$1801
    sta $4300
    rts

; and the end of it: the sprites' colours A, bank X; the layers Y
view_on:
    .a16
    phy
    jsr palettes_begin
    pla
    BYTE_A
    sta $212C
    sta layers_shown
    WORD_A
    lda #VIEW_CAMERA
    sta camera_x
    stz camera_y
    lda back_y
    sta layer_a_down
    jmp screen_on

; ---- the way home, under the staff's names: the console's alone, as the arcade's recording has it (convert.py's views) ----
ROLL_VIEW     = 4
.bss
roll_at:        .res 2          ; the frame,
roll_next:      .res 2          ; what comes next of what the family does,
roll_card:      .res 2          ; of the cards,
roll_step:      .res 2          ; and of the steps to the dark
card_from:      .res 4          ; the card for the vertical blank; 0: none
.code
staff_roll:
    .a16
    .i16
    lda #ROLL_VIEW
    jsr view_begin
    SHOW_VIEW night, NIGHT_PALETTES_BYTES, 1
    BYTE_A
    COPY_TO_VIDEO HUD_TILES + 8 * 256, card_tiles, CARD_TILES_BYTES
    COPY_COLOURS 8, card_palettes, 16
    lda #$FF                    ; (the third layer's map from its first line on)
    sta $2112
    sta $2112
    ldx #HUD_MAP
    stx $2116
    ldx #$0400
:   stz $2118
    lda #$21                    ; (the 256th tile, the first card tile, is empty)
    sta $2119
    dex
    bne :-
    WORD_A
    jsr clear_slots
    stz roll_at
    stz roll_next
    stz roll_card
    stz roll_step
    stz card_from
    stz front_x
    lda #$FFFF
    sta start_held              ; (one that is down already does not count)
    lda #.loword(night_colours)
    ldx #^night_colours
    ldy #$0017
    jsr view_on
    lda #.loword(night_steps)
    jsr cycle_begin
@frame:
    jsr read_pads
    ; the next card
    ldx roll_card
    lda f:roll_cards,x
    cmp roll_at
    bne @objects                ; (FFFF: no more)
    lda f:roll_cards + 4,x
    sta card_from + 2
    lda f:roll_cards + 2,x
    sta card_from
    txa
    clc
    adc #6
    sta roll_card
@objects:
    ldx roll_next
    lda f:roll_events,x
    cmp roll_at
    bne @colours
    lda f:roll_events + 2,x
    pha
    txa
    clc
    adc #4
    sta roll_next
    plx
    ldy #$0000
@object:
    lda f:roll_steps,x
    sta slot_wanted,y
    beq @none
    lda f:roll_steps + 2,x
    sta slot_wanted_bank,y
    and #$F000
    sta slot_flip,y
    lda #$FFFF
    sta slot_palette,y
    lda f:roll_steps + 4,x
    sta slot_x,y
    lda f:roll_steps + 6,x
    sta slot_y,y
    clc
    adc #$0400                  ; the nearer, the lower on the screen
    sta slot_depth,y
    lda f:roll_steps + 8,x
    sta slot_z,y
    bra :+
@none:
    sta slot_depth,y
:   txa
    clc
    adc #ROLL_STEP
    tax
    iny
    iny
    cpy #2 * ROLL_OBJECTS
    bne @object
@colours:
    jsr roll_darker
    jsr choose_cells
    jsr draw_objects
    jsr sound_frame
    jsr end_frame
    inc roll_at
    lda roll_at
    cmp #ROLL_FRAMES
    bcs @done
    jsr start_buttons
    bne @done                   ; (start: on to the attract mode)
    jmp @frame
@done:
    rts

; four times all but the lights and the names grows darker: the layers' colours, then the sprites' (as gorge.s's white)
roll_darker:
    .a16
    ldx roll_step
    lda f:roll_dark,x
    dec a                       ; (the frame before: the colours as they are now)
    cmp roll_at
    bne :+
    lda #$0001
    sta fade_job
@done:
    rts
:   inc a
    cmp roll_at
    bne @done
    inc roll_step
    inc roll_step
    txa
    asl
    tax                         ; (the tables have long addresses)
    lda f:roll_dark_colours,x
    pha
    lda f:roll_dark_colours + 2,x
    pha
    lda f:roll_dark_layers,x
    sta frame_at
    lda f:roll_dark_layers + 2,x
    sta frame_at + 2
    ldy #222
@layer:
    lda [frame_at],y
    cmp #$FFFF                  ; (one that goes round)
    beq :+
    tyx
    sta f:faded,x
:   dey
    dey
    bpl @layer
    pla
    sta frame_at + 2
    pla
    sta frame_at
    ldy #510
:   lda [frame_at],y
    sta a:arcade_colours,y
    dey
    dey
    bpl :-
    lda #$0002
    sta fade_job
    ; the sprites' that are in use, and the shadows'
    ldy #2
    lda #2 * 8
    jsr load_slot
    ldx #2 * KEPT_SLOTS
:   lda slot_holds,x
    bmi @next
    txy
    jsr load_slot
@next:
    inx
    inx
    cpx #16
    bne :-
    rts

; the vertical blank's: a card
card_nmi:
    .a16
    lda gorge_shown
    beq hole_nmi
    cmp #ROLL_VIEW
    bne @done
    lda card_from
    beq @done
    sta $4302
    stz card_from
    lda #$1801
    sta $4300
    lda #HUD_MAP + 32 * CARD_ROW
    sta $2116
    lda #CARD_BYTES
    sta $4305
    BYTE_A
    lda #$80
    sta $2115
    lda card_from + 2
    sta $4304
    lda #$01
    sta $420B
    WORD_A
@done:
    rts

; or, in the street, the wall where the robot came through, some columns each time: as the arcade has it, from the map's 64th column
; on a row further down
HOLE_AT_ONCE  = 8
hole_nmi:
    .a16
    .i16
    lda scene_number
    beq @done
    lda wall_broken
    beq @done
    lda hole_done
    cmp #HOLE_COLUMNS
    bcs @done
    BYTE_A
    lda #$81                    ; down a column
    sta $2115
    WORD_A
    ldx #HOLE_AT_ONCE
@column:
    lda hole_done
    clc
    adc #HOLE_FIRST .MOD 64
    cmp #64
    bcc :+
    adc #(32 - 64 - 1) & $FFFF            ; (the carry is set; the first screen, a row further down)
    bra @place
:   adc #$0400 - 32                         ; (the second screen's)
@place:
    clc
    adc #LAYER_B_MAP + 32 * HOLE_TOP
    sta $2116
    lda #HOLE_EMPTY
    ldy #HOLE_ROWS / 2
:   sta $2118
    sta $2118
    dey
    bne :-
    inc hole_done
    dex
    bne @column
    BYTE_A
    lda #$80
    sta $2115
    WORD_A
@done:
    rts
.assert HOLE_FIRST .MOD 64 >= 32, error, "the hole's columns"
