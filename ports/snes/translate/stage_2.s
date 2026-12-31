; stage_2.s: stage 2's part of the hand-written code (translate.py includes it after stage_2.txt's routines)

; stage_players_exit (07B136): the players walk out, by the other units' own ways in. C set: they are
.import scenery_far : far, children_far : far, players_update_far : far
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

; the phases of stage 2 (src/stages/stage_2.c) for the console's own program, in another bank: entered with 8 bits, the
; window's bank as the arcade's
opening_far:                    ; stage_opening's scene: the actors' script, until it clears scene_running
    .a8
    lda #$1F
    sta <$0E
    jsr stage_2_events
    rtl
over_far:
    .a8
    lda #$01                    ; (map_area: the deck is broken. The console draws it, park.s)
    sta <$76
    rep #$20
    .a16
    lda #$4F00
    sep #$20
    .a8
    jsr vector_queue_sound_unless_attract
    jsr stage_over
    rtl
exit_far:
    .a8
    jsr stage_players_exit
    rtl
ending_story_far:
    .a8
    lda #$1F
    sta <$0E
    jsr story_stage_2_end
    rtl
ending_far:
    .a8
    lda #$12
    sta <$0E
    jsr stage_2_end
    rtl
rank_far:
    .a8
    lda #$20
    sta <$0E
    jsr rank_update
    rtl

; vector_draw_layer_strips (0781AD): the end's pictures, which the console draws itself (fight.s, by the scene's state)
vector_draw_layer_strips:
    rts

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

; the layers' clearing and the sprite records': the console's own (fight.s)
vector_queue_job:
vector_clear_layer_b:
vector_clear_sprites:
    rts
