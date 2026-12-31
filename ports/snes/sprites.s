; sprites.s: how all the stages draw an object's frame: the console's 8 palettes, given to the arcade's 16 as they are needed; a
; frame's cells from its corner (convert.py's characters)
; A frame's cells have their pens in the order of the arcade's palette it has (cells.py's PENS). When the object says another, the
; console's palette is that one's colours in this one's order: a PAIR, 32 * (1 + the frame's) + twice the other
PAIR          = 32
PALETTE_SLOTS = 16 + 16 * 16
KEPT_SLOTS    = 2               ; the palettes that are always there (stages.py's SHARED_PALETTES)
NO_PALETTE    = $FFFF

.bss
palette_slots:  .res 2 * PALETTE_SLOTS  ; by the arcade's palette or a PAIR: 8000 and the sprites' attribute, 0: not here
frame_plain:    .res 2          ; 8000: the frame's cells are in the order of their numbers
slot_used:      .res 16         ; by the console's: the frame that used it last
slot_holds:     .res 16         ; by the console's palette: what it is for: twice the arcade's palette, or a PAIR,
slot_load:      .res 16         ; and where the colours are that the NMI is to copy, or 0
slot_colours:   .res 8 * 32     ; these
arcade_colours: .res 16 * 32    ; the arcade's palettes
said_palette:   .res 2          ; the one the object says, twice, or FFFF
load_from:      .res 2
.code
; the sprites' palettes as they are at first, from the arcade's at A, bank X
palettes_begin:
    .a16
    phb
    tay
    txa
    BYTE_A
    pha
    plb
    WORD_A
    ldx #0
:   lda a:$0000,y
    sta f:arcade_colours,x
    iny
    iny
    inx
    inx
    cpx #16 * 32
    bne :-
    plb
    ldx #2 * PALETTE_SLOTS - 2
:   stz palette_slots,x
    dex
    dex
    bpl :-
    ldx #14
:   stz slot_load,x
    stz slot_used,x
    lda #NO_PALETTE
    sta slot_holds,x
    dex
    dex
    bpl :-
    lda #$8000
    sta palette_slots           ; the arcade's 0 and 8
    lda #$8200
    sta palette_slots + 2 * 8
    lda #$0100
    sta draw_count
    rts

; the attribute of the arcade's palette A (twice it), or of a PAIR, for a sprite. One that is not here takes the place of the one not
; used for the longest time; when all are in this very picture, it is the players' (stage 4 and 8 have ten for a moment)
palette_of:
    .a16
    .i16
    phx
    tax
    lda palette_slots,x
    beq @load
    and #$0E00
    pha
    xba
    tay
    lda draw_count
    sta a:slot_used,y
    pla
    plx
    rts
@load:
    phx
    ldy #14
    lda #$0000                  ; the longest time so far
    ldx #$0000                  ; and whose
@slot:
    pha
    lda draw_count
    sec
    sbc a:slot_used,y
    cmp 1,s
    beq @no
    bcc @no
    sta 1,s
    tyx
@no:
    pla
    dey
    dey
    cpy #2 * KEPT_SLOTS
    bcs @slot
    txy
    beq @none
    ; the arcade's that was in it is not here any more
    ldx slot_holds,y
    bmi :+
    stz palette_slots,x
:   plx
    stx work_2_draw
    tya
    xba
    ora #$8000
    sta palette_slots,x
    lda draw_count
    sta a:slot_used,y
    txa
    jsr load_slot
    tya
    xba
    plx
    rts
@none:
    plx
    plx
    lda #$0000
    rts
.bss
work_2_draw:    .res 2
.code

; the console's palette Y (twice it) is for A, one of the arcade's or a PAIR: its colours, for the vertical blank that shows this
; picture. X and Y stay
load_slot:
    .a16
    .i16
    phx
    phy
    sta a:slot_holds,y
    pha
    and #$001E
    asl
    asl
    asl
    asl
    sta load_from
    pla
    cmp #PAIR
    bcs :+
    asl
    asl
    asl
    bra :++
:   and #$FFE0
    sec
    sbc #PAIR
    lsr
:   tax                         ; its pens' order
    tya
    asl
    asl
    asl
    asl
    tay
@colour:
    lda f:pen_orders,x
    and #$00FF
    clc
    adc load_from
    phx
    tax
    lda a:arcade_colours,x
    plx
    sta a:slot_colours,y
    inx
    iny
    iny
    tya
    and #$001F
    bne @colour
    tya
    clc
    adc #.loword(slot_colours) - 32
    ply
    sta a:slot_load,y
    plx
    rts

; the palettes the frame Y has, the object X's: into draw_attributes when it is one, or else 'remap' (remap_from is set then). The
; arcade's object can say one for all its sprites. DB: the frame's bank
frame_attributes:
    .a16
    stz remap_from
    lda slot_palette,x
    sta said_palette
    bpl @said
    lda $000C,y
    cmp #$1000
    bcs @own
    asl
    phy
    tay
    lda a:palette_slots,y
    beq @load
    ; (palette_of's own beginning, for most come here)
    and #$0E00
    tsb draw_attributes
    xba
    tay
    lda draw_count
    sta a:slot_used,y
    ply
    rts
@load:
    tya
    ply
    jsr palette_of
    tsb draw_attributes
    rts
@said:
    lda $000C,y
    cmp #$1000
    bcs @own
    jsr said_or_own
    tsb draw_attributes
    rts
@own:
    sta frame_palettes
    jsr said_or_own
    sta remap
    lda frame_palettes
    lsr
    lsr
    lsr
    lsr
    jsr said_or_own
    sta remap + 2
    lda frame_palettes
    cmp #$2000
    bcc @several
    xba
    jsr said_or_own
    sta remap + 4
@several:
    lda oam_at
    inc a                       ; (not 0)
    sta remap_from
    rts

; the attribute of the frame's palette A (its low digit), in the colours the object says
said_or_own:
    .a16
    and #$000F
    asl
    ldy said_palette
    bmi :+
    cmp said_palette
    beq :+
    asl
    asl
    asl
    asl
    adc said_palette            ; (no carry)
    adc #PAIR
:   jmp palette_of

; the sprites from remap_from on: from a palette's number in the frame to the console's
remap_sprites:
    .a16
    ldx remap_from
    dex
    bra @check
:   lda oam + 2,x
    and #$0600
    xba
    tay
    lda oam + 2,x
    and #$F1FF
    ora a:remap,y
    sta oam + 2,x
    inx
    inx
    inx
    inx
@check:
    cpx oam_at
    bcc :-
    rts

; the cells of the frame Y, cells_left of them, to oam from X on. DB: its bank; the object is at draw_x, draw_y
FRAME_BYTES = 18
.macro NEXT_BLOCK_OF_CELLS done, again      ; the next block's first tile, or 'done' if it comes a frame later
    stx work
    ldx block_at
    cpx late_end
    bne :+
    ldx work
    jmp done
:   lda slot_tiles,x
    inx
    inx
    stx block_at
    ora draw_attributes
    sta tile_base
    ldx work
    jmp again
.endmacro
.macro CORNER_CELLS flip
    .local cell, last
cell:
    lda $0000,y
.if flip
    eor #$00FF
.endif
    clc
    adc draw_corner
    sta oam,x
    lda $0002,y
    bmi last
    clc
    adc tile_base
    sta oam + 2,x
    txa
    adc #$0004
    tax
    iny
    iny
    iny
    iny
    dec cells_left
    bne cell
    jmp cells_done
last:                           ; (its block's)
    clc
    adc tile_base
    and #$7FFF
    sta oam + 2,x
    inx
    inx
    inx
    inx
    iny
    iny
    iny
    iny
    dec cells_left
    bne :+
    jmp cells_done
:   NEXT_BLOCK_OF_CELLS cells_done, cell
.endmacro
.macro SIDE_PLACE flip, off     ; the cell Y's place, when some of the frame is over a side: to 'off' if it is not on the screen
    .local next, wide, seen
    lda $0000,y
    and #$00FF
.if flip
    eor #$FFFF
    sec
    adc draw_wide
.endif
    clc
    adc draw_x
    sta work
    cmp #$0100
    bcc seen
    cmp #.loword(-15)
    bcc off
seen:
    lda $0001,y
    and #$00FF
    clc
    adc draw_y
    cmp #224
    bcc :+
    cmp #.loword(-15)
    bcc off
:   xba
    and #$FF00
    sta oam,x
    lda work
    cmp #$00F1
    bcc wide
    pha
    and #$00FF
    ora oam,x
    sta oam,x
    pla
    and #$0100
    beq next
    jsr ninth_bit
    bra next
wide:
    ora oam,x
    sta oam,x
next:
.endmacro
.macro SIDE_CELLS flip          ; the same, a cell at a time
    .local cell, off
cell:
    SIDE_PLACE flip, off
    lda $0002,y
    and #$7FFF
    clc
    adc tile_base
    sta oam + 2,x
    inx
    inx
    inx
    inx
off:
    lda $0002,y
    php
    iny
    iny
    iny
    iny
    dec cells_left
    bne :+
    plp
    jmp cells_done
:   plp
    bmi :+
    jmp cell
:   NEXT_BLOCK_OF_CELLS cells_done, cell
.endmacro
; the same two for a frame whose cells are in their numbers' order: they have no tile of their own
.macro NEXT_TILE done, again
    .local more
    lda tile_base
    inc a
    inc a
    sta tile_base
    dec cells_left
    bne more
    jmp done
more:
    bit #$0006
    beq :+
    jmp again
:   NEXT_BLOCK_OF_CELLS done, again
.endmacro
.macro CORNER_PLAIN flip        ; (a whole block of 4 at once, as long as there is one)
    .local block, cell, rest, more
block:
    lda cells_left
    sec
    sbc #$0004
    bcc rest
    sta cells_left
.repeat 4, INDEX
    lda 2 * INDEX,y
.if flip
    eor #$00FF
.endif
    clc
    adc draw_corner
    sta oam + 4 * INDEX,x
    lda tile_base
.if INDEX
    ora #2 * INDEX
.endif
    sta oam + 4 * INDEX + 2,x
.endrepeat
    tya
    clc
    adc #$0008
    tay
    txa
    adc #$0010
    tax
    lda cells_left
    bne more
    jmp cells_done
more:
    NEXT_BLOCK_OF_CELLS cells_done, block
rest:                           ; (1 to 3)
cell:
    lda $0000,y
.if flip
    eor #$00FF
.endif
    clc
    adc draw_corner
    sta oam,x
    lda tile_base
    sta oam + 2,x
    inc a
    inc a
    sta tile_base
    iny
    iny
    inx
    inx
    inx
    inx
    dec cells_left
    bne cell
    jmp cells_done
.endmacro
.macro SIDE_PLAIN flip
    .local cell, off
cell:
    SIDE_PLACE flip, off
    lda tile_base
    sta oam + 2,x
    inx
    inx
    inx
    inx
off:
    iny
    iny
    NEXT_TILE cells_done, cell
.endmacro

.macro PLAIN_OR one, other, flip
    .local own, others
    lda frame_plain
    bmi own
    jmp others
own:
    one flip
others:
    other flip
.endmacro

draw_cells:
    .a16
    .i16
    lda $0006,y
    sta frame_plain
    ; its place on the screen: the corner
    lda $000A,y
    sec
    sbc $0008,y
    sec
    sbc #16
    sta draw_wide
    lda draw_attributes
    and #$4000
    beq :+
    lda draw_x
    sec
    sbc $000A,y
    bra :++
:   lda draw_x
    clc
    adc $0008,y
:   sta draw_x
    lda draw_y
    sta work
    clc
    adc $000E,y
    sta draw_y
    ; all of it on the screen?
    cmp #224
    bcs to_sides
    lda work
    adc $0010,y                 ; (its bottom)
    cmp #224 + 16
    bcs to_sides
    lda draw_x
    cmp #$0100
    bcs to_sides
    adc draw_wide
    cmp #$00F1
    bcs to_sides
    ; draw_wide on from the left is its last cell's
    lda draw_attributes
    and #$4000
    bne :+
    jmp corner_right
to_sides:
    jmp cells_sides
:   tya
    clc
    adc #FRAME_BYTES
    tay
    lda draw_y
    xba
    and #$FF00
    sta draw_corner
    lda draw_x
    clc
    adc draw_wide
    sec
    sbc #$00FF
    clc
    adc draw_corner
    sta draw_corner
    PLAIN_OR CORNER_PLAIN, CORNER_CELLS, 1
corner_right:
    tya
    clc
    adc #FRAME_BYTES
    tay
    lda draw_y
    xba
    ora draw_x
    sta draw_corner
    PLAIN_OR CORNER_PLAIN, CORNER_CELLS, 0
cells_sides:
    tya
    clc
    adc #FRAME_BYTES
    tay
    lda draw_attributes
    and #$4000
    bne :+
    jmp sides_right
:   PLAIN_OR SIDE_PLAIN, SIDE_CELLS, 1
sides_right:
    PLAIN_OR SIDE_PLAIN, SIDE_CELLS, 0
cells_done:
    rts

; the vertical blank's: the palettes that are new in this picture
copy_sprite_palettes:
    .a16
.if STAGE = 6
    ldx #2                      ; (the shadows' grows white too)
.else
    ldx #2 * KEPT_SLOTS
.endif
@slot:
    lda slot_load,x
    beq @next
    sta $4302
    stz slot_load,x
    lda #$2200
    sta $4300
    ldy #$0020
    sty $4305
    txa
    asl
    asl
    asl
    ora #$0080
    BYTE_A
    sta $2121
    stz $4304
    lda #$01
    sta $420B
    WORD_A
@next:
    inx
    inx
    cpx #16
    bne @slot
    rts
