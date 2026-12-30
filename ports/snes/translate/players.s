; players.s: the players' part of the hand-written code (translate.py includes it after players.txt's routines)

; players_update_second_sprites (03E03F, 03EA46-03EAB2): the marks, the hit sparks and what else a player shows apart from
; itself. The second half, a stage's end's, is not translated
players_update_second_sprites:
    .a8
    ldy #$4A40
    jsr player_second_sprite_run
    sep #$20
    ldy #$4B00
    jsr player_second_sprite_run
    sep #$20
    ldy #$4BC0
    jsr player_second_sprite_run
    sep #$20
    ldy #$4C80
    jsr player_second_sprite_run
    sep #$20
    .a8
    lda a:$3F4D
    bmi @playing
    cmp #$02
    bcc @playing
    pea $EA66
    pea $0003
    jmp translated_trap
@playing:
    rep #$20
    .a16
    lda <$E6
    beq @done
    bit #$0080                  ; (its high byte's sign)
    bne :+
    lda #$0002
    bra :++
:   lda #$00FE
:   sta <$E6
@done:
    sep #$20
    .a8
    rts

; for the console's own program, in another bank: entered with 8 bits
players_update_far:
    .a8
    lda #$1C
    sta <$0E                    ; the window's bank, as the arcade's
    jsr player_run_all
    rtl
collisions_far:
    .a8
    jsr check_collisions
    rtl
second_sprites_far:
    .a8
    lda #$1F
    sta <$0E
    jsr players_update_second_sprites
    rtl
