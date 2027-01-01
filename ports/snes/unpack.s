; unpack.s: what the stage has packed (pack.cpp has the format). The SA-1 brings the arcade's tables and the animations to the
; cartridge's RAM (40:6000 on), the console the layers and the rest to its own. A group of these (convert.py's Cartridge) has a
; piece for each part of the RAM it goes to
UNPACK_GROUP  = $3708           ; in the SA-1's RAM: the group JOB_UNPACK is for
GROUP_BYTES   = 32              ; of pack_groups: 4 times the place, the bank (0: no more) and where it goes, the same
START_GROUP   = 1               ; (0: what is there from the beginning on)
LZ_CODE       = REEL_CODE       ; (never at the same time)
LZ_TOKEN = $00                  ; the arcade's page, which nothing uses meanwhile
LZ_BACK  = $02
LZ_X     = $04
LZ_LONG  = $06

LZ_HERE  = $3600                ; the console's direct page for it, in the SA-1's RAM

.code
; the console: the group A, to its own RAM or the cartridge's. With the screen off
unpack_group:
    .a16
    .i16
    pha
    jsr wait_code
    pla
    phd
    pea LZ_HERE
    pld
    jsr bring_group
    pld
    rts

; the group A, for either CPU
bring_group:
    .a16
    .i16
    pha
    ldx #LZ_BYTES & $FFFE
:   lda f:lz,x
    sta f:LZ_CODE,x
    dex
    dex
    bpl :-
    pla
    asl
    asl
    asl
    asl
    asl
    tax
    phb
@piece:
    lda f:pack_groups + 2,x
    beq @done
    phx
    BYTE_A
.if STAGE = 4
    xba                         ; (80: it is in the block 0, which is at D0 until it is unpacked. The console's CPU alone can do that:
    beq :+                      ; build.py's join)
    lda #$00
    sta f:$002221
:   xba
.endif
    .repeat 7, place
    sta f:LZ_CODE + .ident(.sprintf("lz_from_%d", place)) - lz + 3
    .endrepeat
    sta f:LZ_CODE + lz_literals - lz + 2
    lda f:pack_groups + 6,x
    sta f:LZ_CODE + lz_literals - lz + 1
    sta f:LZ_CODE + lz_copy - lz + 1
    sta f:LZ_CODE + lz_copy - lz + 2
    WORD_A
    lda f:pack_groups + 4,x
    tay
    lda f:pack_groups,x
    tax
    jsl LZ_CODE
.if STAGE = 4
    tdc                         ; (the console's: its direct page is LZ_HERE, the SA-1's 0)
    beq :+
    BYTE_A
    lda #>BLOCKS_CD(STAGE)
    sta f:$002221
    WORD_A
:
.endif
    pla
    clc
    adc #8
    tax
    and #GROUP_BYTES - 1
    bne @piece
@done:
    plb
    rts

lz:                             ; X the packed piece, Y where it goes; the banks are written in here
lz_from_0:
    lda f:$000000,x             ; (and the byte after it)
    inx
    sta z:LZ_TOKEN
    and #$0030
    beq lz_distance
    cmp #$0030
    beq lz_more_literals
    lsr
    lsr
    lsr
    lsr
    dec a
lz_literals:
    mvn #$00, #$40
lz_distance:
    lda z:LZ_TOKEN
    bit #$0080
    bne lz_word_back
    bit #$0040
    beq lz_as_far
lz_from_1:
    lda f:$000000,x
    inx
    and #$00FF
    sta z:LZ_BACK
    bra lz_as_far
lz_word_back:
lz_from_2:
    lda f:$000000,x
    inx
    inx
    sta z:LZ_BACK
lz_as_far:
    lda z:LZ_TOKEN
    and #$000F
    cmp #$000F
    beq lz_more
    inc a                       ; (one less than it copies)
lz_copy_it:
    stx z:LZ_X
    sta z:LZ_LONG
    tya
    sec
    sbc z:LZ_BACK
    tax
    lda z:LZ_LONG
lz_copy:
    mvn #$40, #$40
    ldx z:LZ_X
    bra lz
lz_more_literals:
lz_from_3:
    lda f:$000000,x
    inx
    and #$00FF
    cmp #$00FF
    beq :+
    adc #2                      ; (C is clear)
    bra lz_literals
:
lz_from_4:
    lda f:$000000,x
    inx
    inx
    dec a
    bra lz_literals
lz_more:
lz_from_5:
    lda f:$000000,x
    inx
    and #$00FF
    cmp #$00FF
    beq :+
    adc #16
    bra lz_copy_it
:
lz_from_6:
    lda f:$000000,x
    inx
    inx
    dec a
    cmp #$FFFF
    bne lz_copy_it
    rtl
LZ_BYTES = * - lz
.assert LZ_BYTES < $0200, error, "lz"

.rodata
; build.py writes where they are, after it has made them of what this program and convert.py leave it
pack_groups:    .res GROUP_BYTES * PACK_GROUPS, 0
.code
