; scenes.s: what the stages from the third on have in the console's program (stages.py describes them), included by main.s: their
; scenes, one after the other, each with its record; the sprites' palettes, given as they are needed; a frame's cells drawn from its
; corner; the cemetery's lift; the lightning.

; a scene's record (convert.py's later_data), copied to the SA-1's RAM, where both CPUs have it
SCENE         = $37B0
SC_COLUMNS    = SCENE           ; its map's columns,
SC_LAST       = SCENE + 2       ; the camera's last x,
SC_LOW        = SCENE + 4       ; and its lowest y; where it begins,
SC_START      = SCENE + 6
SC_HEIGHT     = SCENE + 8
SC_SPAWNS     = SCENE + 10      ; the bytes of the stage's list. Then the long addresses:
SC_LAYER_A    = SCENE + 12      ; a layer's map, what its columns bring, and their index
SC_LAYER_B    = SCENE + 24
SC_FLOOR      = SCENE + 36
SC_LIST       = SCENE + 40
SC_RAM        = SCENE + 44      ; the arcade's RAM where it begins, its tiles' RAM, what the picks make different
SC_SPARE      = SCENE + 48
SC_PICKS      = SCENE + 52
SC_COLOURS    = SCENE + 56      ; the arcade's palettes of the sprites,
SC_PALETTES   = SCENE + 60      ; and the console's at first
SC_ROWS       = SCENE + 64      ; the lift's rows of the back layer
SC_SONGS      = SCENE + 68      ; by the stage's part
SC_FLAGS      = SCENE + 76
SC_NUMBER     = SCENE + 78
SC_BYTES      = 80
.assert SCENE + SC_BYTES <= $3800, error, "a scene's record"
HAS_RING      = 1               ; the arcade's floor is in its RAM as it begins
HAS_LIFT      = 2
HAS_BOLT      = 4
HAS_SKY       = 8               ; the back layer goes its own way (gorge.s): all of it is there from the start
SONG_FADES    = $0100           ; of a song: the one before fades out first

.zeropage
nmi_from:       .res 4
nmi_index:      .res 4
.bss
nmi_map:        .res 4
scene_number:   .res 2
layer_a_down:   .res 2          ; the second layer's y
.if STAGE = 4 || STAGE = 7
patch_job:      .res 2          ; the record of patch_records that the NMI is to copy, or FFFF
patch_next:     .res 2          ; the next one, and the first that is not to be copied yet
patch_end:      .res 2
curtain_done:   .res 2          ; stage 7: the curtain's columns that are in the front layer
patch_step:     .res 2          ; how many times the furniture has moved
rise_time:      .res 2
.endif
late_done:      .res 2          ; the furniture has its palette (ask_late)
late_colours:   .res 32
row_next:       .res 2          ; the lift's next row,
row_job:        .res 2          ; and the one the NMI copies, or FFFF
bolt_shown:     .res 2
back_white:     .res 2          ; the backdrop is white, and nothing before it but the bars and the lightning

.code
; the record of the scene scene_number
scene_begin:
    .a16
    .i16
    lda scene_number
    asl
    asl
    asl
    asl
    sta work
    asl
    asl
    adc work                    ; 80 bytes a scene
    tax
    ldy #$0000
:   lda f:scene_records,x
    sta SCENE,y
    inx
    inx
    iny
    iny
    cpy #SC_BYTES
    bne :-
    rts

; its colours, with the screen off. Entered with 8 bits, as 'screen_off' has its DMA
scene_colours:
    .a8
    stz $2121
    ldx #$2200
    stx $4300
    ldx SC_PALETTES
    stx $4302
    lda SC_PALETTES + 2
    sta $4304
    ldx #512
    stx $4305
    lda #$01
    sta $420B
    ldx #$1801
    stx $4300
    rts

; the rest of what begin_street does: the palettes, the lift's first rows over the columns', the lightning's tiles
scene_street:
    .a16
    lda SC_COLOURS
    ldx SC_COLOURS + 2
    jsr palettes_begin
    lda camera_y
    sta layer_a_down
    stz row_next
    stz late_done
.ifdef CYCLES
    lda #.loword(cycle_steps)
    jsr cycle_begin
.endif
.if STAGE = 4 || STAGE = 7
    lda #$FFFF
    sta patch_job
    stz patch_next
    stz patch_end
    stz patch_step
    stz curtain_done
    stz rise_time
.endif
.if PICTURES
    jsr gorge_begin
.endif
    lda SC_FLAGS
    and #HAS_LIFT | HAS_SKY
    beq @no_lift
:   lda row_next
    sta row_job
    jsr copy_row
    inc row_next
    lda row_next
    cmp #32
    bne :-
    lda #$FFFF
    sta row_job
@no_lift:
.ifdef BOLTS
    lda SC_FLAGS
    and #HAS_BOLT
    beq :+
    ldx #$1801
    stx $4300
    BYTE_A
    lda #$80
    sta $2115
    COPY_TO_VIDEO HUD_TILES, bolt_tiles, BOLT_BYTES
    WORD_A
:
.endif
    rts

.ifdef CYCLES
; the layers' colours that go round (convert.py's cycle_table): water. From the table A on
.zeropage
cycle_from:     .res 2
cycle_at:       .res 2
cycle_wait:     .res 2
.code
cycle_begin:
    .a16
    sta cycle_from
    sta cycle_at
    lda #$0001
    sta cycle_wait
    rts
; the vertical blank's part: a step is how long it stays, how many colours change, and these with their places
copy_cycle:
    .a16
    dec cycle_wait
    bne @done
    BYTE_A
    lda #^cycle_steps
    pha
    plb
    WORD_A
    ldx cycle_at
    lda a:$0000,x
    bne :+
    ldx cycle_from
    lda a:$0000,x
:   sta cycle_wait
    ldy a:$0002,x
    inx
    inx
    inx
    inx
    BYTE_A
:   lda a:$0000,x
    sta f:$002121
    lda a:$0001,x
    sta f:$002122
    lda a:$0002,x
    sta f:$002122
    inx
    inx
    inx
    dey
    bne :-
    lda #$00
    pha
    plb
    WORD_A
    stx cycle_at
@done:
    rts
.endif

; the palette that a scene's furniture gets once the camera is past the last columns that had it (convert.py's late_palette)
ask_late:
    .a16
    lda late_done
    bne @done
    lda scene_number
    asl
    asl
    asl
    tax
    lda camera_x
    cmp f:late_records,x
    bcc @done
    inc late_done
    lda f:late_records + 2,x
    sta palette_to
    lda f:late_records + 4,x
    sta work
    lda f:late_records + 6,x
    sta work_2
    ldy #30
:   lda [work],y
    sta late_colours,y
    dey
    dey
    bpl :-
    lda #.loword(late_colours)
    sta palette_job
@done:
    rts

.if STAGE = 7
; ---- the doors before the boss: in the front layer while they are shut, sprites while they move (fight.s); then the closing
; scene's curtain, whose first fold is sprites and those behind it the layer's, a column at a time ----

ask_furniture:
    .a16
    lda patch_job
    bpl @done
    lda patch_next
    cmp patch_end
    bcc @copy
    lda patch_step              ; 0 shut, 1 open, 2 shut again
    cmp #$0002
    bcs @curtain
    eor doors_away
    beq @done
    inc patch_step
    lda patch_step
    asl
    tax
    lda f:patch_ends,x
    sta patch_end
    lda patch_next
@copy:
    sta patch_job
    clc
    adc #8
    sta patch_next
@done:
    rts
@curtain:
    lda curtain_done
    cmp #CURTAIN_COLUMNS
    bcs @done
    clc
    adc #CURTAIN_FIRST
    cmp next_column             ; (the map's column has to be there)
    bcs @done
    asl
    asl
    asl
    cmp curtain_at
    bcs @done
    lda curtain_done
    inc curtain_done
    asl
    asl
    asl
    adc #CURTAIN_RECORDS
    sta patch_job
    rts
.endif

.if STAGE = 4
; ---- the bar at the end: the counter sinks in the layers' maps, a few pixels at a time; the shelves go when they rise ----

RISE_WAIT = 16                  ; the frames until their sprites are all there
ask_furniture:
    .a16
    lda patch_job
    bpl @done
    lda patch_next
    cmp patch_end
    bcc @copy
    lda patch_step
    cmp #SINKS
    bcs @sunk
    ; the next place, when it is nearer than this one
    asl
    asl
    adc #COUNTER_STEP / 2
    cmp counter_down
    bcc @move
    bra @done
@sunk:
    bne @done
    lda shelves_rise
    beq @done
    inc rise_time
    lda rise_time
    cmp #RISE_WAIT
    bcc @done
@move:
    inc patch_step
    lda patch_step
    asl
    tax
    lda f:patch_ends,x
    sta patch_end
    lda patch_next
@copy:
    sta patch_job
    clc
    adc #8
    sta patch_next
@done:
    rts
.assert COUNTER_STEP = 4, error, "ask_furniture's shifts"
.endif

.if STAGE = 4 || STAGE = 7

; in the vertical blank
copy_patch:
    .a16
    lda patch_job
    bmi @done
    tax
    lda #$1801
    sta $4300
    lda f:patch_records + 2,x
    sta $4302
    lda f:patch_records + 6,x
    sta $4305
    BYTE_A
    lda f:patch_records + 4,x
    sta $4304
    ldy #$80                    ; words of a row, or down a column
    WORD_A
    lda f:patch_records,x
    bpl :+
    iny
:   and #$7FFF
    sta $2116
    BYTE_A
    tya
    sta $2115
    lda #$01
    sta $420B
    lda #$80
    sta $2115
    WORD_A
    lda #$FFFF
    sta patch_job
@done:
    rts
.endif

; ---- the lift: the back layer's rows, one each time it has gone by one ----

ask_row:
    .a16
    lda camera_y
    clc
    adc lift_scroll
.if STAGE = 6
    ldx gorge_shown
    bne :+
    lda sky_down
:
.elseif STAGE = 8
    adc back_y
.endif
    sta layer_a_down
    lda #$FFFF
    sta row_job
    lda SC_FLAGS
    and #HAS_LIFT
    beq @done
    lda row_next
    cmp #192
    bcs @done
    lda layer_a_down
    lsr
    lsr
    lsr
    clc
    adc #31
    cmp row_next
    bcc @done
    lda row_next
    sta row_job
    inc row_next
@done:
    rts

.if STAGE = 7
; the front layer rises with the helicopter (stage_7_scene_lift): the row that comes in under the screen is emptied, as the arcade does
clear_row:
    .a16
    lda front_lift
    beq @done
    clc
    adc camera_y
    adc #231
    and #$00F8
    asl
    asl
    ora #LAYER_B_MAP
    pha
    ldx #$0080
    stx $2115
    jsr @half
    pla
    clc
    adc #$0400                  ; (the map's second screen)
    jsr @write
@done:
    rts
@half:
    lda 3,s
@write:
    sta $2116
    lda #RISE_EMPTY
    ldx #32
:   sta $2118
    dex
    bne :-
    rts
.endif

; the row row_job, 64 words in the map's two screens
copy_row:
    .a16
    lda row_job
    bmi @done
    and #$001F
    asl
    asl
    asl
    asl
    asl
    ora #LAYER_A_MAP
    pha
    sta $2116
    lda #$1801
    sta $4300
    lda row_job
    xba
    lsr                         ; 128 bytes a row
    clc
    adc SC_ROWS
    sta $4302
    ldy #64
    sty $4305
    BYTE_A
    lda #$80
    sta $2115
    lda SC_ROWS + 2
    sta $4304
    lda #$01
    sta $420B
    WORD_A
    pla
    ora #$0400
    sta $2116
    sty $4305
    BYTE_A
    lda #$01
    sta $420B
    WORD_A
@done:
    rts

; ---- the lightning: 8 frames, every other one white (stage_3_forest_play's flash) ----

ask_bolt:
    .a16
.if STAGE = 8
    stz back_white              ; (the bombs')
    lda bolt
    beq :+
    inc back_white
:
.endif
.ifdef BOLTS
    stz back_white
    lda bolt
    beq @none
    lsr
    bcc :+
    inc back_white
:   lda bolt_shown
    bne @done
    inc bolt_shown
    ldy #.loword(bolt_map)
    lda #^bolt_map
    bra @rows
@none:
    lda bolt_shown
    beq @done
    stz bolt_shown
    inc hud_dirty
    ldy #.loword(no_bolt)
    lda #^no_bolt
@rows:
    ldx queued
    sta cells_queue + 4,x
    tya
    sta cells_queue + 2,x
    lda #HUD_MAP + 32 * BOLT_AT
    sta cells_queue,x
    lda #64 * BOLT_ROWS
    sta cells_queue + 6,x
    txa
    clc
    adc #$0008
    sta queued
@done:
.endif
    rts
; ---- the vertical blank's ----

; the sprites' palettes that are new in this picture; the backdrop
copy_scene_palettes:
    .a16
    jsr copy_sprite_palettes
    BYTE_A
    stz $2121
    lda back_white
    beq :+
    lda #$FF
    sta $2122
    lda #$7F
    sta $2122
    lda #$14                    ; the bars' layer and the sprites, their faces
    bra :++
:
.if STAGE = 7
    lda gorge_shown             ; (the sky over the power plant)
    beq :+
    lda layers_shown
    and #$03
    beq :+
    lda #<PLANT_BACK
    sta $2122
    lda #>PLANT_BACK
    sta $2122
    bra @layers
:
.endif
    stz $2122
    stz $2122
@layers:
    lda layers_shown
:   sta $212C
    WORD_A
    rts

; the map's column column_job of both layers, from the scene's record: the tiles it brings, then its 32 map words
copy_column:
    .a16
    .i16
    lda column_job
    bpl :+
    rts
:   lda #$1801
    sta $4300
    ldx #$0000
    lda #LAYER_A_MAP
    jsr copy_layer
    ldx #SC_LAYER_B - SC_LAYER_A
    lda #LAYER_B_MAP
copy_layer:
    sta nmi_place
    lda SC_LAYER_A,x
    sta nmi_map
    lda SC_LAYER_A + 2,x
    sta nmi_map + 2
    lda SC_LAYER_A + 4,x
    sta nmi_from
    lda SC_LAYER_A + 6,x
    sta nmi_from + 2
    lda SC_LAYER_A + 8,x
    sta nmi_index
    lda SC_LAYER_A + 10,x
    sta nmi_index + 2
    BYTE_A
    lda #$80
    sta $2115
    WORD_A
    lda column_job
    asl
    tay
    lda [nmi_index],y
    tay
    lda [nmi_from],y
    beq @map
    sta work_2_nmi
    iny
    iny
@run:
    lda [nmi_from],y
    sta $2116
    iny
    iny
    lda [nmi_from],y
    sta $4305
    iny
    iny
    lda [nmi_from],y
    sta $4302
    iny
    iny
    lda [nmi_from],y
    iny
    iny
    BYTE_A
    sta $4304
    lda #$01
    sta $420B
    WORD_A
    dec work_2_nmi
    bne @run
@map:
    BYTE_A
    lda #$81                    ; a column down
    sta $2115
    WORD_A
    lda column_job
    and #$0020                  ; the map's second screen, 400 words on
    xba
    lsr
    lsr
    lsr
    sta work_2_nmi
    lda column_job
    and #$001F
    ora work_2_nmi
    ora nmi_place
    sta $2116
    lda nmi_map
    sta nmi_from
    lda nmi_map + 2
    sta nmi_from + 2
    lda column_job
    asl
    tay
    lda [nmi_from],y            ; (where the column's is: some are the same)
    clc
    adc nmi_map
    sta $4302
    lda #64
    sta $4305
    BYTE_A
    lda nmi_map + 2
    sta $4304
    lda #$01
    sta $420B
    WORD_A
    rts
.bss
nmi_place:      .res 2
.code
