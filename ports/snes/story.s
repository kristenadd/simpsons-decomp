; story.s: how it began, between the select screen and the title card: Smithers leaves the jewelry store and runs into the
; family (the street's own layers, and what the arcade's objects do frame by frame: story_steps), then the three drawn
; pictures, a reel: the diamond flies, Maggie catches it, Smithers carries both off. A button goes on to the title card
STORY_BUTTONS = $D0C0           ; B Y start, A X
SONG_STORY    = $0091
SOUND_FAMILY  = $253F           ; as the drawn pictures begin

.bss
story_at:       .res 2

.code
story:
    .a16
    .i16
    jsr screen_off
    jsr street_layers
    jsr clear_slots
    BYTE_A
    COPY_COLOURS 128, story_colours, 32          ; (those that are always there)
    COPY_COLOURS 128 + 16, (story_colours + 32 * 8), 32
    COPY_COLOURS 8, story_post_palettes, 16
    lda #$80
    sta $2115                   ; (a column was the last)
    COPY_TO_VIDEO STORY_POST_TILES, story_post_tiles, STORY_POST_BYTES
    COPY_TO_VIDEO HUD_MAP, story_post_map, 2048
    lda #$17
    sta $212C
    WORD_A
    lda #.loword(story_colours)
    ldx #^story_colours
    jsr palettes_begin
    stz story_at
    lda #$FFFF
    sta start_held
    lda #STORY_BUTTONS
    sta start_mask
    lda #SONG_STORY
    jsr play_sound
    jsr screen_on
@frame:
    jsr start_buttons
    beq :+
    jmp @done
:   ldx #$0000
@sound:
    lda f:story_sounds,x
    beq @sounded
    cmp story_at
    bne :+
    phx
    lda f:story_sounds + 2,x
    jsr play_sound
    plx
:   inx
    inx
    inx
    inx
    bra @sound
@sounded:
    ; the objects' frames and places
    lda story_at
    asl
    tax
    lda f:story_frames,x
    tax
    ldy #$0000
@object:
    lda f:story_steps,x
    sta slot_wanted,y
    beq @none
    lda f:story_steps + 2,x
    sta slot_wanted_bank,y
    and #$F000
    sta slot_flip,y
    lda f:story_steps + 2,x
    and #$00FF
    bne :+                      ; (one that the converter made: its place is in story_made)
    lda slot_wanted,y
    clc
    adc #.loword(story_made) - $8000
    sta slot_wanted,y
:   lda f:story_steps + 3,x     ; the palette all its sprites have, one more, or 0: their own
    and #$000F
    dec a
    bmi :+
    asl
:   sta slot_palette,y
    lda f:story_steps + 4,x
    sta slot_x,y
    lda f:story_steps + 6,x
    sta slot_y,y
    clc
    adc #$0400                  ; the nearer, the lower on the screen
    sta slot_depth,y
    lda f:story_steps + 8,x
    sta slot_z,y
    bra :+
@none:
    sta slot_depth,y
:   txa
    clc
    adc #STORY_STEP
    tax
    iny
    iny
    cpy #2 * STORY_OBJECTS
    bne @object
    jsr same_tiles
    jsr choose_cells
    jsr draw_objects
    jsr sound_frame
    jsr end_frame
    inc story_at
    lda story_at
    cmp #STORY_FRAMES
    beq :+
    jmp @frame
:   lda #SOUND_FAMILY
    jsr play_sound
    PLAY_REEL reel_story
@done:
    lda #START_BUTTON
    sta start_mask
    lda #SOUND_SILENCE
    jmp play_sound

; a frame with the tiles of the one its object shows (convert.py's within_limits): there is nothing to copy
same_tiles:
    ldx #2 * STORY_OBJECTS - 2
@object:
    lda slot_wanted,x
    beq @next
    cmp slot_frame,x
    beq @next
    sta frame_at
    lda slot_wanted_bank,x
    sta frame_at + 2
    lda [frame_at]
    sta work
    ldy #$0002
    lda [frame_at],y
    sta work_2
    lda slot_frame,x
    beq @next
    sta frame_at
    lda slot_frame_bank,x
    sta frame_at + 2
    lda [frame_at]
    cmp work
    bne @next
    lda [frame_at],y
    cmp work_2
    bne @next
    lda slot_wanted,x
    sta slot_frame,x
    lda slot_wanted_bank,x
    sta slot_frame_bank,x
@next:
    dex
    dex
    bpl @object
    rts

.rodata
story_sounds:                   ; the frame, the arcade's command: the goons, the door, the bomb
    .word 1, $0046, 32, $0059, 111, $006F, 0
.code
