; own_7.s: the hand-written code of stage 7's own unit (translate.py includes it after own_7.txt's routines)

; vector_play_scene_music (0781..): the part's music, which the console plays by stage_part (sound.s)
vector_play_scene_music:
    rts
; what no other unit has of the scroll (stage_7_scroll): the music of the stage's second part. For the console's own program, in
; another bank, entered with 8 bits
SCROLL_STEP = $AB
scroll_far:
    .a8
    lda <SCROLL_STEP
    bne :+
    jsr stage_7_next_part
    sep #$20
:   rtl

; stage_7_boss_blink_out (022A5B): he blinks, and after C0 frames the stage is over
stage_7_boss_blink_out:
    .a8
    lda <$16                    ; the frames' count: shown in every second
    lsr
    lda a:$0000,x
    and #$7F
    bcc :+
    ora #$80
:   sta a:$0000,x
    inc a:$0029,x
    lda a:$0029,x
    cmp #$C0
    bne @done
    phx
    rep #$20
    .a16
    lda #$9600
    jsr far_vector_queue_sound
    sep #$20
    .a8
    plx
    lda a:$0027,x
    ora #$81
    sta a:$0027,x
    stz a:$0000,x
    lda #$01
    sta <$7D
    inc <$04
    sta <$05
    stz <$06
@done:
    rts

; robot_shock_92_sparks, robot_shock_91_sparks, robot_advance_shock_sparks (032CE7, 032D25, 032CA5): the sparks of the frame an animation has come to. The arcade takes a
; record's address past 8000 for none, and here they are all past it: none is FFFF
robot_shock_92_sparks:
    .a8
    ldy #TABLE_25_7C3C
    bra robot_sparks
robot_advance_shock_sparks:
    ldy #TABLE_25_7C16
    bra robot_sparks
robot_shock_91_sparks:
    ldy #TABLE_25_7C76
robot_sparks:
    lda a:$0006,x
    bit #$02
    beq @over
    phy
    lda a:$0007,x
    cmp #$06
    beq :+
    cmp #$0E                    ; (the longest's second)
    bne :++
:
    rep #$20
    .a16
    lda #$2300
    sep #$20
    .a8
    jsr far_vector_queue_sound
:   ply
    rep #$20
    .a16
    sty <$30
    lda a:$0007,x
    and #$00FF
    asl a
    adc <$30
    sta <$2A
    lda (<$2A)
    xba
    cmp #$FFFF
    beq :+
    sta <$30
    sep #$20
    .a8
    jsr far_vector_spawn_child
:   sep #$20
    .a8
@over:
    lda a:$0006,x
    lsr a
    bcc :+
    inc a:$0029,x
:   rts
