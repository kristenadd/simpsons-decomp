; gorge.s: the ends of the stages 5, 6 and 7 in the console's program, included by main.s. Stage 7's is one picture, the power plant
; from afar. Stage 5's: the gorge from above, into which the
; players jump after Krusty, and the river bank where they lie, over which the arcade's dream wave goes while all grows dark. Each is
; a picture in both layers (convert.py's gorge); the arcade's code says which by its scene's state (stage_ends.c)
; Stage 6's, the dream's: all grows white, then the same bank, where the wave dies away. And its sky, which goes up behind the stage
; in lines that stand each in its place of such a wave
GORGE_STATE   = 1               ; from this state on the first,
BANK_STATE    = 3               ; the second,
FADE_STATE    = 4               ; and its end
GORGE_CAMERA  = 16              ; (the arcade shows 288 pixels, from its layers' 0 on)
ROAR_FRAMES   = 186             ; the waterfall's: as loud as it is, then in 8 steps of 6 to nothing
FADE_WAIT     = 14              ; frames between two of the 16 steps to the dark
WAVE_LINES    = 128             ; the wave repeats after these
WAVE_LARGEST  = $C0
WHITE_STATE   = 2               ; the scene's state from which on they are,
WHITE_WAIT    = 16              ; the frames between two of the steps
WAVE_HELD     = 64              ; the frames before the wave dies away
SKY_BEGINS    = 1               ; the back layer's line that is the highest as the stage begins,
BOB_BEGINS    = 8               ; and where the street is in its rise and fall
wave_rows     = $7E3000         ; two of them, a frame each: each line's scroll, twice the wave; and the HDMA's tables of these
WAVE_BYTES    = $0400
wave_tables   = wave_rows + 2 * WAVE_BYTES
WAVE_TABLE    = 8

.bss
gorge_shown:    .res 2          ; 1 the gorge, 2 the bank
roar_time:      .res 2          ; the frames of the waterfall's roar, which dies away
fade_wait:      .res 2          ; 0: not yet
wave_size:      .res 2
wave_phase:     .res 2
wave_made:      .res 2          ; the table that is ready, + 1, or 0
wave_on:        .res 2          ; and the one the HDMA has
wave_next:      .res 2          ; where the next is made: 0 or WAVE_BYTES
row_end:        .res 2
.if STAGE = 6
sky_down:       .res 2          ; the back layer's highest line
bob_time:       .res 2          ; the street's rise and fall: 64 frames
camera_bob:     .res 2          ; how much of camera_y is its
wave_held:      .res 2
.endif
.code
gorge_begin:
    .a16
    stz gorge_shown
    stz fade_wait
    stz wave_size
    stz wave_phase
    stz wave_made
    stz wave_on
    stz wave_next
.if STAGE = 6
    lda #SKY_BEGINS
    sta sky_down
    sta layer_a_down
    lda #BOB_BEGINS
    sta bob_time
    stz camera_bob
    lda #$0001
    sta wave_on                 ; (the sky's lines: wave_nmi)
.endif
    rts

.if STAGE = 6
; the street's camera without its rise and fall, for the arcade's code; and with it, for the picture. The sky goes up
bob_out:
    .a16
    lda camera_y
    sec
    sbc camera_bob
    sta camera_y
    stz camera_bob
    rts
bob_in:
    .a16
    lda gorge_shown
    bne @done
    lda sky_down
    inc a
    and #$00FF
    sta sky_down
    sta layer_a_down
    lda bob_time
    inc a
    and #$003F
    sta bob_time
    lsr
    lsr
    lsr
    cmp #$0005
    bcc :+
    eor #$FFFF                  ; (down again: 8 less it)
    adc #$0008
:   sta camera_bob
    clc
    adc camera_y
    sta camera_y
@done:
    rts

ask_gorge:
    .a16
    lda stage_phase
    cmp #PHASE_ENDING
    beq white
    cmp #PHASE_ENDING + 1
    beq :+
@done:
    rts
:   lda gorge_shown
    bne @wave
    lda gorge_state
    beq @done
    jsr screen_dark
    lda #GORGE_GROUP
    jsr unpack_group
    lda #2
    sta gorge_shown
    stz wave_on
    lda #WAVE_LARGEST
    sta wave_size
    lda #WAVE_HELD
    sta wave_held
    lda #.loword(bank_colours)
    ldx #^bank_colours
    jsr picture_on
    lda #.loword(bank_steps)
    jsr cycle_begin
@wave:
    jmp wave

; all but the bars and their faces grows white: a step each WHITE_WAIT frames
white:
    .a16
    .i16
    lda gorge_state
    cmp #WHITE_STATE
    bcs :+
    rts
:   lda fade_wait
    bne @begun
    ; (the faces keep the palette they had with the players)
    stz palette_slots
    lda #$0001
    sta fade_job                ; (the layers' colours to 'faded')
    lda #WHITE_WAIT
    sta fade_wait
    rts
@begun:
    dec fade_wait
    beq :+
    rts
:   lda #WHITE_WAIT
    sta fade_wait
    ldx #222
:   lda f:faded,x
    jsr whiter
    sta f:faded,x
    dex
    dex
    bpl :-
    ldx #510
:   lda a:arcade_colours,x
    jsr whiter
    sta a:arcade_colours,x
    dex
    dex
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

; the colour A, each of its parts one more until it is 30
whiter:
    .a16
    and #$7FFF
    sta work
    and #$001F
    cmp #$001E
    bcs :+
    inc work
:   lda work
    and #$03E0
    cmp #$03C0
    bcs :+
    lda work
    adc #$0020
    sta work
:   lda work
    cmp #$7800
    bcs :+
    adc #$0400
:   rts
.elseif STAGE = 7
; the power plant from afar, as soon as the closing scene is over
ask_gorge:
    .a16
    lda stage_phase
    cmp #PHASE_ENDING + 1
    bne @done
    lda gorge_shown
    bne @done
    jsr screen_dark
    lda #GORGE_GROUP
    jsr unpack_group
    inc gorge_shown
    lda #.loword(plant_colours)
    ldx #^plant_colours
    jmp picture_on
@done:
    rts
.else

ask_gorge:
    .a16
    lda stage_phase
    cmp #PHASE_ENDING + 1
    beq :+
@done:
    rts
:   jsr roar
    lda gorge_state
    cmp #GORGE_STATE
    bcc @done
    cmp #BANK_STATE
    bcs @bank
    lda gorge_shown
    bne @done
    jsr screen_dark
    lda #GORGE_GROUP            ; both pictures
    jsr unpack_group
    inc gorge_shown
    lda #ROAR_FRAMES + 48
    sta roar_time
    lda #.loword(gorge_colours)
    ldx #^gorge_colours
    jsr picture_on
    lda #.loword(gorge_steps)
    jmp cycle_begin
@bank:
    lda gorge_shown
    cmp #2
    bcs @there
    lda #2
    sta gorge_shown
    lda #.loword(bank_colours)
    ldx #^bank_colours
    jsr picture_on
    lda #.loword(bank_steps)
    jmp cycle_begin
@there:
    lda gorge_state
    cmp #FADE_STATE
    bcc @done
    lda fade_wait
    bne :+
    ; it begins: the colours to 'faded', and none goes round any more
    lda #FADE_WAIT
    sta fade_wait
    stz cycle_wait
    lda #$0001
    sta fade_job
    bra @wave
:   dec fade_wait
    bne @wave
    lda #FADE_WAIT
    sta fade_wait
    jsr fade
@wave:
    jmp wave

roar:
    .a16
    lda roar_time
    beq @done
    dec roar_time
    lda roar_time
    beq @level                  ; (0: none)
    cmp #48
    bcs @done
    ldx #HELD_ROAR + 7
:   sec
    sbc #6
    bcc :+
    dex
    bra :-
:   txa
@level:
    jmp hold_level
@done:
    rts
.endif


; the picture gorge_shown with the arcade's sprites' colours from A, bank X on: no bars, no faces
picture_on:
    .a16
    pha
    phx
    jsr screen_off
    BYTE_A
    stz $210B                   ; (the two layers' tiles are together)
    lda #$80
    sta $2115
    ldx #$1801
    stx $4300
.if STAGE = 5
    lda gorge_shown
    cmp #2
    beq :+
    COPY_TO_VIDEO 0, gorge_tiles, gorge_tiles_size
    COPY_TO_VIDEO LAYER_A_MAP, gorge_map, 4096
    COPY_TO_VIDEO LAYER_B_MAP, (gorge_map + 4096), 4096
    COPY_COLOURS 16, gorge_palettes, GORGE_PALETTES_BYTES
    bra @maps
:
.endif
.if STAGE = 7
    COPY_TO_VIDEO 0, plant_tiles, plant_tiles_size
    COPY_TO_VIDEO LAYER_A_MAP, plant_map, 4096
    COPY_TO_VIDEO LAYER_B_MAP, (plant_map + 4096), 4096
    COPY_COLOURS 16, plant_palettes, PLANT_PALETTES_BYTES
.else
    COPY_TO_VIDEO 0, bank_tiles, bank_tiles_size
    COPY_TO_VIDEO LAYER_A_MAP, bank_map, 4096
    COPY_TO_VIDEO LAYER_B_MAP, (bank_map + 4096), 4096
    COPY_COLOURS 16, bank_palettes, BANK_PALETTES_BYTES
.endif
@maps:
    lda #$13
    sta $212C
    sta layers_shown
    WORD_A
    plx
    pla
    jsr palettes_begin
    lda #GORGE_CAMERA
    sta camera_x
    stz camera_y
    stz layer_a_down
.if STAGE <> 7
    lda gorge_shown
    cmp #2
    bne @on
    ; who does not play does not lie there: each has a quarter of the picture
    ldx #$0006
@who:
    txa
    lsr
    cmp seat_who
    beq @next
    cmp seat_who + 2
    beq @next
    lda f:lying,x
    sta work
    and #$FFE0
    clc
    adc #$0020
    sta row_end
    lda #LYING_ROWS
    sta work_2
@row:
    lda work
    ldy #LYING_COLUMNS
@cell:
    pha
    cmp row_end                 ; (the map's second screen)
    bcc :+
    adc #$0400 - $0020 - 1
:   sta $2116
    lda #BANK_EMPTY
    sta $2118
    pla
    inc a
    dey
    bne @cell
    lda work
    clc
    adc #$0020
    sta work
    lda row_end
    adc #$0020
    sta row_end
    dec work_2
    bne @row
@next:
    dex
    dex
    bpl @who
.endif
@on:
    jmp screen_on

.if STAGE <> 7
; the back layer's lines, a sine that grows and moves up: dream_wave_grow, dream_wave_keep
wave:
    .a16
    .i16
    lda wave_made
    beq :+                      ; (or the last one has not been shown)
    rts
:
    phb
    BYTE_A
    lda #^wave_rows
    pha
    plb
    lda wave_size
    sta f:$004202
    WORD_A
    ldy wave_next
    ldx #$0000
@line:
    ; the lines go down from the phase, twice the angle: line x is the sine of -2x
    BYTE_A
    lda f:wave_sines,x
    sta f:$004203
    WORD_A
    inx
    nop
    nop
    lda f:$004216
    xba
    and #$00FF
    pha
    eor #$FFFF
    inc a
    clc
    adc #GORGE_CAMERA
    sta a:.loword(wave_rows),y
    sta a:.loword(wave_rows) + 2 * WAVE_LINES,y
    sta a:.loword(wave_rows) + 4 * WAVE_LINES,y     ; (what the phase and a screen's lines reach)
    pla
    clc
    adc #GORGE_CAMERA
    sta a:.loword(wave_rows) + WAVE_LINES,y
    sta a:.loword(wave_rows) + 3 * WAVE_LINES,y
    sta a:.loword(wave_rows) + 5 * WAVE_LINES,y
    iny
    iny
    cpx #WAVE_LINES / 2
    bne @line
    ; the table: twice 112 lines, from the phase on
    lda wave_phase
    asl
    clc
    adc wave_next
    adc #.loword(wave_rows)
    pha
    ldx #$0000
    lda wave_next
    beq :+
    ldx #WAVE_TABLE
:   lda #$80 | 112
    sta a:.loword(wave_tables),x
    sta a:.loword(wave_tables) + 3,x
    pla
    sta a:.loword(wave_tables) + 1,x
    clc
    adc #224
    sta a:.loword(wave_tables) + 4,x
    lda a:.loword(wave_tables) + 6,x
    and #$FF00
    sta a:.loword(wave_tables) + 6,x
    plb
    txa
    clc
    adc #.loword(wave_tables)
    sta wave_made
    lda wave_next
    eor #WAVE_BYTES
    sta wave_next
    lda wave_phase
    inc a
    inc a
    and #WAVE_LINES - 1
    sta wave_phase
.if STAGE = 6
    lda wave_held
    beq :+
    dec wave_held
    rts
:   lda wave_size
    beq @done
    dec a
    dec a
.else
    lda wave_size
    cmp #WAVE_LARGEST
    bcs @done
    adc #8
.endif
    sta wave_size
@done:
    rts
.endif

; the vertical blank's part: the wave's next table. Channel 7, each line both bytes of the back layer's scroll
wave_nmi:
    .a16
.if STAGE = 6
    lda gorge_shown
    bne :+
    BYTE_A
    lda #$02
    sta $4370
    lda #$0F
    sta $4371
    ldx #.loword(sky_rows)
    stx $4372
    lda #^sky_rows
    sta $4374
    WORD_A
    rts
:
.endif
    lda wave_made
    beq @done
    sta $4372
    sta wave_on
    stz wave_made
    BYTE_A
    lda #$42
    sta $4370
    lda #$0F
    sta $4371
    lda #^wave_tables
    sta $4374
    lda #^wave_rows
    sta $4377
    WORD_A
@done:
    rts
.rodata
; the arcade's quarter of a cosine (wave_cosines), as the half wave the lines go through
wave_sines:
    .incbin "wave.bin"
.code
