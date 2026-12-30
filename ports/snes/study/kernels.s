; kernels.s: routines of the 053248's program written for the 65816 by hand, timed on the arcade's own work RAM
; (kernels.py builds it, runs it and reads the answers from the picture's colour). The arcade's direct page 48xx is the
; console's at 0000; its RAM at 4000-5FFF is at 7E4000, its words turned to the console's order by kernels.py, with a
; place of 24 bits (0C-0E, 11-13) turned whole: the fraction first.
.p816
.smart -
.include "kernels.inc"
X_WHOLE = $0D
Y_WHOLE = $12
.zeropage
arcade_page: .res 256           ; the arcade's
.segment "LOWRAM"
frames:     .res 2
start:      .res 2
times:      .res 32
answers:    .res 32
which:      .res 2
rounds:     .res 2
cells_left: .res 2
oam_at:     .res 2
oam_low:    .res 544

.code
reset:
    sei
    clc
    xce
    jml f:fast
fast:
    rep #$30
    .a16
    .i16
    ldx #$1FFF
    txs
    lda #$0000
    tcd
    sep #$20
    .a8
    lda #$80
    pha
    plb
    sta $2100
    lda #$01
    sta $420D
    stz $212C
    stz $212D
    stz $2130
    stz $2131
    rep #$20
    .a16
    ; the work RAM to 7E4000, and its 48xx to the direct page
    phb
    ldx #$8000
    ldy #$4000
    lda #$1FFF
    mvn #$81, #$7E
    ldx #$8800
    ldy #$0000
    lda #$00FF
    mvn #$81, #$7E
    plb
    ; the depth table empty
    ldx #$0200
:   lda #$0000
    sta f:$7E3000,x
    dex
    dex
    bpl :-
    stz a:frames
    sep #$20
    .a8
    lda #$80
    sta $4200
    lda #$7E
    pha
    plb
    rep #$20
    .a16

    stz which
@kernel:
    ldx which
    lda f:kernel_rounds,x
    sta rounds
    jsr clock
    sta start
@round:
    ldx which
    jsr (.loword(kernel_places),x)
    dec rounds
    bne @round
    ldx which
    sta answers,x
    jsr clock
    sec
    sbc start
    ldx which
    sta times,x
    inx
    inx
    stx which
    cpx #KERNELS * 2
    bne @kernel

    ; the answers as colours, 12 frames each: white, black, then each kernel's time and answer, and black for good
    lda #$7FFF
    jsr show
    lda #$0000
    jsr show
    stz which
:   ldx which
    lda times,x
    jsr show
    ldx which
    lda answers,x
    and #$7FFF
    jsr show
    inc which
    inc which
    lda which
    cmp #KERNELS * 2
    bne :-
    lda #$0000
    jsr show
:   bra :-

show:
    pha
    ldx #$000C
    lda frames
:   cmp frames
    beq :-
    lda frames
    dex
    bne :-
    pla
    sep #$20
    .a8
    phb
    pha
    lda #$80
    pha
    plb
    pla
    stz $2121
    sta $2122
    xba
    sta $2122
    lda #$0F
    sta $2100
    plb
    rep #$20
    .a16
    rts

; the time in lines, from the NMI's
clock:
    sep #$20
    .a8
    lda f:$802137
    lda f:$80213F
    lda f:$80213D
    xba
    lda f:$80213D
    and #$01
    xba
    rep #$20
    .a16
    cmp #225
    bcs :+
    adc #262
:   sec
    sbc #225
    pha
    ; frames x 262
    lda frames
    asl
    sta cells_left
    asl
    clc
    adc cells_left              ; 6
    sta cells_left
    lda frames
    xba
    and #$FF00
    clc
    adc cells_left
    sta cells_left
    pla
    clc
    adc cells_left
    rts

; ---- the kernels ----

nothing:
    rts

; the rows the sort filled and its links, emptied (what 07957B on does while it numbers the sprites)
sort_clean:
    lda #$0000
    ldx #$4A40
:   sta a:$5E,x
    txa
    clc
    adc #$60
    tax
    lda #$0000
    cpx #$5640
    bne :-
    ldx #$017E
:   stz $3000,x
    dex
    dex
    bpl :-
    rts

; sort_objects_by_depth's first half (079536-079579)
sort:
    ldx #$4A40
    clc
@object:
    lda a:$00,x
    and #$00FF
    cmp #$0002
    bcc @next
    lda a:Y_WHOLE,x
    bmi @zero
    cmp #$0180
    bcc @row
    lda #$017F
    bra @row
@zero:
    lda #$0000
@row:
    and #$FFFE
    tay
    lda $3000,y
    beq @first
@follow:
    tay
    lda a:$5E,y
    bne @follow
    txa
    sta a:$5E,y
    bra @next
@first:
    txa
    sta $3000,y
@next:
    txa
    clc
    adc #$60
    tax
    cpx #$5640
    bne @object
    rts

sort_and_clean:
    jsr sort
    jsr sort_clean
    ; the answer: how the rows were, by a last sort's (once is enough: it is the same each time)
    rts

sort_answer:
    jsr sort
    lda #$0000
    ldx #$017E
:   clc
    adc $3000,x
    dex
    dex
    bpl :-
    pha
    jsr sort_clean
    pla
    rts

; collide_players_with_enemies (07BCA1-07BCD7): in this frame no pair of them is on
collide:
    ldx #$4A40
    lda #$0008
    sta $F0
@player:
    lda a:$00,x
    bit #$0040
    beq @next_player
    ldy #$4F80
    lda #$0008
    sta $F1
@enemy:
    lda a:$00,y
    bit #$0040
    beq @next_enemy
    jsr boxes
@next_enemy:
    tya
    clc
    adc #$60
    tay
    dec $F1
    lda $F1
    and #$00FF
    bne @enemy
@next_player:
    txa
    clc
    adc #$60
    tax
    sep #$20
    dec $F0
    rep #$20
    bne @player
    rts

; boxes_overlap (07BDA1-07BE46) of the objects at X and Y (its U): C set when they do
.macro SIGNED_BYTE place, index
    lda a:place - 1,index
    and #$FF00
    xba
    cmp #$0080
    bcc :+
    ora #$FF00
:
.endmacro
boxes:
    SIGNED_BYTE $23, x
    clc
    adc a:Y_WHOLE,x
    sta $F6
    SIGNED_BYTE $23, y
    clc
    adc a:Y_WHOLE,y
    sec
    sbc $F6
    bpl :+
    eor #$FFFF
    inc a
:   sta $F6
    lda a:$20,x
    and #$00FF
    sta $F4
    lda a:$20,y
    and #$00FF
    clc
    adc $F4
    cmp $F6
    bcs :+
    jmp @apart
:   SIGNED_BYTE $22, x
    sta $F4
    lda a:$09,x
    and #$0040
    beq @right
    lda a:X_WHOLE,x
    sec
    sbc $F4
    bra @first
@right:
    lda a:X_WHOLE,x
    clc
    adc $F4
@first:
    sta $F6
    SIGNED_BYTE $22, y
    sta $F4
    lda a:$09,y
    and #$0040
    beq @right_2
    lda a:X_WHOLE,y
    sec
    sbc $F4
    bra @second
@right_2:
    lda a:X_WHOLE,y
    clc
    adc $F4
@second:
    sec
    sbc $F6
    bpl :+
    eor #$FFFF
    inc a
:   sta $F6
    lda a:$1F,x
    and #$00FF
    sta $F4
    lda a:$1F,y
    and #$00FF
    clc
    adc $F4
    cmp $F6
    bcc @apart
    lda a:$24,x
    and #$00FF
    clc
    adc a:$16,x
    sta $F6
    lda a:$24,y
    and #$00FF
    clc
    adc a:$16,y
    sec
    sbc $F6
    bpl :+
    eor #$FFFF
    inc a
:   sta $F6
    lda a:$21,x
    and #$00FF
    sta $F4
    lda a:$21,y
    and #$00FF
    clc
    adc $F4
    cmp $F6
    rts
@apart:
    clc
    rts

boxes_far:
    ldx #FAR_X
    ldy #FAR_Y
    bra :+
boxes_near:
    ldx #NEAR_X
    ldy #NEAR_Y
:   jsr boxes
    lda #$0000
    rol
    rts

; floor_cell_at (079034-07908F) of the object at X, off by the words at E9 and ED (8.8)
floor:
    ldx #$4F80
    ldy #$0000
    lda $E9
    bpl :+
    dey
:   clc
    adc a:$0C,x                 ; the fraction and the low byte
    sta $D0
    tya
    adc a:$0E,x
    xba
    and #$FF00
    sta $D2
    lda $D0
    xba
    and #$00FF
    ora $D2
    clc
    adc $AC
    sec
    sbc #$0040
    lsr
    lsr
    lsr
    and #$003F
    sta $D0
    ldy #$0000
    lda $ED
    bpl :+
    dey
:   clc
    adc a:$11,x
    sta $D4
    tya
    adc a:$13,x
    xba
    and #$FF00
    sta $D2
    lda $D4
    xba
    and #$00FF
    ora $D2
    sta $D4
    lda #$0170
    sec
    sbc $D4
    clc
    adc $B2
    lsr
    lsr
    lsr
    and #$003F
    xba
    lsr
    lsr
    ora $D0
    clc
    adc #$4000
    tay
    lda a:$0000,y
    and #$00FF
    rts

; ten cells of a frame into the sprite list, as main.s's draw_player has them
cells:
    stz oam_at
    lda #$000A
    sta cells_left
    ldy #$0000
    lda #$2000
    sta $F0
@cell:
    tyx
    lda f:some_cells,x
    clc
    adc #$0070
    sta $F2
    cmp #$0100
    bcc @across
    cmp #.loword(-15)
    bcc @hidden
@across:
    lda f:some_cells + 4,x
    clc
    adc #$0090
    cmp #224
    bcc @down
    cmp #.loword(-15)
    bcc @hidden
@down:
    ldx oam_at
    xba
    and #$FF00
    sta oam_low,x
    lda $F2
    and #$00FF
    ora oam_low,x
    sta oam_low,x
    lda $F0
    sta oam_low + 2,x
    txa
    clc
    adc #4
    sta oam_at
@hidden:
    lda $F0
    clc
    adc #2
    bit #$0010
    beq :+
    clc
    adc #$0010
:   sta $F0
    tya
    clc
    adc #6
    tay
    dec cells_left
    bne @cell
    lda oam_at
    rts

nmi:
    jml f:counted
counted:
    pha
    inc a:frames
    pla
    rti
ignore:
    rti

.rodata
kernel_places: .word .loword(nothing), .loword(sort_clean), .loword(sort_and_clean), .loword(sort_answer), .loword(collide), .loword(boxes_far), .loword(boxes_near), .loword(floor), .loword(cells)
KERNELS = (* - kernel_places) / 2
kernel_rounds: .word 8000, 400, 200, 1, 500, 2000, 1000, 2000, 500
some_cells:
.repeat 10, i
    .word .loword(-16 + (i .mod 2) * 16), 0, .loword(-80 + (i / 2) * 16)
.endrepeat

.segment "HEADER"
    .res 16, $20
    .byte "KERNELS              "
    .byte $30, $00, $06, $00, $01, $00, $00
    .word $FFFF, $0000
    .word 0, 0, .loword(ignore), .loword(ignore), .loword(ignore), .loword(nmi), 0, .loword(ignore)
    .word 0, 0, .loword(ignore), 0, .loword(ignore), .loword(ignore), .loword(reset), .loword(ignore)
.segment "IMAGE"
    .incbin "work_ram.bin"
