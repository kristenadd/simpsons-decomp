/* play: runs a cartridge of the port without a picture, thousands of frames a second, with pads pressed at random, and
   looks for what must not happen: code that is not translated (TRAPPED), a crash, a frame that takes longer than one.
   play CARTRIDGE.sfc SYMBOLS.lbl FRAMES SEED [ACTIVE: how often in 256 a button is down]
   With PICK=AB the seats' characters are these (0 Marge, 1 Homer, 2 Bart, 3 Lisa, 4 nobody), whatever the cartridge picks.
   With COPIES=1 what each frame copies to the video RAM, a sum of each 64 bytes, 0 for zeros: to compare two cartridges.
   With DRY=1 each sound asked for, and each frame a ring of the sound is behind.
   With FLOOR=N the floor map and the objects are printed every N frames; with CROWD=1, each frame's cells past a line's limit.
   With NO_COINS=1 nobody presses select, so that the game is over when the credits are.
   With LIVES=N the players have N each, when it begins at a stage after the first.
   With BONUS=N, in stage 4's program, it begins at the bonus round 1 or 2 (main.s's CARRY_BONUS).
   With BOT=FILE in the environment the players go for the nearest goon and hit it, and what they press is written to FILE
   as main.s's demo_script has it (demo.inc is one of these); with PADS=FILE the random ones are.
   The two CPUs, the console's and the SA-1, are check.c's, run in turns by their clocks (without what they wait for each
   other's ROM and RAM accesses); of the rest only what the program needs: the NMI, its wait, the sizes of the DMAs. */
#define main check_main
#include "translate/check.c"
#undef main

/* each CPU's registers while the other runs */
static struct cpu { uint32_t X, Y, S, PC, D, DB, PB, C; int N, V, Z, CY, M; uint64_t clocks; } other;
static int sa1_runs; static uint64_t sa1_busy, busy_all, busy_top;
static void change_cpu(void)
{
	const struct cpu now = { X, Y, S, PC, D, DB, PB, C, N, V, Z, CY, M, clocks };
	X = other.X; Y = other.Y; S = other.S; PC = other.PC; D = other.D; DB = other.DB; PB = other.PB; C = other.C;
	N = other.N; V = other.V; Z = other.Z; CY = other.CY; M = other.M; clocks = other.clocks; other = now; on_sa1 = !on_sa1;
}
static int decimal, waiting, interrupts_on, shown;
static uint32_t pad[2], dma_bytes, dma_most;
static uint8_t registers[0x10000];
static int program_changes;     /* another stage's program from here on: its symbols are to be read */
static const char block_stages[8] = { 1, 2, 3, 4, 5, 6, 7, 8 };
static int program_block(void) { return g_blocks[0] & 0x80 ? g_blocks[0] & 7 : 0; }
static uint32_t symbol_if(const char *path, const char *wanted)
{
	FILE *f = fopen(path, "r"); long value; char name[128]; uint32_t found = 0;
	while (fscanf(f, "al %lx .%127s\n", &value, name) == 2) if (!strcmp(name, wanted)) found = (uint32_t)value;
	fclose(f);
	return found;
}
static uint32_t symbol(const char *path, const char *wanted)
{
	const uint32_t found = symbol_if(path, wanted);
	if (!found) { fprintf(stderr, "no %s\n", wanted); exit(2); }
	return found;
}
static uint32_t opcode(void)
{
	if (PB >= 0xC0) return rom[(long)(g_blocks[PB >> 4 & 3] & 7) << 20 | (long)(PB & 15) << 16 | (long)PC];
	return PC < 0x8000 ? (on_sa1 || PC >= 0x3000 ? iram[PC & 0x7FF] : wram[PC]) : rom[half_of(PB) + (long)PC - 0x8000];
}
/* what check.c's core does not have: the console's registers, and the opcodes only the program itself uses */
/* the sprites' cells as they were before cells.py packed them (build.py's cells.bin): is each what the program makes of it? */
static uint8_t *cells; static long cells_size, unpacked, unlike, in_frame, frame_most; static uint32_t cells_at, cell_number, cell_to; static uint64_t cell_from, cell_clocks;
static void cell_done(void)
{
	const uint8_t *there = DB == 0x40 ? bwram : wram + (DB == 0x7F ? 0x10000 : 0);
	unpacked++; in_frame++; cell_clocks += clocks - cell_from;
	if (cells && (128L * cell_number + 128 > cells_size || memcmp(there + cell_to, cells + 128 * cell_number, 64) || memcmp(there + cell_to + 0x100, cells + 128 * cell_number + 64, 64)))
		if (!unlike++) { printf("the cell %04X at %02X:%04X is not what it was\n", cell_number, DB, cell_to); if (getenv("CELLS")) for (int i = 0; i < 128; i++) printf("%02X/%02X%s", there[cell_to + i + (i & 64) * 3], cells[128 * cell_number + i], (i & 15) == 15 ? "\n" : " "); }
}
static int also(void)
{
	if ((PB << 16 | PC) == cells_at) { cell_number = C; cell_to = X; cell_from = clocks; }
	const uint32_t op = opcode();
	uint32_t a, v;
	switch (op)
	{
		case 0xF8: PC++; in(1); decimal = 1; return 1;
		case 0xD8: PC++; in(1); decimal = 0; return 1;
		case 0x69:                                          /* ADC # of 16 bits in decimal: the only one there is */
			if (!decimal) return 0;
			if (M) { fault = 9; return 1; }
			PC++; v = f16(); a = CY;
			for (int digit = 0; digit < 16; digit += 4) { a = (C >> digit & 15) + (v >> digit & 15) + a; const uint32_t d = a > 9 ? a - 10 : a; a = a > 9; v = (v & ~(15u << digit)) | d << digit; }
			CY = (int)a; C = v; nz(C, 1); return 1;
		case 0x78: case 0x58: case 0xFB: PC++; in(1); return 1;                                  /* SEI CLI XCE */
		case 0xFC: PC++; a = f16(); in(1); push16((PC - 1) & 0xFFFF); PC = r16((uint32_t)PB << 16 | ((a + X) & 0xFFFF)); return 1;       /* JSR (abs,X) */
		case 0x82: PC++; a = f16(); in(1); PC = (PC + a) & 0xFFFF; return 1;                         /* BRL */
		case 0x62: PC++; a = f16(); in(1); push16((PC + a) & 0xFFFF); return 1;                      /* PER */
		case 0x5C: PC++; a = f16(); PB = f8(); PC = a; return 1;                                  /* JML */
		case 0x22: PC++; a = f16(); in(1); push(PB); v = f8(); push16((PC - 1) & 0xFFFF); PB = v; PC = a; return 1;
		case 0x6B: if (PB == cells_at >> 16 && PC < (cells_at & 0xFFFF) + 0x400) cell_done(); PC++; in(2); PC = (pull16() + 1) & 0xFFFF; PB = pull(); return 1;                 /* RTL */
		case 0x9A: PC++; in(1); S = X; return 1;
		case 0x5B: PC++; in(1); D = C; nz(D, 1); return 1;
		case 0x7B: PC++; in(1); C = D; nz(C, 1); return 1;
		case 0x0B: PC++; in(1); push16(D); return 1;
		case 0x2B: PC++; in(2); D = pull16(); nz(D, 1); return 1;
		case 0x4B: PC++; in(1); push(PB); return 1;
		case 0x8B: PC++; in(1); push(DB); return 1;
		case 0xAB: PC++; in(2); DB = pull(); nz(DB, 0); return 1;
		case 0xCB: PC++; in(2); waiting = 1; return 1;
		case 0x54: PC++; v = f8(); a = f8(); DB = v; do { wr(v << 16 | Y, rd(a << 16 | X)); X = (X + 1) & 0xFFFF; Y = (Y + 1) & 0xFFFF; C = (C - 1) & 0xFFFF; in(4); } while (C != 0xFFFF); return 1;
		case 0x04: PC++; a = dp(); goto tsb;
		case 0x0C: PC++; a = DB << 16 | f16();
		tsb: v = get(a); Z = !(v & getA()); in(1); put(a, v | getA()); return 1;
		case 0x14: PC++; a = dp(); goto trb;
		case 0x1C: PC++; a = DB << 16 | f16();
		trb: v = get(a); Z = !(v & getA()); in(1); put(a, v & ~getA()); return 1;
		case 0xB4: PC++; Y = r16z(mode(0x15, 0)); nz(Y, 1); return 1;
		case 0x94: PC++; w16(mode(0x15, 1), Y); return 1;
		case 0x00: case 0x02: case 0x42: case 0xDB: fault = 9; return 1;
	}
	return 0;
}
/* the sound's processor, as far as the console sees it: it takes every packet at once, and half a ring as soon as it is full */
static long heard[65536];            /* the sounds asked for, by the arcade's command word */
static uint64_t spent[0x10000];      /* the console's clocks by address, for PROFILE=FILE */
static uint8_t apu[4] = { 0xAA }; static long packets[8], played[3] = { -1, -1, -1 }, frame_now, late[3]; static int apu_runs, tune; static long notes_from; static long bytes;
static uint32_t apu_read(uint32_t port)
{
	if (port == 0) return apu[0];
	if (!apu_runs) return port == 1 ? 0xBB : 0;
	if (port == 1 && !packets[1]) return 0x5A;
	/* the halves done with, by the time that has passed since the ring began to sound; the music's notes: 1200
	   bytes a second, more than any song has (they have 600 to 900) */
	const int kind = port == 1 ? 4 : (int)port, ring = kind - 2; const long half = kind == 4 ? 672 : 336;
	const double lasts = ring == 2 ? 3584 / 13000.0 : 1792 / 10000.0;
	if (ring == 2 && !tune)
	{
		const long there = packets[kind] >= half ? packets[kind] / half - 1 : 0, read = (long)((frame_now - notes_from) / 60.1 / (2016 / 1200.0));
		return (uint32_t)(read < there ? read : there) & 255;
	}
	return played[ring] < 0 ? 0 : (uint32_t)((frame_now - played[ring]) / 60.1 / lasts) & 255;
}
static void apu_write(uint32_t port, uint32_t value)
{
	static uint8_t sent[4];
	sent[port] = (uint8_t)value;
	if (port) return;
	if (!apu_runs) { if (sent[0] != 0xCC && !sent[1] && bytes > 1 && sent[0] != (uint8_t)(apu[0] + 1)) apu_runs = 1; bytes++; apu[0] = sent[0]; return; }	/* its own loader: a byte with each count, then a jump */
	static int more, kind;
	if (value == apu[0]) printf("frame: a packet with the last one's number\n");
	if (more && value != (uint8_t)(apu[0] + 1)) printf("a burst with a wrong number\n");
	apu[0] = (uint8_t)value; clocks += 900;
	if (more) { more--; packets[kind]++; return; }
	kind = (int)(value >> 5); packets[kind]++; clocks += 900;
	if (kind != 1) { more = 15; return; }
	if (sent[1] == 7) { apu_runs = 0; bytes = 0; apu[0] = 0xAA; memset(packets, 0, sizeof packets); for (int i = 0; i < 3; i++) played[i] = -1; return; }      /* its own loader again */
	if (sent[1] == 5) played[sent[2]] = frame_now;
	if (sent[1] == 1) { packets[4] = 0; played[2] = -1; tune = sent[2] == 2; notes_from = frame_now; }
	else if (sent[1] == 2 || sent[1] == 3) { packets[sent[1]] = 0; played[sent[1] - 2] = -1; }
}
/* the registers: check.c's rd and wr stop at them, so the program's own accesses are looked at first */
static int io(void)
{
	if (on_sa1 || (PC < 0x8000 && PC >= 0x2000)) return 0;
	const uint8_t *at = PC < 0x8000 ? wram + PC : rom + half_of(PB) + (long)PC - 0x8000;
	const uint32_t op = at[0];
	const int length = op == 0x8F || op == 0xAF ? 4 : 3;
	const uint32_t low = at[1] | at[2] << 8, bank = length == 4 ? at[3] : DB;
	uint32_t value = 0, index = 0;
	int store = 0, wide = !M;
	switch (op)
	{
		case 0x8D: case 0x8F: store = 1; value = C; break;
		case 0x9C: store = 1; break;
		case 0x9E: store = 1; index = X; break;
		case 0x8E: store = 1; value = X; wide = 1; break;
		case 0x8C: store = 1; value = Y; wide = 1; break;
		case 0xAD: case 0xAF: case 0xCD: break;
		case 0xEC: wide = 1; break;
		case 0xBD: index = X; break;
		default: return 0;
	}
	const uint32_t place = low + index;
	if ((bank & 0x7F) >= 0x40 || place < 0x2100 || place >= 0x4400 || (place >= 0x2300 && place < 0x4200)) return 0;
	PC += (uint32_t)length; clocks += 6 * (uint32_t)(length + 1 + wide);
	if (place >= 0x2140 && place < 0x2144)
	{
		if (store) { apu_write(place - 0x2140, value & 255); if (wide) apu_write(place - 0x213F, value >> 8 & 255); return 1; }
		clocks += 300;                  /* (its answer takes a while) */
		value = apu_read(place - 0x2140) | (wide && place < 0x2143 ? apu_read(place - 0x213F) << 8 : 0);
		if (op == 0xCD) { cmp(getA(), value, !M); }
		else if (op == 0xEC) { cmp(X, value, 1); }
		else setA(value);
		return 1;
	}
	if (op == 0xCD || op == 0xEC || op == 0xBD) { PC -= (uint32_t)length; return 0; }
	if (!store && place >= 0x4214 && place < 0x4218) { setA((uint32_t)(registers[place] | registers[place + 1] << 8)); return 1; }
	if (!store) { value = place == 0x4218 ? pad[0] : place == 0x421A ? pad[1] : place == 0x4212 ? 0 : 0xC2; setA(value); return 1; }
	if (place == 0x2200 && value & 0x20) sa1_runs = 0;
	if (place == 0x2200 && !(value & 0x20) && !sa1_runs)       /* the SA-1 starts */
	{
		sa1_runs = 1; other = (struct cpu){ 0 }; other.PC = registers[0x2203] | registers[0x2204] << 8; other.M = 1; other.clocks = clocks;
	}
	if (place >= 0x2220 && place < 0x2224) { const int was = program_block(); g_blocks[place & 3] = value & 0x87; if (wide) g_blocks[(place + 1) & 3] = value >> 8 & 0x87; if (program_block() != was) program_changes = 1; }
	registers[place] = (uint8_t)value; if (wide) registers[place + 1] = (uint8_t)(value >> 8);
	if (place == 0x4206)        /* the division */
	{
		const uint32_t of = registers[0x4204] | registers[0x4205] << 8, by = registers[0x4206];
		const uint32_t whole = by ? of / by : 0xFFFF, rest = by ? of % by : of;
		registers[0x4214] = (uint8_t)whole; registers[0x4215] = (uint8_t)(whole >> 8); registers[0x4216] = (uint8_t)rest; registers[0x4217] = (uint8_t)(rest >> 8);
	}
	if (place == 0x4200) interrupts_on = value & 0x80;
	if (place == 0x420B && value == 2)          /* the title card's cells, to the console's RAM */
	{
		uint32_t to = 0x7E0000 | registers[0x2181] | registers[0x2182] << 8, from = registers[0x4312] | registers[0x4313] << 8 | registers[0x4314] << 16;
		for (int left = registers[0x4315]; left; left--) wr(to++, rd(from++));      /* (both count: 16 clocks a byte, for 8) */
		return 1;
	}
	if (place == 0x420B && registers[0x4301] == 0x18 && getenv("COPIES"))      /* what goes to the video RAM, 64 bytes at a time */
	{
		uint32_t from = registers[0x4302] | registers[0x4303] << 8 | registers[0x4304] << 16, to = registers[0x2116] | registers[0x2117] << 8; const uint64_t was = clocks;
		for (int left = registers[0x4305] | registers[0x4306] << 8; left > 0; left -= 64, to += 32)
		{
			uint32_t sum = 2166136261u; int any = 0;
			for (int i = 0; i < 64 && i < left; i++) { const uint8_t v = rd(from++); any |= v; sum = (sum ^ v) * 16777619u; }
			printf("copy %ld %04X %08X\n", frame_now, to, any ? sum : 0);
		}
		clocks = was;
	}
	if (place == 0x420B) { const uint32_t size = registers[0x4305] | registers[0x4306] << 8; dma_bytes += size ? size : 0x10000; clocks += 8 * (size ? size : 0x10000); }
	if (place == 0x2100 && (value & 0x8F) == 0x0F) shown = 1;
	return 1;
}
/* a word of the program's: in the console's RAM, or at 6000 in the cartridge's */
static const uint8_t *at_place(uint32_t a) { return (a & 0xFFFF) >= 0x6000 ? bwram + (a & 0xFFFF) - 0x6000 : wram + (a & 0x1FFFF); }
static uint32_t word(uint32_t a) { const uint8_t *p = at_place(a); return p[0] | p[1] << 8; }
static uint32_t arcade(uint32_t a) { return ram[a] << 8 | ram[a + 1]; }
/* a player's pad, to walk up to the nearest enemy on the screen and hit it; to the right when there is none */
static uint32_t bot(int p, uint32_t me, long frame, uint32_t chance)
{
	const int x = (int16_t)arcade(me + 0xC), y = (int16_t)arcade(me + 0x11);
	int best = 100000, dx = 0, dy = 0;
	for (uint32_t o = 0x4F80; o < 0x5280; o += 0x60)
	{
		if (ram[o] < 2 || !ram[o + 0x1B]) continue;
		const int ex = (int16_t)arcade(o + 0xC), ey = (int16_t)arcade(o + 0x11), away = abs(ex - x) + 2 * abs(ey - y);
		if (ex < 100 || ex > 340) continue;
		if (away < best) { best = away; dx = ex - x; dy = ey - y; }
	}
	uint32_t pad = 0;
	if (ram[me] < 2 && chance % 200 == 0) return 0x1000;        /* in again, */
	if (ram[me] < 2 && chance % 200 == 1 && !getenv("NO_COINS")) return 0x2000;     /* for a coin */
	/* round what is in its way: up or down for a while when it does not get on */
	static int was_x[2], was_y[2], still[2]; static long round[2];
	if (x == was_x[p] && y == was_y[p]) still[p]++; else still[p] = 0;
	was_x[p] = x; was_y[p] = y;
	if (still[p] > 60) { still[p] = 0; round[p] = frame + 30 + chance % 40; }
	if (frame < round[p]) return 0x0100 | (round[p] & 1 ? 0x0400 : 0x0800);
	if (best == 100000) return 0x0100;
	if (dx > 34) pad |= 0x0100; else if (dx < -34) pad |= 0x0200;
	else if (abs(dx) < 14) pad |= dx > 0 ? 0x0200 : 0x0100;      /* (too near to hit) */
	else if ((dx > 0) == ((ram[me + 9] & 0x40) != 0)) pad |= dx > 0 ? 0x0100 : 0x0200;     /* turn to it */
	if (dy > 6) pad |= 0x0800; else if (dy < -6) pad |= 0x0400;
	if (abs(dx) < 48 && abs(dy) < 12 && (frame + 5 * p) % 12 < 4) pad |= 0x4000;
	if (best < 90 && chance % 150 == 0) pad |= 0x8000;
	return pad;
}
int main(int argc, char **argv)
{
	FILE *f = fopen(argv[1], "rb");
	fseek(f, 0, SEEK_END); rom_size = ftell(f); rewind(f); rom = malloc((size_t)rom_size); fread(rom, 1, (size_t)rom_size, f); fclose(f);
	const long frames = atol(argv[3]);
	uint32_t random = (uint32_t)atol(argv[4]) * 2654435761u + 1;
	const uint32_t active = argc > 5 ? (uint32_t)atoi(argv[5]) : 60;
	/* a stage's program has its own symbols: NAME.lbl stage 1's, NAME_2.lbl stage 2's. The one that is given is where it begins */
	char symbols[1024]; snprintf(symbols, sizeof symbols, "%s", argv[2]);
	uint32_t trapped, nmi_at, wait_at, at_left, ready_at, at_x, at_y, at_oam, at_wanted, at_shown, at_late, at_camera, at_phase, at_play, at_who, spin_at; long outside = 0;
#define READ_SYMBOLS() do { trapped = symbol(symbols, "trapped_at"); nmi_at = symbol(symbols, "nmi_fast"); wait_at = symbol(symbols, "frame_wait") & 0xFFFF; at_left = symbol(symbols, "st_left"); \
	ready_at = symbol(symbols, "frame_count") - 2; at_x = symbol(symbols, "slot_x"); at_y = symbol(symbols, "slot_y"); at_oam = symbol(symbols, "oam"); at_wanted = symbol(symbols, "slot_wanted"); \
	at_shown = symbol(symbols, "slot_frame"); at_late = symbol(symbols, "late_end"); at_camera = symbol(symbols, "camera_x"); at_phase = symbol(symbols, "stage_phase"); at_play = symbol(symbols, "play_sound"); at_who = symbol(symbols, "seat_who"); spin_at = symbol_if(symbols, "reel_spin") & 0xFFFF; } while (0)
	READ_SYMBOLS();
	const char *own = strstr(symbols, ".lbl"); const int begins = own - symbols > 2 && own[-2] == '_' && own[-1] >= '2' && own[-1] <= '8' ? own[-1] - '0' : 1;
	const int trace = getenv("TRACE") != NULL;
	FILE *script = getenv("BOT") ? fopen(getenv("BOT"), "w") : getenv("PADS") ? fopen(getenv("PADS"), "w") : NULL; const int bots = getenv("BOT") != NULL;
	if (script) fprintf(script, "; demo.inc: main.s's demo_script: frames, pad 1, pad 2. Written by play.c (BOT), seed %s\n%s", argv[4], begins > 1 ? "" : "    .word 2, 0, 0\n");
	/* counts: hits taken, goons beaten, lives, states seen */
	uint64_t work, total = 0, most = 0; long over = 0, hits[3] = { 0 }, beaten = 0, lost = 0; uint32_t last[3] = { 0 }, was = 0;
	long came[256] = { 0 }, at_once[9] = { 0 }, thrown = 0, sparks = 0, crowded = 0, waits = 0, cut_off = 0; int sprites = 0, across = 0; uint64_t work_of[9] = { 0 };
	static uint32_t object[3] = { 0x4B00, 0x4BC0, 0x4F80 };     /* the second pad's player, the first's, a goon */
	const char *pick = getenv("PICK");
	 uint8_t states[3][256] = { { 0 } }, animations[3][256] = { { 0 } };
	{ FILE *f = fopen("build/snes/cells.at", "r"); if (f) { fscanf(f, "%x", &cells_at); fclose(f); } }
	{ FILE *f = fopen("build/snes/cells.bin", "rb"); if (f) { fseek(f, 0, SEEK_END); cells_size = ftell(f); rewind(f); cells = malloc(cells_size); fread(cells, 1, cells_size, f); fclose(f); } }
	gathered_at = 0xC000;       /* main.s: GATHERED */
	const uint32_t boss_at = begins == 1 ? 1380 : 0xFFFF; const uint16_t lives = getenv("LIVES") ? (uint16_t)atoi(getenv("LIVES")) : 2;     /* (stage 1's bots press at random before its boss) */
	if (begins > 1)
	{
		static uint8_t second[4] = { 0x87, 4, 5, 6 }; for (int i = 0; i < 8; i++) if (block_stages[i] == begins) second[0] = (uint8_t)(0x80 | i); memcpy(g_blocks, second, 4);
		/* the players as main.s's CARRY has them: their characters, 2 lives, all their vitality, no points; 3 credits */
		const uint16_t carry[10] = { pick ? pick[0] - '0' : 2, pick ? pick[1] - '0' : 1, lives, lives, 0x28, 0x28, 0, 0, 3, getenv("BONUS") ? (uint16_t)atoi(getenv("BONUS")) : 0 };
		for (int i = 0; i < 10; i++) { wram[0x1FF00 + 2 * i] = (uint8_t)carry[i]; wram[0x1FF01 + 2 * i] = (uint8_t)(carry[i] >> 8); }
	}
	on_sa1 = 0; PB = 0; PC = rom[half_of(0) + 0x7FFC] | rom[half_of(0) + 0x7FFD] << 8; M = 1; S = 0x1FF; D = 0; DB = 0;
	/* the script of a later stage's game has the pads each time its program reads them, to play the same there */
	uint32_t was_pressed[2] = { 0, 0 }; int times = begins > 1; const uint32_t reads_at = begins > 1 ? symbol(symbols, "read_pads") & 0xFFFF : 0x10000;
	uint32_t history[64] = { 0 }; uint64_t n = 0;
	for (long frame = -1; frame < frames; frame++)
	{
		const uint64_t start = clocks;
		uint64_t steps = 0, done_at = 0;
		frame_now = frame;
		waiting = 0;
		for (;;)
		{
			while (!fault && !waiting && steps++ < 60000000u)
			{
				if (sa1_runs && other.clocks < clocks)
				{
					change_cpu();
					const uint64_t from = clocks; const int job = iram[0x700];
					if (job == 2 && pick) { iram[0x702] = pick[0] - '0'; iram[0x704] = pick[1] - '0'; }
					while (!fault && clocks < other.clocks + 100 && !(frame >= 0 && word(trapped)))
					{
						if (PB < 0xC0 && PC < 0x8000 && (PC < 0x3400 || PC >= 0x3600)) { fault = 8; break; }      /* (reel.s's and unpack.s's code is in its RAM) */
						history[n++ & 63] = PB << 16 | PC;
						if (!also()) { fault = 0; step(); }
					}
					if (job) sa1_busy += clocks - from;
					if (fault) break;       /* (its registers are the ones printed) */
					change_cpu();
				}
				if (frame >= 0 && word(trapped)) break;
				if (PC >= 0x2000 && PC < 0x8000 && (PC < 0x3400 || PC >= 0x3600)) { fault = 8; break; }
				if (PC >= 0x8000) history[n++ & 63] = PB << 16 | PC;
				/* the frame's work is done: until the vertical blank the console hands the sound over */
				if ((PC == wait_at && word(ready_at)) || PC == spin_at) { if (!done_at) done_at = clocks; if (clocks - start >= 295056) { waiting = 1; break; } }
				{ const uint32_t at_pc = PC; if (at_pc == (at_play & 0xFFFF) && (PB & 0x7F) == (at_play >> 16 & 0x7F)) { heard[(C & 255) << 8 | C >> 8]++; if (getenv("DRY")) printf("sound %04X at frame %ld\n", (C & 255) << 8 | C >> 8, frame); } const uint64_t was_clocks = clocks; const int idle = done_at != 0;
				if (PC == reads_at && !(PB & 0x7F) && script)
				{
					if (times && (pad[0] != was_pressed[0] || pad[1] != was_pressed[1])) { fprintf(script, "    .word %d, $%04X, $%04X\n", times, was_pressed[0], was_pressed[1]); times = 0; }
					was_pressed[0] = pad[0]; was_pressed[1] = pad[1]; times++;
				}
				if (!io() && !also()) { fault = 0; step(); }
				if (program_changes)
				{
					char *end = strstr(symbols, ".lbl"); program_changes = 0; steps = 0; pick = NULL;
					if (end - symbols > 2 && end[-2] == '_' && end[-1] >= '2' && end[-1] <= '8') end -= 2;
					const int stage = block_stages[program_block()]; if (stage == 1) strcpy(end, ".lbl"); else sprintf(end, "_%d.lbl", stage);
					printf("frame %ld: on to another program, %s\n", frame, strrchr(symbols, '/') ? strrchr(symbols, '/') + 1 : symbols); READ_SYMBOLS();
				}
				static long from = -1; if (from < 0) from = getenv("FROM") ? atol(getenv("FROM")) : 2; if (!idle && frame >= from && at_pc < 0x10000) spent[at_pc] += clocks - was_clocks; }
			}
			if (getenv("RINGS") && frame >= atol(getenv("RINGS")) && frame < atol(getenv("RINGS")) + 40) for (int ring = 0; ring < 3; ring++)
				printf("%s%ld:%d state %u left %u half %u sent %u done %u", ring ? "  " : "\nrings ", frame, ring, word(at_left + 2 * (uint32_t)ring - 12), word(at_left + 2 * (uint32_t)ring), word(at_left + 2 * (uint32_t)ring + 60), word(at_left + 2 * (uint32_t)ring + 66), apu_read(ring == 2 ? 1 : (uint32_t)ring + 2));
			for (int ring = 0; ring < 3; ring++)
			{
				static long told[3]; const int half = ring == 2 ? 672 : 336; const uint32_t left = word(at_left + 2 * (uint32_t)ring);
				if (played[ring] < 0 || !left || (ring == 2 && !tune)) continue;
				const double turns = (frame - played[ring]) / 60.1 / (ring == 2 ? 3584 / 13000.0 : 1792 / 10000.0);
				if ((long)(packets[ring + 2] / (double)half * 100) < (long)(turns * 100)) { late[ring]++; told[ring] = frame; if (getenv("DRY")) printf("dry %d frame %ld age %ld had %ld of %.0f left %u work %llu\n", ring, frame, frame - played[ring], packets[ring + 2], turns * half, left, (unsigned long long)(done_at - start)); }
			}
			break;
		}
		if (fault || !waiting || word(trapped))
		{
			printf("STOPPED at frame %ld: %s, fault %d, %02X:%04X, trapped %02X%02X%02X, S %04X DB %02X D %04X X %04X Y %04X\n", frame, word(trapped) ? "code not translated" : "crash or endless", fault, PB, PC, at_place(trapped)[2], at_place(trapped)[1], at_place(trapped)[0], S, DB, D, X, Y);
			for (int i = 0; i < 3; i++) printf("  %04X: state %02X anim %02X x %04X y %04X z %04X vitality %02X action %02X\n", object[i], ram[object[i]], ram[object[i] + 5], arcade(object[i] + 0xC), arcade(object[i] + 0x11), arcade(object[i] + 0x16), ram[object[i] + 0x1B], ram[object[i] + 0x30]);
			for (uint32_t o = 0x4A40; o < 0x56A0; o += 0x60) if (ram[o]) printf("  %04X: flags %02X type %d character %02X anim %02X state %02X x %04X y %04X\n", o, ram[o], ram[o + 1], ram[o + 4], ram[o + 5], ram[o + 0x30], arcade(o + 0xC), arcade(o + 0x11));
			for (uint64_t i = n > 24 ? n - 24 : 0; i < n; i++) printf(" %06X", history[i & 63]);
			printf("\n"); return 1;
		}
		 const uint64_t busy = sa1_busy; sa1_busy = 0; if (frame > 1) { busy_all += busy; if (busy > busy_top) busy_top = busy; }
		work = (done_at ? done_at : clocks) - start; if (frame > 1) { total += work; if (work > most) most = work; if (work > 346888 - 38 * 1364) over++; }
		/* the NMI */
		const uint64_t before = clocks;
		if (interrupts_on)
		{
			push(PB); push16(PC); push(flags()); PB = nmi_at >> 16; PC = nmi_at & 0xFFFF; const uint32_t s = S; (void)before;
			dma_bytes = 0;
			if (in_frame > frame_most) frame_most = in_frame; in_frame = 0;
			for (;;)
			{
				const uint32_t op = opcode();
				if (op == 0x40 && S == s) { uint32_t v = pull(); N = v >> 7 & 1; V = v >> 6 & 1; M = v >> 5 & 1; Z = v >> 1 & 1; CY = v & 1; PC = pull16(); PB = pull(); break; }
				if (!io() && !also()) step();
				if (fault) { printf("STOPPED in the NMI at frame %ld: %02X:%04X\n", frame, PB, PC); return 1; }
			}
			if (dma_bytes > dma_most) dma_most = dma_bytes;
			static uint64_t nmi_most; if (frame > 1 && clocks - before > nmi_most) { nmi_most = clocks - before; if (nmi_most > 38 * 1364) { printf("frame %ld: the NMI takes %llu clocks, past the blank\n", frame, (unsigned long long)nmi_most); } }
		}

		for (int p = 0; p < 2; p++)
		{
			random = random * 1103515245u + 12345; const uint32_t r = random >> 12;
			static uint32_t held[2]; static int until[2], coin[2];
			if (until[p]-- <= 0) { held[p] = (r & 3) == 0 ? 0x0100 : (r & 3) == 1 ? 0x0200 : (r & 3) == 2 ? 0x0100 : 0; if ((r >> 2 & 3) == 0) held[p] |= 0x0400; if ((r >> 2 & 3) == 1) held[p] |= 0x0800; until[p] = (int)(r >> 4 & 63); }
			random = random * 1103515245u + 12345;
			if (--coin[p] < -2 && (random >> 8 & 255) == 9 && !getenv("NO_COINS")) coin[p] = 4;      /* (down for two frames at least) */
			pad[p] = held[p] | ((random >> 16 & 255) < active ? 0x4000 : 0) | ((random >> 24 & 255) < active / 6 ? 0x8000 : 0) | ((random >> 8 & 255) == 7 ? 0x1000 : 0) | (coin[p] > 0 ? 0x2000 : 0);     /* (start: in again; select: a coin) */
		}
		if (script && (!bots || word(at_camera) > boss_at)) { static uint32_t kept[2]; if (frame % 3 == 0) { kept[0] = pad[0]; kept[1] = pad[1]; } pad[0] = kept[0]; pad[1] = kept[1]; }      /* (a short script) */
		if (script)
		{
			if (bots && word(at_camera) <= boss_at) for (int p = 0; p < 2; p++) { random = random * 1103515245u + 12345; pad[!p] = bot(p, object[p], frame, random >> 12); }
			if (begins == 1 && times && (pad[0] != was_pressed[0] || pad[1] != was_pressed[1])) { fprintf(script, "    .word %d, $%04X, $%04X\n", times, was_pressed[0], was_pressed[1]); times = 0; }
			if (begins == 1) { was_pressed[0] = pad[0]; was_pressed[1] = pad[1]; times++; }
			if (frame == frames - 1) { fprintf(script, "    .word %d, $%04X, $%04X\n    .word 0\n", times, pad[0], pad[1]); fclose(script); }
		}
		for (int i = 0; i < 3; i++)
		{
			const uint32_t o = object[i], v = ram[o + 0x1B];
			if (ram[o] >= 2) { states[i][ram[o + 0x30]] = 1; animations[i][ram[o + 5] & 127] = 1; if (v < last[i]) hits[i]++; }
			if (i < 2 && ram[o + 0x30] == 0x1F && was != 0x1F && i == 0) lost++;
			last[i] = v;
		}
		was = ram[object[0] + 0x30];
		object[0] = 0x4A40 + 0xC0 * (word(at_who + 2) & 3); object[1] = 0x4A40 + 0xC0 * (word(at_who) & 3);
		/* the enemies: how many come of each type, how many at once; those gone. The sprites on a line (the console has 32,
		   and 34 tiles: 17 of these) and the frames' cells that wait for a later vertical blank */
		static int goon[8]; int now = 0;
		for (int i = 0; i < 8; i++)
		{
			const uint32_t o = 0x4F80 + 0x60 * (uint32_t)i; const int there = ram[o] >= 2;
			if (goon[i] && !there) beaten++;
			if (there && !goon[i]) came[ram[o + 1]]++;
			goon[i] = there; now += there;
		}
		{ static uint32_t phase = 99; const uint32_t is = word(at_phase); if (is != phase) { printf("phase %u at frame %ld\n", is, frame); phase = is; } }
		at_once[now]++; if (now) { work_of[now] += work; }
		for (uint32_t o = 0x4D40; o < 0x4F80; o += 0x60) if (ram[o] >= 2) thrown++;
		if (ram[object[0] + 0x60] >= 2 && ram[object[0] + 0x64] == 0x0E) sparks++;
		if (ram[object[1] + 0x60] >= 2 && ram[object[1] + 0x64] == 0x0E) sparks++;
		uint8_t line[256] = { 0 }; int used = 0, widest = 0;
		for (uint32_t i = 0; i < 512; i += 4) if (at_place(at_oam + i + 1)[0] < 224 || at_place(at_oam + i + 1)[0] > 240) { used++; for (int k = 0; k < 16; k++) line[(uint8_t)(at_place(at_oam + i + 1)[0] + k)]++; }
		for (int i = 0; i < 224; i++) if (line[i] > widest) widest = line[i];
		if (used > sprites) sprites = used;
		if (widest > across) across = widest;
		if (widest > 17) crowded++;
		if (word(at_late) != 0xFFFF && word(at_phase) != 0) cut_off++;     /* an object without its last cells */
		if (getenv("CROWD") && word(at_phase) == 4)     /* the lines with more than the console shows: how many cells are lost, and who is there */
		{
			int lost_cells = 0;
			for (int i = 0; i < 224; i++) if (line[i] > 17) lost_cells += line[i] - 17;
			printf("crowd %ld camera %u widest %d lost %d:", frame, word(at_camera), widest, lost_cells);
			for (uint32_t o = 0x4B00; o < 0x56A0; o += 0x60) if (ram[o] >= 0x80) printf(" %d.%d.%d", o < 0x4D40 ? 9 : o < 0x4F80 ? 2 : o < 0x5280 ? 0 : 1, ram[o + 1], (int)arcade(o + 0xC) - 64 + (int)(ram[symbol(symbols, "arcade_x")] | ram[symbol(symbols, "arcade_x") + 1] << 8));
			printf("\n");
		}
		for (uint32_t i = 0; i < 66; i += 2) if (word(at_wanted + i) != word(at_shown + i)) waits++;
		/* a player's feet out of the picture */
		for (int i = 0; i < 2; i++) { const int x = (int)(int16_t)word(at_x + (object[i] - 0x4A40) / 0x30) - (int)word(at_camera), y = (int)(int16_t)word(at_y + (object[i] - 0x4A40) / 0x30) - (int)word(at_camera + 2); if (ram[object[i]] >= 2 && (x < 0 || x > 255 || y > 224)) outside++; }
		{ static uint32_t phase = 99; if (word(at_phase) != phase) { phase = word(at_phase); printf("  frame %ld: phase %u, camera %u, part %u, lives %d %d\n", frame, phase, word(at_camera), ram[0x4880], arcade(0x49E0), arcade(0x49E8)); } }
		if (frame == frames - 1 && getenv("SOUNDS")) { for (int i = 0; i < 65536; i++) if (heard[i]) printf("%04X %ld\n", i, heard[i]); printf("\n"); }
		if (getenv("FLOOR") && frame % atol(getenv("FLOOR")) == 0)     /* the floor's cells round the players, and the scenery */
		{
			printf("floor at frame %ld, list %04X, scroll %04X %04X, street %u %u, camera %u %u\n", frame, iram[0x73] << 8 | iram[0x74], iram[0xAC] << 8 | iram[0xAD], iram[0xB2] << 8 | iram[0xB3], ram[symbol(symbols, "arcade_x")] | ram[symbol(symbols, "arcade_x") + 1] << 8, ram[symbol(symbols, "arcade_y")] | ram[symbol(symbols, "arcade_y") + 1] << 8, word(at_camera), word(at_camera + 2));
			for (uint32_t row = 0; row < 32; row++) { printf("  "); for (uint32_t column = 0; column < 64; column++) printf("%02X", ram[0x4000 + row * 64 + column]); printf("\n"); }
			for (uint32_t o = 0x4A40; o < 0x56A0; o += 0x60) if (ram[o]) printf("  %04X: flags %02X type %d character %02X anim %02X state %02X x %04X y %04X z %04X floor %04X attributes %02X\n", o, ram[o], ram[o + 1], ram[o + 4], ram[o + 5], ram[o + 0x30], arcade(o + 0xC), arcade(o + 0x11), arcade(o + 0x16), arcade(o + 0x18), ram[o + 9]);
		}
		if (getenv("AT") && atol(getenv("AT")) == frame)      /* what there is to draw, and the sprites */
		{
			for (uint32_t i = 0; i < 66; i += 2) if (word(at_wanted + i) || word(at_shown + i))
				printf("object %u: frame %02X:%04X shown %04X x %d y %d depth %04X\n", i / 2, at_place(symbol(symbols, "slot_wanted_bank") + i)[0], word(at_wanted + i), word(at_shown + i), (int16_t)word(at_x + i), (int16_t)word(at_y + i), word(symbol(symbols, "slot_depth") + i));
			for (uint32_t i = 0; i < 512; i += 4) if (at_place(at_oam + i + 1)[0] != 0xF0) printf("%u: %d %d %04X%s", i / 4, at_place(at_oam + i)[0], at_place(at_oam + i + 1)[0], word(at_oam + i + 2), i % 24 == 20 ? "\n" : "; ");
			printf("\n");
		}
		if (trace) printf("%ld pads %04X %04X | H %02X st%02X an%02X x%d y%d z%d v%d | B %02X st%02X an%02X x%d y%d z%d v%d | G %02X st%02X an%02X x%d y%d z%d v%d | cam %d work %llu\n", frame, pad[0], pad[1],
			ram[0x4B00], ram[0x4B30], ram[0x4B05], arcade(0x4B0C), arcade(0x4B11), arcade(0x4B16), ram[0x4B1B], ram[0x4BC0], ram[0x4BF0], ram[0x4BC5], arcade(0x4BCC), arcade(0x4BD1), arcade(0x4BD6), ram[0x4BDB],
			ram[0x4F80], ram[0x4FB0], ram[0x4F85], arcade(0x4F8C), arcade(0x4F91), arcade(0x4F96), ram[0x4F9B], word(symbol(symbols, "camera_x")), (unsigned long long)work);
	}
	int seen_states[3] = { 0 }, seen_animations[3] = { 0 };
	for (int i = 0; i < 3; i++) for (int k = 0; k < 256; k++) { seen_states[i] += states[i][k]; seen_animations[i] += animations[i][k]; }
	printf("the sprites' cells: %ld unpacked, %ld%s wrong; %.0f clocks each, %.1f a frame, %ld at most\n", unpacked, unlike, cells ? "" : " looked at, none", (double)cell_clocks / (double)(unpacked ? unpacked : 1), (double)unpacked / (double)frames, frame_most);
	if (strcmp(symbols, argv[2]) || getenv("REELS")) printf("the drawn screens: %u blanks without the next picture\n", word(symbol(symbols, "reel_late")));
	if (getenv("PROFILE")) { FILE *p = fopen(getenv("PROFILE"), "w"); for (uint32_t i = 0; i < 0x10000; i++) if (spent[i]) fprintf(p, "%04X %llu\n", i, (unsigned long long)(spent[i] / (uint64_t)(frames - (getenv("FROM") ? atol(getenv("FROM")) : 0)))); fclose(p); }
	printf("frames a ring of the sound was dry: %ld %ld, the tunes' %ld\n", late[0], late[1], late[2]);
	printf("%ld frames, seed %s: no stop; hits taken by 2P %ld, 1P %ld, goons %ld; goons gone %ld; 2P's lives lost %ld; states %d %d %d, animations %d %d %d; work %.0f clocks mean, %llu most (a frame's picture has 295,056), %ld over; NMI's DMA %u bytes at most; a player out of the picture %ld times\n",
		frames, argv[4], hits[0], hits[1], hits[2], beaten, lost, seen_states[0], seen_states[1], seen_states[2], seen_animations[0], seen_animations[1], seen_animations[2], (double)total / (double)frames, (unsigned long long)most, over, dma_most, outside);
	printf("  the SA-1's part %.0f clocks mean, %llu most\n", (double)busy_all / (double)frames, (unsigned long long)busy_top);
	printf("  goons that came, by type:"); for (int i = 0; i < 256; i++) if (came[i]) printf(" %d: %ld", i, came[i]);
	printf("; at once:"); for (int i = 0; i < 9; i++) if (at_once[i]) printf(" %d: %ld (%.0f clocks)", i, at_once[i], i ? (double)work_of[i] / (double)at_once[i] : 0.0);
	printf("\n  frames with a missile %ld, with a spark %ld; sprites %d at most, %d on a line at most, over 17 in %ld frames; frames of an object that waited for their cells %ld; frames with an object cut off %ld; camera %d\n", thrown, sparks, sprites, across, crowded, waits, cut_off, (int)word(at_camera));
	return 0;
}
