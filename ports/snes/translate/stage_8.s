; stage_8.s: stage 8's part of the hand-written code (translate.py includes it after stage_8.txt's routines)
SCRIPT = $30                    ; the arcade's Y (translate.py's HOME_Y)

; stage_players_exit (07B136): the players walk out, by the other units' own ways in. C set: they are
.import scenery_far : far, children_far : far, players_update_far : far, events_far : far, collisions_far : far
stage_players_exit:
    .a8
    lda #$01
    sta <$72
    jsl scenery_far
    jsl children_far
    jsl players_update_far
    clc
    lda a:$3F4E
    beq :+
    lda <$50
    sta <$85
    inc <$04
    sec
:   rts

; the phases of stage 8 (src/stages/stage_8.c) for the console's own program, in another bank: entered with 8 bits, the
; window's bank as the arcade's. fight.s has their numbers
entrance_far:                   ; the yard of the power plant, until it clears scene_running
    .a8
    lda #$12
    sta <$0E
    jsr stage_8_start
    rtl
opening_far:                    ; the opening's actors
    .a8
    lda #$1F
    sta <$0E
    jsr stage_8_events
    rtl
exit_far:
    .a8
    jsr stage_players_exit
    rtl
robot_story_far:                ; between the two parts: they come back, and the wall breaks when stage_cue is set
    .a8
    stz <$7D
    lda #$1F
    sta <$0E
    jsr story_burns_robot_entrance
    rtl
over_far:
    .a8
    jsr stage_over
    rtl
ending_story_far:               ; the closing scene: Maggie on Burns
    .a8
    lda #$1F
    sta <$0E
    jsr story_stage_8_end
    rtl
ending_far:
    .a8
    jsl collisions_far
    rtl
closing_far:                    ; the end's phase: the pictures, which the console draws (gorge.s), and the family together again
    .a8
    lda #$12
    sta <$0E
    jsr stage_8_end
    rtl
rank_far:
    .a8
    lda #$20
    sta <$0E
    jsr rank_update
    rtl

; scene_put_placement (02538C): an actor as the stage's end's record A has it. Leaves the 053248's Y at it (HOME_Y)
HOME_Y = $30
scene_put_placement:
    .a8
    phy
    rep #$20
    .a16
    and #$00FF
    asl a
    asl a
    asl a
    tay
    lda TABLE_18_77BA,y         ; its place; FFFF: the object at X
    xba
    cmp #$FFFF
    bne :+
    txa
:   sta <HOME_Y
    phx
    tax
    lda TABLE_18_77BA + 2,y
    ora #$8000                  ; (the low byte is the second: the animation starts)
    sta a:$0004,x
    lda TABLE_18_77BA + 4,y
    cmp #$FFFF
    beq :+
    sta a:$000C,x
    lda #$8000                  ; 0080
    sta a:$0011,x
:   lda TABLE_18_77BA + 6,y
    cmp #$FFFF
    beq :+
    sta a:$0016,x
:   sep #$20
    .a8
    lda #$80
    sta a:$0000,x
    plx
    ply
    rts

vector_check_skip:              ; (078153: a button leaves the scene: the console's, fight.s's scene_skipped)
    clc
    rts
; the layers' clearing and the sprite records': the console's own (fight.s)
vector_queue_job:
vector_draw_layer_strips:       ; (the pictures: the console's)
vector_palette_request:
vector_set_layer_modes:
blank_absent_player:
vector_clear_layer_b:
vector_clear_sprites:
    rts
; the actors' scripts name variables by the arcade's addresses: its 48xx page is the direct page here, its 18xx 3Fxx
story_actor_set_variable:       ; command: a byte into a variable
    .a8
    rep #$20
    .a16
    phx
    ldy <SCRIPT
    lda a:$0000,y
    xba
    pha
    iny
    iny
    sep #$20
    .a8
    lda a:$0000,y
    iny
    sty <SCRIPT
    ply
    cpy #$1900
    bcs :+
    pha
    rep #$20
    .a16
    tya
    clc
    adc #$2700
    tay
    sep #$20
    .a8
    pla
:   cpy #$4800
    bcc @far
    cpy #$4900
    bcs @far
    pha
    rep #$20
    .a16
    tya
    and #$00FF
    tax
    sep #$20
    .a8
    pla
    sta <$00,x
    plx
    jmp story_actor_continue
@far:
    sta a:$0000,y
    plx
    jmp story_actor_continue
story_actor_walk_to_object_in:  ; command: to the object a variable has
    .a8
    rep #$20
    .a16
    ldy <SCRIPT
    lda a:$0000,y
    xba
    iny
    iny
    sty <SCRIPT
    cmp #$1900
    bcs :+
    clc
    adc #$2700
:   tay
    lda a:$0000,y
    xba
    sep #$20
    .a8
    jmp story_actor_set_target

; stage_8_start_finish (024D12): the yard's scene is over, and its variables are cleared
stage_8_start_finish:
    .a8
    ldx #$001F
:   stz a:$3FE0,x
    dex
    bpl :-
    rep #$20
    .a16
    lda #$0000
    sep #$20
    .a8
    jsr far_vector_queue_sound
    jsr vector_clear_objects
    stz <$72
    rts

; stage_8_end_set_up (024DDB): silence, the screen's place, no objects. (The palettes are the console's)
stage_8_end_set_up:
    .a8
    rep #$20
    .a16
    lda #$0000
    sep #$20
    .a8
    jsr far_vector_queue_sound_always
    rep #$20
    .a16
    lda #$FFF0
    sep #$20
    .a8
    jsr vector_set_scroll_x
    rep #$20
    .a16
    lda #$0000
    sep #$20
    .a8
    jsr vector_set_scroll_y
    jsr vector_clear_objects
    inc a:$3FE0                 ; (scene_state)
    rts
