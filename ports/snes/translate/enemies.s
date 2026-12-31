; enemies.s: the enemies' part of the hand-written code (translate.py includes it after enemies.txt's routines)

; animate_enemy: animate_object (0793BD-0793F3) with the half of 0795E8 that steps an animation (to 0796D1), for the
; object at X, whose character (+4) has its set in animations.py. In place of the arcade's sprite list, whose address the
; step holds, ENEMY_FRAME = this console's frame, which the converter writes in the steps, and ENEMY_FRAME_BANK its
; bank. Entered with 8 bits
STEPS = ANIMATION_WINDOW - $0100      ; (animations.py's START; a bank of 64 KB)
SET = $34                       ; (JUMP and HOME_Y: not in use here)
LIST = $30
animate_enemy:
    .a8
    lda a:$0005,x
    bmi @show                   ; an animation just set
    lda a:$0006,x
    bmi @held
    and #$40
    bne @quiet
    lda a:$0000,x
    and #$10
    bne @held
    lda a:$0008,x
    beq @show
    dec a:$0008,x
@quiet:
    stz a:$0006,x
    rts
@held:
    lda a:$0008,x
    beq @show
    jsr @show
    dec a:$0008,x
    rts
@show:
    lda a:$0000,x               ; drawn: what asked for it at another size is done (079A2E). A slot freed in the same frame is
    and #$EF                    ; free only by this
    sta a:$0000,x
    stz a:$0006,x
    lda a:$0004,x
    rep #$20
    .a16
    and #$00FF
    asl a
    phx
    tax
    lda f:ANIMATION_LIST,x
    bne :+
    jmp @unknown
:   sta <LIST
    lda f:ANIMATION_SET,x
    sta <SET
    lda f:ANIMATION_BANK,x
    sta a:ENEMY_FRAME_BANK
    plx
    sep #$20
    .a8
    lda a:$0008,x
    bne :+
    inc a:$0007,x
:   lda a:$0005,x
    bpl :+
    stz a:$0008,x
    stz a:$0007,x
    and #$7F
    sta a:$0005,x
:   rep #$20
    .a16
    and #$00FF
    asl a
    adc <LIST                   ; (C is clear)
    phx
    tax
    lda f:STEPS,x
    bne :+
    jmp @unknown                ; (nor this animation of a set that is here in part)
:   xba
    plx
    clc
    adc <SET
    sta <KEEP
    lda a:$0007,x
    and #$00FF
    asl a
    asl a
    clc
    adc <KEEP
    phx
    tax
    lda f:STEPS + 2,x
    sta <KEEP_2
    lda f:STEPS,x               ; its flags, and its time high
    plx
    sta <KEEP
    sep #$20
    .a8
    lda <KEEP
    bmi @end
    lda a:$0008,x
    bne @shown
    lda <KEEP + 1
    sta a:$0008,x
    bra @shown
@end:                           ; where it goes on, and that it ended
    inc a:$0006,x
    lsr a
    lda <KEEP + 1
    bcs :+
    stz a:$0007,x
    sta a:$0005,x
    bra :++
:   sta a:$0007,x
:   rep #$20
    .a16
    lda <KEEP_2
    xba
    clc
    adc <SET
    phx
    tax
    lda f:STEPS + 2,x
    sta <KEEP_2
    lda f:STEPS,x
    plx
    sta <KEEP
    sep #$20
    .a8
    lda <KEEP + 1
    sta a:$0008,x
@shown:
    lda <KEEP
    and #$10
    beq :+
    lda a:$0006,x
    ora #$02
    sta a:$0006,x
:   rep #$20
    .a16
    lda <KEEP_2
    sta a:ENEMY_FRAME
    sep #$20
    .a8
    rts
@unknown:
    pea $95E8
    pea $0007
    jmp translated_trap         ; another set of animations

; enemies_update: what run_enemies does (07C7AC-07C7FF), without the call to bank 1A's 6009 at its start (a boss's ball)
enemies_update:
    .a8
    jsr share_out_attackers
    sep #$20
    .a8
    lda a:$3F76
    sta a:$3F80
    stz a:$3F76
    stz a:$3F83
    stz a:$3F78
    ldx #$4F80
@enemy:
    lda a:$0000,x
    cmp #$02
    bcc @next
    lda #20
    sta <$0E                    ; the window's bank: the goon's
    lda a:$0002,x
    xba
    lda a:$0001,x
    asl a
    phx
    rep #$20
    .a16
    pha
    and #$00FF                  ; (as a signed byte)
    bit #$0080
    beq :+
    ora #$FF00
:   clc
    adc #$F336
    tax
    lda a:$0000,x
    sta <$34
    pla
    plx
    ldy #$F336
    xba
    sep #$20
    .a8
    jsr through_jump
    lda a:$0042,x
    bmi :+
    inc a:$3F76
:   lda a:$0057,x
    bne @next
    inc a:$3F83
@next:
    rep #$20
    .a16
    txa
    clc
    adc #$0060
    tax
    sep #$20
    .a8
    cpx #$5280
    bcc @enemy
    rts

; for the console's own program, in another bank: entered with 8 bits
enemies_update_far:
    .a8
    jsr enemies_update
    rtl
objects_move_far:
    .a8
    jsr move_objects
    rtl
; the object at X
animate_far:
    .a8
    jsr animate_enemy
    rtl
; the rest of the arcade's frame, in its order: what the stage puts in; what the enemies throw; the stage's events
spawn_far:
    .a8
    jsr spawn_stage_objects
    rtl
children_far:
    .a8
    jsr run_child_objects
    rtl
events_far:
    .a8
    jsr run_stage_event
    rtl
