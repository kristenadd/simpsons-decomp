; own_5.s: the hand-written code of stage 5's own unit (translate.py includes it after own_5.txt's routines)

; vector_play_scene_music (0781..): the part's music, which the console plays by stage_part (sound.s)
vector_play_scene_music:
    rts

; bear_change (03CD05): he swells, and is a goon in a bear's skin. The arcade counts the frames in 002F, where no variable is
; ("DEC $002F" for "DEC #$2F,X"): what is there is 0 at first and after it, so 256 frames. Here that byte is one of the closing scene's
CHANGE_WAIT = $3FEA
bear_change:
    .a8
    dec a:CHANGE_WAIT
    beq @changed
    lda a:CHANGE_WAIT
    cmp #$11
    bne :+
    pei ($30)
    ldy #TABLE_30_7E94
    sty <$30
    jsr far_vector_spawn_child
    pla
    sta <$30
    pla
    sta <$31
:   lda a:CHANGE_WAIT
    cmp #$28 + 1
    bcs @done
    lda #$90
    sta a:$0000,x
    lda a:$000A,x
    inc a
    sta a:$000A,x
    sta a:$000B,x
@done:
    rts
@changed:
    lda #$0E
    sta a:$002E,x
    lda #$78
    sta a:$002F,x
    lda #$81
    sta a:$0004,x
    lda #$BB
    sta a:$0005,x
    jmp bear_changed
