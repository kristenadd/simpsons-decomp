; fight.s: the arcade's memory for the translated code (translate/), and its stage 1 a frame at a time: the opening's crowd,
; the play, the players' way out and the closing scene, then the lives, the continues and what the console has to show.
; Included by main.s.
; All of this runs on the cartridge's SA-1, with the arcade's RAM in the cartridge's (bank 40, where the data bank stays)
; and the arcade's direct page in its own; what the console's CPU reads too is main.s's segment SHARED.
; Each frame the pads and the camera are written into the arcade's RAM, its routines run in the arcade's order (stage_1.c's
; phases), and where they left the objects is what main.s draws.
;
; The arcade's places: an object's x is the street's less the camera's plus 64; its y goes up, 376 less the street's
; plus the camera's; the words high byte first. Its screen is 64 pixels wider: its camera is 32 to the left of this one's.

ARCADE_PAGE = $0000             ; the arcade's direct page (48xx)
.export ARCADE_PAGE : abs, TRAPPED, ENEMY_FRAME, ENEMY_FRAME_BANK, PALETTE_EFFECT
.import enemies_update_far : far, objects_move_far : far, animate_far : far, FIXED_START : far, WINDOW_START : far
.import players_update_far : far, collisions_far : far, second_sprites_far : far
.import spawn_far : far, children_far : far, events_far : far, scenery_far : far, rank_far : far
.if PICTURES
.import closing_far : far
.endif
.if STAGE = 4
.import bonus_intro_far : far, bonus_contest_far : far
.endif
.import opening_far : far, over_far : far, exit_far : far, ending_story_far : far, ending_far : far
.if LATER
.if STAGE = 8
.import entrance_far : far, robot_story_far : far
.elseif STAGE = 3
.import play_end_far : far, scroll_far : far
.elseif STAGE = 7
.import scroll_far : far
.endif
.endif
OBJECTS = $4A40                 ; every list of the arcade's, 60 bytes an object: the 4 players, each with its second
                                ; sprite, the 6 things thrown, the 8 enemies, the 10 of the scenery, the scenes' own
ENEMIES = $4F80
SPAWNS = $7000                  ; the stage's list, where the window has code of the arcade's
.if .not LATER
.assert SPAWNS + SPAWN_BYTES <= $75C0, error, "the stage's list is too long"
.endif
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
.if STAGE = 8
; its phases: the opening and the first fight as the others'; then these, and the play again; the closing scene is the ENDING, and
; what follows it. The yard comes first of all, a scene of its own
PHASE_FIRST_EXIT = 0            ; the players go on
PHASE_STORY = 1                 ; the family is shown the robot
PHASE_ROBOT = 2                 ; and it comes through the wall
PHASE_WAIT  = 8                 ; until Maggie is on the floor
PHASE_VIEWS = 9
PHASE_YARD  = 10
PHASE_DONE  = 11
STAGE_CUE   = $81
BOSS_BEATEN = $7D
PLAYERS_STOP = $3F4B
WALL_BROKEN = $3FCE             ; (translate/own_8.s)
.endif
LIFT_STATE  = 3                 ; from this one on the helicopter rises
SCENE_STATE = $3FE0             ; (the arcade's scene_state)
LIVES = 2                       ; a credit's, the arcade's default
CREDITS = 0                     ; what there is at first: select inserts coins (main.s)
CONTINUE_SECONDS = 19           ; (the seconds shown, less one),
OVER_FRAMES_SEAT = 192          ; then how long a seat's bar says GAME OVER
BIG_SECONDS = 20                ; what the two have when nobody plays any more
ATTACKS = $4040                 ; the buttons that take a second of these off
; an arcade player's screen x that is the sides' of this screen (its camera's 32 and the 64)
LEFT_SIDE = SIDE + 96
RIGHT_SIDE = 256 - SIDE + 96

.segment "SHARED"
trapped_at:     .res 4          ; the arcade's place the code stopped at, if it met some that is not translated
TRAPPED = trapped_at - ON_SA1
stage_phase:    .res 2          ; the arcade's, for the console's camera and scenes; FF: the game is over
camera_push:    .res 2          ; what the closing scene adds to the camera's y (8.8, up is more)
camera_push_x:  .res 2          ; and to its x
stage_part:     .res 2          ; which of the stage's musics
hang_kind:      .res 2          ; what hangs over the street: 0 nothing, 1 the boss's lights, 2 the balloon,
hang_y:         .res 2          ; and how far down the screen its place is
CURTAIN_AT = 2536 - 64          ; how far the closing scene's curtain (stages.py) has come where its first fold comes to a halt, how much of it has the
CURTAIN_UNDER = 48              ; layer's behind it, and the frames it is still sprites there
CURTAIN_HOLD = 60
DOORS_AT = 2271                 ; (stages.py: the first door's x; the others 64 further each)
DOORS_HOLD = 30
COUNTER_UP = 32                 ; (stages.py)
counter_down:   .res 2          ; stage 4: how far the counter has sunk, and whether the shelves rise
shelves_rise:   .res 2
doors_away:     .res 2          ; stage 7: 1 while one of the doors before the boss is not at its place
curtain_at:     .res 2          ; and how far the closing scene's curtain has come
shutter_y:      .res 2          ; the bottom of the fire station's shutter on the street, or 0
; Bart, then Homer, for the status bars
seat_state:     .res 4          ; 0 plays, 2 may continue, 8 its time is over, 4 is out
big_count:      .res 2          ; nobody plays: the seconds both have, + 1, or 0
seat_seconds:   .res 4
seat_vitality:  .res 4
seat_lives:     .res 4
seat_kept:      .res 4          ; the vitality the arcade keeps from one stage to the next
seat_points:    .res 4          ; BCD
seat_credits:   .res 2
seat_who:       .res 4          ; its character: 0 Marge, 1 Homer, 2 Bart, 3 Lisa
.if STAGE = 2
boss_pose:      .res 2          ; the boss's pose, from 1 on, or 0; where he is on the screen; how much he is squashed (40: not)
boss_x:         .res 2
boss_y:         .res 2
boss_zoom:      .res 2
balloon_pose:   .res 2          ; the opening's balloon, which has the same place: 1 with Smithers in its basket, 2 without him
park_area:      .res 2          ; the arcade's map_area: 1 the deck is broken, 2 the cliff, 3 the rock face
park_fall:      .res 2          ; and how far down the last is (its low byte)
.endif
.if LATER
scene_last:     .res 2          ; the camera's last x and lowest y for now: the cemetery's stays until its lift is there
scene_low:      .res 2
lift_scroll:    .res 2          ; how far the lift's back has gone by
bolt:           .res 2          ; the frames of the lightning still to come
gorge_state:    .res 2          ; stage 5's end: its scene's state
front_lift:     .res 2          ; stage 7's: how far the front layer has risen, with the helicopter; or, in stage 8's yard, come down
wall_broken:    .res 2          ; stage 8: the robot is through the wall
.endif
light_off:      .res 2          ; the light goes when the boss comes: 1 on the sky, 2 on the street
sound_count:    .res 2          ; the arcade's sound commands of the frame,
sound_commands: .res 16         ; high byte the command
.segment "SA1RAM"
ENEMY_FRAME:    .res 2          ; enemies.s: the frame the last object's animation shows
arcade_x:       .res 2          ; the arcade's camera
skip_phase:     .res 1          ; the phase whose frames these are, before it can be skipped
skip_wait:      .res 1
arcade_y:       .res 2
ring_next:      .res 2          ; the next column of the street for the arcade's floor (4000: 64 columns of 32, by row)
ENEMY_FRAME_BANK: .res 2        ; and its bank
seat_frames:    .res 4
big_frames:     .res 2
seat_new:       .res 4          ; an empty seat's buttons: those that go down on this frame,
seat_held:      .res 4          ; and down
seat_place:     .res 2
PALETTE_EFFECT: .res 2          ; by_hand.s's palette_request: the last that is asked for
sa1_work:       .res 2
sa1_work_2:     .res 2
frame_place:    .res 4
.if LATER
floor_from:     .res 4          ; the scene's floor
.endif
.if STAGE = 7
doors_hold:     .res 2          ; the frames the doors are still sprites
curtain_hold:   .res 2          ; and how long the curtain has been at its place
.endif
.if STAGE = 8
second_part:    .res 2          ; not 0: the first fight is over
.endif
slot_shown:     .res 2 * SLOTS      ; the frame each object is at, on the screen or not
slot_shown_bank: .res 2 * SLOTS
left_edge:      .res 2
bottom_edge:    .res 2
ABOVE_MARGIN = 8                ; (the camera can have gone down since)
phase_was:      .res 2
phase_new:      .res 2          ; for so many frames after the phase has changed
.if STAGE = 2
balloon_basket: .res 2
boss_depth:     .res 2
.endif
.ifdef ZOOMED
shrink_at:      .res 2
.endif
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
; what the CPUs share, 0 to 3FFF, cleared but for the credits: a coin may fall meanwhile
CREDITS_AT = seat_credits - ON_SA1
clear_shared:
    .a16
    .i16
    lda #$0000
    sta f:$400000
    ldx #$0000
    ldy #$0001
    lda #.loword(CREDITS_AT - 2)
    mvn #$40, #$40
    lda #$0000
    sta f:$400000 + CREDITS_AT + 2
    ldx #.loword(CREDITS_AT + 2)
    ldy #.loword(CREDITS_AT + 3)
    lda #.loword($3FFE - CREDITS_AT - 2)
    mvn #$40, #$40
    rts

start_fight:
    .a16
    .i16
.if .not LATER                  ; (a later stage's are there already, for all its scenes)
    lda #START_GROUP
    jsr bring_group
.endif
.if LATER
    ; nothing below, what the CPUs share with it; then the scene's, whose places its record has
    jsr clear_shared
    lda f:SC_FLOOR
    sta a:floor_from
    lda f:SC_FLOOR + 2
    sta a:floor_from + 2
    lda f:SC_SPAWNS
    ldx #SC_LIST - SCENE
    ldy #SPAWNS
    jsr scene_piece
    lda #$2000
    ldx #SC_RAM - SCENE
    ldy #$4000
    jsr scene_piece
    lda #$0100
    ldx #SC_SPARE - SCENE
    ldy #$3F00
    jsr scene_piece
    ldx #$4800
    ldy #ARCADE_PAGE
    lda #$00FF
    mvn #$40, #$00
    pea $4040
    plb
    plb
.else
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
    jsr clear_shared
    ldx #.loword(arcade_spare_ram)
    ldy #$3F00
    lda #$00FF
    mvn #^arcade_spare_ram, #$40
.endif
    ; and what these players' characters make different (convert.py's pick_rams)
    lda f:PICK
    asl
    asl
    adc f:PICK
    adc f:PICK + 2
    asl
    asl
.if LATER
    adc f:SC_PICKS
    sta a:frame_place
    lda f:SC_PICKS + 2
    sta a:frame_place + 2
    phd
    lda #.loword(frame_place) + ON_SA1
    tcd
    ldy #$0002
    lda [$00],y
    tax
    lda [$00]
    sta <$00
    stx <$02
    pld
.else
    tax
    lda f:pick_rams + 2,x
    sta a:frame_place + 2
    lda f:pick_rams,x
    sta a:frame_place
.endif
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
.if LATER
    lda f:SC_START
    sec
    sbc #32
    sta arcade_x
    lda f:SC_HEIGHT
    sta arcade_y
.else
    lda #START_CAMERA - 32
    sta arcade_x
    lda #START_HEIGHT
    sta arcade_y
.endif
    lda #.loword((SPAWNS >> 8) | (SPAWNS << 8))
    sta <$73                    ; the stage's list, high byte first
    lda a:$4900
    sta a:$4902                 ; the sounds asked for before are not this stage's
    stz a:big_count - ON_SA1
    ; what the players bring from the stage before (main.s's CARRY)
    lda f:CARRIED
    beq @new
    ldy #$0002
@brings:
    lda a:seat_state - ON_SA1,y
    bne :+
    tyx
    lda f:CARRIED + 2 + CARRY_LIVES,x
    xba
    pha
    lda f:CARRIED + 2 + CARRY_POINTS,x
    xba
    pha
    lda f:CARRIED + 2 + CARRY_VITALITY,x
    pha
    jsr seat_values
    pla
    BYTE_A
    sta a:$0002,x
    WORD_A
    pla
    sta a:$0004,x
    pla
    sta a:$0000,x
:   dey
    dey
    bpl @brings
@new:
.if STAGE = 1 .and .defined(START_LIVES)
    ldx #3 * 8                  ; (build.py --lives, for those who are in)
:   lda a:PLAYER_VALUES,x
    beq :+
    lda #START_LIVES << 8
    sta a:PLAYER_VALUES,x
:   txa
    sec
    sbc #8
    tax
    bpl :--
.endif
.ifdef HOLD_GOONS
    ldx #2 * GOONS - 2
:   stz a:goon_held,x
    stz a:goon_waits,x
    dex
    dex
    bpl :-
.endif
    ; the floor
.if LATER
    lda a:arcade_x
    lsr
    lsr
    lsr
    clc
    adc #60
    sta a:sa1_work_2
    sta ring_next
    lda f:SC_FLAGS
    bit #HAS_RING
    beq @whole
    lda ring_next               ; the scene has made it its own, as far as the arcade's screen reaches; the rest is the
    sec                         ; map's, a column a frame
    sbc #60 - 40
    sta ring_next
    bra @floor_there
@whole:
    lda ring_next
    sec
    sbc #64
    sta ring_next
:   jsr ring_column
    lda ring_next
    cmp a:sa1_work_2
    bne :-
@floor_there:
.else
    lda #.loword((START_CAMERA - 32) / 8 - 4)
    sta ring_next
:   jsr ring_column
    lda ring_next
    cmp #(START_CAMERA - 32) / 8 + 60
    bne :-
.endif
.if STAGE = 8
    stz a:second_part
    BYTE_A
    stz a:WALL_BROKEN
    WORD_A
.endif
    jsr show_state
    jmp held_frames             ; (and no more of them yet: the title card shows its own meanwhile)

.if LATER
; A bytes from the long address at SCENE + X to the bank's Y on
scene_piece:
    .a16
    .i16
    sta a:sa1_work
    lda f:SCENE,x
    sta a:frame_place
    lda f:SCENE + 2,x
    sta a:frame_place + 2
    tyx
    ldy #$0000
    phd
    lda #.loword(frame_place) + ON_SA1
    tcd
:   lda [$00],y
    sta a:$0000,x
    inx
    inx
    iny
    iny
    cpy a:sa1_work
    bcc :-
    pld
    rts
.endif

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
.if LATER
    asl
    asl
    asl
    sec
    sbc #351 - 32 + 1           ; the last the arcade takes: its screen reaches past the map kept here (convert.py's
    bmi :+                      ; floor_columns)
    cmp f:SC_LAST
    bcs @past
:   lda ring_next
    bmi @past
.else
    cmp #SCENE_COLUMNS
    bcs @past
.endif
    and #$003F
    tay                         ; its place in the first row
    lda ring_next
    asl
    asl
    asl
    asl
    asl
    tax                         ; its 32 bytes (a stage can have more than 256 columns)
.if LATER
    phd
    lda #.loword(floor_from) + ON_SA1
    tcd
    txa                         ; (the pointer's index is Y)
    tyx
    tay
    BYTE_A
    lda #32
    sta a:sa1_work
:   lda [$00],y
    sta a:$4000,x
    iny
    WORD_A
    txa
    clc
    adc #64
    tax
    BYTE_A
    dec a:sa1_work
    bne :-
    WORD_A
    pld
.else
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
.endif
@past:
    inc ring_next
    rts

; what each frame of the arcade's begins with
frame_begins:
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
    rts

update_fight:
    .a16
    .i16
    jsr frame_begins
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
.if LATER
    jsr spawn_in_turn
.else
    jsl spawn_far
.endif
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
.if STAGE = 3
    lda f:SC_FLAGS
    and #HAS_LIFT
    beq :+
    jsl scroll_far
:   jsl play_end_far
.elseif STAGE = 7
    jsl scroll_far              ; (its next part begins at a place)
.endif
    lda <BOSS_ARRIVED
    beq :+
    stz <BOSS_ARRIVED
    inc <STAGE_PART             ; its music
:
.if STAGE = 8
    lda <PHASE
    cmp #PHASE_OVER
    bne :+
    lda a:second_part
    bne :+
    inc a:second_part
    stz <PHASE                  ; (Smithers is beaten: the stage goes on)
:
.endif
    WORD_A
    jsr points
moved:
    .a16
    ; the camera moves, and everything on the screen with it
.if PICTURES
    lda <PHASE                  ; (but for the way to the gorge's pictures: the arcade clears its layers meanwhile, and what is
    and #$00FF                  ; in them is put there after)
.if STAGE = 8
    cmp #PHASE_VIEWS
    bcc :+
.else
    cmp #PHASE_ENDING + 1
    bne :+
.endif
    lda a:sa1_camera_x - ON_SA1
    sec
    sbc #32
    sta a:arcade_x
    lda a:sa1_camera_y - ON_SA1
    sta a:arcade_y
:
.endif
    lda a:arcade_x
    ARCADE_WORD {<$AF}
    lda a:sa1_camera_x - ON_SA1
    sec
    sbc #32
    pha
    sec
    sbc a:arcade_x
    and #$00FF
    sta <$DE                    ; how fast (its high byte first), and whether there is more of the stage to come: HURRY UP
    pla                         ; does not come otherwise
    sta a:arcade_x
    ARCADE_WORD {<$AC}
    ldx #$0000
    lda <PHASE
    and #$00FF
    cmp #PHASE_PLAY
    bne :+
    lda a:sa1_camera_x - ON_SA1
.if LATER
    cmp a:scene_last - ON_SA1
.else
    cmp #CAMERA_LAST
.endif
    bcs :+
    inx
:   BYTE_A
    txa
    sta <$92
    WORD_A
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

.if LATER
; the stage's list, which puts its events in one object: the next one is lost when that is still another's. The arcade's
; camera never comes to it that soon; this one is faster. So the list ends for now at the event that is one too many.
; Entered with 8 bits
spawn_in_turn:
    .a8
    WORD_A
    lda a:EVENT_OBJECT
    and #$00FF
    cmp #$0002                  ; C: there is one
    lda #$0001
    bcc :+
    dec a
:   sta a:sa1_work              ; how many can come
    lda <$73
    xba
    tax
@entry:
    lda a:$0000,x
    and #$00FF
    cmp #$00FF                  ; (the list's end)
    beq @whole
    lda a:$0004,x
    and #$0008
    beq @next
    dec a:sa1_work
    bmi @too_many
@next:
    txa
    clc
    adc #8
    tax
    bra @entry
@too_many:
    BYTE_A
    lda a:$0000,x
    pha
    phx
    lda #$FF
    sta a:$0000,x
    jsl spawn_far
    BYTE_A
    .i16
    rep #$10
    plx
    pla
    sta a:$0000,x
    rts
@whole:
    BYTE_A
    jsl spawn_far
    rts
EVENT_OBJECT = $5640
.endif

.if LATER
; a scene of the end: C, a player who plays has pressed attack or jump, 240 frames after it began or later (check_skip)
scene_skipped:
    .a8
    lda <PHASE
    cmp a:skip_phase
    beq :+
    sta a:skip_phase
    lda #240
    sta a:skip_wait
:   lda a:skip_wait
    beq :+
    dec a:skip_wait
    clc
    rts
:   lda <CONTROLS + 2
    ora <CONTROLS + 6
    ora <CONTROLS + 10
    ora <CONTROLS + 14
    and #$30
    cmp #$01
    rts
.endif

; the phases before and after the play
scenes:
    .a8
    cmp #PHASE_OPENING
    bne @over
    lda #$01
    sta <SCENE_RUNNING
.if STAGE = 8
    jsr spawn_in_turn
.endif
    jsl children_far
    jsl opening_far
    lda <SCENE_RUNNING
    bne :+
    inc <PHASE
.if STAGE = 8
    inc <STAGE_PART
.endif
:   jsl collisions_far
    bra @moved
@over:
.if STAGE = 8
    jmp power_scenes
.endif
    cmp #PHASE_OVER
    bne @exit
    jsl over_far                ; (it goes on to the next)
    bra @moved
.if STAGE = 2
    ; its closing scene is the actors' alone, and its end's pictures (stage_2_closing_scene, stage_2_end_phase)
@exit:
    cmp #PHASE_EXIT
    bne @ending
    lda #$01
    sta <SCENE_RUNNING
    jsl ending_story_far
    bra @story
@ending:
    cmp #PHASE_ENDING
    bne @moved
    lda #$01
    sta <SCENE_RUNNING
    jsl ending_far
@story:
    lda <SCENE_RUNNING
    bne @moved
    inc <PHASE
.elseif LATER
@exit:
    cmp #PHASE_EXIT
    bne @ending
    jsl exit_far
    bra @moved
@ending:
    cmp #PHASE_ENDING
.if PICTURES
    bne @closing
.else
    bne @moved
.endif
    jsr scene_skipped
    bcc :+
    inc <PHASE
    bra @moved
:   lda #$01
    sta <SCENE_RUNNING
.if STAGE <> 5 && STAGE <> 6    ; (their actors have the scenery's places, whose update would break them as obstacles)
    jsl scenery_far
    jsl children_far
.endif
    jsl ending_story_far
    lda <SCENE_RUNNING
    bne :+
    inc <PHASE                  ; the scene is done
    stz a:SCENE_STATE
:   jsl ending_far
.if PICTURES
    bra @moved
@closing:                       ; the gorge from above, which the console draws by its state (gorge.s)
    cmp #PHASE_ENDING + 1
    bne @moved
    jsr scene_skipped
    bcs :+
    lda #$01
    sta <SCENE_RUNNING
    jsl closing_far
    lda <SCENE_RUNNING
    bne @moved
:   inc <PHASE
.endif
.else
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
.endif
@moved:
    WORD_A
    jmp moved

.if STAGE = 8
; stage 8's (src/stages/stage_8.c's step_stage_8)
power_scenes:
    .a8
    cmp #PHASE_FIRST_EXIT
    bne @story
    lda #$01
    sta a:PLAYERS_STOP
    jsl exit_far
    bra @done
@story:
    cmp #PHASE_STORY
    bne @robot
    lda #$01
    sta <SCENE_RUNNING
    jsl robot_story_far
    lda <SCENE_RUNNING
    bne :+
    lda #$01
    sta <STAGE_CUE
    inc <PHASE
:   jsl scenery_far
    jsl children_far
    bra @done
@robot:
    cmp #PHASE_ROBOT
    bne @over
    jsr boss_music
    jsl scenery_far
    jsl enemies_update_far
    jsl children_far
    lda <PHASE
    cmp #PHASE_ROBOT
    beq @done
    lda #PHASE_PLAY             ; (burns_robot_start_fight)
    sta <PHASE
    bra @done
@over:
    cmp #PHASE_OVER
    bne @exit
    jsl over_far
    bra @done
@exit:
    cmp #PHASE_EXIT
    bne @closing
    jsl exit_far
    bra @done
@closing:
    cmp #PHASE_ENDING
    bne @wait
    lda #$01
    sta <SCENE_RUNNING
    jsl ending_story_far
    jsl scenery_far
    jsl children_far
    lda <SCENE_RUNNING
    bne @done
    inc <PHASE
@done:
    WORD_A
    jmp moved
@wait:
    .a8
    cmp #PHASE_WAIT
    bne @views
    jsl scenery_far
    jsl children_far            ; (rescued_maggie_finish goes on)
    bra @done
@views:
    cmp #PHASE_VIEWS
    bne @yard
    lda #$01
    sta <SCENE_RUNNING
    jsl closing_far
    jsl scenery_far
    jsl children_far
    bra @running
@yard:
    cmp #PHASE_YARD
    bne @done
    lda #$01
    sta <SCENE_RUNNING
    jsl entrance_far
    jsr scene_skipped
    bcs @skipped
@running:
    lda <SCENE_RUNNING
    bne @done
@skipped:
    lda #PHASE_DONE
    sta <PHASE
    bra @done

boss_music:
    lda <BOSS_ARRIVED
    beq :+
    stz <BOSS_ARRIVED
    inc <STAGE_PART
:   rts
.endif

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
    jsr seat
    ; nobody plays: both have the same seconds, and the attack buttons make them shorter
    lda a:seat_state - ON_SA1
    beq @plays
    lda a:seat_state - ON_SA1 + 2
    beq @plays
    lda a:big_count - ON_SA1
    bne @counts
    lda #BIG_SECONDS + 1
    sta a:big_count - ON_SA1
    bra @whole
@plays:
    stz a:big_count - ON_SA1
    rts
@counts:
    lda a:seat_new
    ora a:seat_new + 2
    and #ATTACKS
    bne @second
    dec a:big_frames
    bne @limit
@second:
    dec a:big_count - ON_SA1
    beq @over
@whole:
    lda #60
    sta a:big_frames
@limit:
    ; (no seat shows more than there is)
    ldy #$0002
:   lda a:big_count - ON_SA1
    dec a
    dec a
    cmp a:seat_seconds - ON_SA1,y
    bpl @less
    sta a:seat_seconds - ON_SA1,y
@less:
    dey
    dey
    bpl :-
    rts
@over:
    lda #$0004
    sta a:seat_state - ON_SA1
    sta a:seat_state - ON_SA1 + 2
    BYTE_A
    lda #$FF
    sta <PHASE
    WORD_A
    rts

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
    lda a:seat_new,y
    and #$1000                  ; start
    beq @other
    ; in again, with a credit's lives
    dec a:seat_credits - ON_SA1
.ifdef START_LIVES
    lda #START_LIVES << 8       ; (build.py --lives)
.else
    lda #LIVES << 8
.endif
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
    cmp #$0004
    beq @still
    cmp #$0008
    beq @gone
    lda a:seat_credits - ON_SA1 ; (with a credit it has all the time there is)
    bne @still
    lda a:seat_frames,y
    dec a
    sta a:seat_frames,y
    bne @still
    lda #60
    sta a:seat_frames,y
    lda a:seat_seconds - ON_SA1,y
    dec a
    sta a:seat_seconds - ON_SA1,y
    cmp #$FFFE
    bne @still
    lda #OVER_FRAMES_SEAT
    sta a:seat_frames,y
    lda #$0008
    sta a:seat_state - ON_SA1,y
@still:
    rts
@gone:
    lda a:seat_frames,y
    dec a
    sta a:seat_frames,y
    bne @still
    lda #$0004
    sta a:seat_state - ON_SA1,y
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
.if LATER
    ; how far the camera may go now, and the lift
    ldx #$0000
    lda f:SC_FLAGS
    bit #HAS_LIFT
    beq @no_lift
    lda <$B8                    ; (cemetery_scroll)
    xba
    tax
    lda <$AB                    ; (stage_scroll_step: 5 when it is there)
    and #$00FF
    cmp #$0005
    bcs @no_lift
    lda f:SC_START
    sta a:scene_last - ON_SA1
    stz a:scene_low - ON_SA1
    bra @limits
@no_lift:
    lda f:SC_LAST
    sta a:scene_last - ON_SA1
    lda f:SC_LOW
    sta a:scene_low - ON_SA1
@limits:
    stx a:lift_scroll - ON_SA1
    lda a:bolt - ON_SA1
    beq :+
    dec a:bolt - ON_SA1
:   lda a:PALETTE_EFFECT
    stz a:PALETTE_EFFECT
    and #$00FF
.if STAGE = 8
    cmp #$0020                  ; (the bombs': the request 0E20, as many frames)
    bne @same
.else
    cmp #$00E8                  ; (stage_3.s's WHITE_FLASH)
    bne @same
    lda #$0008
.endif
    sta a:bolt - ON_SA1
.else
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
.endif
@same:
    ; players_push_y: the closing scene's camera goes up with it
    lda <$E6
    xba
    sta a:camera_push - ON_SA1
    lda <$E4
    xba
    sta a:camera_push_x - ON_SA1
    stz <$E6
    stz <$E4
    lda <PHASE
    and #$00FF
    cmp a:phase_was
    beq :+
    sta a:phase_was
    lda #$0008
    sta a:phase_new
:   lda a:phase_new
    beq :+
    dec a:phase_new
:   ldy #$0000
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
    lda a:$0002,x
    and #$00FF
    sta a:seat_kept - ON_SA1,y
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
    bne :+
    lda a:phase_new             ; (one that the fight has just been given to has none for a moment: what it has kept)
    beq :+
    lda a:seat_kept - ON_SA1,y
:   sta a:seat_vitality - ON_SA1,y
    plx
    rts

; the frames of who is there from the first: the stage begins with the arcade's RAM as their animations have taken a step
; already, and one that holds a step for long writes its frame only then. Each takes its step again, has its counters back, and goes on
; by a step, as in a frame
held_frames:
    .a16
    ldx #OBJECTS + (SLOTS - 1) * $60
    ldy #2 * SLOTS - 2
@object:
    lda a:$0000,x
    and #$00FF
    cmp #$0002
    bcc @next
    lda a:$0005,x
    bit #$0080
    bne @step                   ; (an animation that has just been set begins by itself)
    pha
    lda a:$0007,x
    pha
    lda a:$0000,x
    pha
    phy
    lda #$0000
    sta a:slot_shown,y
    stz a:ENEMY_FRAME
    BYTE_A
    stz a:$0006,x
    stz a:$0008,x
    dec a:$0007,x
    jsl animate_far
    WORD_A
    ply
    lda a:ENEMY_FRAME
    sta a:slot_shown,y
    lda a:ENEMY_FRAME_BANK
    sta a:slot_shown_bank,y
    pla
    sta a:$0000,x
    pla
    sta a:$0007,x
    pla
    sta a:$0005,x
@step:
    lda a:slot_shown,y
    sta a:ENEMY_FRAME
    lda a:slot_shown_bank,y
    sta a:ENEMY_FRAME_BANK
    phy
    BYTE_A
    jsl animate_far
    WORD_A
    ply
    lda a:ENEMY_FRAME
    sta a:slot_shown,y
    lda a:ENEMY_FRAME_BANK
    sta a:slot_shown_bank,y
@next:
    txa
    sec
    sbc #$0060
    tax
    dey
    dey
    bpl @object
    rts

; the next frame of each object, and where it is on the street, for main.s. DB = 40, the arcade's page
show_objects:
    .a16
    stz a:hang_kind - ON_SA1
    stz a:shutter_y - ON_SA1
.if STAGE = 7
    stz a:doors_away - ON_SA1
    stz a:curtain_at - ON_SA1
    lda a:doors_hold
    beq :+
    dec a:doors_hold
:
.endif
    stz a:counter_down - ON_SA1
    stz a:shelves_rise - ON_SA1
.if STAGE = 2
    stz a:boss_pose - ON_SA1
    stz a:balloon_pose - ON_SA1
    stz a:balloon_basket
    lda <$76
    and #$00FF
    sta a:park_area - ON_SA1
    lda <$C6                    ; (layer_a_scroll_y)
    and #$00FF
    sta a:park_fall - ON_SA1
.endif
.if PICTURES
    lda a:SCENE_STATE
    and #$00FF
    sta a:gorge_state - ON_SA1
.if STAGE = 8
    lda a:WALL_BROKEN
    and #$00FF
    sta a:wall_broken - ON_SA1
    ldy #$0000
    lda <PHASE
    and #$00FF
    cmp #PHASE_YARD
    bcc :+
    lda <$D5                    ; (layer_b_scroll_y, its high byte first)
    xba
    tay
:   tya
    sta a:front_lift - ON_SA1
.endif
.if STAGE = 7
    ldy #$0000
    lda <PHASE
    and #$00FF
    cmp #PHASE_ENDING
    bne :+
    lda a:SCENE_STATE
    and #$00FF
    cmp #LIFT_STATE
    bcc :+
    lda <$D5                    ; (layer_b_scroll_y, its high byte first)
    xba
    tay
:   tya
    sta a:front_lift - ON_SA1
.endif
.endif
    ldx #OBJECTS + (SLOTS - 1) * $60
    ldy #2 * SLOTS - 2
@object:
    lda #$0000
    sta a:slot_shadow - ON_SA1,y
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
.if STAGE = 2
    ; who stands farther than the boss is drawn between the layers, behind him
    lda a:boss_pose - ON_SA1
    beq :++
    ldy #2 * SLOTS - 2
@farther:
    lda a:slot_depth - ON_SA1,y
    cmp a:boss_depth
    bcs :+
    lda a:slot_flip - ON_SA1,y
    and #$EFFF
    sta a:slot_flip - ON_SA1,y
:   dey
    dey
    bpl @farther
:
.endif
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
.ifdef ZOOMED
    jsr shrink
.endif
    lda a:$0011,x
    xba
    eor #$FFFF
    sec
    adc #376
    clc
    adc a:arcade_y
    sta a:slot_y - ON_SA1,y
    lda a:$0016,x
    xba
    sta a:slot_z - ON_SA1,y
    lda a:$0000,x
    bit #$0080
    bne :+
    jmp @hidden                 ; the arcade does not show it (it blinks): its cells stay in the video RAM
:   bit #$0008
    beq :+
    jsr cast_shadow             ; it is in the air
:
    lda a:$0004,x               ; its character and animation: what the layers show instead
    and #$7FFF
.if STAGE = 2
    cmp #$130F                  ; the opening's balloon, in the layer that will be the boss's (krustyland.py): the basket comes first
    beq @basket
    cmp #$220F
    beq @basket
    cmp #$120F
    beq @head
    and #$00FF
    cmp #$009D
    bne :+
    jmp @boss
:   jmp @drawn
@basket:
    and #$0100
    xba
    eor #$0001
    inc a
    sta a:balloon_basket
    jmp @painted
@head:
    lda a:balloon_basket
    bne :+
    lda #$0002
:   sta a:balloon_pose - ON_SA1
    lda a:$000C,x
    xba
    sec
    sbc #96
    sta a:boss_x - ON_SA1
    lda a:slot_y - ON_SA1,y
    sec
    sbc a:slot_z - ON_SA1,y
    sec
    sbc a:arcade_y
    inc a                       ; (its map begins a line under the boss's)
    sta a:boss_y - ON_SA1
    lda #$0040
    sta a:boss_zoom - ON_SA1
    jmp @painted
.endif
.if STAGE = 4
    and #$FCFF                  ; the bar at the end, and its shelves: in the layers (stages.py)
    cmp #$0010
    beq @furniture
.endif
.if STAGE = 7
    ; the four doors before the boss: as wide as the screen, so they are in the front layer (stages.py) but for the moment when
    ; they slide open and shut again
    and #$00FF
    cmp #$0012
    bne @no_door
    lda a:$0004,x
    xba
    and #$00FF
    cmp #$0007
    bcc @no_door
    cmp #$0009
    bcs @curtain
    lda a:$000C,x
    xba
    clc
    adc a:arcade_x
    sec
    sbc #64 + DOORS_AT
    cmp #4 * 64
    bcs @away
    bit #63
    bne @away
    lda a:doors_hold
    bne @no_door
    jmp @painted
@away:
    lda #DOORS_HOLD             ; (as long as the layer takes to change)
    sta a:doors_hold
    lda #$0001
    sta a:doors_away - ON_SA1
    bra @no_door
    ; the curtain: its first fold (the scene's first two objects) until it is at its place and all of it in the layer
@curtain:
    cmp #$000D
    bcc @no_door
    cmp #$000F
    bcs @no_door
    cpx #$4F80 + 2 * $60
    bcs @folds
    lda a:$000C,x
    xba
    clc
    adc a:arcade_x
    sec
    sbc #128 - CURTAIN_UNDER
    cmp #CURTAIN_AT + CURTAIN_UNDER
    bcc :+
    inc a:curtain_hold          ; (both of its objects count)
    lda #$7FFF
:   sta a:curtain_at - ON_SA1
    lda a:curtain_hold
    cmp #2 * CURTAIN_HOLD
    bcc @no_door
@folds:
    jmp @painted
@no_door:
    lda a:$0004,x
    and #$7FFF
.endif
.if STAGE = 6
    ; the long trunk of the boss's last form, 21 balls that half cover each other: every second one, for level it has more on a
    ; line than the console shows. Its balls are of the type FF and numbered; the last has the last slot
    and #$00FF
    cmp #$00D1
    bne :+
    lda a:$55E0
    and #$FF00
    eor a:$0000,x
    and #$FF00
    bne :+
    lda a:$0000,x
    and #$FF00
    cmp #$FF00
    bne :+
    lda a:$55E0
    and #$00FF
    beq :+
    lda a:$0030,x
    and #$0001
    bne :+
    jmp @painted
:
.endif
.if LATER
    jmp @drawn
.endif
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
.if STAGE = 4
    bra @painted
@furniture:
    lda a:$0004,x
    bit #$0200
    bne @shelves
    lda #COUNTER_UP             ; how far the counter has sunk
    sec
    sbc a:slot_z - ON_SA1,y
    sta a:counter_down - ON_SA1
    bra @painted
@shelves:
    lda a:$0002,x               ; they rise from the state 2 on
    and #$00FF
    cmp #$0002
    bcc @painted
    sta a:shelves_rise - ON_SA1
    jmp @drawn
.endif
@painted:
    lda #$0000
    sta a:slot_wanted - ON_SA1,y
    jmp @hidden
.if STAGE = 2
@boss:
    phb
    phx
    ldx a:frame_place
    lda a:frame_place + 1
    pha
    plb
    plb
    lda a:$0006,x               ; (its cells: a balloon he throws has some)
    beq :+
    plx
    plb
    jmp @drawn
:   lda a:$0000,x
    plx
    plb
    sta a:boss_pose - ON_SA1
    lda a:$000C,x
    xba
    sec
    sbc #96                     ; the arcade's camera and the 32 of this screen's
    sta a:boss_x - ON_SA1
    lda a:slot_y - ON_SA1,y
    clc
    adc #$0400
    sta a:boss_depth
    lda a:slot_y - ON_SA1,y
    sec
    sbc a:slot_z - ON_SA1,y
    sec
    sbc a:arcade_y
    sta a:boss_y - ON_SA1
    lda a:$000A,x               ; how large: down the screen the second
    xba
    and #$00FF
    sta a:boss_zoom - ON_SA1
    jmp @painted
.endif
@drawn:
    lda a:$000C,x
    cmp #$4801                  ; (0148: where HURRY UP waits, over this narrower screen's side)
    bne :+
    lda a:$0004,x
    and #$00FF
    cmp #$00AE
    bne :+
    lda #$3001
    sta a:$000C,x
:   lda a:$000C,x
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
    lda a:$0010,x
    sta f:$400000 + .loword(bottom_edge)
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
    ; (nor what is all above it: the players' balloons as they leave)
    lda a:slot_y - ON_SA1,y
    sec
    sbc a:slot_z - ON_SA1,y
    sec
    sbc a:sa1_camera_y - ON_SA1
    clc
    adc a:bottom_edge
    clc
    adc #ABOVE_MARGIN
    bmi @outside
    lda a:$0009,x               ; 40: it faces left; 20: it is behind the layer B, as in a shop, until it comes out
    and #$0060
    bit #$0020
    bne :+
    ora #$0030
:   xba                         ; the sprite's: 4000 its flip, 3000 before both layers, 2000 between them
    sta a:slot_flip - ON_SA1,y
    lda a:$0009,x               ; 80: all its sprites have the palette of its low digit
    asl
    and #$011E
    eor #$0100
    bit #$0100
    beq :+
    lda #$FFFF
:   sta a:slot_palette - ON_SA1,y
    ; the order to draw them in: from 1 on, however far they are
    lda a:slot_y - ON_SA1,y
    clc
    adc #$0400
    sta a:slot_depth - ON_SA1,y
    jmp @next

.ifdef ZOOMED
; who is larger or smaller than usual: their frame in the size nearest to what the arcade draws (convert.py's falls)
shrink:
    .a16
.if STAGE = 2
    lda <$76
    and #$00FF
    cmp #$0002
    bne @done
.endif
    lda a:$000B,x
    and #$00F8
    beq @done
    lsr
    lsr
    phx
    tax
    lda f:zoom_sizes,x
    cmp #ZOOM_NONE
    beq @out
    sta a:shrink_at
    ldx #$0000
@look:
    lda f:shrunk_frames,x
    beq @out
    cmp a:frame_place
    bne @next
    lda f:shrunk_frames + 2,x
    cmp a:frame_place + 2
    beq @found
@next:
    txa
    clc
    adc #SHRUNK_ENTRY
    tax
    bra @look
@found:
    txa
    clc
    adc a:shrink_at
    tax
    lda f:shrunk_frames + 4,x
    sta a:frame_place
    sta a:slot_wanted - ON_SA1,y
    lda #SHRUNK_BANK
    sta a:frame_place + 2
    sta a:slot_wanted_bank - ON_SA1,y
@out:
    plx
@done:
    rts
.endif

; write_shadow_sprite: the shadow of the object X, in the slot Y: which (its field 5B), and where
cast_shadow:
    .a16
    lda a:$005B,x
    and #$000F
    cmp #SHADOW_KINDS
    bcs @none
    inc a
    sta a:slot_shadow - ON_SA1,y
    lda a:$005C,x               ; the floor there
    xba
    eor #$FFFF
    sec
    adc a:slot_y - ON_SA1,y
    sta a:slot_floor - ON_SA1,y
    lda a:$000C,x
    xba
    clc
    adc a:arcade_x
    sec
    sbc #64
    sta a:slot_x - ON_SA1,y
    lda a:$0009,x               ; (as its own sprites: 20 is behind the layer B)
    and #$0020
    bne :+
    ora #$0030
:   xba
.if STAGE = 2
    lda #$2000                  ; (the boss is in that layer)
.endif
    sta a:slot_shadow_flip - ON_SA1,y
@none:
    rts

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
