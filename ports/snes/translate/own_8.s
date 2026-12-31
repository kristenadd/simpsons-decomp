; own_8.s: the hand-written code of stage 8's own unit (translate.py includes it after own_8.txt's routines)
WALL_BROKEN = $3FCE             ; not 0 once the robot has come through the wall: for the console, which takes it out of the front layer

; stage_8_boss_phase_2 (03A441): he runs around, one way or the other by the random number, the other if there is no floor
stage_8_boss_phase_2:
    .a8
    lda #$0D
    jsr stage_8_boss_start_state
    stz a:$0014,x
    stz a:$0015,x
    rep #$20
    .a16
    lda <$57
    and #$00FF
    bit #$0080
    beq :+
    ora #$FF00
:   clc
    adc #TABLE_29_7AAD
    sta <$30
    sep #$20
    .a8
    lda (<$30)
    bit <$58
    bpl :+
    eor #$FF
    inc a
:   pha
    jsr far_vector_floor_ahead
    xba
    ora #$00
    bmi :+
    pla
    bra :++
:   pla
    eor #$FF
    inc a
:   sta a:$000F,x
    xba                         ; (the speed's low byte is what floor_ahead left)
    sta a:$0010,x
    xba
    sta a:$0036,x
    lda #$80
    sta a:$0034,x
    jmp stage_8_boss_run_around

; burns_robot_aim_at_target (03B2A6): the way to its target's side, the one that has floor
burns_robot_aim_at_target:
    .a8
    rep #$20
    .a16
    lda a:$002B,x
    xba
    tay
    lda a:$000C,x
    xba
    eor #$8000
    sta <$2E
    lda a:$000C,y
    xba
    eor #$8000
    cmp <$2E
    sep #$20
    .a8
    lda #$40
    bcc :+
    lda #$C0
:   phx
    pha
    tyx
    xba
    lda #$00
    jsr vector_floor_at_offset
    xba
    ora #$00
    bpl :+
    lda 1,s
    eor #$FF
    inc a
    sta 1,s
:   pla
    plx
    jsr far_vector_direction_to_offset
    xba
    sta a:$002D,x
    xba
    jsr far_vector_direction_to
    xba
    sta a:$002E,x
    rts

; burns_breakout_break_wall (03B5EC): the arcade empties 32 x 16 of the front layer's cells
burns_breakout_break_wall:
    .a8
    rep #$20
    .a16
    lda a:$0028,x
    xba
    tay
    sep #$20
    .a8
    lda a:$0006,y
    and #$02
    beq @done
    rep #$20
    .a16
    lda a:$0011,y
    xba
    sec
    sbc #$0010
    xba
    sta a:$0011,y
    lda #$4F00
    sep #$20
    .a8
    jsr far_vector_queue_sound
    lda #$04
    sta a:$0000,x
    sta a:WALL_BROKEN
    inc a:$0002,x
@done:
    rts

; stage_8_boss_reel (03A6F3): down after a hit. The arcade compares its hits with the text layer's RAM, by a slip that has
; an address for the table: with 0 there, so that in the second phase every fall leaves it safe for a while
stage_8_boss_reel:
    .a8
    jsr stage_8_boss_move
    lda a:$0006,x
    lsr a
    bcc at_03A72C
    lda #$C0
    sta a:$0000,x
    lda a:$002D,x
    cmp #$01
    bne :+
    stz a:$0033,x
    rep #$20
    .a16
    lda <$57
    and #$00FF
    clc
    adc #TABLE_29_7AB5
    sta <$30
    sep #$20
    .a8
    lda (<$30)
    sta a:$0032,x
    jsr stage_8_boss_make_invulnerable
:   jmp stage_8_boss_resume
at_03A72C:                      ; (stage_8_boss_fall_down leaves here too)
    .a8
    rts
