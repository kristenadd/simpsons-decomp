; stage_3.s: stage 3's part of the hand-written code (translate.py includes it after stage_3.txt's routines)
;
; Its two scenes are the arcade's steps 6, the forest, and 7, the cemetery. The arcade numbers their phases each its own
; way; here both have stage 1's (fight.s), which nothing of the arcade's code but these looks at.
STEP = $03                      ; game_step
CEMETERY = 7
CUE = $81                       ; stage_cue,
CUE_TIMER = $82                 ; and its timer: from the flash until its picture goes; 80 then, for the time after it
BOSS_BEATEN = $7D
SCRIPT = $30                    ; the arcade's Y (translate.py's HOME_Y)
PLAYERS_STOP = $3F4B

; stage_players_exit (07B136): the players walk out, by the other units' own ways in. C set: they are
.import scenery_far : far, children_far : far, players_update_far : far, events_far : far, collisions_far : far
.import PALETTE_EFFECT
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

; the phases of stage 3 (src/stages/stage_3.c) for the console's own program, in another bank: entered with 8 bits, the
; window's bank as the arcade's
opening_far:                    ; stage_opening's scene: the actors' script, until it clears scene_running
    .a8
    lda #$1F
    sta <$0E
    lda <STEP
    cmp #CEMETERY
    beq :+
    jsr stage_3_forest_events
    rtl
:   jsr stage_3_cemetery_events
    rtl

; after the play's frame: the forest's end, from the cue on (stage_3_forest_play, stage_3_forest_cleared)
play_end_far:
    .a8
    lda <STEP
    cmp #CEMETERY
    beq @done
    lda <CUE_TIMER
    bne @after
    lda <CUE
    beq @done
    lda #$08
    sta <CUE_TIMER
    lda #WHITE_FLASH
    sta a:PALETTE_EFFECT
    jsr clear_list_1_objects
    sep #$20
    .a8
@done:
    rtl
@after:
    bmi @beaten
    dec <CUE_TIMER
    bne @beaten
    lda #$80
    sta <CUE_TIMER
    stz <CUE
@beaten:
    lda <BOSS_BEATEN
    beq @done
    lda #$01
    sta a:PLAYERS_STOP
    inc <$04
    rtl
WHITE_FLASH = $E8               ; (what fight.s shows it by: no effect of the arcade's has this number)

over_far:
    .a8
    lda <STEP
    cmp #CEMETERY
    beq :+
    rep #$20
    .a16
    lda #$9400
    sep #$20
    .a8
    jsr vector_queue_sound_unless_attract
    jsr clear_enemy_objects
    sep #$20
    .a8
    inc <$04
    rtl
:   jsr stage_over
    rtl
exit_far:
    .a8
    jsr stage_players_exit
    lda <STEP
    cmp #CEMETERY
    beq :+
    jsl collisions_far
:   rtl

; the end's phase, less its lists of objects: what clears scene_running
ending_story_far:
    .a8
    lda <STEP
    cmp #CEMETERY
    beq :+
    jsl events_far
    rtl
:   lda #$1F
    sta <$0E
    jsr story_stage_3_end
    rtl
ending_far:
    .a8
    lda <STEP
    cmp #CEMETERY
    beq :+
    jsl collisions_far
:   rtl
rank_far:
    .a8
    lda #$20
    sta <$0E
    jsr rank_update
    rtl

; the layers' clearing and the sprite records': the console's own (fight.s)
vector_queue_job:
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
