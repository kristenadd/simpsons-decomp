; fight.s: the arcade's memory for the translated code (translate/), and its stage 1 a frame at a time: the opening's crowd,
; the play, the players' way out and the closing scene, then the lives, the continues and what the console has to show.
; Included by main.s.
; All of this runs on the cartridge's SA-1, with the arcade's RAM in the cartridge's (bank 40, where the data bank stays)
; and the arcade's direct page in its own; what the console's CPU reads too is main.s's segment SHARED.
; Each frame the pads and the camera are written into the arcade's RAM, its routines run in the arcade's order (stage_1.c's
; phases), and where they left the objects is what main.s draws.
;
; The arcade's places: an object's x is the street's less the camera's plus 64; its y goes up, 368 less the street's
; plus the camera's; the words high byte first. Its screen is 64 pixels wider: its camera is 32 to the left of this one's.

ARCADE_PAGE = $0000             ; the arcade's direct page (48xx)
.export ARCADE_PAGE : abs, TRAPPED, ENEMY_FRAME, ENEMY_FRAME_BANK, PALETTE_EFFECT
.import enemies_update_far : far, objects_move_far : far, animate_far : far, FIXED_START : far, WINDOW_START : far
.import players_update_far : far, collisions_far : far, second_sprites_far : far
.import spawn_far : far, children_far : far, events_far : far, scenery_far : far, rank_far : far
.import opening_far : far, over_far : far, exit_far : far, ending_story_far : far, ending_far : far
OBJECTS = $4A40                 ; every list of the arcade's, 60 bytes an object: the 4 players, each with its second
                                ; sprite, the 6 things thrown, the 8 enemies, the 10 of the scenery, the scenes' own
ENEMIES = $4F80
SPAWNS = $7000                  ; the stage's list, where the window has code of the arcade's
.assert SPAWNS + SPAWN_BYTES <= $75C0, error, "the stage's list is too long"
PLAYER_VALUES = $49D0           ; 8 bytes a player: lives (a word), its vitality, whether it is in, its points (BCD)
CHARACTER_SEATS = $4A3A         ; by character, the seat that has it (FF none)
CONTROLS = $40                  ; on the arcade's page, 4 bytes a character
; the arcade's page: its phase of the stage (step_phase), and others of its variables
PHASE = $04
PLAYING = $50                   ; players_playing: 1 Marge, 2 Homer, 4 Bart, 8 Lisa
PLAYER_COUNT = $57
SCENE_RUNNING = $72
BOSS_ARRIVED = $7C
STAGE_PART = $80
.ifdef HOLD_GOONS                   ; build.py --hold-goons: with this many on the screen, the others wait beside it
GOONS       = 8                 ; the arcade's enemies, from 4F80
GOONS_SHOWN = HOLD_GOONS
GOON_WAITS  = 600               ; the frames one waits at most, so that nothing depends on it
SEEN_LEFT   = 96 - 48           ; the arcade's x of what can be on the screen, with room for a goon's arms and feet
SEEN_WIDTH  = 256 + 2 * 48
.endif
PHASE_OPENING = 3
PHASE_PLAY = 4
PHASE_OVER = 5
PHASE_EXIT = 6
PHASE_ENDING = 7
LIVES = 2                       ; a credit's, the arcade's default
CREDITS = 3                     ; what the players have to continue with
CONTINUE_SECONDS = 9
; an arcade player's screen x that is the sides' of this screen (its camera's 32 and the 64)
LEFT_SIDE = SIDE + 96
RIGHT_SIDE = 256 - SIDE + 96

.segment "SHARED"
trapped_at:     .res 4          ; the arcade's place the code stopped at, if it met some that is not translated
TRAPPED = trapped_at - ON_SA1
stage_phase:    .res 2          ; the arcade's, for the console's camera and scenes; FF: the game is over
camera_push:    .res 2          ; what the closing scene adds to the camera's y (8.8, up is more)
stage_part:     .res 2          ; which of the stage's musics
hang_kind:      .res 2          ; what hangs over the street: 0 nothing, 1 the boss's lights, 2 the balloon,
hang_y:         .res 2          ; and how far down the screen its place is
shutter_y:      .res 2          ; the bottom of the fire station's shutter on the street, or 0
; Bart, then Homer, for the status bars
seat_state:     .res 4          ; 0 plays, 2 may continue, 4 is out
seat_seconds:   .res 4
seat_vitality:  .res 4
seat_lives:     .res 4
seat_points:    .res 4          ; BCD
seat_credits:   .res 2
seat_who:       .res 4          ; its character: 0 Marge, 1 Homer, 2 Bart, 3 Lisa
light_off:      .res 2          ; the light goes when the boss comes: 1 on the sky, 2 on the street
sound_count:    .res 2          ; the arcade's sound commands of the frame,
sound_commands: .res 16         ; high byte the command
.segment "SA1RAM"
ENEMY_FRAME:    .res 2          ; enemies.s: the frame the last object's animation shows
arcade_x:       .res 2          ; the arcade's camera
arcade_y:       .res 2
ring_next:      .res 2          ; the next column of the street for the arcade's floor (4000: 64 columns of 32, by row)
ENEMY_FRAME_BANK: .res 2        ; and its bank
seat_frames:    .res 4
seat_new:       .res 4          ; an empty seat's buttons: those that go down on this frame,
seat_held:      .res 4          ; and down
seat_place:     .res 2
PALETTE_EFFECT: .res 2          ; by_hand.s's palette_request: the last that is asked for
sa1_work:       .res 2
sa1_work_2:     .res 2
frame_place:    .res 4
slot_shown:     .res 2 * SLOTS      ; the frame each object is at, on the screen or not
slot_shown_bank: .res 2 * SLOTS
left_edge:      .res 2
right_edge:     .res 2
.ifdef HOLD_GOONS
goon_held:      .res 2 * GOONS  ; the flags of one that waits off the screen, or 0
goon_waits:     .res 2 * GOONS  ; the frames it has waited
goon_across:    .res 2 * GOONS  ; its speeds
goon_down:      .res 2 * GOONS
goons_seen:     .res 2
.endif

; the word of the accumulator to the arcade's: high byte first
.macro ARCADE_WORD place
    xba
    sta place
.endmacro

.code
start_fight:
    .a16
    .i16
    ldx #.loword(FIXED_START)
    ldy #$8000
    lda #$7FFF
    mvn #^FIXED_START, #$40
    ldx #.loword(WINDOW_START)
    ldy #$6000
    lda #$1FFF
    mvn #^WINDOW_START, #$40
.ifdef FEWER_NPCS
    ldx #.loword(spawn_list_fewer)
    ldy #SPAWNS
    lda #SPAWN_BYTES_FEWER - 1
    mvn #^spawn_list_fewer, #$40
.else
    ldx #.loword(spawn_list)
    ldy #SPAWNS
    lda #SPAWN_BYTES - 1
    mvn #^spawn_list, #$40
.endif
    ldx #.loword(arcade_ram)
    ldy #$4000
    lda #$1FFF
    mvn #^arcade_ram, #$40
    ldx #.loword(arcade_ram) + $0800
    ldy #ARCADE_PAGE
    lda #$00FF
    mvn #^arcade_ram, #$00
    ; the sprite records it has not: none. And nothing below, what the CPUs share with it
    lda #$0000
    sta f:$400000
    ldx #$0000
    ldy #$0001
    lda #$3FFE
    mvn #$40, #$40
    ldx #.loword(arcade_spare_ram)
    ldy #$3F00
    lda #$00FF
    mvn #^arcade_spare_ram, #$40
    ; and what these players' characters make different (convert.py's pick_rams)
    lda f:PICK
    asl
    asl
    adc f:PICK
    adc f:PICK + 2
    asl
    asl
    tax
    lda f:pick_rams + 2,x
    sta a:frame_place + 2
    lda f:pick_rams,x
    sta a:frame_place
    jsr apply_pick
    ; the seats: one that nobody has shows the first character that is free
    ldy #$0002
@seat:
    tyx
    stz a:seat_held,x
    stz a:seat_new,x
    lda f:PICK,x
    cmp #$0004
    bne :++
    lda #$0004
    sta a:seat_state - ON_SA1,y
    lda #$FFFF
:   inc a
    cmp f:PICK
    beq :-
    cmp f:PICK + 2
    beq :-
:   sta a:seat_who - ON_SA1,y
    dey
    dey
    bpl @seat
    lda #START_CAMERA - 32
    sta arcade_x
    lda #START_HEIGHT
    sta arcade_y
    lda #.loword((SPAWNS >> 8) | (SPAWNS << 8))
    sta <$73                    ; the stage's list, high byte first
    lda a:$4900
    sta a:$4902                 ; the sounds asked for before are not this stage's
    lda #CREDITS
    sta a:seat_credits - ON_SA1
.ifdef HOLD_GOONS
    ldx #2 * GOONS - 2
:   stz a:goon_held,x
    stz a:goon_waits,x
    dex
    dex
    bpl :-
.endif
    ; the floor
    lda #.loword((START_CAMERA - 32) / 8 - 4)
    sta ring_next
:   jsr ring_column
    lda ring_next
    cmp #(START_CAMERA - 32) / 8 + 60
    bne :-
    jsr show_state
    jmp show_objects

; pieces of the arcade's RAM, from frame_place: where, how many bytes, the bytes; 0 the end. (The pointer is on a direct
; page of the SA-1's own)
apply_pick:
    .a16
    .i16
    ldy #$0000
    phd
    lda #.loword(frame_place) + ON_SA1
    tcd
@piece:
    lda [$00],y
    beq @end
    tax
    iny
    iny
    lda [$00],y
    sta a:sa1_work
    iny
    iny
    BYTE_A
:   lda [$00],y
    sta a:$0000,x
    cpx #$4800
    bcc @not_page
    cpx #$4900
    bcs @not_page
    phx
    pha
    WORD_A
    txa
    sec
    sbc #$4800
    tax
    BYTE_A
    pla
    sta f:ARCADE_PAGE,x         ; (48xx is the SA-1's direct page)
    plx
@not_page:
    inx
    iny
    WORD_A
    dec a:sa1_work
    BYTE_A
    bne :-
    WORD_A
    bra @piece
@end:
    pld
    rts

; a column of the street's floor into the arcade's ring
ring_column:
    lda ring_next
    cmp #SCENE_COLUMNS
    bcs @past
    and #$003F
    tay                         ; its place in the first row
    lda ring_next
    xba
    lsr
    lsr
    lsr
    tax                         ; its 32 bytes
    BYTE_A
    lda #32
    sta a:sa1_work
@row:
    lda f:floor_map,x
    sta $4000,y
    inx
    WORD_A
    tya
    clc
    adc #64
    tay
    BYTE_A
    dec a:sa1_work
    bne @row
    WORD_A
@past:
    inc ring_next
    rts

update_fight:
    .a16
    .i16
    ; the pads as the arcade's four bytes of a character's controls: now, last frame's, newly pressed, held
    ldy #$0000
@pad:
    lda a:sa1_pads - ON_SA1,y
    pha
    lda a:seat_who - ON_SA1,y
    asl
    asl
    sta a:seat_place
    pla
    jsr arcade_buttons
    ldx a:seat_place
    BYTE_A
    xba
    lda <CONTROLS,x
    sta <CONTROLS + 1,x
    xba
    sta <CONTROLS,x
    eor <CONTROLS + 1,x
    and <CONTROLS,x
    sta <CONTROLS + 2,x
    lda <CONTROLS,x
    and <CONTROLS + 1,x
    sta <CONTROLS + 3,x
    WORD_A
    iny
    iny
    cpy #$0004
    bne @pad
    lda <$15                    ; the arcade's count of frames
    xba
    inc a
    ARCADE_WORD {<$15}
    ; its random number (next_random): five times it and 3711 more
    lda <$57
    xba
    sta a:sa1_work
    asl
    asl
    adc a:sa1_work
    clc
    adc #$3711
    ARCADE_WORD {<$57}
    jsr seats
    lda <PLAYING
    and #$000F
    beq @nobody                 ; all stands still until one continues
    ldy #1
    sta a:sa1_work
    dec a
    and a:sa1_work              ; (0: a bit alone)
    beq :+
    iny
:   BYTE_A
    tya
    sta <PLAYER_COUNT
    lda <PHASE
    cmp #PHASE_PLAY
    beq play
    jmp scenes
    .a16
@nobody:
    jmp stands_still
play:
    .a8
    jsl rank_far
    jsl collisions_far
    jsl spawn_far
    jsl scenery_far
.ifdef HOLD_GOONS
    jsr hold_goons
.endif
    jsl enemies_update_far
.ifdef HOLD_GOONS
    jsr stop_goons
.endif
    jsl children_far
    jsl events_far
    jsl players_update_far
    jsl second_sprites_far
    lda <BOSS_ARRIVED
    beq :+
    stz <BOSS_ARRIVED
    inc <STAGE_PART             ; its music
:   WORD_A
    jsr points
moved:
    .a16
    ; the camera moves, and everything on the screen with it
    lda a:arcade_x
    ARCADE_WORD {<$AF}
    lda a:sa1_camera_x - ON_SA1
    sec
    sbc #32
    sta a:arcade_x
    ARCADE_WORD {<$AC}
    lda a:arcade_y
    ARCADE_WORD {<$B5}
    lda a:sa1_camera_y - ON_SA1
    sta a:arcade_y
    ARCADE_WORD {<$B2}
    BYTE_A
    jsl objects_move_far
    WORD_A
.ifdef HOLD_GOONS
    jsr free_goons
.endif
    lda <PHASE
    and #$00FF
    cmp #PHASE_PLAY
    bne @free
    ; the players within this narrower screen
    lda a:seat_who - ON_SA1
    jsr player_inside
    lda a:seat_who - ON_SA1 + 2
    jsr player_inside
@free:
    jsr show_objects
    lda arcade_x
    lsr
    lsr
    lsr
    clc
    adc #60
    cmp ring_next
    bcc :+
    beq :+
    jsr ring_column
:
stands_still:
    jmp show_state
player_inside:
    asl
    tax
    lda f:player_objects,x
    tax
    jmp keep_inside

.ifdef HOLD_GOONS
; the console shows 17 cells on a line wherever they are on it, so with enough goons on the screen the ones beside it stay
; there: for this frame's enemies_update they are not in, and they do not move. Entered with 8 bits
hold_goons:
    WORD_A
    stz a:goons_seen
    ldx #$4F80
@count:
    lda a:$0000,x
    bit #$0080
    beq :+
    lda a:$000C,x
    xba
    sec
    sbc #SEEN_LEFT
    cmp #SEEN_WIDTH
    bcs :+
    inc a:goons_seen
:   txa
    clc
    adc #$0060
    tax
    cpx #$4F80 + GOONS * $60
    bcc @count
    ldx #$4F80
    ldy #$0000
@goon:
    lda #$0000
    sta a:goon_held,y
    lda a:$0000,x
    bit #$0080
    beq @away
    lda a:$000C,x
    xba
    sec
    sbc #SEEN_LEFT
    cmp #SEEN_WIDTH
    bcc @away
    lda a:goons_seen
    cmp #GOONS_SHOWN
    bcc @next
    lda <STAGE_PART             ; (the boss has the street to himself)
    and #$00FF
    bne @next
    lda a:$0016,x               ; on the floor
    cmp a:$005C,x
    bne @next
    lda a:goon_waits,y
    cmp #GOON_WAITS
    bcs @next
    inc a
    sta a:goon_waits,y
    lda a:$0000,x
    sta a:goon_held,y
    and #$FF00
    ora #$0001                  ; neither in nor a free place
    sta a:$0000,x
    bra @next
@away:
    lda #$0000
    sta a:goon_waits,y
@next:
    txa
    clc
    adc #$0060
    tax
    iny
    iny
    cpy #2 * GOONS
    bcc @goon
    BYTE_A
    rts

; back in, counted as enemies_update counts, and still. Entered with 8 bits
stop_goons:
    .a8
    WORD_A
    ldx #$4F80
    ldy #$0000
@goon:
    lda a:goon_held,y
    beq @next
    sta a:$0000,x
    lda a:$000F,x
    sta a:goon_across,y
    lda a:$0014,x
    sta a:goon_down,y
    stz a:$000F,x
    stz a:$0014,x
    BYTE_A
    lda a:$0042,x
    bmi :+
    inc a:$3F76
:   lda a:$0057,x
    bne :+
    inc a:$3F83
:   WORD_A
@next:
    txa
    clc
    adc #$0060
    tax
    iny
    iny
    cpy #2 * GOONS
    bcc @goon
    BYTE_A
    rts

free_goons:
    .a16
    ldx #$4F80
    ldy #$0000
@goon:
    lda a:goon_held,y
    beq @next
    lda a:goon_across,y
    sta a:$000F,x
    lda a:goon_down,y
    sta a:$0014,x
    lda #$0000
    sta a:goon_held,y
@next:
    txa
    clc
    adc #$0060
    tax
    iny
    iny
    cpy #2 * GOONS
    bcc @goon
    rts
.endif

; the phases before and after the play
scenes:
    .a8
    cmp #PHASE_OPENING
    bne @over
    lda #$01
    sta <SCENE_RUNNING
    jsl children_far
    jsl opening_far
    lda <SCENE_RUNNING
    bne :+
    inc <PHASE
:   jsl collisions_far
    bra @moved
@over:
    cmp #PHASE_OVER
    bne @exit
    jsl over_far                ; (it goes on to the next)
    bra @moved
@exit:
    cmp #PHASE_EXIT
    bne @ending
    jsl exit_far
    bra @moved
@ending:
    cmp #PHASE_ENDING
    bne @moved
    jsl scenery_far
    jsl children_far
    jsl ending_story_far
    lda #$01
    sta <SCENE_RUNNING
    jsl ending_far
    lda <SCENE_RUNNING
    bne :+
    inc <PHASE                  ; the stage is done
:   jsl collisions_far
@moved:
    WORD_A
    jmp moved

; the points of the enemies beaten (award_enemy_points): their byte 27 has who beat it and whether it counts
points:
    .a16
    ldx #ENEMIES
@enemy:
    lda a:$0027,x
    and #$00FF
    bit #$0080
    beq @next
    bit #$0040
    bne @next
    lsr                         ; 30: the player, by 8 bytes
    pha
    and #$0018
    tay
    pla
    bcc @counted
    lda a:PLAYER_VALUES + 4,y
    xba
    sed
    clc
    adc #$0001
    cld
    xba
    sta a:PLAYER_VALUES + 4,y
@counted:
    BYTE_A
    stz a:$0027,x
    WORD_A
@next:
    txa
    clc
    adc #$0060
    tax
    cpx #ENEMIES + 8 * $60
    bcc @enemy
    rts

; the seats: a player whose lives are gone may continue with a credit, for some seconds or while the other plays
seats:
    .a16
    ldy #$0000
    jsr seat
    ldy #$0002
seat:
    ldx a:sa1_pads - ON_SA1,y
    txa
    eor #$FFFF
    ora a:seat_held,y
    eor #$FFFF
    sta a:seat_new,y
    txa
    sta a:seat_held,y
    jsr seat_values
    lda a:seat_state - ON_SA1,y
    bne @out
    ; does it still play? The arcade's object goes when its last life has
    lda a:$0000,x
    bne @done
    phx
    lda a:seat_who - ON_SA1,y
    asl
    tax
    lda f:player_objects,x
    tax
    lda a:$0000,x
    plx
    and #$00FF
    bne @done
    phx
    lda a:seat_who - ON_SA1,y
    asl
    tax
    lda f:player_bits,x
    plx
    trb <PLAYING
    lda #$0002
    sta a:seat_state - ON_SA1,y
    lda #CONTINUE_SECONDS
    sta a:seat_seconds - ON_SA1,y
    lda #60
    sta a:seat_frames,y
@done:
    rts
@out:
    lda <PHASE
    and #$00FF
    cmp #PHASE_PLAY
    bne @wait
    lda a:seat_credits - ON_SA1
    beq @wait
    phx
    tyx
    lda f:$400000 + sa1_pads - ON_SA1,x
    plx
    and #$1000                  ; start
    beq @other
    ; in again, with a credit's lives
    dec a:seat_credits - ON_SA1
    lda #LIVES << 8
    sta a:$0000,x
    stz a:$0002,x               ; not in yet: the arcade puts it in
    stz a:$0004,x               ; and no points
    phx
    lda a:seat_who - ON_SA1,y
    asl
    tax
    lda f:player_bits,x
    plx
    tsb <PLAYING
    lda #$0000
    sta a:seat_state - ON_SA1,y
    ; the character is this seat's now
    ldx a:seat_who - ON_SA1,y
    tya
    lsr
    BYTE_A
    sta a:CHARACTER_SEATS,x
    WORD_A
    rts
@other:
    jsr other_character
@wait:
    lda a:seat_state - ON_SA1,y
    cmp #$0002
    bne @done
    lda a:seat_frames,y
    dec a
    sta a:seat_frames,y
    bne @done
    lda #60
    sta a:seat_frames,y
    lda a:seat_seconds - ON_SA1,y
    dec a
    sta a:seat_seconds - ON_SA1,y
    bpl @done
    lda #$0004
    sta a:seat_state - ON_SA1,y
    ; the other one's too: the game is over
    lda a:seat_state - ON_SA1
    and a:seat_state - ON_SA1 + 2
    cmp #$0004
    bne @done
    BYTE_A
    lda #$FF
    sta <PHASE
    WORD_A
    rts

; an empty seat's left and right: another character, that the other seat has not
other_character:
    .a16
    lda a:seat_state - ON_SA1,y
    cmp #$0004
    bne @none
    lda a:seat_new,y
    and #$0300
    beq @none
    pha
    ; (the one it leaves: no buttons, and no seat's)
    lda a:seat_who - ON_SA1,y
    tax
    BYTE_A
    lda #$FF
    sta a:CHARACTER_SEATS,x
    WORD_A
    txa
    asl
    asl
    tax
    stz <CONTROLS,x
    stz <CONTROLS + 2,x
    lda a:seat_who - ON_SA1,y
    sta a:sa1_work
    pla
    bit #$0200
    beq :+
    dec a:sa1_work
    dec a:sa1_work
:   inc a:sa1_work
    tya                         ; whose the other is
    eor #$0002
    tax
@next_who:
    lda a:sa1_work
    and #$0003
    cmp a:seat_who - ON_SA1,x
    beq @once_more
    sta a:seat_who - ON_SA1,y
    rts
@once_more:
    ; the way it went on
    lda a:seat_new,y
    bit #$0200
    beq :+
    dec a:sa1_work
    dec a:sa1_work
:   inc a:sa1_work
    bra @next_who
@none:
    rts

; X: where the arcade has the values of the seat Y's character
seat_values:
    .a16
    lda a:seat_who - ON_SA1,y
    asl
    asl
    asl
    adc #PLAYER_VALUES
    tax
    rts

; what the console shows besides the objects, and the frame's sounds
show_state:
    .a16
    lda <PHASE
    and #$00FF
    sta a:stage_phase - ON_SA1
    lda <STAGE_PART
    and #$00FF
    sta a:stage_part - ON_SA1
    lda a:PALETTE_EFFECT
    stz a:PALETTE_EFFECT
    and #$00FF
    beq @same
    ldx #$0003
    cmp #$0016
    beq :+
    dex
    dex
    cmp #$0021                  ; (the street's comes back)
    beq :+
    dex
:   stx a:light_off - ON_SA1
@same:
    ; players_push_y: the closing scene's camera goes up with it
    lda <$E6
    xba
    sta a:camera_push - ON_SA1
    stz <$E6
    stz <$E4
    ldy #$0000
    jsr @seat
    ldy #$0002
    jsr @seat
    ; the arcade's queue of sounds: words in a ring from 4904 on
    ldy #$0000
    lda a:$4902
    xba
    tax
@sound:
    txa
    xba
    cmp a:$4900
    beq @heard
    cpy #16
    bcs @heard
    lda a:$0000,x
    sta a:sound_commands - ON_SA1,y
    iny
    iny
    inx
    inx
    cpx #$4940
    bcc @sound
    ldx #$4904
    bra @sound
@heard:
    sta a:$4902
    sty a:sound_count - ON_SA1
    rts
@seat:
    jsr seat_values
    lda a:$0000,x
    xba
    sta a:seat_lives - ON_SA1,y
    lda a:$0004,x
    xba
    sta a:seat_points - ON_SA1,y
    phx
    lda a:seat_who - ON_SA1,y
    asl
    tax
    lda f:player_objects,x
    tax
    lda a:$0000,x
    and #$00FF
    beq :+                      ; (not in: an empty bar)
    lda a:$001B,x
    and #$00FF
:   sta a:seat_vitality - ON_SA1,y
    plx
    rts

; the next frame of each object, and where it is on the street, for main.s. DB = 40, the arcade's page
show_objects:
    .a16
    stz a:hang_kind - ON_SA1
    stz a:shutter_y - ON_SA1
    ldx #OBJECTS + (SLOTS - 1) * $60
    ldy #2 * SLOTS - 2
@object:
    lda a:$0000,x
    and #$00FF
    cmp #$0002
    bcs @there
    lda #$0000
    sta a:slot_wanted - ON_SA1,y
@hidden:
    lda #$0000
    sta a:slot_depth - ON_SA1,y
@next:
    txa
    sec
    sbc #$0060
    tax
    dey
    dey
    bpl @object
    rts
@there:
    lda a:slot_shown,y
    sta a:ENEMY_FRAME           ; (a frame that is held is not written again)
    lda a:slot_shown_bank,y
    sta a:ENEMY_FRAME_BANK
    phy
    BYTE_A
    jsl animate_far
    WORD_A
    ply
    lda a:ENEMY_FRAME
    sta a:slot_shown,y
    sta a:slot_wanted - ON_SA1,y
    sta a:frame_place
    lda a:ENEMY_FRAME_BANK
    sta a:slot_shown_bank,y
    sta a:slot_wanted_bank - ON_SA1,y
    sta a:frame_place + 2
    lda a:$0011,x
    xba
    eor #$FFFF
    sec
    adc #368
    clc
    adc a:arcade_y
    sta a:slot_y - ON_SA1,y
    lda a:$0016,x
    xba
    sta a:slot_z - ON_SA1,y
    lda a:$0000,x
    bit #$0080
    beq @hidden                 ; the arcade does not show it (it blinks): its cells stay in the video RAM
    lda a:$0004,x               ; its character and animation: what the layers show instead
    and #$7FFF
    cmp #$000F
    beq @painted
    cmp #$110F
    beq @lights
    cmp #$120F
    beq @balloon
    cmp #$170F
    beq @shutter
.ifdef FEWER_NPCS
    and #$00FF                  ; the woman in the restaurant: there, for her door is hers, but not drawn
    cmp #$0087
    beq @painted
.endif
    jmp @drawn
@lights:
    lda #$0001
    bra @hang
@balloon:
    lda #$0002
@hang:
    sta a:hang_kind - ON_SA1
    lda a:slot_y - ON_SA1,y
    sec
    sbc a:slot_z - ON_SA1,y
    sec
    sbc a:arcade_y
    sta a:hang_y - ON_SA1
    bra @painted
@shutter:
    lda a:slot_y - ON_SA1,y
    sec
    sbc a:slot_z - ON_SA1,y
    sta a:shutter_y - ON_SA1
@painted:
    lda #$0000
    sta a:slot_wanted - ON_SA1,y
    jmp @hidden
@drawn:
    lda a:$000C,x
    xba
    clc
    adc a:arcade_x
    sec
    sbc #64
    sta a:slot_x - ON_SA1,y
    ; is any of it on the screen? Its frame has how far it goes (convert.py)
    lda a:slot_wanted - ON_SA1,y
    bne :+
    jmp @hidden
:   phx
    phy
    phb
    ldx a:frame_place
    lda a:frame_place + 1       ; (the bank high)
    pha
    plb
    plb
    lda a:$0008,x
    tay
    lda a:$000A,x
    tax
    plb
    sty a:left_edge
    stx a:right_edge
    ply
    plx
    lda a:slot_x - ON_SA1,y
    sec
    sbc a:sa1_camera_x - ON_SA1
    sta a:sa1_work
    lda a:$0009,x
    bit #$0040
    bne @flipped
    lda a:sa1_work
    clc
    adc a:right_edge
    dec a
    bmi @outside
    lda a:sa1_work
    clc
    adc a:left_edge
    bra @edge
@flipped:
    lda a:sa1_work
    sec
    sbc a:left_edge
    dec a
    bmi @outside
    lda a:sa1_work
    sec
    sbc a:right_edge
@edge:
    bmi @seen
    cmp #$0100
    bcc @seen
@outside:
    jmp @painted
@seen:
    lda a:$0009,x               ; 40: it faces left; 20: it is behind the layer B, as in a shop, until it comes out
    and #$0060
    bit #$0020
    bne :+
    ora #$0030
:   xba                         ; the sprite's: 4000 its flip, 3000 before both layers, 2000 between them
    sta a:slot_flip - ON_SA1,y
    ; the order to draw them in: from 1 on, however far they are
    lda a:slot_y - ON_SA1,y
    clc
    adc #$0400
    sta a:slot_depth - ON_SA1,y
    jmp @next

; the arcade's player X no nearer to the sides than SIDE
keep_inside:
    lda a:$000C,x
    xba
    cmp #LEFT_SIDE
    bpl :+
    lda #LEFT_SIDE
    bra @put
:   cmp #RIGHT_SIDE
    bmi @in
    lda #RIGHT_SIDE
@put:
    ARCADE_WORD {a:$000C,x}
@in:
    rts

; the pad's word (B Y select start up down left right, A X L R) as the arcade's byte: left 1, right 2, up 4, down 8,
; attack 10 (Y or X), jump 20 (B or A)
arcade_buttons:
    sta a:sa1_work
    xba
    and #$000F
    asl
    tax
    lda f:joystick,x
    sta a:sa1_work_2
    lda a:sa1_work
    bit #$4040
    beq :+
    lda #$0010
    tsb a:sa1_work_2
    lda a:sa1_work
:   bit #$8080
    beq :+
    lda #$0020
    tsb a:sa1_work_2
:   lda a:sa1_work_2
    rts

.rodata
player_objects: .word $4A40, $4B00, $4BC0, $4C80       ; by character
player_bits:    .word 1, 2, 4, 8
.code
