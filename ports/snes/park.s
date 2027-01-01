; park.s: what is stage 2's in the console's program, included by main.s: the boss, a balloon in the front layer, and the night
; that comes with him. By the camera's last place that layer has nothing else (krustyland.py), and all his poses' tiles are
; there: a pose is a map of 28 x 26. He is squashed down the screen by an HDMA that gives each line its row of the map;
; across, he keeps his width.
BOSS_ROWS     = 26
BOSS_LEFT     = 103             ; of his map, from his place
BOSS_TOP      = 129
NIGHT_COLOURS = 16 * 6
NIGHT_STEP    = 5               ; frames
BALLOON_TOP   = 128             ; the opening's balloon has his layer until it has gone: of its map, 28 rows
LAYER_LINES   = 8 * 28
BLANK_ROW     = LAYER_LINES + 8
boss_table    = $7E3000         ; the HDMA's two tables, a frame each: 7F lines or fewer at a time, 4 bytes each
BOSS_TABLE    = $0400

.zeropage
boss_left_tiles: .res 2         ; the bytes of his tiles still to come
boss_from:      .res 2
boss_to:        .res 2
boss_clear:     .res 2          ; the quarters of the layer's map still to empty of the street
boss_map_job:   .res 2          ; the pose whose map the NMI copies, + 1, or 0
boss_map_shown: .res 2
boss_shown:     .res 2          ; the table the HDMA takes, or 0
boss_table_at:  .res 2
boss_x_was:     .res 2          ; what the table was made for
boss_y_was:     .res 2
boss_zoom_was:  .res 2
boss_row:       .res 4          ; the row of his map a line shows, 16.16
boss_step:      .res 4
night_step:     .res 2
night_wait:     .res 2
night_job:      .res 2
ending_shown:   .res 2          ; the end's pictures: 1 the broken deck's tiles come, 2 its map, 3 it is there, 4 the cliff,
CLIFF_SHOWN = 4
ROCK_SHOWN = 5                  ; 5 the rock face
deck_job:       .res 2          ; the palette the front layer's last is to be: the boss's, the deck's
balloon_on:     .res 2          ; the opening's balloon: 1 it is still to come, 2 it is there, 3 without Smithers, 0 gone
park_map:       .res 2          ; the front layer's map, for the PPU's register
run_first:      .res 2          ; the lines the layer's picture has, when it is not squashed: from this one
run_end:        .res 2          ; up to this one
run_to:         .res 2
run_lines:      .res 2
run_scroll:     .res 2
park_side:      .res 2          ; the lines' first points the layer does not show, + 1: what its map has past its right side

.code
park_begin:
    .a16
    .i16
    lda #4
    sta boss_clear
    stz boss_map_job
    stz boss_map_shown
    stz boss_shown
    stz night_step
    stz night_wait
    stz night_job
    stz ending_shown
    stz deck_job
    lda #boss_tiles_size
    sta boss_left_tiles
    lda #.loword(boss_tiles)
    sta boss_from
    stz boss_to
    stz boss_table_at
    ; the opening's balloon
    lda #$0001
    sta balloon_on
    lda #(LAYER_B_MAP >> 8) | 1
    sta park_map
    stz park_side
    BYTE_A
    lda #$02                    ; (the window hides that side of the front layer)
    sta $2123
    stz $2126
    stz $2127
    lda #$80
    sta $2115
    ldx #$1801
    stx $4300
    COPY_TO_VIDEO 0, opening_tiles, opening_tiles_size
    COPY_TO_VIDEO HANG_MAP, opening_map, 2048
    WORD_A
    rts

; the opening's balloon: where it is, its basket when Smithers has jumped out, and when it has gone the layer is the street's again
ask_balloon:
    .a16
    lda balloon_on
    beq @done
    lda balloon_pose
    bne @there
    lda balloon_on
    cmp #$0002
    bcc @done
    stz balloon_on
    stz boss_shown
    stz park_side
    lda #(LAYER_B_MAP >> 8) | 1
    sta park_map
    lda #.loword(boss_palette)
    sta deck_job
@done:
    rts
@there:
    cmp #$0002
    bcc :+
    lda balloon_on
    cmp #$0003
    beq @place
    ldx queued
    cpx #16 * (BLOCKS_A_FRAME - POSE_BLOCKS) + 1
    bcs @place
    lda #HANG_MAP + 32 * opening_basket_row
    sta cells_queue,x
    lda #.loword(opening_basket)
    sta cells_queue + 2,x
    lda #^opening_basket
    sta cells_queue + 4,x
    lda #opening_basket_size
    sta cells_queue + 6,x
    txa
    clc
    adc #$0008
    sta queued
    lda #$0002
:   inc a                       ; (1: 2, 2: 3)
    sta balloon_on
@place:
    lda #HANG_MAP >> 8
    sta park_map
    lda boss_x
    sec
    sbc #BOSS_LEFT - 1
    bpl :+
    lda #$0000
:   cmp #$0100
    bcc :+
    lda #$00FF
:   sta park_side
    jmp boss_lines_rows

; the night, from the boss's coming on: 7 steps
night:
    .a16
    lda stage_part
    beq @done
    lda night_step
    cmp #NIGHT_STEPS
    bcs @done
    lda night_wait
    beq :+
    dec night_wait
    rts
:   lda night_job
    bne @done
    lda night_step
    asl
    asl
    asl
    asl
    asl
    asl                         ; 192 bytes a step
    sta work
    asl
    adc work
    adc #.loword(night_palettes)
    sta night_job
    inc night_step
    lda #NIGHT_STEP - 1
    sta night_wait
@done:
    rts

; the boss's layer: his tiles, 1 KB at a time while few cells are on their way, then his pose and the lines' rows
ask_boss:
    .a16
    lda ending_shown
    bne @gone
    lda camera_x
    cmp #CAMERA_LAST
    beq :+
    jmp ask_balloon
@gone:
    rts
:   lda boss_left_tiles
    beq @pose
    lda late_from
    bne @busy
    lda queued
    cmp #16 * (BLOCKS_A_FRAME - 2)
    bcs @busy
    tax
    lda boss_left_tiles
    cmp #1024
    bcc :+
    lda #1024
:   ldy boss_clear
    beq @tiles
    ; the map first: what the street left there would show beside him
    dec boss_clear
    lda boss_clear
    xba
    asl
    adc #LAYER_B_MAP
    sta cells_queue,x
    lda #.loword(boss_blank)
    sta cells_queue + 2,x
    lda #^boss_blank
    sta cells_queue + 4,x
    lda #1024
    sta cells_queue + 6,x
    txa
    adc #$0008
    sta queued
    rts
@tiles:
    sta cells_queue + 6,x
    sta work
    lda boss_from
    sta cells_queue + 2,x
    clc
    adc work
    sta boss_from
    lda boss_to
    sta cells_queue,x
    lda work
    lsr
    clc
    adc boss_to
    sta boss_to
    lda #^boss_tiles
    sta cells_queue + 4,x
    txa
    clc
    adc #$0008
    sta queued
    lda boss_left_tiles
    sec
    sbc work
    sta boss_left_tiles
@busy:
    rts
@pose:
    lda boss_pose
    bne :+
    stz boss_shown              ; he is not there
    rts
:   cmp boss_map_shown
    beq :+
    ldy queued                  ; (choose_cells left the time for his map, but for what came late)
    cpy #16 * (BLOCKS_A_FRAME - POSE_BLOCKS) + 1
    bcs :+
    sta boss_map_job
    sta boss_map_shown
:
boss_lines_rows:
    ; the table is as it was while he is where he was
    lda boss_shown
    beq :+
    lda boss_x
    cmp boss_x_was
    bne :+
    lda boss_y
    cmp boss_y_was
    bne :+
    lda boss_zoom
    cmp boss_zoom_was
    bne :+
    rts
:   lda boss_x
    sta boss_x_was
    lda boss_y
    sta boss_y_was
    lda boss_zoom
    sta boss_zoom_was
    ; the row of his map each line shows: from his place's line, up and down, (line - place) * zoom / 64
    lda boss_table_at
    eor #BOSS_TABLE
    sta boss_table_at
    tax
    ; how many rows a line, 16.16: zoom / 64
    lda boss_zoom
    and #$00FF
    xba
    asl
    asl
    sta boss_step               ; (the low word: zoom * 1024, its overflow the whole rows)
    lda boss_zoom
    and #$00FF
    lsr
    lsr
    lsr
    lsr
    lsr
    lsr
    sta boss_step + 2
    ; the first line's: BOSS_TOP - y * zoom / 64
    lda boss_y
    bpl :+
    eor #$FFFF
    inc a
:   sta work
    ; |y| is less than 512 and the zoom than 128: the product, a bit of y at a time
    lda #$0000
    ldy #$0009
    sta work_2
@bit:
    asl work_2
    lda work
    and #$0100
    beq :+
    lda boss_zoom
    and #$00FF
    clc
    adc work_2
    sta work_2
:   asl work
    dey
    bne @bit
    ; work_2 = |y| * zoom: its 64ths to 16.16
    lda work_2
    xba
    and #$FF00
    asl
    asl
    sta boss_row
    lda work_2
    lsr
    lsr
    lsr
    lsr
    lsr
    lsr
    sta boss_row + 2
    lda boss_y
    bmi @above
    lda #$0000
    sec
    sbc boss_row
    sta boss_row
    lda #BOSS_TOP
    sbc boss_row + 2
    sta boss_row + 2
    bra :+
@above:
    lda boss_row + 2
    clc
    adc #BOSS_TOP
    sta boss_row + 2
:   ; the table: 112 lines and 112, each with how far across and down
    lda boss_x
    eor #$FFFF
    sec
    adc #BOSS_LEFT
    and #$01FF
    sta work                    ; the scroll across
    ldy #$0000                  ; the line
    lda boss_zoom
    and #$00FF
    cmp #64
    bne @half
    ; nobody is squashed: all lines of the picture have the same scroll, and those above and under it go 24 by 24 over the
    ; map's last three rows, which are empty. (Line by line it takes most of a frame)
    lda #$0000
    sec
    sbc boss_row + 2
    jsr in_lines
    sta run_first
    lda #LAYER_LINES
    sec
    sbc boss_row + 2
    jsr in_lines
    sta run_end
    lda run_first
    jsr empty_lines
@picture:
    sty work_2
    lda run_end
    sec
    sbc work_2
    beq @under
    cmp #127
    bcc :+
    lda #127
:   sta run_lines
    lda boss_row + 2
    dec a
    jsr lines_run
    bra @picture
@under:
    lda #224
    jsr empty_lines
    bra @end
@half:
    BYTE_A
    lda #$80 | 112
    sta f:boss_table,x
    WORD_A
    inx
@line:
    lda work
    sta f:boss_table,x
    lda boss_row + 2
    cmp #LAYER_LINES
    bcc :+
    lda #BLANK_ROW              ; (over him or under)
:   sty work_2
    clc
    sbc work_2                  ; the console shows the scroll's row plus the line's number, from 1
    and #$01FF
    sta f:boss_table + 2,x
    inx
    inx
    inx
    inx
    lda boss_row
    clc
    adc boss_step
    sta boss_row
    lda boss_row + 2
    adc boss_step + 2
    sta boss_row + 2
    iny
    cpy #112
    beq @half
    cpy #224
    bne @line
@end:
    BYTE_A
    lda #$00
    sta f:boss_table,x
    WORD_A
    lda boss_table_at
    clc
    adc #.loword(boss_table)
    sta boss_shown
    rts

; A, a line of the screen's or 224
in_lines:
    .a16
    bpl :+
    lda #$0000
:   cmp #224
    bcc :+
    lda #224
:   rts
; the lines from Y up to A show nothing
empty_lines:
    .a16
    sta run_to
@run:
    sty work_2
    lda run_to
    sec
    sbc work_2
    beq @done
    cmp #256 - BLANK_ROW
    bcc :+
    lda #256 - BLANK_ROW
:   sta run_lines
    lda #BLANK_ROW - 1
    sec
    sbc work_2
    jsr lines_run
    bra @run
@done:
    rts
; an entry of the table, X: run_lines lines from Y on with the scroll down A
lines_run:
    .a16
    and #$01FF
    sta run_scroll
    lda run_lines
    BYTE_A
    sta f:boss_table,x
    WORD_A
    lda work
    sta f:boss_table + 1,x
    lda run_scroll
    sta f:boss_table + 3,x
    txa
    clc
    adc #$0005
    tax
    tya
    clc
    adc run_lines
    tay
    rts

; the stage's end: once the boss has gone, the broken deck in his layer, which shows again when its tiles and map have come;
; then the cliff and the rock face, whose tiles and maps come together, with the screen off
ask_ending:
    .a16
    lda park_area
    bne :+
    rts
:   cmp #2
    bcc @deck
    beq @cliff
    lda #ROCK_SHOWN
    sta ending_shown
    rts
@cliff:
    lda ending_shown
    cmp #CLIFF_SHOWN
    beq :+
    jmp show_cliff
:   rts
@deck:
    lda ending_shown
    bne :+
    inc ending_shown
    lda #.loword(deck_palette)
    sta deck_job
    stz boss_shown
    lda #$16                    ; (his layer is hidden)
    sta layers_shown
    lda #deck_tiles_size
    sta boss_left_tiles
    lda #.loword(deck_tiles)
    sta boss_from
    stz boss_to
    rts
:   cmp #3
    bcs @done
    lda boss_left_tiles
    bne @more
    inc ending_shown
    lda ending_shown
    cmp #3
    bne :+
    lda #$17
    sta layers_shown
    rts
:   lda #4096
    sta boss_left_tiles
    lda #.loword(deck_map)
    sta boss_from
    lda #LAYER_B_MAP
    sta boss_to
@more:
    ; 2 KB at once when few cells are on their way, or 1
    lda late_from
    bne @done
    lda #1024
    ldy queued
    cpy #16 * (BLOCKS_A_FRAME - 4) + 1
    bcs :+
    asl
    bra :++
:   cpy #16 * (BLOCKS_A_FRAME - 2) + 1
    bcs @done
:   cmp boss_left_tiles
    bcc :+
    lda boss_left_tiles
:   sta work
    sta cells_queue + 6,y
    lda boss_from
    sta cells_queue + 2,y
    clc
    adc work
    sta boss_from
    lda boss_to
    sta cells_queue,y
    lda work
    lsr
    clc
    adc boss_to
    sta boss_to
    lda #^deck_tiles
    ldx ending_shown
    cpx #1
    beq :+
    lda #^deck_map
:   sta cells_queue + 4,y
    tya
    clc
    adc #$0008
    sta queued
    lda boss_left_tiles
    sec
    sbc work
    sta boss_left_tiles
@done:
    rts

show_cliff:
    .a16
    lda #CLIFF_SHOWN
    sta ending_shown
    jsr screen_off              ; (no bars, no faces)
    BYTE_A
    lda #$80
    sta $2115
    ldx #$1801
    stx $4300
    COPY_TO_VIDEO 0, cliff_tiles, cliff_tiles_size
    COPY_TO_VIDEO LAYER_B_MAP, cliff_map, 4096
    COPY_COLOURS 112, cliff_palette, 32
    lda #$11
    sta $212C
    sta layers_shown
    WORD_A
    lda #.loword(falling_colours)
    ldx #^falling_colours
    jsr palettes_begin
    jmp screen_on

; the front layer's place there: the cliff its map's first screen, the rock face its second
ending_scroll:
    .a16
    lda park_fall
    sec
    sbc #$0021                  ; (the arcade shows a scroll two frames later; and the console a layer's line 1 first)
    ldx ending_shown
    cpx #ROCK_SHOWN
    beq :+
    lda #$FFFF
:   BYTE_A
    sta $210E
    xba
    sta $210E
    stz $210D
    lda #$00
    cpx #ROCK_SHOWN
    bne :+
    inc a
:   sta $210D
    WORD_A
    rts

; the vertical blank's part: the night's colours, the pose's map
park_nmi:
    .a16
    lda park_side
    BYTE_A
    beq @no_side
    dec a
    sta $2127
    lda #$01
@no_side:
    sta $212E
    WORD_A
    ldx deck_job
    beq :+
    stx $4302
    BYTE_A
    lda #112
    sta $2121
    ldx #$2200
    stx $4300
    .assert ^deck_palette = ^boss_palette, error
    lda #^deck_palette
    sta $4304
    ldx #32
    stx $4305
    lda #$01
    sta $420B
    WORD_A
    stz deck_job
:
    lda night_job
    beq @map
    sta $4302
    BYTE_A
    lda #16
    sta $2121
    lda #^night_palettes
    sta $4304
    ldx #$2200
    stx $4300
    ldx #2 * NIGHT_COLOURS
    stx $4305
    lda #$01
    sta $420B
    WORD_A
    stz night_job
@map:
    lda boss_map_job
    beq @done
    dec a
    sta work_2_nmi
    asl
    adc work_2_nmi
    tax                         ; 3 bytes a pose
    lda f:boss_poses,x
    sta copied
    BYTE_A
    lda f:boss_poses + 2,x
    sta $4304
    lda #$80
    sta $2115
    WORD_A
    lda #$1801
    sta $4300
    lda #LAYER_B_MAP
    sta $2116
    lda copied
    sta $4302
    lda #2 * 32 * BOSS_ROWS
    sta $4305
    BYTE_A
    lda #$01
    sta $420B
    WORD_A
    stz boss_map_job
@done:
    rts

; the table of the lines' rows, before the copies
boss_lines:
    .a16
    BYTE_A
    lda layers_shown
    sta $212C
    WORD_A
    lda boss_shown
    beq @done
    sta $4372
    BYTE_A
    lda #^boss_table
    sta $4374
    WORD_A
@done:
    rts
