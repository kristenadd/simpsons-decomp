"""
Name:        driver.py
Description: the program of the Super Nintendo's sound processor: the notes, tunes and effects the console hands over (sound.s)

The console has all of it in the cartridge and hands it over in packets of 3 bytes, as it is needed: into three rings, one for the
music (notes, or a tune as samples) and one for each of the two effects that can sound at once, as on the arcade (0 one of its samples, 1
one of its FM sounds). A ring has two halves; the console fills one while the other sounds, and is told of each that is done with.

The ports, from the console: 0 the packet's number (it is there when this changes): its kind in the bits 5-7, a counter in the
others; 1-3 its bytes. To the console: 0 the number of the last packet taken, 1-3 the halves done with of the music's ring and the
effects' (since the ring was started).
Kinds: 1 a command (byte 1), its two others in bytes 2 and 3; the others are 48 bytes in 16 packets, the first with the kind and the rest
each with a number one more than the last's: 0 for the memory, from the place of command 0 on, 2-4 for the effects' rings and the music's.
Commands: 0 the place; 1 the music's ring again: its kind (1 notes, 2 samples, 0 none); 2, 3 the effects' rings again;
4 the pitch of the next command 5; 5 a ring's samples start to sound: the ring, the volume; 6 the music fades out;
7 back to the processor's own loader, which takes another program (another stage's); 8 the sound that goes on and on (a waterfall, the
first instrument), its volumes left and right: the voice 5 is its own until both are 0.
The music's notes: a byte of the time since the last (4 ms), then a byte: 00 nothing (20 the same, with a byte more), 80 and a voice: a note (the instrument, the pitch,
the volumes left and right), 40 and a voice: its end (how fast it dies away, as the DSP's GAIN has it).
The voices 6 and 7 are the effects' while they sound.
"""
import spc700

START = 0x0200
TABLES = 0x0800                 # the samples' directory, then their envelopes
RINGS = 0x0A00
EFFECT_HALF = 1008
MUSIC_HALF = 2016
SAMPLES = RINGS + 4 * EFFECT_HALF + 2 * MUSIC_HALF
END = 0xFFC0
EFFECT_RATE, MUSIC_RATE = 10000, 13000      # the samples a second in the rings, and how long a half of them sounds, in ticks of 4 ms
EFFECT_TICKS, MUSIC_TICKS = (round(half / 9 * 16 / rate / 0.004) for half, rate in ((EFFECT_HALF, EFFECT_RATE), (MUSIC_HALF, MUSIC_RATE)))
STREAMS = 3                     # the directory's first entries: the rings

SOURCE = """
; the direct page
passed = $03            ; the ticks since the last look
age = $34               ; (3 words) the ticks each ring's voice has been in its half
last = $00
kind = $01
music = $02             ; 0 none, 1 notes, 2 samples
place = $04
at0 = $06               ; where the next packet goes in each ring
at1 = $08
at2 = $0A
end0 = $0C              ; the end of the half it is in
end1 = $0E
end2 = $10
read = $12              ; the notes' next byte
read_end = $14          ; the end of its half
avail = $16             ; the bytes that are there
pitch = $18
clock = $1A
wait = $1B
have = $1C              ; the wait is read
taken = $1D             ; the effects' voices that sound (their bits)
keys = $1E              ; the notes that start
burst_size = $20
to = $3A
ring = $3C
level = $22             ; the music's, 255 when it does not fade
fading = $23
slow = $24
half_at = $26           ; (3 words) the half each ring's voice is in
young = $2C             ; ticks since an effect started, by effect (2)
voice = $2E
work = $30
side = $32
heed = $33             ; the voices whose rings sound
done = $F5              ; (the ports: the halves done with)
RING0 = $0A00           ; the effects'
RING1 = RING0 + 2016
RING2 = RING1 + 2016    ; the music's
    clrp
    di
    mov x,#$FF
    mov sp,x
    mov a,#0
    mov x,#1
clear:
    mov d_0+x,a
    inc x
    cmp x,#$F0
    bne clear
    mov $F1,#$00
    mov $FA,#32         ; a tick: 4 ms
    mov y,#0
setup:
    mov a,!dsp+y
    beq ready
    mov $F2,a
    inc y
    mov a,!dsp+y
    mov $F3,a
    inc y
    bra setup
ready:
    mov a,#RING2 % 256
    mov y,#RING2 / 256
    movw at2,ya
    mov level,#255
    mov burst_size,#48
    mov last,$F4
    mov $F6,#0
    mov $F7,#0
    mov $F1,#$01
    mov $F5,#$5A        ; ready for the packets
main:
    mov a,$F4
    cmp a,last
    beq no_packet
    cmp a,$F4           ; (both of its reads the same)
    bne main
    mov last,a
    xcn a
    lsr a
    and a,#7
    cmp a,#1
    beq command
    ; 48 bytes: 16 packets, the first of them there already, the others as fast as they come
    asl a
    mov x,a
    mov ring,a
    movw ya,place
    cmp x,#0
    beq to_there
    mov a,at0-4+x
    mov y,at0-3+x
to_there:
    movw to,ya
    mov y,#0
    mov x,last
    bra there
burst:
    inc x
come:
    cmp x,$F4
    bne come
there:
    mov a,$F5
    mov [to]+y,a
    inc y
    mov a,$F6
    mov [to]+y,a
    inc y
    mov a,$F7
    mov $F4,x
    mov [to]+y,a
    inc y
    cmp y,#48
    bne burst
    mov last,x
    movw ya,to
    addw ya,burst_size
    mov x,ring
    beq was_place
    mov at0-4+x,a
    mov at0-3+x,y
    dec x
    dec x
    dec x
    dec x
    cmp x,#4
    bne its_end
    movw ya,avail
    addw ya,burst_size
    movw avail,ya
its_end:
    mov a,at0+x
    cmp a,end0+x
    bne to_main
    mov a,at0+1+x
    cmp a,end0+1+x
    beq half_full
to_main:
    jmp !main
was_place:
    movw place,ya
    jmp !main
command:
    mov a,$F5
    asl a
    mov x,a
    mov y,$F7
    mov a,$F6
    jmp [!commands+x]
no_packet:
    mov a,$FD
    beq rings_too
    mov passed,a
    clrc
    adc a,clock
    mov clock,a
    call !tick
rings_too:
    call !halves
    jmp !main

; a half is full: its last block is marked (it ends there and goes on in the other half), the writing goes on in the other
half_full:
    mov a,at0+x
    setc
    sbc a,#9
    mov work,a
    mov a,at0+1+x
    sbc a,#0
    mov work+1,a
    cmp x,#4
    bne marked
    mov a,music
    cmp a,#2
    bne unmarked
marked:
    mov y,#0
    mov a,[work]+y
    and a,#$01
    bne unmarked        ; (the sound's own end)
    mov a,[work]+y
    or a,#$03
    mov [work]+y,a
unmarked:
    mov a,!middles+x
    cmp a,at0+x
    bne to_first
    mov a,!middles+1+x
    cmp a,at0+1+x
    bne to_first
    mov a,!ends+x       ; into the second
    mov end0+x,a
    mov a,!ends+1+x
    mov end0+1+x,a
    jmp !main
to_first:
    mov a,!starts+x
    mov at0+x,a
    mov a,!starts+1+x
    mov at0+1+x,a
    mov a,!middles+x
    mov end0+x,a
    mov a,!middles+1+x
    mov end0+1+x,a
    jmp !main

commands:
    .word set_place, music_again, effect0_again, effect1_again, set_pitch, sound_on, fade_out, leave, hold
set_place:
    movw place,ya
echo:
    mov $F4,last
    jmp !main
set_pitch:
    movw pitch,ya
    bra echo
fade_out:
    mov fading,#1
    bra echo
; the voice 5 plays the first instrument for ever, at the volumes A and Y
hold:
    mov side,y
    mov y,a
    or a,side
    bne held
    mov $F2,#$5C        ; still again: the notes have it back
    mov $F3,#$20
    and taken,#$DF
    call !settle
    mov $F2,#$5C
    mov $F3,#0
    jmp !echo
held:
    mov $F2,#$50
    mov $F3,y
    inc $F2
    mov $F3,side
    mov a,taken
    and a,#$20
    bne hold_done
    or taken,#$20
    inc $F2
    mov $F3,#@HELD_LOW
    inc $F2
    mov $F3,#@HELD_HIGH
    inc $F2
    mov $F3,#@STREAMS
    inc $F2
    mov $F3,#$8F
    inc $F2
    mov $F3,#$E0
    mov $F2,#$4C
    mov $F3,#$20
hold_done:
    jmp !echo
; to the processor's own loader, for another program and its instruments: nothing sounds
leave:
    mov $F2,#$5C
    mov $F3,#$FF
    mov $F2,#$6C
    mov $F3,#$60
    mov $F1,#$B0
    jmp !$FFC0

; the music's ring again, for A
music_again:
    mov music,a
    mov $F2,#$5C
    mov a,taken
    eor a,#$FF
    mov $F3,a           ; its voices off
    mov level,#255
    mov a,#0
    mov fading,a
    mov have,a
    mov clock,a
    mov slow,a
    mov avail,a
    mov avail+1,a
    mov a,#RING2 % 256
    mov y,#RING2 / 256
    movw read,ya
    mov a,#(RING2 + 2016) % 256
    mov y,#(RING2 + 2016) / 256
    movw read_end,ya
    mov $F5,#0
    mov x,#4
    call !again
    call !settle
    mov $F2,#$5C
    mov $F3,#0
    jmp !echo
effect0_again:
    mov x,#0
    mov $F6,#0
    mov a,#$40
    bra effect_again
effect1_again:
    mov x,#2
    mov $F7,#0
    mov a,#$80
effect_again:
    or a,taken
    mov taken,a
    mov a,!levels+x     ; its volume: nothing
    and a,#$F0
    mov $F2,a
    mov $F3,#0
    inc $F2
    mov $F3,#0
    mov a,!bits+x
    mov $F2,#$5C
    mov $F3,a
    call !again
    call !settle
    mov $F2,#$5C
    mov $F3,#0
    mov a,x             ; (it is young: its envelope's silence is not its end)
    lsr a
    mov y,a
    mov a,#0
    mov !young+y,a
    jmp !echo
; the ring X from its start
again:
    mov a,!bits+x
    eor a,#$FF
    and a,heed          ; (it does not sound yet)
    mov heed,a
    mov a,!starts+x
    mov at0+x,a
    mov a,!starts+1+x
    mov at0+1+x,a
    mov a,!middles+x
    mov end0+x,a
    mov a,!middles+1+x
    mov end0+1+x,a
    mov a,#0
    mov half_at+x,a
    mov half_at+1+x,a
    mov a,x             ; its directory entry: from the first half into the second
    asl a
    mov y,a
    mov a,!starts+x
    mov !directory+y,a
    mov a,!starts+1+x
    mov !directory+1+y,a
    mov a,!middles+x
    mov !directory+2+y,a
    mov a,!middles+1+x
    mov !directory+3+y,a
    ret
; two samples' time, so that the DSP sees the keys
settle:
    mov y,#24
settling:
    dbnz y,settling
    ret

; the ring A's samples sound, at the volume Y
sound_on:
    mov side,y
    mov x,a
    asl a
    mov voice,a         ; (its place in the tables)
    mov a,!voices+x     ; the voice's registers
    mov $F2,a
    mov $F3,side
    inc a
    mov $F2,a
    mov $F3,side
    inc a
    mov $F2,a
    mov $F3,pitch
    inc a
    mov $F2,a
    mov $F3,pitch+1
    inc a
    mov $F2,a
    mov $F3,x
    inc a
    mov $F2,a
    mov $F3,#$8F
    inc a
    mov $F2,a
    mov $F3,#$E0
    mov x,voice
    mov a,!bits+x
    mov $F2,#$4C
    mov $F3,a
    push a
    call !settle
    pop a
    push a
    mov x,voice
    mov a,#0
    mov age+x,a
    pop a
    or a,heed           ; (what ended there before is forgotten: the key clears it)
    mov heed,a
    jmp !echo

; the samples' rings: a voice that came to the end of its half goes on in the other
halves:
    mov $F2,#$7C
    mov a,$F3
    and a,heed
    beq halves_done
    mov a,$F3           ; (any writing clears them all: right after they are read, or another's is lost)
    mov $F3,a
    and a,heed
    mov work,a
    mov x,#0
half_of:
    mov a,!bits+x
    and a,work
    beq half_next
    mov a,age+x
    cmp a,#12
    bcc half_next       ; (told twice: the DSP can put a flag back that was just cleared)
    mov a,#0
    mov age+x,a
    call !half_turn
half_next:
    inc x
    inc x
    cmp x,#6
    bne half_of
halves_done:
    ret
half_turn:
    mov a,x
    asl a
    mov y,a
    mov a,half_at+x     ; it is in this half now, and from there into the one it left
    eor a,#1
    mov half_at+x,a
    beq in_first
    mov a,!starts+x
    mov !directory+2+y,a
    mov a,!starts+1+x
    mov !directory+3+y,a
    bra half_tell
in_first:
    mov a,!middles+x
    mov !directory+2+y,a
    mov a,!middles+1+x
    mov !directory+3+y,a
half_tell:
    mov a,x
    lsr a
    mov y,a
    mov a,!tells+y
    mov y,a
    inc half_at+1+x
    mov a,half_at+1+x
    mov !$00F0+y,a
    ret

; the time has gone on
tick:
    ; a half that has lasted longer than it can: its end was missed (the flags are cleared all at once)
    mov x,#0
age_of:
    mov a,!bits+x
    and a,heed
    beq age_next
    mov a,age+x
    clrc
    adc a,passed
    mov age+x,a
    cmp a,!longest+x
    bcc age_next
    setc
    sbc a,!lasting+x
    mov age+x,a
    call !half_turn
age_next:
    inc x
    inc x
    cmp x,#6
    bne age_of
    ; an effect that has died away gives its voice back
    mov a,taken
    beq effects_seen
    mov x,#0
effect_of:
    mov a,!bits+x
    and a,taken
    beq effect_next
    mov a,x
    lsr a
    mov y,a
    mov a,!bits+x       ; (one whose ring is still being filled does not age: that can take longer than this)
    and a,heed
    bne effect_ages
    mov a,at0+x
    cmp a,!starts+x
    beq effect_ages
    mov a,#0
    mov !young+y,a
    bra effect_next
effect_ages:
    mov a,!young+y
    cmp a,#24           ; (a tenth of a second at least)
    bcs effect_old
    inc a
    mov !young+y,a
    bra effect_next
effect_old:
    mov a,!levels+x
    mov $F2,a
    mov a,$F3
    bne effect_next
    mov a,!bits+x
    eor a,#$FF
    and a,taken
    mov taken,a
effect_next:
    inc x
    inc x
    cmp x,#4
    bne effect_of
effects_seen:
    mov a,fading
    beq no_fade
    inc slow
    mov a,slow
    cmp a,#4
    bcc no_fade
    mov slow,#0
    mov a,level
    beq no_fade
    setc
    sbc a,#5
    mov level,a
no_fade:
    mov a,music
    cmp a,#1
    beq notes
    mov clock,#0
    ret
notes:
    mov keys,#0
next_note:
    mov a,avail+1
    bne enough
    mov a,avail
    cmp a,#8
    bcs enough
    mov clock,#0        ; the console is late: the notes wait
    jmp !notes_done
enough:
    mov a,have
    bne waiting
    call !next
    mov wait,a
    mov have,#1
waiting:
    mov a,clock
    cmp a,wait
    bcs due
    jmp !notes_done
due:
    setc
    sbc a,wait
    mov clock,a
    mov have,#0
    call !next
    mov voice,a
    cmp a,#0            ; (neither a move to the memory nor a pop tells)
    beq to_next_note
    bmi a_note
    jmp !note_ends
a_note:
    ; a note
    and a,#7
    mov voice,a
    call !next
    mov side,a
    mov x,voice
    mov a,!masks+x
    and a,taken
    beq its_voice
    call !next          ; an effect has it
    call !next
    call !next
    call !next
    jmp !next_note
its_voice:
    mov a,!masks+x
    or a,keys
    mov keys,a
    mov a,voice
    xcn a
    mov work,a          ; its registers
    inc a
    inc a
    mov $F2,a
    call !next
    mov $F3,a
    inc $F2
    call !next
    mov $F3,a
    mov $F2,work
    call !next
    call !faded
    mov $F3,a
    inc $F2
    call !next
    call !faded
    mov $F3,a
    mov a,work
    or a,#4
    mov $F2,a
    mov a,side
    mov $F3,a
    asl a
    mov y,a
    inc $F2
    mov a,!envelopes+y
    mov $F3,a
    inc $F2
    mov a,!envelopes+1+y
    mov $F3,a
to_next_note:
    jmp !next_note
note_ends:
    cmp a,#$40
    bcs its_end_comes
    call !next          ; (nothing, in three bytes)
    jmp !next_note
its_end_comes:
    and a,#7
    mov x,a
    call !next
    mov side,a
    mov a,!masks+x
    and a,taken
    bne to_next_note
    mov a,x
    xcn a
    or a,#7
    mov $F2,a
    mov $F3,side
    mov a,x
    xcn a
    or a,#5
    mov $F2,a
    mov $F3,#0
    bra to_next_note
notes_done:
    mov a,keys
    beq no_keys
    mov $F2,#$4C
    mov $F3,a
no_keys:
    ret

; the music's level while it fades
faded:
    mov y,level
    cmp y,#255
    beq at_full
    mul ya
    mov a,y
at_full:
    ret

; the notes' next byte
next:
    mov y,#0
    mov a,[read]+y
    push a
    decw avail
    incw read
    movw ya,read
    cmpw ya,read_end
    bne next_done
    inc half_at+5       ; a half is done with
    mov $F5,half_at+5
    cmp y,#(RING2 + 2016) / 256
    bne next_first
    mov a,#(RING2 + 4032) % 256
    mov y,#(RING2 + 4032) / 256
    movw read_end,ya
    bra next_done
next_first:
    mov a,#RING2 % 256
    mov y,#RING2 / 256
    movw read,ya
    mov a,#(RING2 + 2016) % 256
    mov y,#(RING2 + 2016) / 256
    movw read_end,ya
next_done:
    pop a
    ret

starts:
    .word RING0, RING1, RING2
middles:
    .word RING0 + 1008, RING1 + 1008, RING2 + 2016
ends:
    .word RING0 + 2016, RING1 + 2016, RING2 + 4032
bits:                   ; the voices that play the rings
    .word $40, $80, $01
levels:
    .word $68, $78, $08
voices:
    .word $7060
    .word $0000
lasting:                ; the ticks a half of each ring lasts, and what no half does
    .word @EFFECT, @EFFECT, @MUSIC
longest:
    .word @EFFECT + 7, @EFFECT + 7, @MUSIC + 7
masks:
    .word $0201, $0804, $2010, $8040
tells:
    .word $0706, $0005
dsp:                    ; the DSP as it starts
    .word $7F0C, $7F1C, $002C, $003C, $005C, $FF7C, $002D, $003D, $004D, $005D + 256 * (directory / 256), $206C, $000D
    .word $0000
"""


class Image:
    """The audio RAM. held: the pitch of the sound that goes on (command 8), which is the first sample added then"""
    def __init__(self, held=0):
        names = {"directory": TABLES, "envelopes": TABLES + 0x100, "d_0": 0}
        source = SOURCE
        for name, value in (("EFFECT", EFFECT_TICKS), ("MUSIC", MUSIC_TICKS), ("HELD_LOW", held & 255), ("HELD_HIGH", held >> 8), ("STREAMS", STREAMS)):
            source = source.replace(f"@{name}", str(value))
        self.program, self.names = spc700.assemble(source, START, names)
        self.program_bytes = RINGS - START
        assert START + len(self.program) <= TABLES, f"the driver: {len(self.program)} bytes"
        self.directory, self.envelopes, self.samples = bytearray(256), bytearray(256), bytearray()
        self.count = STREAMS

    def add_sample(self, data, loop, envelope):
        number, place = self.count, SAMPLES + len(self.samples)
        self.count += 1
        assert self.count <= 64
        again = place + (0 if loop is None else loop // 16 * 9)
        place, again = min(place, 0xFFFF), min(again, 0xFFFF)
        self.directory[4 * number:4 * number + 4] = place.to_bytes(2, "little") + (again & 0xFFFF).to_bytes(2, "little")
        self.envelopes[2 * number:2 * number + 2] = bytes(envelope)
        self.samples += data
        return number

    def even(self):
        """What comes next begins with a packet; how far it is from SAMPLES"""
        self.samples += bytes(-len(self.samples) % 48)
        return len(self.samples)

    def bytes(self):
        """The driver and its tables (program_bytes, for START), then the instruments (for SAMPLES)"""
        if SAMPLES + len(self.samples) > END:
            raise SystemExit(f"the instruments: {SAMPLES + len(self.samples) - END} bytes too many for the audio RAM")
        self.samples += bytes(-len(self.samples) % 48)
        return self.program.ljust(TABLES - START, b"\0") + self.directory + self.envelopes + self.samples
