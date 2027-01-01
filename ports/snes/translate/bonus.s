; bonus.s: the hand-written part of the bonus rounds' unit (translate.py includes it after bonus.txt's routines)
; The arcade's records of the players (TABLE_16_7BC8) name the presses at 18E8 on, which are at 3FE8 here, and the
; controls in its direct page
RESULT = $30                    ; (translate.py's HOME_Y: the arcade's Y)
TEXT_COLOURS = $0800            ; from the fixed layer's tiles to where their colours are here: what the two CPUs share is at the arcade's

; the phases for the console's own program: entered with 8 bits, the accumulator's the bonus' number, 0 or 1
bonus_intro_far:
    .a8
    cmp #$00
    bne :+
    jsr bonus_1_intro
    rtl
:   jsr bonus_2_intro
    rtl
bonus_contest_far:
    .a8
    cmp #$00
    bne :+
    jsr bonus_1_contest
    rtl
:   jsr bonus_2_contest
    rtl

; the placement A of the bonus' objects, on its own object or on X: the arcade's Y = the object
bonus_put_placement:
    .a8
    phy
    phx
    rep #$20
    .a16
    and #$00FF
    asl a
    tax
    lda a:TABLE_16_7C00,x
    xba
    tax                         ; X: the record
    lda a:$0000,x
    xba
    cmp #$FFFF
    bne :+
    lda 1,s
:   tay
    sty <RESULT
    lda a:$0002,x
    ora #$8000                  ; (the animation is from its start)
    sta a:$0004,y
    sep #$20
    .a8
    lda a:$0000,y
    ora #$80
    sta a:$0000,y
    rep #$20
    .a16
    lda a:$0004,x
    cmp #$FFFF
    beq :+
    sta a:$000C,y
    lda #$B000
    sta a:$0011,y
    lda a:$0006,x
    cmp #$FFFF
    beq :+
    sta a:$0016,y
:   sep #$20
    .a8
    plx
    ply
    rts

; bonus 1's intro: the one who shows it presses, a frame in four
bonus_1_intro_show_how:
    .a8
    jsr bonus_blink_hints
    lda a:$3FEE
    jsr bonus_1_record
    lda a:$0000,x
    ora #$10
    sta a:$0000,x
    phx
    ldx #$0000
    lda <$16
    and #$03
    bne :+
    ldx #$0010
:   txa
    sta (<$2A)
    phy
    jsr bonus_1_press_sound
    ply
    plx
    lda a:$3FEE
    jmp bonus_1_blow

; A, a player: Y = its record, X = its object, 2A the place of its presses
bonus_1_record:
    .a8
    rep #$20
    .a16
    and #$00FF
    pha
    clc
    adc #$3FE8
    sta <$2A
    lda 1,s
    asl a
    tax
    lda a:TABLE_16_7BC8,x
    xba
    tay
    pla
    lda a:$0005,y
    xba
    tax
    sep #$20
    .a8
    rts

; who is too small for the flight is blown up, a press every second frame
bonus_1_top_up_balloons:
    .a8
    stz <$F0
    ldx #$4A40
    lda #$00
    pha
@player:
    lda a:$003F,x
    beq @next
    rep #$20
    .a16
    lda a:$0030,x
    xba
    cmp #$0161
    sep #$20
    .a8
    bcs @enough
    lda 1,s
    jsr bonus_1_record
    lda <$16
    and #$01
    dec a                       ; FF, or 0
    and #$10
    sta (<$2A)
    lda 1,s
    jsr bonus_1_blow
    bra @next
@enough:
    stz a:$003F,x
    jsr bonus_1_rest
@next:
    lda a:$003F,x
    ora <$F0
    sta <$F0
    rep #$20
    .a16
    txa
    clc
    adc #$00C0
    tax
    sep #$20
    .a8
    lda 1,s
    inc a
    sta 1,s
    cmp #$04
    bne @player
    lda <$F0
    bne :+
    rep #$20
    .a16
    lda #$AD00
    sep #$20
    .a8
    jsr vector_queue_sound
    inc a:$3FE1
:   jsr bonus_1_press_sound
    pla
    rts

; what hangs behind the one who shows the game, if it is not there yet
bonus_keep_backdrop:
    .a8
    lda a:$4E60
    bne :+
    lda #$19
    jsr bonus_put_placement
    lda #$80
    sta (<RESULT)
:   rts

; the one who blows X's balloon up stands, and its hose is still
bonus_1_rest:
    .a8
    phy
    rep #$20
    .a16
    lda a:$0037,x
    xba
    tay
    sep #$20
    .a8
    lda a:$003E,x
    bpl :+
    lda #$A9
    bra :++
:   lda #$81
:   sta a:$0005,y
    jsr bonus_1_still_hose
    ply
    rts
bonus_1_still_hose:             ; (takes Y)
    .a8
    rep #$20
    .a16
    lda a:$0035,x
    xba
    tay
    sep #$20
    .a8
    lda #$81
    sta a:$0005,y
    rts

; one frame of the balloon of X, the player A, whose presses are its record's, Y
bonus_1_blow:
    .a8
    sta <$F3
    phy
    lda a:$3FE0
    bne @on
    ; the intro's first state: the one who blows stands still
    rep #$20
    .a16
    lda a:$0037,x
    xba
    tay
    sep #$20
    .a8
    lda a:$0006,y
    ora #$40
    sta a:$0006,y
    ply
    rts
@on:
    lda a:$0006,x
    and #$BF
    sta a:$0006,x
    stz a:$002D,x
    stz a:$002E,x
    ; its presses, at 3FE8 and the record's low byte of their place
    rep #$20
    .a16
    lda a:$0000,y
    xba
    clc
    adc #$3FE0 - $18E0
    sta <$2A
    sep #$20
    .a8
    lda (<$2A)
    and #$30
    beq @none
    stz a:$003B,x
    rep #$20
    .a16
    lda a:$0037,x
    xba
    tay
    sep #$20
    .a8
    lda a:$003E,x
    bpl :+
    lda #$2A
    bra :++
:   lda #$02
:   sta a:$0005,y
    lda a:$0006,y
    and #$BF
    sta a:$0006,y
    rep #$20
    .a16
    lda a:$0035,x
    xba
    tay
    sep #$20
    .a8
    lda a:$0005,y
    cmp #$02
    beq :+
    lda #$82
    sta a:$0005,y
:   rep #$20
    .a16
    lda #$001C                  ; 1C00
    sta a:$002D,x
    sep #$20
    .a8
    lda #$10
    sta a:$0032,x
    bra @grow
@none:
    lda a:$0032,x
    beq :+
    dec a:$0032,x
    bra @grow
:   rep #$20
    .a16
    lda a:$0037,x
    xba
    tay
    sep #$20
    .a8
    lda a:$0006,y
    bit #$01
    beq :+
    lda #$01
    sta a:$003B,x
:   lda a:$003B,x
    beq :+
    lda a:$0006,y
    ora #$40
    sta a:$0006,y
    jsr bonus_1_still_hose
:   rep #$20
    .a16
    lda #$00E8                  ; E800
    sta a:$002D,x
    sep #$20
    .a8
@grow:
    stz <$F2
    lda a:$002D,x
    bpl :+
    rep #$20
    .a16
    lda a:$002D,x
    xba
    eor #$FFFF
    inc a
    xba
    sta a:$002D,x
    sep #$20
    .a8
    inc <$F2
    bra @any
:   lda a:$0000,x
    and #$20
    bne @height_first
@any:
    lda <$58
    and #$03
    bne @height_first
    jsr bonus_1_stretch_width
    bcc @sized
    jsr bonus_1_stretch_height
    bra @sized
@height_first:
    jsr bonus_1_stretch_height
    bcc @sized
    jsr bonus_1_stretch_width
@sized:
    ; its zoom, and its size: how much smaller than 100 each of the two is
    lda a:$0029,x
    sta a:$000A,x
    lda a:$002B,x
    sta a:$000B,x
    rep #$20
    .a16
    lda a:$0029,x
    and #$00FF
    jsr @less
    pha
    lda a:$002B,x
    and #$00FF
    jsr @less
    clc
    adc 1,s
    ply
    xba
    sta a:$0030,x
    ; the box that is hit, by the zoom
    lda #$0001
    sta f:$002250
    lda #$4000
    sta f:$002251
    lda a:$000A,x
    and #$00FF
    sta f:$002253
    nop
    nop
    lda f:$002306
    asl a
    asl a
    asl a
    asl a
    asl a
    xba
    pha
    lda #$0000
    sta f:$002250               ; (what multiplies counts on it)
    pla
    sep #$20
    .a8
    sta a:$001F,x
    lda #$40
    sta a:$0020,x
    stz a:$0022,x
    lda #$20
    sta a:$0023,x
    lda #$01
    sta a:$0021,x
    lda a:$003E,x
    bmi @done
    lda #$86
    sta a:$0005,x
    lda a:$0029,x
    cmp #$B0
    bne @done
    lda a:$002B,x
    cmp #$B0
    bne @done
    lda #$85                    ; the small face has a picture of its own
    sta a:$0005,x
    lda #$40
    sta a:$000A,x
    sta a:$000B,x
@done:
    ply
    rts
; 100 less A, a byte; of 0, 0
@less:
    .a16
    eor #$FFFF
    inc a
    and #$00FF
    rts

; the width of X's balloon, or its height, by its speed: the square of what it is, so that a large one grows slower (or
; shrinks, F2). C set: it is at an end
.macro STRETCH field, lowest
    .local @positive, @add, @below, @not_low
    .a8
    phy
    rep #$20
    .a16
    lda a:field,x
    xba
    tay                         ; what it is
    lda #$0000
    sta f:$002250
    tya
    sta f:$002251
    sta f:$002253
    nop
    nop
    lda f:$002308               ; the square's high word: the multiplier's numbers have a sign, these have not
    cpy #$8000
    bcc @positive
    sta <$2A
    tya
    asl a
    clc
    adc <$2A
@positive:
    sta f:$002251
    lda a:$002D,x
    xba
    sta f:$002253
    nop
    nop
    lda f:$002308
    sta <$2A
    lda <$F2
    and #$00FF
    bne @add
    lda <$2A
    eor #$FFFF
    inc a
    sta <$2A
@add:
    tya
    clc
    adc <$2A
    cmp #$B001
    bcc @below
    lda #$B000
    sec
    bra @end
@below:
    cmp #lowest
    bcs @not_low
    lda #lowest
    sec
    bra @end
@not_low:
    clc
@end:
    xba
    sta a:field,x
    sep #$20
    .a8
    ply
    rts
.endmacro
bonus_1_stretch_width:
    STRETCH $0029, $4000
bonus_1_stretch_height:
    STRETCH $002B, $2000

; the contest's ten seconds, in hundredths that go two a frame (BCD). C set: it is over
bonus_timer_tick:
    .a8
    lda <$7B
    beq @second
    jsr bcd_less_1
    beq @second
    jsr bcd_less_1
    beq @second
    sta <$7B
    lda #$00
    clc
    rts
@second:
    sta <$7B
    lda <$7A
    beq @over
    jsr bcd_less_1
    sta <$7A
    lda #$98
    sta <$7B
    lda #$00
    clc
    rts
@over:
    rep #$20
    .a16
    lda #$E000
    sta <$F8
    lda #$B800
    sta <$FA
    sep #$20
    .a8
    lda #$FF
    sec
    rts

bcd_less_1:                     ; A, two digits, not 0: less one, and Z
    .a8
    bit #$0F
    bne :+
    sec
    sbc #$06
:   dec a
    rts

; the players' buttons of this frame
bonus_1_take_presses:
    .a8
    phy
    ldx #$4B00
    ldy #$0000
@seat:
    lda a:$003E,x
    bmi @next
    phx
    jsr bonus_1_record_keep
    lda a:$0004,x               ; its controls: 48xx is the direct page here
    rep #$20
    .a16
    and #$00FF
    tax
    sep #$20
    .a8
    lda <$00,x
    plx
    sta a:$3FE9,y
@next:
    rep #$20
    .a16
    txa
    clc
    adc #$00C0
    tax
    sep #$20
    .a8
    iny
    cpy #$0002
    bne @seat
    lda #$02
    ply
    rts
bonus_1_record_keep:            ; A, a character: X = its record
    .a8
    rep #$20
    .a16
    and #$00FF
    asl a
    tax
    lda a:TABLE_16_7BC8,x
    xba
    tax
    sep #$20
    .a8
    rts

; and those of who is not there, one in so many frames
bonus_1_absent_presses:
    .a8
    phy
    ldx #$4A40
    ldy #$0000
@player:
    lda a:$003E,x
    bpl @next
    lda a:$0041,x
    bne :+
    lda #$10
    sta a:$3FE8,y
    lda a:$0042,x
    sta a:$0041,x
    bra @next
:   lda #$00
    sta a:$3FE8,y
    dec a:$0041,x
@next:
    rep #$20
    .a16
    txa
    clc
    adc #$00C0
    tax
    sep #$20
    .a8
    iny
    cpy #$0004
    bne @player
    lda #$04
    ply
    rts

; the pump's sound, when a button is down. (The arcade means to leave out who is not there, but looks at its table for it)
bonus_1_press_sound:
    .a8
    lda a:$3FED
    bmi :+
    inc a:$3FED
:   phy
    lda #$00
    pha
    ldy #$0000
@player:
    lda 1,s
    ora a:$3FE8,y
    sta 1,s
    iny
    cpy #$0004
    bne @player
    pla
    ply
    and #$3F
    beq @none
    lda a:$3FED
    cmp #$21
    bcc @none
    stz a:$3FED
    rep #$20
    .a16
    lda #$2900
    sep #$20
    .a8
    jsr vector_queue_sound
@none:
    rts

; the seats the characters have on the screen, at 3F47: the two players', then who is left; and the characters by seat, at 3F4B
bonus_number_characters:
    .a8
    pha
    phx
    phy
    rep #$20
    .a16
    lda #$FFFF
    sta a:$3F47
    sta a:$3F49
    sep #$20
    .a8
    lda <$53
    lsr a
    pha
    bcc :+
    lda a:$4A38
    jsr @index
    lda #$01
    sta a:$3F47,x
    lda a:$4A38
    sta a:$3F4C
:   pla
    lsr a
    bcc :+
    lda a:$4A39
    jsr @index
    lda #$02
    sta a:$3F47,x
    lda a:$4A39
    sta a:$3F4D
:   ldy #$0000                  ; a seat: has somebody it?
@seat:
    ldx #$0003
:   tya
    cmp a:$3F47,x
    beq @next
    dex
    bpl :-
    ldx #$0000
:   lda a:$3F47,x
    bmi :+
    inx
    cpx #$0004
    bne :-
    bra @put
:   tya
    sta a:$3F47,x
@put:
    txa
    sta a:$3F4B,y
@next:
    iny
    cpy #$0004
    bne @seat
    ply
    plx
    pla
    rts
@index:
    .a8
    rep #$20
    .a16
    and #$00FF
    tax
    sep #$20
    .a8
    rts

; the next place's results: its players' signs (kind and animation X), their boxes and texts
bonus_results_place_next:
    .a8
    rep #$20
    .a16
    txa
    xba
    sta <$F8
    stz <$F0
    ; the best result that has no place yet, and how many have it
    ldy #$4A40
@look:
    sep #$20
    .a8
    lda a:$0001,y
    cmp a:$3F44
    bcs :+
    cmp <$F1
    bcc :+
    inc <$F0
    sta <$F1
:   rep #$20
    .a16
    tya
    clc
    adc #$00C0
    tay
    cpy #$4A40 + 4 * $C0
    bne @look
    sep #$20
    .a8
    lda <$F0
    bne :+
    rts
:   lda <$F1
    sta a:$3F44
    stz <$F0
    ldy #$4F80
    lda #$00
@player:
    pha
    inc <$F0
    rep #$20                    ; (the player's own object is 540 before)
    .a16
    tya
    sec
    sbc #$0540
    tax
    sep #$20
    .a8
    lda a:$0001,x
    cmp a:$3F44
    beq :+
    jmp @next
:   phx
    lda 3,s
    jsr bonus_character_seat_offset_low
    rep #$20
    .a16
    clc
    adc #$0078
    pha
    xba
    sta a:$000C,y
    sta a:$006C,y
    lda #$6000
    sta a:$0011,y
    sta a:$0071,y
    lda #$D000
    sta a:$0016,y
    sta a:$0076,y
    lda <$F8
    sta a:$0004,y
    clc
    adc #$0500                  ; (the animation is the high half here)
    sta a:$0064,y
    sep #$20
    .a8
    lda #$80
    sta a:$0000,y
    sta a:$0060,y
    lda #$1F
    sta a:$0047,y
    lda #$0A
    sta a:$0031,y
    lda a:$3F46
    sta a:$0045,y
    ldx #TABLE_16_7D9C
    lda a:$002F,y
    cmp #$03
    bne @text
    rep #$20
    .a16
    lda 3,s
    tax
    sep #$20
    .a8
    lda a:$0001,x
    beq :+
    ldx #TABLE_16_7DAF
    bra @text
:   lda #$01
    sta a:$0048,y
    lda #$04
    sta a:$0045,y
    ldx #TABLE_16_7DC3
@text:
    rep #$20
    .a16
    txa
    xba
    sta a:$0043,y
    lda #$C022
    sta <$FA
    plx                         ; the box's x
    sep #$20
    .a8
    lda a:$002F,y
    jsr bonus_results_draw_box
    plx
    inc a:$0001,x
    inc a:$3F45
@next:
    rep #$20
    .a16
    tya
    clc
    adc #$00C0
    tay
    sep #$20
    .a8
    pla
    inc a
    cmp #$04
    beq :+
    jmp @player
:   lda a:$3F45
    cmp <$F0
    bne :+
    lda #$04
:   inc a
    sta a:$3F42
    lda #$0E
    sta a:$3F43
    inc a:$3F46
    rts
bonus_character_seat_offset_low:    ; A, a character: its seat's place times 48, 16 bits
    .a8
    phx
    rep #$20
    .a16
    and #$00FF
    tax
    lda a:$3F47,x
    and #$00FF
    asl a
    asl a
    asl a
    sta <$2A
    asl a
    asl a
    asl a
    clc
    adc <$2A
    plx
    sep #$20
    .a8
    rep #$20
    rts

; the places the four have, for who asks by a pointer too (3EF0)
bonus_results_read_places:
    .a8
    xba                         ; (B is the caller's)
.repeat 4, I
    lda a:$4FC5 + I * $C0
    sta <$F0 + I
    sta a:$3EF0 + I
.endrepeat
    xba
    rts
at_021077:                      ; (bonus_results_count_points's end, which the arcade has behind it: all are counted)
    .a8
    stz a:$3F42
    stz a:$3F43
    lda #$FF
    sec
    rts

; the box of the results of Y, whose look is A, at X across: its tiles in the fixed layer, and their colours (TEXT_COLOURS)
bonus_results_draw_box:
    .a8
    phy
    phx
    xba
    lda #$F2
    xba
    cmp #$03
    bne :+
    lda #$B2
    xba
:   xba
    pha                         ; its colours
    rep #$20
    .a16
    tya
    sec
    sbc #$0540
    tay
    lda #$0007
    sta <$2C
    lda a:$0001,y
    and #$00FF
    bne :+
    lda #$0004
    sta <$2C
:   lda a:$3EA0                 ; (the arcade's scroll of that layer: none)
    lda 2,s
    lsr a
    lsr a
    lsr a
    clc
    adc #$22C0
    tax
    ldy #TABLE_16_7DD1
@row:
    lda #$0008
    sta <$2A
    sep #$20
    .a8
@tile:
    lda a:$0000,y
    sta a:$0000,x
    lda 1,s
    sta a:TEXT_COLOURS,x
    inx
    iny
    dec <$2A
    bne @tile
    rep #$20
    .a16
    txa
    clc
    adc #$0038
    tax
    dec <$2C
    bne @row
    sep #$20
    .a8
    pla
    plx
    ply
    rts
