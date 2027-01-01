; reel.s: the screens nobody plays (the attract mode), as reel/reel.cpp wrote them: a list of what each vertical blank copies.
; It is packed: the SA-1 unpacks it into a ring in the cartridge's RAM (where the arcade's memory is while a stage is played),
; as far ahead of the picture as there is room
; The two layers' tiles and maps are where the street has them; the third layer is the reel's own
.include "reels.inc"
.if STAGE = 1
.include "title.inc"            ; (reel/letters.py: its words, of the title screen's own letters)
.endif

REEL_TEXT     = $7000           ; the third layer's map, and its tiles, from the 128th on
START_BUTTON  = $1000
DEMO_FRAMES   = 1400            ; the attract's game, as long as the arcade's,
DEMO_SKIPS    = TITLE_STEPS     ; whose pads (demo.inc) begin with the title card, which it has not
PRESS_START   = 1200            ; how long the title waits for start

TITLE_WORDS   = REEL_TEXT + 32 * 15 + 10    ; PRESS START or INSERT COIN, and CREDIT
TITLE_CREDIT  = REEL_TEXT + 32 * 27 + 1
REEL_RING     = $4000           ; the ring, 40:4000-FFFF (reel.cpp has the same)
REEL_RING_BYTES = $C000
REEL_FROM     = $3760           ; in the SA-1's RAM: the packed reel, address and bank,
REEL_READ     = $3764           ; the record the vertical blank is at,
REEL_READY    = $3766           ; the records there are so far,
REEL_STOP     = $3768           ; not 0: no more of it
REEL_CODE     = $3400           ; the unpacking, which writes its own banks

.zeropage
reel_at:        .res 4          ; the next record,
reel_stay:      .res 2          ; the frames until it,
reel_head:      .res 2          ; its first word,
reel_count:     .res 2          ; and its copies left
.bss
reel_on:        .res 2          ; not 0: the vertical blank is the reel's
reel_over:      .res 2
reel_tick:      .res 2
reel_taken:     .res 2          ; the records done
reel_late:      .res 2          ; the blanks a record was not there yet
reel_lines:     .res 2          ; not 0: the second layer's lines are torn apart, from another place of torn_lines on in each picture
reel_torn:      .res 8          ; the HDMA's: 112 lines and 112 lines, and where their scrolls are
reel_sound:     .res 2
start_held:     .res 2
start_mask:     .res 2          ; the buttons that count as it
start_pressed:  .res 2          ; bit 0 the first pad's start, bit 1 the second's, on the frame they go down
demo_on:        .res 2          ; the pads are demo.inc's
attract_on:     .res 2          ; the game is the attract's
demo_left:      .res 2
attract_step:   .res 2          ; 1 the attract mode, which start or a coin ends; 2 the title screen, which start ends if there is a credit; else 0
title_seen:     .res 2          ; what it says: the credits, and 100 while its words are there
title_job:      .res 2          ; not 0: the vertical blank is to copy
title_row:      .res 2 * 11

.macro PLAY_REEL which
    lda #.loword(which)
    ldx #^which
    jsr play_reel
.endmacro

.code
; the attract mode, round and round, until someone presses start on the title
.if STAGE = 1
attract:
    .a16
    .i16
    lda #$FFFF
    sta start_held
    lda #START_BUTTON
    sta start_mask
    lda seat_credits
    bne @title
@round:
    lda #$0001
    sta attract_step
    stz coin_fell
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
    lda #$0002
    sta attract_step
    PLAY_REEL reel_start
    bcs @play
    lda #PRESS_START
    sta demo_left
    lda #$FFFF
    sta title_seen
:   jsr start_or_coin
    bne @play
    jsr title_says
    jsr sound_frame
    jsr reel_wait
    lda seat_credits            ; (with a credit it waits as long as it takes)
    bne :-
    dec demo_left
    bne :-
    jmp @round
@play:
    stz attract_step
    rts


; what ends a reel (Z: nothing): start, in the attract mode a coin too, on the title screen only start with a credit
start_or_coin:
    .a16
    jsr start_buttons
    jsr take_coins
    lda attract_step
    cmp #$0001
    beq @attract
    bcc @start
    lda start_pressed
    beq :+
    lda seat_credits
:   rts
@attract:
    lda coin_fell
    bne :+
@start:
    lda start_pressed
:   rts


; the title screen's words, for the vertical blank if they are others: PRESS START comes and goes, INSERT COIN stays
title_says:
    .a16
    lda reel_tick
    and #$0020
    beq :+
    lda seat_credits
    beq :+
    bra @says                   ; (no words)
:   lda #$0100
    ora seat_credits
@says:
    cmp title_seen
    beq @done
    sta title_seen
    ldx #$0000
@letter:
    lda title_seen
    bit #$0100
    bne :+
    lda #TITLE_BLANK
    bra @put
:   and #$00FF
    beq :+
    lda f:title_press,x
    bra @put
:   lda f:title_insert,x
@put:
    sta title_row,x
    inx
    inx
    cpx #2 * 11
    bcc @letter
    inc title_job
@done:
    rts

; and the vertical blank's part
title_copy:
    .a16
    stz title_job
    BYTE_A
    lda #$80
    sta $2115
    lda #16                     ; the words' colours: red, and its shade
    sta $2121
    ldx #$0000
:   lda f:title_reds,x
    sta $2122
    inx
    cpx #8
    bcc :-
    WORD_A
    ldx #TITLE_WORDS
    stx $2116
    ldx #$0000
:   lda title_row,x
    sta $2118
    inx
    inx
    cpx #2 * 11
    bcc :-
    ldx #TITLE_CREDIT
    stx $2116
    ldx #$0000
:   lda f:title_credit,x
    sta $2118
    inx
    inx
    cpx #2 * 8
    bcc :-
    ldx #REEL_TEXT + 8 * TITLE_DIGIT
    stx $2116
    lda title_seen
    and #$000F
    asl
    asl
    asl
    asl
    tax
    ldy #$0008
:   lda f:title_digits,x
    sta $2118
    inx
    inx
    dey
    bne :-
    rts
title_reds:
    .word 0, $001F, $0010, $0010

; a reel from A (its address), X (bank) to its end, carry clear, or until start, carry set
play_reel:
    .a16
    pha
    phx
    jsr wait_code
    plx
    pla
    sta REEL_FROM
    stx REEL_FROM + 2
    lda #REEL_RING
    sta reel_at
    sta REEL_READ
    lda #$0040
    sta reel_at + 2
    stz REEL_READY
    stz REEL_STOP
    stz reel_taken
    lda #JOB_REEL
    sta SA1_JOB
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
    stz reel_lines
    ; the HDMA 4: the second layer's scroll, line by line
    lda #112 | $80 | (112 | $80) << 8
    sta reel_torn
    sta reel_torn + 2
    stz reel_torn + 6
    lda #$0F42
    sta $4340
    lda #.loword(reel_torn)
    sta $4342
    lda #^torn_lines << 8
    sta $4346
    BYTE_A
    stz $4344
    WORD_A
:   jsr sound_pump
    lda REEL_READY
    beq :-
    lda #$0001
    sta reel_on
    jsr screen_on
@frame:
    jsr start_or_coin
    bne @pressed
    lda reel_sound
    beq :+
    stz reel_sound
    jsr play_sound
:   lda attract_step
    cmp #$0002
    bne :+
    lda #$FFFF                  ; (the title screen's picture has the arcade's PRESS START at first: ours is over it in each)
    sta title_seen
    jsr title_says
:   jsr sound_frame
    jsr reel_wait
    lda reel_over
    beq @frame
    clc
    bra :+
@pressed:
    sec
:   lda #$0001
    sta reel_over
    sta REEL_STOP
    jmp wait_code               ; (the carry stays)

reel_wait:
    .a16
    lda reel_tick
    pha
reel_spin:                      ; (play.c: the picture's work ends here)
    jsr sound_pump
    lda reel_tick
    cmp 1,s
    beq reel_spin
    pla
    rts

.endif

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

.if STAGE = 1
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
    jsr start_or_coin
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
    plp
    rts

; the reel's vertical blank (the NMI: every register is kept there)
reel_nmi:
    .a16
    .i16
    inc reel_tick
    lda reel_over
    beq :+
    jmp @lit                    ; done: the picture stays, and the ring is no longer the reel's
:   lda reel_stay
    beq @record
    dec reel_stay
    jmp @lit
@record:
    lda REEL_READY
    cmp reel_taken
    bne :+
    inc reel_late               ; not yet: the picture stays as it is
    jmp nmi_done
:   lda [reel_at]
    sta reel_head               ; its frames, and its flags
    bit #$2000
    beq :+
    inc reel_over               ; the end: the last picture stays
    jmp @lit
:   and #$00FF
    sta reel_stay
    lda reel_head
    bit #$1000
    beq :+
    jmp @next
:   and #$0800
    sta reel_lines
    BYTE_A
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
    ldy #12
    lda [reel_at],y
    beq :+
    sta $4302
    BYTE_A
    lda #$40
    sta $4304
    stz $2121
    WORD_A
    lda #$2200
    sta $4300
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
@next:
    ldy #14
    lda [reel_at],y
    sta reel_at
    sta REEL_READ
    inc reel_taken
    lda reel_head
    bpl @lit
    BYTE_A                      ; what took more than a blank is shown from the next one on
    lda $4210
    lda #$81
    sta $4200
    WORD_A
    jmp nmi_done
@lit:
    lda title_job
    beq :+
    jsr title_copy
:   lda reel_lines
    beq :+
    lda reel_tick               ; from where on: the frame's number times 157
    BYTE_A
    sta $4202
    lda #157
    sta $4203
    WORD_A
    nop
    nop
    nop
    lda $4216
    and #$00FF
    asl
    clc
    adc #.loword(torn_lines)
    sta reel_torn + 1
    adc #2 * 112
    sta reel_torn + 4
    lda #$0010
:   BYTE_A
    sta $420C
    lda #$0F
    sta $2100
    WORD_A
    jmp nmi_done
; the arcade's scrolls as the television is tuned, a line's each: round and round
torn_lines:
.repeat 2
    .word 274, 18, 276, 20, 273, 13, 270, 16, 275, 11, 267, 16, 267, 12, 267, 18
    .word 275, 16, 271, 11, 274, 10, 277, 20, 275, 21, 274, 20, 267, 22, 274, 22
    .word 276, 13, 278, 15, 274, 21, 272, 11, 276, 19, 269, 11, 268, 20, 269, 13
    .word 277, 11, 272, 19, 275, 19, 266, 15, 277, 16, 276, 15, 269, 17, 276, 17
    .word 277, 22, 267, 10, 276, 16, 273, 19, 278, 14, 270, 19, 270, 15, 270, 21
    .word 278, 19, 274, 14, 277, 14, 268, 11, 266, 11, 278, 10, 271, 12, 278, 13
    .word 266, 17, 268, 18, 278, 11, 275, 15, 266, 22, 272, 14, 272, 10, 272, 17
    .word 267, 14, 276, 9, 278, 22, 269, 19, 267, 20, 266, 18, 272, 21, 266, 21
    .word 268, 12, 270, 14, 266, 19, 277, 10, 268, 17, 273, 22, 273, 18, 274, 12
    .word 268, 22, 277, 18, 267, 17, 271, 14, 269, 15, 268, 13, 274, 16, 268, 16
    .word 269, 20, 271, 22, 268, 14, 278, 18, 270, 12, 275, 17, 275, 13, 275, 20
    .word 270, 18, 266, 13, 269, 12, 272, 22, 271, 10, 269, 21, 276, 11, 270, 11
    .word 271, 15, 273, 17, 270, 10, 267, 13, 271, 20, 277, 12, 276, 21, 277, 15
    .word 272, 13, 267, 21, 270, 20, 274, 17, 272, 18, 271, 16, 277, 19, 271, 19
    .word 273, 10, 275, 12, 271, 18, 268, 21, 273, 15, 278, 20, 278, 17, 266, 10
    .word 273, 21, 269, 16, 272, 15, 276, 12, 274, 13, 273, 12, 266, 14, 273, 14
.endrepeat

; ---- the SA-1's part (JOB_REEL): reel.cpp's packer, back to the reel. Copied to its own RAM, where the banks are written into it
REEL_NEED = $00                 ; (the arcade's page, which nothing uses meanwhile)
REEL_Y    = $02
REEL_X    = $04
REEL_LONG = $06
unpack_reel:
    .a16
    .i16
    ldx #UNPACK_BYTES & $FFFE
:   lda f:unpack,x
    sta f:REEL_CODE,x
    dex
    dex
    bpl :-
    phb
    lda f:REEL_FROM + 2
    jsl REEL_CODE + unpack_banks - unpack
    lda f:REEL_FROM
    tax
    jsl REEL_CODE
    plb
    rts

unpack:
    ldy #REEL_RING
    bra unpack_packet
unpack_none:
    rtl
unpack_packet:
unpack_1:
    lda f:$000000,x             ; how much of the ring it takes
    inx
    inx
    sta z:REEL_NEED
    cmp #$0000
    beq unpack_none
unpack_wait:
    lda f:REEL_STOP
    bne unpack_done
    sty z:REEL_Y
:   lda f:REEL_READ             ; (the console writes it a byte at a time: twice the same is all of it)
    cmp f:REEL_READ
    bne :-
    clc
    sbc z:REEL_Y
    bcs :+
    adc #REEL_RING_BYTES
:   cmp z:REEL_NEED
    bcc unpack_wait
unpack_token:
unpack_2:
    lda f:$000000,x
    inx
    bit #$0080
    bne unpack_again
    and #$007F
    cmp #$007F
    beq unpack_special
unpack_3:
    mvn #$00, #$40
    bra unpack_token
unpack_again:                         ; what the ring has already
    and #$007F
    inc a
    inc a
    sta z:REEL_LONG
unpack_4:
    lda f:$000000,x
    inx
    inx
    stx z:REEL_X
    tax
    lda z:REEL_LONG
    mvn #$40, #$40
    ldx z:REEL_X
    bra unpack_token
unpack_special:
unpack_5:
    lda f:$000000,x
    inx
    and #$00FF
    beq unpack_end
    lsr
    beq unpack_bank
    ldy #REEL_RING
    bra unpack_token
unpack_bank:
    ldx #$0000
    lda f:REEL_CODE + unpack_1 - unpack + 3
    inc a
    phk
    per unpack_on - 1
    bra unpack_banks
unpack_on:
    bra unpack_token
unpack_end:
    tya
    bne :+
    ldy #REEL_RING
:   lda f:REEL_READY
    inc a
    sta f:REEL_READY
    brl unpack_packet
unpack_done:
    rtl
unpack_banks:                   ; the bank, A, where the reel is
    BYTE_A
    sta f:REEL_CODE + unpack_1 - unpack + 3
    sta f:REEL_CODE + unpack_2 - unpack + 3
    sta f:REEL_CODE + unpack_3 - unpack + 2
    sta f:REEL_CODE + unpack_4 - unpack + 3
    sta f:REEL_CODE + unpack_5 - unpack + 3
    WORD_A
    rtl
UNPACK_BYTES = * - unpack
.assert UNPACK_BYTES < $0200, error, "unpack"
.endif
