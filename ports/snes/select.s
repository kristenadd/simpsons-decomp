; select.s: the character select screen: the arcade's scene (game_start_portraits.c, players.c's seat_choose_character)
; written again for this console. A panel a character: its eyes open and its face comes up under a player's hand, and its
; light goes round once it is picked. The faces and the hands are sprites like the street's (main.s's slots), the panels
; the two layers, each 8 pixels narrower than the arcade's

SELECT_SECONDS = 9              ; what the bar counts from, less one (the arcade's 10)
SELECT_PALETTE = 5              ; the sprites' palette of the faces (the bars' have the street's own)
SELECT_WAITS   = 68             ; the frames after the last pick
CHOOSES        = 6              ; seat_state while one chooses (status_bar)
MOVE_SOUND     = $0139
VOICES         = $183F          ; and the character in the high byte
PICK_BUTTONS   = $D0C0          ; B Y start, A X
SELECT_FACE_FRAMES = 12         ; select_frames by character: the eyes as they open (0 closed), the blink, the face
SELECT_BLINK   = 6
SELECT_FACE    = 11
SELECT_UP      = 10             ; the frames until the face is there
GLOW_STEPS     = 9
GLOW_FRAMES    = 5

.bss
pick_state:     .res 4          ; by seat: 0 nobody, 1 chooses, 2 has picked
pick_new:       .res 4          ; its buttons that go down on this frame
pick_held:      .res 4
pick_frames:    .res 4
pick_wait:      .res 2
panel_age:      .res 8          ; by character: the frames since a hand came to it, 0 none is there
panel_blink:    .res 8          ; the frames left of a blink
panel_glow:     .res 8          ; the frames since it was picked, 0 it is not
panel_turn:     .res 2
pick_random:    .res 2

.code
; start_pressed: the seats that are in at first. Leaves the characters in PICK, where start_fight looks
select_screen:
    .a16
    .i16
    lda #NOBODY
    sta PICK
    sta PICK + 2
    jsr screen_off
    lda #START_GROUP + 1        ; what this screen and the story have
    jsr unpack_group
    BYTE_A
    COPY_TO_VIDEO 0, select_b_tiles, SELECT_B_BYTES
    COPY_TO_VIDEO $2000, select_a_tiles, SELECT_A_BYTES
    COPY_TO_VIDEO LAYER_B_MAP, select_b_map, 2048
    COPY_TO_VIDEO LAYER_A_MAP, select_a_map, 2048
    COPY_COLOURS 32, select_palettes, 160
    COPY_COLOURS 128 + 16 * SELECT_PALETTE, select_sprites_palette, 32
    WORD_A
    stz camera_x
    stz camera_y
    jsr clear_slots
    lda #.loword(street_colours)
    ldx #^street_colours
    jsr palettes_begin
    ldx #64 * 4 - 2
:   lda f:hud_start,x
    sta hud_map,x
    dex
    dex
    bpl :-
    inc hud_dirty
    inc faces_shown
    ldx #6
:   stz panel_age,x
    stz panel_blink,x
    stz panel_glow,x
    dex
    dex
    bpl :-
    stz pick_wait
    ; the bars, as if it were played (fight.s's words of the seats)
    lda #PHASE_PLAY
    sta stage_phase
    lda #$FFFF
    sta pick_held
    sta pick_held + 2
    ldx #$0002
:   stz pick_state,x
    stz seat_points,x
    stz seat_vitality,x
    lda #LIVES
    sta seat_lives,x
    lda #$0004
    sta seat_state,x
    lda f:first_faces,x         ; (whose face an empty seat's bar has)
    sta seat_who,x
    dex
    dex
    bpl :-
    jsr load_faces
    lda start_pressed
    lsr
    bcc :+
    ldx #$0000
    jsr sits_down
:   lda start_pressed
    and #$0002
    beq :+
    ldx #$0002
    jsr sits_down
:   BYTE_A
    lda #$17
    sta $212C
    WORD_A
    lda #SOUND_SILENCE
    jsr play_sound
    jsr screen_on
@frame:
    jsr read_pads
    ldx #$0000
    jsr choose
    ldx #$0002
    jsr choose
    jsr show_panels
    jsr choose_cells
    jsr ask_faces
    jsr glow
    jsr status_bars
    jsr draw_objects
    jsr sound_frame
    jsr end_frame
    ; on, some time after everyone who is in has picked
    lda pick_state
    ora pick_state + 2
    and #$0001
    bne @again
    inc pick_wait
    lda pick_wait
    cmp #SELECT_WAITS
    bcc @frame
    ldx #$0002
:   lda pick_state,x
    beq :+
    lda seat_who,x
    sta PICK,x
:   dex
    dex
    bpl :--
    rts
@again:
    stz pick_wait
    bra @frame

; the seat X comes in: its hand on the first character that is free (the second player's alone, on Lisa)
sits_down:
    .a16
    lda seat_credits
    bne :+
    rts
:   dec seat_credits
    lda #$0001
    sta pick_state,x
    lda #CHOOSES
    sta seat_state,x
    lda #SELECT_SECONDS
    sta seat_seconds,x
    lda #60
    sta pick_frames,x
    ldy #$0006
    cpx #$0002
    bne @first
    lda pick_state
    beq @here
@first:
    ldy #$0000
:   lda panel_age,y
    beq @here
    iny
    iny
    bra :-
@here:
    ; falls through

; the hand of the seat X to the character Y / 2
hand_to:
    .a16
    tya
    lsr
    sta seat_who,x
    lda #$0001
    sta panel_age,y
    lda #$0000
    sta panel_blink,y
    rts

; a frame of the seat X
choose:
    .a16
    lda pick_held,x
    eor #$FFFF
    and pads,x
    sta pick_new,x
    lda pads,x
    sta pick_held,x
    lda pick_state,x
    beq @nobody
    cmp #$0002
    beq @done
    dec pick_frames,x
    bne :+
    lda #60
    sta pick_frames,x
    dec seat_seconds,x          ; (-1 is the arcade's 0)
    lda seat_seconds,x
    cmp #$FFFE
    beq @picks                  ; the time is over
:   lda pick_new,x
    bit #PICK_BUTTONS
    bne @picks
    bit #$0300
    beq @done
    ; to the next that nobody has: back, or on
    lda seat_who,x
    asl
    tay
    lda #$0000
    sta panel_age,y
    lda pick_new,x
    bit #$0200
    bne @back
:   iny
    iny
    cpy #$0008
    bcc :+
    ldy #$0000
:   lda panel_age,y
    bne :--
    bra @moves
@back:
    dey
    dey
    bpl :+
    ldy #$0006
:   lda panel_age,y
    bne @back
@moves:
    jsr hand_to
    phx
    lda #MOVE_SOUND
    jsr play_sound
    plx
@done:
    rts
@nobody:
    lda pick_new,x
    and #START_BUTTON
    beq @done
    jmp sits_down
@picks:
    lda #$0002
    sta pick_state,x
    lda #$0000
    sta seat_state,x
    lda #40
    sta seat_vitality,x
    lda seat_who,x
    asl
    tay
    lda #$0001
    sta panel_glow,y
    lda seat_who,x
    xba
    clc
    adc #VOICES
    phx
    inc name_asked
    jsr play_sound
    plx
    rts

; the four panels' eyes and faces, and the hands, as the sprites' slots: a character's eyes and its face, then the hands
show_panels:
    .a16
    lda pick_random             ; the arcade's next_random
    asl
    asl
    adc pick_random
    clc
    adc #$3711
    sta pick_random
    ldx #$0000                  ; the character's, in words
@panel:
    lda panel_age,x
    beq @closed
    cmp #SELECT_UP
    bcs @up
    lsr                         ; two frames a step
    inc panel_age,x
    bra @eyes
@closed:
    lda #$0000
@eyes:
    pha
    lda #$0000
    sta slot_depth + 8,x        ; no face yet
    sta slot_wanted + 8,x
    pla
    bra @show
@up:
    lda #SELECT_FACE
    jsr select_frame
    sta slot_wanted + 8,x
    lda work_2
    sta slot_wanted_bank + 8,x
    lda #$0100
    sta slot_depth + 8,x
    lda f:panel_middles,x
    sta slot_x + 8,x
    lda #160
    sta slot_y + 8,x
    lda #$2000 | SELECT_PALETTE << 9        ; between the layers: the ribbon is before it
    sta slot_flip + 8,x
    lda panel_blink,x
    bne @blinks
    txa
    xba
    eor pick_random
    and #$F700
    bne @open
    lda #10
    sta panel_blink,x
@blinks:
    dec panel_blink,x
    lda #11
    sec
    sbc panel_blink,x
    lsr
    clc
    adc #SELECT_BLINK - 1
    cmp #SELECT_FACE
    bcc @show
@open:
    lda #$0005
@show:
    jsr select_frame
    sta slot_wanted,x
    lda work_2
    sta slot_wanted_bank,x
    lda #$0200
    sta slot_depth,x
    lda f:panel_middles,x
    clc
    adc f:eyes_x,x
    sta slot_x,x
    lda f:eyes_y,x
    sta slot_y,x
    lda #$2000 | SELECT_PALETTE << 9
    sta slot_flip,x
    inx
    inx
    cpx #$0008
    beq :+
    jmp @panel
:   ; the hands
    ldx #$0002
@hand:
    lda #$0000
    sta slot_depth + 16,x
    sta slot_wanted + 16,x
    lda pick_state,x
    beq @no_hand
    lda seat_who,x
    asl
    tay
    phx
    tyx
    lda f:panel_middles,x
    plx
    sta slot_x + 16,x
    lda #216
    sta slot_y + 16,x
    lda #$3000 | SELECT_PALETTE << 9
    sta slot_flip + 16,x
    lda #$0300
    sta slot_depth + 16,x
    txa
    asl
    phx
    tax
    lda f:select_frames + 4 * 4 * SELECT_FACE_FRAMES + 2,x
    pha
    lda f:select_frames + 4 * 4 * SELECT_FACE_FRAMES,x
    ply
    plx
    sta slot_wanted + 16,x
    tya
    sta slot_wanted_bank + 16,x
@no_hand:
    dex
    dex
    bpl @hand
    rts

; the frame A of the character X / 2: in A its place, in work_2 its bank
select_frame:
    .a16
    asl
    asl
    sta work
    txa
    asl
    asl
    asl
    sta work_2                  ; (48 bytes a character: 8 and 16 times X)
    asl
    adc work_2
    adc work
    phx
    tax
    lda f:select_frames + 2,x
    sta work_2
    lda f:select_frames,x
    plx
    rts

; the light of a panel that is picked: a panel a frame
glow:
    .a16
    ldx #$0006
:   lda panel_glow,x
    beq :+
    inc panel_glow,x
    lda panel_glow,x
    cmp #6 + GLOW_STEPS * GLOW_FRAMES
    bcc :+
    lda #6
    sta panel_glow,x
:   dex
    dex
    bpl :--
    lda panel_turn
    inc a
    inc a
    and #$0006
    sta panel_turn
    tax
    lda panel_glow,x
    sec
    sbc #6
    bcc @done
    sta $4204
    BYTE_A
    lda #GLOW_FRAMES
    sta $4206
    WORD_A
    txa
    asl
    asl
    asl
    clc
    adc #32
    sta palette_to
    txa                         ; 9 of 32 bytes a character
    asl
    asl
    asl
    asl
    sta work
    asl
    asl
    asl
    adc work
    sta work
    lda $4214
    asl
    asl
    asl
    asl
    asl
    adc work
    adc #.loword(glow_palettes)
    sta palette_job
@done:
    rts

.rodata
first_faces:    .word 2, 1
panel_middles:  .word 32, 96, 160, 224
eyes_x:         .word .loword(-16), .loword(-6), .loword(-1), .loword(-8)
eyes_y:         .word 133, 117, 131, 133        ; 248 less the arcade's z
.code
