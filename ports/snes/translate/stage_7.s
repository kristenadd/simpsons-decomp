; stage_7.s: stage 7's part of the hand-written code (translate.py includes it after stage_7.txt's routines)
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

; the phases of stage 7 (src/stages/stage_7.c) for the console's own program, in another bank: entered with 8 bits, the
; window's bank as the arcade's
opening_far:                    ; stage_opening's scene: the actors' script, until it clears scene_running
    .a8
    lda #$1F
    sta <$0E
    jsr stage_7_events
    rtl
over_far:
    .a8
    jsr stage_over
    rtl
exit_far:
    .a8
    jsr stage_players_exit
    rtl
; the closing scene: Smithers behind the curtains, the helicopter; the front layer goes up with it (fight.s's front_lift)
ending_story_far:
    .a8
    lda #$12
    sta <$0E
    jsr stage_7_scene
    lda #$1F
    sta <$0E
    jsr story_stage_7_end
    rtl
ending_far:
    .a8
    jsl collisions_far
    rtl
closing_far:                    ; the end's phase, the power plant from afar: the console draws its picture (gorge.s)
    .a8
    lda #$12
    sta <$0E
    jsr stage_7_end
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
; stage_7_scene_lift (0247AE): the front layer (48D5, 48D6 its fraction last) and the helicopter rise faster and faster. The rows
; of tiles it empties as it goes are the console's own work
LIFT_WAIT  = $3FE2
LIFT_SPEED = $3FEB
stage_7_scene_lift:
    .a8
    rep #$20
    .a16
    lda a:LIFT_WAIT
    xba
    dec a
    beq @over
    xba
    sta a:LIFT_WAIT
    lda a:LIFT_SPEED
    bne :+
    stz <$D5                    ; (it is only what the console has to add to the camera's)
    stz <$D6
:   xba
    inc a
    inc a
    pha
    xba
    sta a:LIFT_SPEED
    sta a:$4D40 + $19           ; the four parts of the helicopter
    sta a:$4DA0 + $19
    sta a:$4E00 + $19
    sta a:$4E60 + $19
    lda <$D6
    xba
    clc
    adc 1,s
    xba
    sta <$D6
    pla
    sep #$20
    .a8
    lda <$D5
    adc #$00
    sta <$D5
    rep #$20
    .a16
    lda a:$4E00 + $16           ; (its shadow goes)
    xba
    sec
    sbc #$008F
    bmi :+
    sep #$20
    .a8
    lda #$01
    sta a:$4E00 + $5B
:   sep #$20
    .a8
    rts
@over:
    .a16
    ldx #$001E
:   stz a:$3FE0,x
    dex
    dex
    bpl :-
    sep #$20
    .a8
    jsr vector_clear_objects
    stz <$72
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
