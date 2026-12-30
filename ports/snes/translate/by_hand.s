; by_hand.s: routines written for the 65816 in place of translate.py's, which leaves out what this file names
; (a line 'NAME:' at the margin). Entered and left as the translated ones are; checked with them (make.py).
KEEP = $2C
KEEP_2 = $2E

; floor_cell_at (079034): A = the floor's cell under the object X, off by the 8.8 words at E9 and ED. Leaves U, B
floor_cell_at:
    .a8
    rep #$20
    .a16
    lda <$E9
    xba
    sta <KEEP
    lda a:$000D,x
    xba
    clc
    adc <KEEP                   ; the fraction low, the pixels' low byte high
    sta <KEEP_2
    sep #$20
    .a8
    lda <$E9
    bmi @left
    lda a:$000C,x
    adc #$00
    bra @across
@left:
    lda a:$000C,x
    adc #$FF
@across:
    xba
    lda <KEEP_2 + 1
    rep #$20
    .a16
    sta <KEEP
    lda <$AC
    xba
    clc
    adc <KEEP
    sec
    sbc #$0040
    lsr a
    lsr a
    lsr a
    and #$003F
    sta <KEEP
    xba
    sta <$E8                    ; (as the arcade leaves it)
    lda <$ED
    xba
    sta <KEEP_2
    lda a:$0012,x
    xba
    clc
    adc <KEEP_2
    sta <KEEP_2
    sep #$20
    .a8
    lda <$ED
    bmi @up
    lda a:$0011,x
    adc #$00
    bra @down
@up:
    lda a:$0011,x
    adc #$FF
@down:
    sta <$EC
    xba
    lda <KEEP_2 + 1
    sta <$ED
    rep #$20
    .a16
    eor #$FFFF
    sec
    adc #$0170
    sta <KEEP_2
    lda <$B2
    xba
    clc
    adc <KEEP_2
    and #$00F8
    asl a
    asl a
    asl a
    ora <KEEP
    ora #$4000
    tay                         ; (U: the scenery writes there)
    sep #$20
    .a8
    lda a:$0000,y
.if floor_cell_at_low_b          ; (its callers in this unit take D: A high)
    php
    xba
    tya                         ; B: the place's low byte
    plp                         ; (Z and N are A's)
.endif
    rts

; palette_request: of the palettes' effects, those of the light on the street (16 and 17 it goes, 21 comes back on the
; street, 20 on the sky) are kept for the console, which does them its own way (main.s's light); the small ones are not on
; this console (the portrait's flash when its player is hit)
.import PALETTE_EFFECT
palette_request:
    .a8
    php
    cmp #$16
    beq @keep
    cmp #$20
    beq @keep
    cmp #$21
    bne @no
@keep:
    sta a:PALETTE_EFFECT
@no:
    plp
    rts

; request_absent_player_palettes: nor the colours of who does not play
request_absent_player_palettes:
    rts

; boss_shade_by_vitality: nor the boss's red as he loses
boss_shade_by_vitality:
    rts
