; reel.s: the screens nobody plays (the attract mode), as reel/reel.cpp wrote them: a list of what each vertical blank copies.
; The two layers' tiles and maps are where the street has them; the third layer is the reel's own
.include "reels.inc"

REEL_TEXT     = $7000           ; the third layer's map, and its tiles, from the 128th on
START_BUTTON  = $1000
DEMO_FRAMES   = 1400            ; the attract's game, as long as the arcade's,
DEMO_SKIPS    = TITLE_STEPS     ; whose pads (demo.inc) begin with the title card, which it has not
PRESS_START   = 1200            ; how long the title waits for start

.zeropage
reel_at:        .res 4          ; the next record,
reel_stay:      .res 2          ; the frames until it,
reel_head:      .res 2          ; its first word,
reel_count:     .res 2          ; and its copies left
.bss
reel_on:        .res 2          ; not 0: the vertical blank is the reel's
reel_over:      .res 2
reel_tick:      .res 2
reel_sound:     .res 2
start_held:     .res 2
start_mask:     .res 2          ; the buttons that count as it
start_pressed:  .res 2          ; bit 0 the first pad's start, bit 1 the second's, on the frame they go down
demo_on:        .res 2          ; the pads are demo.inc's
attract_on:     .res 2          ; the game is the attract's
demo_left:      .res 2

.macro PLAY_REEL which
    lda #.loword(which)
    ldx #^which
    jsr play_reel
.endmacro

.code
; the attract mode, round and round, until someone presses start on the title
attract:
    .a16
    .i16
    lda #$FFFF
    sta start_held
    lda #START_BUTTON
    sta start_mask
@round:
    jsr reel_banks
    PLAY_REEL reel_family
    bcs @title
    jsr attract_game
    bcs @title
    PLAY_REEL reel_title
    bcs @title
    PLAY_REEL reel_ranking
    bcc @round
@title:
    lda #SOUND_SILENCE
    jsr play_sound
    PLAY_REEL reel_start
    bcs @play
    lda #PRESS_START
    sta demo_left
:   jsr start_buttons
    bne @play
    jsr sound_frame
    jsr reel_wait
    dec demo_left
    bne :-
    bra @round
@play:
    rts

; a reel from A (its address), X (bank) to its end, carry clear, or until start, carry set
play_reel:
    .a16
    sta reel_at
    stx reel_at + 2
    BYTE_A
    stz $4200
    lda #$80
    sta $2100
    stz $420C
    lda #(LAYER_B_MAP >> 8) | 1
    sta $2107
    lda #REEL_TEXT >> 8
    sta $2109
    lda #REEL_TEXT >> 12
    sta $210C
    stz $2111
    stz $2111
    lda #$FF
    sta $2112
    sta $2112
    lda #$07
    sta $212C                   ; (no sprites)
    stz $2131
    WORD_A
    stz reel_stay
    stz reel_over
    stz reel_sound
    lda #$0001
    sta reel_on
    jsr screen_on
@frame:
    jsr start_buttons
    bne @pressed
    lda reel_sound
    beq :+
    stz reel_sound
    jsr play_sound
:   jsr sound_frame
    jsr reel_wait
    lda reel_over
    beq @frame
    clc
    rts
@pressed:
    sec
    rts

reel_wait:
    .a16
    lda reel_tick
    pha
:   jsr sound_pump
    lda reel_tick
    cmp 1,s
    beq :-
    pla
    rts

; the third layer as the title card and the street have it. With the screen off
reel_end:
    .a16
    stz reel_on
    BYTE_A
    lda #HUD_MAP >> 8
    sta $2109
    lda #HUD_TILES >> 12
    sta $210C
    lda #<(-HUD_Y - 1)
    sta $2112
    lda #>(-HUD_Y - 1)
    sta $2112
    WORD_A
    rts

; who presses start now: start_pressed, and Z set for nobody
start_buttons:
    .a16
    BYTE_A
:   lda $4212
    lsr
    bcs :-
    WORD_A
    stz start_pressed
    lda $4218
    and start_mask
    beq :+
    lda #$0001
    sta start_pressed
:   lda $421A
    and start_mask
    beq :+
    lda start_pressed
    ora #$0002
    sta start_pressed
:   lda start_pressed
    pha
    lda start_held
    eor #$FFFF
    and start_pressed
    sta start_pressed
    pla
    sta start_held
    lda start_pressed
    rts

; the attract's game: the stage with demo.inc's pads. Carry set if start ends it
attract_game:
    .a16
    lda #$0001
    sta demo_on
    sta attract_on
    inc a                       ; Bart and Homer
    sta PICK
    dec a
    sta PICK + 2
    jsr stage_banks
    lda #JOB_START
    sta SA1_JOB
    jsr demo_begin
    lda #DEMO_SKIPS
    sta demo_left
:   jsr read_pads
    dec demo_left
    bne :-
    jsr wait_code               ; (start_fight)
    stz music_part
    jsr begin_street
    lda #DEMO_FRAMES
    sta demo_left
@frame:
    jsr start_buttons
    bne @pressed
    jsr street_frame
    dec demo_left
    bne @frame
    clc
    bra @done
@pressed:
    sec
@done:
    php
    stz demo_on
    stz attract_on
    lda #SOUND_SILENCE
    jsr play_sound
    jsr wait_code
    jsr reel_banks
    plp
    rts

; the reel's vertical blank (the NMI: every register is kept there)
reel_nmi:
    .a16
    .i16
    inc reel_tick
    lda reel_stay
    beq @record
    dec reel_stay
    jmp @lit
@record:
    lda [reel_at]
    sta reel_head               ; its frames, and its flags
    bit #$2000
    beq :+
    inc reel_over               ; the end: the last picture stays
    jmp @lit
:   bit #$4000
    beq :+
    ldy #12                     ; the next one is elsewhere
    lda [reel_at],y
    tax
    ldy #14
    lda [reel_at],y
    sta reel_at + 2
    stx reel_at
    bra @record
:   and #$00FF
    sta reel_stay
    lda reel_head
    bit #$1000
    beq :+
    ldy #18                     ; nothing but its frames
    jmp @next
:   BYTE_A
    lda #$80
    sta $2100
    bit reel_head + 1
    bpl :+
    stz $4200                   ; the screen stays off, for as long as it takes
:   WORD_A
    ldy #2
    lda [reel_at],y
    beq :+
    xba
    sta reel_sound
:   ; the colours
    ldy #14
    lda [reel_at],y
    beq :+
    BYTE_A
    sta $4304
    stz $2121
    WORD_A
    lda #$2200
    sta $4300
    ldy #12
    lda [reel_at],y
    sta $4302
    lda #$0100
    sta $4305
    BYTE_A
    lda #$01
    sta $420B
    WORD_A
:   lda #$1801
    sta $4300
    ldy #16
    lda [reel_at],y
    sta reel_count
    ldy #18
    lda reel_count
    beq @scroll
@copy:
    lda [reel_at],y
    sta $2116
    iny
    iny
    lda [reel_at],y
    sta $4302
    iny
    iny
    lda [reel_at],y
    BYTE_A
    sta $4304
    xba
    sta $2115                   ; a row, or a column of a map
    WORD_A
    iny
    iny
    lda [reel_at],y
    sta $4305
    iny
    iny
    BYTE_A
    lda #$01
    sta $420B
    WORD_A
    dec reel_count
    bne @copy
@scroll:
    phy
    BYTE_A
    lda #$80
    sta $2115
.repeat 4, index
    ldy #4 + 2 * index
    lda [reel_at],y
    sta $210D + index
    iny
    lda [reel_at],y
    sta $210D + index
.endrepeat
    WORD_A
    ply
@next:
    tya
    clc
    adc reel_at
    sta reel_at
    lda reel_head
    bpl @lit
    BYTE_A                      ; what took more than a blank is shown from the next one on
    lda $4210
    lda #$81
    sta $4200
    WORD_A
    jmp nmi_done
@lit:
    BYTE_A
    lda #$0F
    sta $2100
    WORD_A
    jmp nmi_done
