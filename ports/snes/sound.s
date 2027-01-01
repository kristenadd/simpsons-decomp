; sound.s: the console's side of the sound. The sound's processor has its own program (sound/driver.py) and the music's instruments;
; the rest, the notes, the short tunes and the effects, it is handed while the console waits for the vertical blank

.segment "RODATA"
.include "sound_places.inc"
.if LATER
; the scenes' sets: each its image, and its two indices with their table, which is copied to the console's RAM at its start
.include "sound_sets.inc"         ; (build.py's)
sound_by_command = $7E4000
sound_by_which = sound_by_command + 256
sound_table   = sound_by_which + 64
SOUND_SET_BYTES = 320 + 22 * 144        ; (as many rows as a set can have)
.else
.include "sound.inc"            ; sound/convert_sound.py's table of the commands: rows of 22 bytes
.endif

EFFECT_HALF   = 21              ; the bursts a half of its rings takes: 48 bytes each
MUSIC_HALF    = 42
EFFECT_FIRST  = 5               ; how many it has before it sounds
MUSIC_FIRST   = 25
NOTES_ENOUGH  = 16              ; of a song that begins: no song plays more than one in two frames
FADE_FRAMES   = 62
MUSIC         = 4
.if STAGE = 2
SONG_STAGE    = $0082
SONG_BOSS     = $008D
.elseif STAGE = 1
SONG_STAGE    = $0081
SONG_BOSS     = $008F
.endif
SOUND_HUM     = $0034           ; the power plant's hall (3403)
.ifdef MSU1
; the optional cartridge's music, the arcade's own from files beside it (build.py --msu1, msu.py): the MSU-1's
MSU_STATUS    = $2000           ; 40: it looks for the track, 08: there is none
MSU_ID        = $2002           ; "S-MSU1"
MSU_TRACK     = $2004
MSU_VOLUME    = $2006
MSU_CONTROL   = $2007           ; 1 play, 2 again and again
.endif
SONG_CONTINUE = $00A1
SONG_OVER     = $0092
SOUND_SILENCE = $0000
SOUND_START   = $0054           ; the title card's,
SOUND_OPENING = $0007           ; and as it goes
; where a sound is
notes_window  = $7E2200         ; the last NOTES_WINDOW bytes of a song
IDLE          = 0
RESTART       = 2               ; its ring is to start again,
FILL          = 4               ; to be filled a little,
PITCH         = 6
SOUND_ON      = 8               ; and it sounds
STREAM        = 10

.zeropage
sound_from:     .res 4
.if LATER
sound_bytes:    .res 2
.endif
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
; a song's notes, which are packed (sound/notes.c)
notes_flags:    .res 2          ; the flags still to come, with a bit past them
notes_left:     .res 2          ; what is copied from the window: the bytes to come, and where
notes_from:     .res 2
notes_put:      .res 2          ; the window's next place
notes_made:     .res 2          ; the bytes of the next piece that are there,
notes_until:    .res 2          ; and how many there are to be
notes_later:    .res 2          ; not 0: they can wait
notes_piece:    .res 48
notes_turn:     .res 2
.ifdef LATE_SONG
late_left:      .res 2          ; the pieces of the instruments that take others' place: to come,
late_at:        .res 2
late_bank:      .res 2
late_time:      .res 2          ; the frames until they do, + 1; 0 not asked for yet
.endif
sound_fade:     .res 2          ; not 0: the music is to fade out
.ifdef MSU1
msu_here:       .res 2          ; not 0: there is an MSU-1
msu_asked:      .res 2          ; the command that is to be played
msu_asked_by:   .res 2          ; the track's
msu_wait:       .res 2          ; not 0: how it is to play once its track is found
msu_missing:    .res 2          ; the last command that has no file: the console's own music plays it
msu_fade:       .res 2          ; the frames until it is silent
.endif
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
.if STAGE = 1
name_asked:     .res 2          ; the sound asked for is a name on the select screen
.endif
st_half:        .res 6          ; those left of the half,
st_sent:        .res 6          ; the halves handed over
st_first:       .res 6

.code
; the driver and the instruments, once: into a processor that has just been reset
sound_boot:
    .a16
    ; what it gets, to the console's RAM (build.py's IMAGE_TO), where nothing is yet
    lda #IMAGE_GROUP
.if LATER
    clc
    adc scene_number
.endif
    jsr unpack_group
    lda #.loword(SOUND_IMAGE)
    sta sound_from
    lda #^SOUND_IMAGE
    sta sound_from + 2
.if LATER
    ; the scene's
    lda scene_number
    asl
    tax
    asl
    tay
    lda f:sound_image_bytes,x
    sta sound_bytes
    lda f:sound_sets,x
    pha
    tyx
    plx
    phb
    ldy #.loword(sound_by_command)
    lda #SOUND_SET_BYTES - 1
    mvn #^sound_sets, #^sound_by_command
    plb
.endif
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
.if LATER
    ldy #$0000
@byte:
    lda [sound_from],y
    sta $2141
    tya
    sta $2140
:   cmp $2140
    bne :-
    iny
    cpy #SOUND_DRIVER_BYTES
    bne @byte
    tyx
.else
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
.endif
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
    stz notes_turn
    lda #$0003
    sta sound_keep
    stz sound_fade
    stz music_next
    stz music_part
.ifdef MSU1
    jsr msu_begin
.endif
.ifdef LATE_SONG
    stz late_left
    stz late_time
.endif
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
    stz sound_kind
.if LATER
    lda sound_bytes
    sec
    sbc #SOUND_DRIVER_BYTES
    sta f:$004204
    BYTE_A
    lda #48
    sta f:$004206
    WORD_A
    nop                         ; (the division takes 16 cycles)
    nop
    nop
    nop
    nop
    nop
    nop
    nop
    lda f:$004214
    beq @no_songs               ; (a scene without a song: it has no instruments)
.else
    lda #(SOUND_IMAGE_BYTES - SOUND_DRIVER_BYTES) / 48
.endif
    sta st_left
    ldy #SOUND_DRIVER_BYTES
:   jsr sound_piece
    dec st_left
    bne :-
@no_songs:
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

; the sound's processor to its own loader again, without a sound: another stage's program begins with sound_boot
sound_leave:
    .a16
.ifdef MSU1
    jsr msu_stop
.endif
    BYTE_A
    lda #$07
    sta $2141
    lda sound_number
    and #$1F
    ora #$20
    sta $2140
    WORD_A
    rts

; some packets of what sounds, to the ring that is next; it takes a millisecond at most
sound_pump:
    .a16
.ifdef LATE_SONG
    lda late_left
    bne :+
@rings:
    jmp ring_pump
:   lda late_time
    cmp #$0001
    bne @rings
    lda sound_sent
    pha
    jsr ring_pump
    pla
    cmp sound_sent
    beq late_piece              ; (the rings need nothing)
    rts
; a piece of the instruments that come while a song plays
late_piece:
    lda late_left
    cmp #LATE_PIECES
    bne :+
    ldy #LATE_TABLES_AT
    bra @place
:   cmp #LATE_PIECES - 11
    bne :+
    ldy #LATE_SAMPLES_AT
@place:
    lda #$0000
    jsr sound_command
:   lda late_bank
    sta sound_from + 2
    stz sound_from
    stz sound_kind
    ldy late_at
    jsr sound_piece
    cpy #$FFF0
    bne :+
    ldy #$0000
    inc late_bank
:   sty late_at
    inc sound_sent
    dec late_left
    rts
; the scene's last song is about to begin: all that is still to come, at once
late_rest:
    lda late_left
    bne :+
    lda late_time
    bne @done
    jsr late_begin
:   jsr late_piece
    lda late_left
    bne :-
@done:
    rts
late_begin:
    lda #.loword(LATE_SOUND)
    sta late_at
    lda #^LATE_SOUND
    sta late_bank
    lda #LATE_PIECES
    sta late_left
    lda #LATE_WAIT
    sta late_time
    rts
LATE_WAIT = 240
ring_pump:
.endif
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
    ; a song that has just begun is not as hungry as it looks: with NOTES_ENOUGH pieces it can wait for the effects, every other time
    cpx #MUSIC
    bne @hungry
    lda st_kind + MUSIC
    cmp #$0001
    bne @hungry
    lda st_sent + MUSIC
    bne @hungry
    lda st_half + MUSIC
    cmp #MUSIC_HALF - NOTES_ENOUGH + 1
    bcs @hungry
    lda st_state
    ora st_state + 2
    beq @hungry
    lda notes_turn
    eor #$0001
    sta notes_turn
    beq @fill
    jmp @others
@hungry:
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
:   cpx #MUSIC
    bne :+
    lda st_kind + MUSIC
    cmp #$0001
    bne :+
    lda notes_later             ; (the game's work goes on, and there is a half in hand: when that is done)
    beq @notes
    lda sound_hungry
    bne @notes
    lda notes_made
    cmp #48
    beq @notes
    jmp @others
@notes:
    lda #48                     ; (what notes_ahead has left)
    jsr notes_unpack
    stz notes_made
    lda #$0080
    sta sound_kind
    stz sound_from
    stz sound_from + 2
    ldy #notes_piece
    jsr sound_piece
    ldx #MUSIC
    inc sound_sent
    bra @sent
:   lda st_bank,x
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
@sent:
    dec st_left,x
    bne :+
    lda st_turn,x               ; from its loop on
    beq :+
    sta st_left,x
    lda st_again,x
    sta st_at,x
    lda st_again_bank,x
    sta st_bank,x
    cpx #MUSIC
    bne :+
    lda #$0001
    sta notes_flags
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

; some more of the song's next piece, in the time a frame leaves: all 48 bytes at once take a sixth of one
NOTES_STEP = 6
notes_ahead:
    .a16
    .i16
    lda st_kind + MUSIC
    cmp #$0001
    bne :+
    lda st_left + MUSIC
    beq :+
    lda notes_made
    cmp #48
    bcs :+
    adc #NOTES_STEP
    bra notes_unpack
:   rts

; the song's next 48 bytes of notes, to notes_piece: until there are A
.macro NOTES_BYTE
    lda [sound_from],y
    iny
    cpy #$FFF0                  ; (a bank's sounds end there)
    bne :+
    ldy #$0000
    inc sound_from + 2
:
.endmacro
notes_unpack:
    .a16
    .i16
    cmp notes_made
    bne :+
    rts
:   sta notes_until
    lda st_bank + MUSIC
    sta sound_from + 2
    stz sound_from
    ldy st_at + MUSIC
@byte:
    .a16
    ldx notes_left
    beq :+
    jmp @copy
:    lsr notes_flags
    bne @flag
    BYTE_A
    NOTES_BYTE
    sta notes_flags
    WORD_A
    lda notes_flags
    and #$00FF
    ora #$0100
    lsr
    sta notes_flags
@flag:
    bcc @match
    BYTE_A
    NOTES_BYTE
    bra @put
@match:
    BYTE_A
    NOTES_BYTE
    sta notes_from
    NOTES_BYTE
    sta notes_from + 1
    WORD_A
    lda notes_from
    xba
    lsr
    lsr
    lsr
    lsr
    and #$000F
    clc
    adc #$0003
    sta notes_left
    lda notes_from
    and #$0FFF
    eor #$FFFF
    sec
    adc notes_put
    bpl :+
    clc
    adc #NOTES_WINDOW
:   sta notes_from
@copy:
    dec notes_left
    ldx notes_from
    BYTE_A
    lda f:notes_window,x
    inx
    cpx #NOTES_WINDOW
    bne :+
    ldx #$0000
:   stx notes_from
@put:
    ldx notes_put
    sta f:notes_window,x
    inx
    cpx #NOTES_WINDOW
    bne :+
    ldx #$0000
:   stx notes_put
    ldx notes_made
    sta notes_piece,x
    WORD_A
    inx
    stx notes_made
    cpx notes_until
    beq :+
    jmp @byte
:   tya
    sta st_at + MUSIC
    lda sound_from + 2
    sta st_bank + MUSIC
    rts

; until the SA-1 has done its job, some of the sound: then, or when there is none to do, the wait that leaves it the ROM
wait_and_sound:
    .a16
    inc notes_later
    jsr @wait
    stz notes_later
    rts
@wait:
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

.if STAGE = 5
; the sound that goes on and on, at the level A (convert_sound.py's held_volumes)
HELD_ROAR = 8                   ; the first of the gorge's
hold_level:
    .a16
    asl
    tax
    lda f:held_volumes,x
    tay
    lda #$0008
    jmp sound_command
.endif

; a sound command of the arcade's: A, its number in the low byte, which of a group's in the high one
play_sound:
    .a16
    sta sound_asked
.ifdef MSU1
    and #$00FF
    sta msu_asked
    lda sound_asked
.endif
    cmp #SOUND_SILENCE
    bne :+
.ifdef MSU1
    jsr msu_stop
    lda #SOUND_SILENCE
.endif
    sta music_next
    sta st_kind + MUSIC
    sta st_left + MUSIC
    sta st_turn + MUSIC
    lda #RESTART
    sta st_state + MUSIC
    rts
:   and #$00FF
.if STAGE = 5
    cmp #$007F
    beq @held
    cmp #$007E
    beq @roar
.endif
    cmp #$003F
    beq @group
    tax
    lda f:sound_by_command,x
    bra @found_row
.if STAGE = 5
    ; the waterfall, which goes on under all: how near it is
@held:
    lda sound_asked
    xba
    and #$0007
    jmp hold_level
@roar:                          ; (the gorge's: gorge.s lets it die away)
    lda #HELD_ROAR
    jmp hold_level
.endif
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
.if STAGE = 1
    ; the select screen's names: both can be heard at once, as the arcade's
    lda name_asked
    beq :+
    stz name_asked
    lda st_time,y
    beq :+
    ldy #$0002
    lda #$0000
    sta st_priority,y
:
.endif
    lda f:sound_table + 3,x
    and #$00FF
    cmp st_priority,y
    bcs :+
    rts
:   sta st_priority,y
    lda #EFFECT_FIRST
    sta st_first,y
    lda #EFFECT_HALF
    bra @start
@music:
    ldy attract_on              ; (the attract's game has its effects alone, as the arcade's)
.ifdef MSU1
    bne @msu
.else
    bne @no
.endif
    ldy #MUSIC
    dec                         ; 1 notes, 2 samples
.ifdef MSU1
    jsr msu_play
    bcc :+
@msu:
    rts
:   jsr msu_stop
    lda f:sound_table + 2,x
    and #$00FF
    dec
    ldy #MUSIC
.endif
    sta st_kind,y
    lda #$0001
    sta notes_flags
    dec a
    sta notes_left
    sta notes_put
    sta notes_made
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

.ifdef MSU1
; is there one?
msu_begin:
    .a16
    stz msu_here
    lda MSU_ID
    cmp #$2D53                  ; S-
    bne :+
    lda MSU_ID + 2
    cmp #$534D                  ; MS
    bne :+
    lda MSU_ID + 4
    cmp #$3155                  ; U1
    bne :+
    inc msu_here
:   stz msu_missing
    ; and on
msu_stop:
    .a16
    stz msu_wait
    stz msu_fade
    lda msu_here
    beq :+
    BYTE_A
    stz MSU_VOLUME
    stz MSU_CONTROL
    WORD_A
:   rts
; the music msu_asked, A 1 a song, 2 a tune that ends: C, the MSU-1 plays it. X stays
msu_play:
    .a16
    pha
    lda msu_here
    beq @not
    lda msu_asked
    cmp msu_missing
    beq @not
    jsr msu_stop
    lda msu_asked
    sta msu_asked_by
    sta MSU_TRACK
    pla
    eor #$0003                  ; (3 again and again, 1 once)
    ora #$0001
    sta msu_wait
    ; the console's own is silent
    lda #$0000
    sta music_next
    sta sound_fade
    sta st_kind + MUSIC
    sta st_left + MUSIC
    sta st_turn + MUSIC
    lda #RESTART
    sta st_state + MUSIC
    sec
    rts
@not:
    pla
    clc
    rts
; the track is there: it begins; there is none: the console's own music; and what fades out
msu_frame:
    .a16
    lda msu_wait
    beq @fade
    lda MSU_STATUS
    bit #$0040
    bne @done                   ; (it still looks for it)
    bit #$0008
    beq @play
    lda msu_asked_by
    sta msu_missing
    stz msu_wait
    jmp play_sound
@play:
    BYTE_A
    lda #$FF
    sta MSU_VOLUME
    lda msu_wait
    sta MSU_CONTROL
    WORD_A
    stz msu_wait
@done:
    rts
@fade:
    lda msu_fade
    beq @done
    dec msu_fade
    bne :+
    jmp msu_stop
:   asl
    asl
    BYTE_A
    sta MSU_VOLUME
    WORD_A
    rts
.endif

; a frame of the sound: the arcade's commands of it (they are read once), what has ended, the song after a fade
sound_frame:
    .a16
.ifdef MSU1
    jsr msu_frame
.endif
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
.ifdef LATE_SONG
    lda late_time
    cmp #$0002
    bcc :+
    dec late_time
:
.endif
    lda music_next
    beq :+
    dec music_wait
    bne :+
.ifdef LATE_SONG
    lda music_next
    and #$00FF
    cmp #LATE_SONG
    bne @other
    jsr late_rest
@other:
.endif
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
.if LATER
.if STAGE = 5
    ldx #$0000
    lda stage_part              ; (the others count how far the waterfall is)
    cmp #$0009
    bcc :+
    inx
    inx
:
.elseif STAGE = 7
    lda stage_part              ; (0, 1, 0 again, 2, 3: the parts from the third on)
    cmp #$0002
    bcc :+
    dec a
    cmp #$0001
    bne :+
    dec a
:   asl
    tax
.elseif STAGE = 8
    ldx #$0000
    lda scene_number            ; (the yard has none)
    beq @song
    dec a
    bne @songs
    lda stage_part              ; (the first's is the machines' hum, an effect; nothing in the second; the fifth fades the fourth's out)
    bne :+
    ldx #SOUND_HUM
    bra @song
:
@songs:
    lda stage_part
    asl
    tax
    lda f:part_songs,x
    bpl :+
    ldx #$0000
    bra @song
:   tax
.else
    lda stage_part
    and #$0003
    asl
    tax
.endif
    lda SC_SONGS,x
    tax
.if STAGE = 8
@song:
.endif
.else
    ldx #SONG_STAGE
    lda stage_part
    beq :+
    ldx #SONG_BOSS
:
.endif
    lda stage_phase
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
.if LATER
    cpx #$0000                  ; (none yet)
    beq @same
    cmp #SONG_CONTINUE
    beq @now
    txa
    bit #SONG_FADES
    beq @now
.else
    cmp #SONG_STAGE
    bne @now
    cpx #SONG_BOSS
    bne @now
.endif
    stx music_next              ; the boss's comes when the street's has faded out
    lda #FADE_FRAMES
    sta music_wait
    inc sound_fade
.ifdef MSU1
    sta msu_fade
.endif
    bra @same
@now:
    txa
.ifdef LATE_SONG
    cmp #LATE_DURING
    bne :+
    ldx late_time
    bne :+
    pha
    jsr late_begin
    pla
:
.endif
    jsr play_sound
@same:
    jmp sound_frame

.if STAGE = 8
.rodata
part_songs: .word $FFFF, $FFFF, 0, 2, 4, 4, 6, 6, 6, 6
.code
.endif
