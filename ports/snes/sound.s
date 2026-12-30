; sound.s: the console's side of the sound. The sound's processor has its own program (sound/driver.py) and the music's instruments;
; the rest, the notes, the short tunes and the effects, it is handed while the console waits for the vertical blank

.segment "RODATA"
.include "sound.inc"            ; sound/convert_sound.py's table of the commands: rows of 22 bytes

EFFECT_HALF   = 21              ; the bursts a half of its rings takes: 48 bytes each
MUSIC_HALF    = 42
EFFECT_FIRST  = 5               ; how many it has before it sounds
MUSIC_FIRST   = 25
FADE_FRAMES   = 62
MUSIC         = 4
SONG_STAGE    = $0081
SONG_BOSS     = $008F
SONG_CONTINUE = $00A1
SONG_OVER     = $0092
SOUND_SILENCE = $0000
SOUND_START   = $0054           ; the title card's,
SOUND_OPENING = $0007           ; and as it goes
; where a sound is
IDLE          = 0
RESTART       = 2               ; its ring is to start again,
FILL          = 4               ; to be filled a little,
PITCH         = 6
SOUND_ON      = 8               ; and it sounds
STREAM        = 10

.zeropage
sound_from:     .res 4
sound_kind:     .res 2
sound_burst:    .res 2
.bss
burst_code:     .res 48         ; sound_burst_rom, here so that it leaves the cartridge's ROM to the SA-1
sound_number:   .res 2          ; the next packet's (its low 5 bits)
sound_turn:     .res 2
sound_hungry:   .res 2          ; not 0: the ring has no half in hand
sound_keep:     .res 2          ; the pieces such a ring may still have before the next one's turn
sound_asked:    .res 2
sound_enough:   .res 2
sound_sent:     .res 2          ; counts what is handed over
sound_fade:     .res 2          ; not 0: the music is to fade out
music_next:     .res 2          ; the song after that, and the frames until then
music_wait:     .res 2
music_part:     .res 2          ; the song the stage is at
; by ring: the arcade's sampled effect, its FM one, the music
st_state:       .res 6
st_kind:        .res 6
st_left:        .res 6          ; the pieces of 48 bytes
st_at:          .res 6
st_bank:        .res 6
st_again:       .res 6
st_again_bank:  .res 6
st_turn:        .res 6
st_pitch:       .res 6
st_volume:      .res 6
st_time:        .res 6          ; the frames it lasts, and its priority until then
st_priority:    .res 6
st_half:        .res 6          ; those left of the half,
st_sent:        .res 6          ; the halves handed over
st_first:       .res 6

.code
; the driver and the instruments, once: into a processor that has just been reset
sound_boot:
    .a16
    BYTE_A
    ldx #$BBAA
:   cpx $2140
    bne :-
    ldx #SOUND_DRIVER_AT
    stx $2142
    lda #$01
    sta $2141
    lda #$CC
    sta $2140
:   cmp $2140
    bne :-
    ldx #$0000
@byte:
    lda f:SOUND_IMAGE,x
    sta $2141
    txa
    sta $2140
:   cmp $2140
    bne :-
    inx
    cpx #SOUND_DRIVER_BYTES
    bne @byte
    stz $2141
    ldy #SOUND_DRIVER_AT
    sty $2142
    txa
    inc
    inc
    ora #$01
    sta $2140
:   cmp $2140
    bne :-
    pha
    lda #$5A
:   cmp $2141
    bne :-
    pla
    inc
    sta sound_number
    stz sound_number + 1
    WORD_A
    ldx #((BURST_BYTES + 1) & $FFFE) - 2
:   lda f:burst_rom,x
    sta burst_code,x
    dex
    dex
    bpl :-
    stz sound_turn
    lda #$0003
    sta sound_keep
    stz sound_fade
    stz music_next
    stz music_part
    ldx #4
:   stz st_state,x
    stz st_left,x
    stz st_priority,x
    stz st_time,x
    dex
    dex
    bpl :-
    ldy #SOUND_SAMPLES_AT
    lda #$0000
    jsr sound_command
    ; the instruments: all at once
    lda #.loword(SOUND_IMAGE)
    sta sound_from
    lda #.loword(^SOUND_IMAGE)
    sta sound_from + 2
    stz sound_kind
    lda #(SOUND_IMAGE_BYTES - SOUND_DRIVER_BYTES) / 48
    sta st_left
    ldy #SOUND_DRIVER_BYTES
:   jsr sound_piece
    dec st_left
    bne :-
    rts

; 48 bytes from [sound_from],Y on, as sound_kind says (bits 5-7)
sound_piece:
    .a16
    lda sound_number
    and #$001F
    ora sound_kind
    sta sound_number
    lda #16
    sta sound_burst
    jmp burst_code
burst_rom:
    .a16
    lda [sound_from],y
    sta $2141
    iny
    iny
    BYTE_A
    lda [sound_from],y
    sta $2143
    iny
    lda sound_number
    sta $2140
:   cmp $2140
    bne :-
    inc
    sta sound_number
    WORD_A
    dec sound_burst
    bne burst_rom
    rts
BURST_BYTES = * - burst_rom
.assert BURST_BYTES <= 48, error, "burst_code"

; the driver's command A, with Y in its other two bytes
sound_command:
    .a16
    sty $2142
    BYTE_A
    sta $2141
    lda sound_number
    and #$1F
    ora #$20
    sta $2140
:   cmp $2140
    bne :-
    inc
    sta sound_number
    WORD_A
    rts

; some packets of what sounds, to the ring that is next; it takes a millisecond at most
sound_pump:
    .a16
    lda sound_fade
    beq :+
    stz sound_fade
    lda #$0006
    jmp sound_command
:   stz sound_hungry
    ldx sound_turn
    ldy st_state,x
    bne @ring
@others:
    ; the next one's turn
    lda #$0003
    sta sound_keep
    ldx sound_turn
    dex
    dex
    bpl :+
    ldx #MUSIC
:   stx sound_turn
    rts
@ring:
    cpy #STREAM
    beq @stream
    cpy #FILL
    bne :+
    jmp @fill
:    cpy #RESTART
    beq @restart
    cpy #PITCH
    beq @pitch
    ; it sounds: its ring and its volume
    lda #STREAM
    sta st_state,x
    lda st_volume,x
    xba
    sta sound_asked
    txa
    lsr
    ora sound_asked
    tay
    lda #$0005
    jsr sound_command
    bra @others
@pitch:
    lda #SOUND_ON
    sta st_state,x
    ldy st_pitch,x
    lda #$0004
    jmp sound_command           ; (and no other's turn before it sounds)
@restart:
    lda #FILL
    sta st_state,x
    ldy st_kind,x
    lda @again,x
    cpx #MUSIC
    bne :+
    cpy #$0002
    bcs :+
    pha                         ; notes: nothing else is to be done for them
    lda #STREAM
    sta st_state,x
    pla
:   jsr sound_command
    bra @others
@again:
    .word 2, 3, 1
@stream:
    ; has the ring room?
    txy
    txa
    lsr
    tax
    lda f:@ports,x
    and #$00FF
    tax
    lda $2100,x
    tyx
    and #$00FF
    sta sound_asked
    lda st_sent,x
    sec
    sbc sound_asked
    and #$00FF
    bne :+
    inc sound_hungry
    bra @fill
:   cmp #$0002
    bcc @fill
    bit #$0080
    bne :+
    jmp @others
    ; the ring ran dry (the console was late): on with the half that comes next in it
:   lda sound_asked
    eor st_sent,x
    and #$0001
    clc
    adc sound_asked
    sta st_sent,x
@fill:
    lda st_left,x
    bne :+
    jmp @ended
:    lda st_bank,x
    sta sound_from + 2
    stz sound_from
    lda @kinds,x
    sta sound_kind
    ldy st_at,x
    jsr sound_piece
    inc sound_sent
    cpy #$FFF0
    bne :+
    ldy #$0000
    inc st_bank,x
:   tya
    sta st_at,x
    dec st_left,x
    bne :+
    lda st_turn,x               ; from its loop on
    beq :+
    sta st_left,x
    lda st_again,x
    sta st_at,x
    lda st_again_bank,x
    sta st_bank,x
:   dec st_half,x
    bne :+
    inc st_sent,x
    lda @halves,x
    sta st_half,x
:   lda st_state,x
    cmp #FILL
    bne @done
    dec st_first,x
    beq @enough
    lda st_left,x
    bne @done
@enough:
    lda #PITCH
    sta st_state,x
    rts
@done:
    lda sound_hungry
    beq :+
    dec sound_keep
    beq :+
    rts
:   jmp @others
@ended:
    lda #IDLE
    sta st_state,x
    jmp @others
@ports:
    .byte $42, $43, $41
@kinds:
    .word $40, $60, $80
@halves:
    .word EFFECT_HALF, EFFECT_HALF, MUSIC_HALF

; until the SA-1 has done its job, some of the sound: then, or when there is none to do, the wait that leaves it the ROM
wait_and_sound:
    .a16
    lda sound_sent
    clc
    adc #3
    sta sound_enough
@again:                         ; (each ring's turn once with nothing to do, and three pieces at most)
    ldy #3
@look:
    lda SA1_JOB
    beq @there
    lda sound_sent
    pha
    phy
    jsr sound_pump
    ply
    pla
    cmp sound_sent
    beq :+
    lda sound_sent
    cmp sound_enough
    bne @again
    jmp wait_code
:    dey
    bne @look
    jmp wait_code
@there:
    rts

; a sound command of the arcade's: A, its number in the low byte, which of a group's in the high one
play_sound:
    .a16
    sta sound_asked
    cmp #SOUND_SILENCE
    bne :+
    sta music_next
    sta st_kind + MUSIC
    sta st_left + MUSIC
    sta st_turn + MUSIC
    lda #RESTART
    sta st_state + MUSIC
    rts
:   and #$00FF
    cmp #$003F
    beq @group
    tax
    lda f:sound_by_command,x
    bra @found_row
@group:
    lda sound_asked
    xba
    and #$003F
    tax
    lda f:sound_by_which,x
@found_row:
    and #$00FF
    bne :+
    rts                         ; not one of the stage's
:   dec                         ; 22 bytes a row
    asl
    sta sound_asked
    asl
    pha
    adc sound_asked
    sta sound_asked
    pla
    asl
    asl
    adc sound_asked
    tax
@found:
    lda f:sound_table + 2,x
    and #$00FF
    cmp #$0002
    bcs @music
.ifdef TUNE
    rts                         ; the music alone
.endif
    ; an effect: over the one that sounds, if that is not more important
    asl
    tay
    lda f:sound_table + 3,x
    and #$00FF
    cmp st_priority,y
    bcc @no
    sta st_priority,y
    lda #EFFECT_FIRST
    sta st_first,y
    lda #EFFECT_HALF
    bra @start
@music:
    ldy attract_on              ; (the attract's game has its effects alone, as the arcade's)
    bne @no
    ldy #MUSIC
    dec                         ; 1 notes, 2 samples
    sta st_kind,y
    lda #$0000
    sta music_next
    sta sound_fade
    lda #MUSIC_FIRST
    sta st_first,y
    lda #MUSIC_HALF
@start:
    sta st_half,y
    lda f:sound_table + 4,x
    sta st_left,y
    lda f:sound_table + 6,x
    sta st_at,y
    lda f:sound_table + 8,x
    sta st_bank,y
    lda f:sound_table + 10,x
    sta st_again,y
    lda f:sound_table + 12,x
    sta st_again_bank,y
    lda f:sound_table + 14,x
    sta st_turn,y
    lda f:sound_table + 16,x
    sta st_pitch,y
    lda f:sound_table + 18,x
    sta st_volume,y
    lda f:sound_table + 20,x
    clc
    adc #6
    sta st_time,y
    lda #$0000
    sta st_sent,y
    lda #RESTART
    sta st_state,y
@no:
    rts

; a frame of the sound: the arcade's commands of it (they are read once), what has ended, the song after a fade
sound_frame:
    .a16
    ldx #$0002
:   lda st_time,x
    beq :+
    dec st_time,x
    bne :+
    stz st_priority,x
    lda #RESTART                ; it is over: its ring is still, whatever the driver may have missed
    sta st_state,x
    stz st_left,x
:   dex
    dex
    bpl :--
    lda music_next
    beq :+
    dec music_wait
    bne :+
    lda music_next
    jsr play_sound
:   rts

; the commands of the arcade's frame, and the stage's song: the street's, the boss's, or the one that waits for a player to go on
street_sound:
    .a16
    ldy #$0000
:   cpy sound_count
    bcs :+
    phy
    lda sound_commands,y
    jsr play_sound
    ply
    iny
    iny
    bra :-
:   stz sound_count
    ldx #SONG_STAGE
    lda stage_part
    beq :+
    ldx #SONG_BOSS
:   lda stage_phase
    cmp #PHASE_PLAY
    bne :+
    lda seat_state
    beq :+
    lda seat_state + 2
    beq :+
    ldx #SONG_CONTINUE
:   cpx music_part
    beq @same
    lda music_part
    stx music_part
    cmp #SONG_STAGE
    bne @now
    cpx #SONG_BOSS
    bne @now
    stx music_next              ; the boss's comes when the street's has faded out
    lda #FADE_FRAMES
    sta music_wait
    inc sound_fade
    bra @same
@now:
    txa
    jsr play_sound
@same:
    jmp sound_frame
