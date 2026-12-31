; own_3.s: the hand-written code of stage 3's own unit (translate.py includes it after own_3.txt's routines)

; for the console's own program, in another bank: the cemetery's scroll (stage_scroll), entered with 8 bits
scroll_far:
    .a8
    lda #$13
    sta <$0E
    jsr cemetery_scroll_update
    sep #$20
    rtl
; vector_play_scene_music (0781..): the part's music, which the console plays by stage_part (sound.s)
vector_play_scene_music:
; the arcade's camera, which is the console's own (main.s): what the scroll's steps would do to it
camera_update:
    rts
