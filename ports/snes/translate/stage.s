; stage.s: the stage's part of the hand-written code (translate.py includes it after stage.txt's routines)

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

; the phases of stage 1 (src/stages/stage_1.c) for the console's own program, in another bank: entered with 8 bits, the
; window's bank as the arcade's
opening_far:                    ; stage_opening's scene: the actors' script, until it clears scene_running
    .a8
    lda #$1F
    sta <$0E
    jsr stage_1_events
    rtl
over_far:
    .a8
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
    jsr story_stage_1_end
    rtl
ending_far:
    .a8
    lda #$12
    sta <$0E
    jsr stage_1_end
    rtl
rank_far:
    .a8
    lda #$20
    sta <$0E
    jsr rank_update
    rtl
