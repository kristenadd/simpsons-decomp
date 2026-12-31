; stage_6.s: stage 6's part of the hand-written code (translate.py includes it after stage_6.txt's routines)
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

; the phases of stage 6 (src/stages/stage_6.c) for the console's own program, in another bank: entered with 8 bits, the
; window's bank as the arcade's
opening_far:                    ; stage_opening's scene: the actors' script, until it clears scene_running
    .a8
    lda #$1F
    sta <$0E
    jsr stage_6_events
    rtl
over_far:
    .a8
    jsr stage_over
    rtl
exit_far:
    .a8
    jsr stage_players_exit
    rtl
; the end's phase: all grows white (the console's, by the scene's state: gorge.s)
ending_story_far:
    .a8
    lda #$12
    sta <$0E
    jsr stage_6_end
    rtl
ending_far:
    rtl
closing_far:                    ; awake at the river bank, the wave dying away: the console draws both
    .a8
    lda #$12
    sta <$0E
    jsr stage_6_wake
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

; the bank's picture, and its wave: the console's
stage_6_wake_show_players:
    jmp stage_end_show_players
stage_6_wake_wave:
    .a8
    rep #$20
    .a16
    lda a:$3FE2                 ; scene_wait
    xba
    dec a
    beq :+
    xba
    sta a:$3FE2
    sep #$20
    .a8
    rts
:   stz a:$3FE2
    sep #$20
    .a8
at_024601:                      ; (a button's way out)
    .a8
    stz <$72
:   rts
vector_check_skip:              ; (078153: a button leaves the scene: the console's, fight.s's scene_skipped)
    clc
    rts
at_025417:                      ; (dream_wave_grow_steps)
    rts
; the colours to white, which the console does, for as long as the arcade
stage_6_end_effect:
    .a8
    dec a:$3FE2
    bne :+
    lda #$02                    ; 0200
    sta a:$3FE2
    stz a:$3FE3
    inc a:$3FE0                 ; scene_state
    rep #$20
    .a16
    lda #$AB00
    jsr vector_queue_sound_unless_attract
    sep #$20
    .a8
:   rts
stage_6_end_finish:
    .a8
    rep #$20
    .a16
    lda a:$3FE2
    xba
    dec a
    beq :+
    xba
    sta a:$3FE2
    sep #$20
    .a8
    rts
:   stz a:$3FE2
    sep #$20
    .a8
    stz a:$3FE0
    stz a:$3FE1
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
