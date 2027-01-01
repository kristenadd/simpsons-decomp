/* check: runs the translated enemy updates on the arcade's RAM before each, and compares the RAM after with the arcade's
   (capture.py's files). check IMAGE SYMBOLS CAPTURE [ROUTINE] [-v | -every: all the enemies' updates, not the goon's alone]
   ROUTINE: what the capture is of, if not an enemy's update; the scratch of animate_enemy (480E on) is not compared, nor
   what move_objects counts the arcade's sprite records with (48F4 on), which the console has not
   A small 65816 of native mode with 16-bit X and Y. The arcade's code runs on the cartridge's SA-1: 2 clocks for the ROM,
   its own RAM and inside cycles, 4 for the cartridge's RAM (bank 40), which has the arcade's. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define STATE 0x210C
static uint8_t bwram[0x20000], iram[0x800], *rom;
#define ram bwram
static int on_sa1 = 1;      /* which of the console's two CPUs runs (play.c has both) */
static int stops; static long rom_size, LISTS, PAGE, FIXED_ROM, WINDOW_ROM, TRAPPED, STOPPED[16];
static uint32_t X, Y, S, PC, D, DB, PB, C;
static int N, V, Z, CY, M;
static uint64_t clocks;
static uint8_t wram[0x20000], sa1_registers[0x100];
static uint32_t arithmetic_a, arithmetic_low, arithmetic_rest;     /* 2251, 2306, 2308 */
static int fault, sa1_dma_done; static uint32_t gathered_at;

static uint8_t g_blocks[4] = { 0, 1, 2, 3 };
/* where a bank's upper half is in the cartridge: 00-1F, 20-3F, 80-9F and A0-BF are its first four megabytes, or with 80 in 2220-2223
   the one those show in C0-FF too */
static long half_of(uint32_t bank)
{
	const uint32_t area = (bank >> 5 & 1) | (bank >> 6 & 2);
	return (long)(g_blocks[area] & 0x80 ? g_blocks[area] & 7 : area) << 20 | (long)(bank & 0x1F) << 15;
}
static uint8_t rd(uint32_t a)
{
	const uint32_t bank = a >> 16 & 0xFF, low = a & 0xFFFF;
	if (gathered_at && on_sa1 && (PC >= 0x8000 || PB >= 0xC0) && bank == 0x40 && low >= gathered_at && low < gathered_at + 0x3000) fault = 9;      /* (play.c's: main.s has the sprites' cells there) */
	if (bank >= 0x40 && bank < 0x50) { clocks += on_sa1 ? 4 : 8; return bwram[a & 0x1FFFF]; }
	if (!on_sa1 && (bank == 0x7E || bank == 0x7F)) { clocks += 8; return wram[a & 0x1FFFF]; }
	if ((bank & 0x7F) < 0x40)
	{
		if (low < 0x2000 && !on_sa1) { clocks += 8; return wram[low]; }
		if (low < 0x800 || (low >= 0x3000 && low < 0x3800)) { clocks += on_sa1 ? 2 : 6; return iram[low & 0x7FF]; }
		if (low >= 0x6000 && low < 0x8000) { clocks += on_sa1 ? 4 : 8; return bwram[low - 0x6000]; }
		if (on_sa1 && low >= 0x2300 && low < 0x2310)
		{
			clocks += 2;
			switch (low) { case 0x2301: return sa1_dma_done; case 0x2306: return arithmetic_low; case 0x2307: return arithmetic_low >> 8; case 0x2308: return arithmetic_rest; case 0x2309: return arithmetic_rest >> 8; }
		}
		if (low >= 0x8000)
		{
			const long at = (rom_size > 0x400000 ? half_of(bank) : (long)((bank & 0x3F) + (bank & 0x80 && rom_size > 0x200000 ? 0x40 : 0)) * 0x8000) + (long)low - 0x8000;
			clocks += on_sa1 ? 2 : 8;
			if ((long)at < rom_size) return rom[at];
		}
	}
	if (bank >= 0xC0)               /* the cartridge in banks of 64 KB: four megabytes of its eight, the SA-1's 2220-2223 */
	{
		const long at = (long)(g_blocks[bank >> 4 & 3] & 7) << 20 | (long)(a & 0xFFFFF);
		if (at < rom_size) { clocks += on_sa1 ? 2 : 8; return rom[at]; }
	}
	fault = 1; return 0;
}
static void wr(uint32_t a, uint8_t v)
{
	const uint32_t bank = a >> 16 & 0xFF, low = a & 0xFFFF;
	if (bank >= 0x40 && bank < 0x50) { clocks += on_sa1 ? 4 : 8; bwram[a & 0x1FFFF] = v; return; }
	if (!on_sa1 && (bank == 0x7E || bank == 0x7F)) { clocks += 8; wram[a & 0x1FFFF] = v; return; }
	if ((bank & 0x7F) < 0x40)
	{
		if (low < 0x2000 && !on_sa1) { clocks += 8; wram[low] = v; return; }
		if (low < 0x800 || (low >= 0x3000 && low < 0x3800)) { clocks += on_sa1 ? 2 : 6; iram[low & 0x7FF] = v; return; }
		if (low >= 0x6000 && low < 0x8000) { clocks += on_sa1 ? 4 : 8; bwram[low - 0x6000] = v; return; }
		if (low >= 0x2200 && low < 0x2300)
		{
			clocks += on_sa1 ? 2 : 6; sa1_registers[low & 0xFF] = v;
			if (low == 0x2237 && sa1_registers[0x30] == 0x84)       /* its DMA, ROM to the cartridge's RAM */
			{
				const uint8_t *r = sa1_registers + 0x32;
				const uint32_t from = r[0] | r[1] << 8 | r[2] << 16, to = r[3] | r[4] << 8;
				for (int i = 0; i < (r[6] | r[7] << 8); i++) bwram[(to + i) & 0xFFFF] = rd(from + i);
				clocks += 2 * (r[6] | r[7] << 8); sa1_dma_done = 0x20;
			}
			if (low == 0x220B && v & 0x20) sa1_dma_done = 0;
			if (low == 0x2254)      /* the arithmetic: 2250 1 divides, 0 multiplies, with signs */
			{
				const int32_t x = (int16_t)(sa1_registers[0x51] | sa1_registers[0x52] << 8);
				const uint32_t y = sa1_registers[0x53] | (uint32_t)v << 8;
				if (sa1_registers[0x50] & 1)
				{
					if (!y || x < 0) { fault = 6; return; }       /* (its rounding of these: not used) */
					arithmetic_low = (uint32_t)x / y; arithmetic_rest = (uint32_t)x % y;
				}
				else { const uint32_t p = (uint32_t)(x * (int16_t)y); arithmetic_low = p & 0xFFFF; arithmetic_rest = p >> 16; }
			}
			return;
		}
	}
	fault = 2;
}
static void in(int n) { clocks += (on_sa1 ? 2 : 6) * n; }
static uint32_t f8(void) { const uint32_t v = rd(PB << 16 | PC); PC = (PC + 1) & 0xFFFF; return v; }
static uint32_t f16(void) { const uint32_t v = f8(); return v | f8() << 8; }
static uint32_t r16(uint32_t a) { const uint32_t v = rd(a); return v | rd((a + 1) & 0xFFFFFF) << 8; }
static uint32_t r16z(uint32_t a) { const uint32_t v = rd(a & 0xFFFF); return v | rd((a + 1) & 0xFFFF) << 8; }
static void w16(uint32_t a, uint32_t v) { wr(a, v); wr((a + 1) & 0xFFFFFF, v >> 8); }
static void push(uint32_t v) { wr(S, v); S = (S - 1) & 0xFFFF; }
static uint32_t pull(void) { S = (S + 1) & 0xFFFF; return rd(S); }
static void push16(uint32_t v) { push(v >> 8 & 255); push(v & 255); }
static uint32_t pull16(void) { const uint32_t v = pull(); return v | pull() << 8; }
static void nz(uint32_t v, int wide) { Z = !(v & (wide ? 0xFFFF : 0xFF)); N = v >> (wide ? 15 : 7) & 1; }
static void setA(uint32_t v) { C = M ? (C & 0xFF00) | (v & 0xFF) : v & 0xFFFF; nz(v, !M); }
static uint32_t getA(void) { return M ? C & 0xFF : C; }
static uint32_t get(uint32_t a) { return M ? rd(a) : r16(a); }
static void put(uint32_t a, uint32_t v) { if (M) wr(a, v); else w16(a, v); }

/* the place an opcode's mode gives (cc = 01's columns and the others') */
static uint32_t dp(void) { const uint32_t d = f8(); if (D & 255) in(1); return (D + d) & 0xFFFF; }
static uint32_t mode(int m, int store)
{
	uint32_t a, b;
	switch (m)
	{
		case 0x01: a = dp(); in(1); return DB << 16 | r16z(a + X);
		case 0x03: a = f8(); in(1); return (S + a) & 0xFFFF;
		case 0x05: return dp();
		case 0x07: a = dp(); b = r16z(a); return b | rd((a + 2) & 0xFFFF) << 16;
		case 0x17: a = dp(); b = r16z(a); return ((b | rd((a + 2) & 0xFFFF) << 16) + Y) & 0xFFFFFF;
		case 0x0D: return DB << 16 | f16();
		case 0x0F: a = f16(); return a | f8() << 16;
		case 0x11: a = dp(); b = r16z(a); if (store || 1) in(1); return ((DB << 16 | b) + Y) & 0xFFFFFF;
		case 0x12: a = dp(); return DB << 16 | r16z(a);
		case 0x15: a = dp(); in(1); return (a + X) & 0xFFFF;
		case 0x19: a = f16(); in(1); return ((DB << 16 | a) + Y) & 0xFFFFFF;
		case 0x1D: a = f16(); in(1); return ((DB << 16 | a) + X) & 0xFFFFFF;
		case 0x1F: a = f16(); a |= f8() << 16; return (a + X) & 0xFFFFFF;
	}
	fault = 3; return 0;
}
static void adc(uint32_t v)
{
	const uint32_t top = M ? 0x80 : 0x8000, mask = M ? 0xFF : 0xFFFF, a = getA(), r = a + (v & mask) + CY;
	V = (~(a ^ v) & (a ^ r) & top) != 0; CY = r > mask; setA(r & mask);
}
static void cmp(uint32_t a, uint32_t v, int wide) { const uint32_t mask = wide ? 0xFFFF : 0xFF; CY = (a & mask) >= (v & mask); nz(a - v, wide); }
static uint32_t shift(int op, uint32_t v)
{
	const uint32_t top = M ? 0x80 : 0x8000; uint32_t r = v;
	switch (op)
	{
		case 0: CY = (v & top) != 0; r = v << 1; break;
		case 1: r = v << 1 | (uint32_t)CY; CY = (v & top) != 0; break;
		case 2: CY = v & 1; r = v >> 1; break;
		case 3: r = v >> 1 | (CY ? top : 0); CY = v & 1; break;
		case 6: r = v - 1; break;
		case 7: r = v + 1; break;
	}
	nz(r, !M); return r;
}
static void branch(int taken) { const int8_t d = (int8_t)f8(); if (taken) { in(1); PC = (PC + d) & 0xFFFF; } }
static uint32_t flags(void) { return N << 7 | V << 6 | M << 5 | Z << 1 | CY; }
static void step(void)
{
	const uint32_t op = f8(), col = op & 0x1F;
	uint32_t a, v;
	if ((op & 3) == 1 || (op & 3) == 3 ? (col == 1 || col == 3 || col == 5 || col == 7 || col == 9 || col == 0xD || col == 0xF || col == 0x11 || col == 0x13 || col == 0x15 || col == 0x17 || col == 0x19 || col == 0x1D || col == 0x1F) : col == 0x12)
	{
		const int what = op >> 5;
		if (op == 0x89) { v = M ? f8() : f16(); Z = !(getA() & v); return; }
		if (what == 4) { a = mode(col, 1); put(a, getA()); return; }
		v = col == 9 ? (M ? f8() : f16()) : get(mode(col, 0));
		switch (what)
		{
			case 0: setA(getA() | v); return;
			case 1: setA(getA() & v); return;
			case 2: setA(getA() ^ v); return;
			case 3: adc(v); return;
			case 5: setA(v); return;
			case 6: cmp(getA(), v, !M); return;
			case 7: adc(~v & (M ? 0xFF : 0xFFFF)); return;
		}
	}
	switch (op)
	{
		case 0x0A: case 0x2A: case 0x4A: case 0x6A: in(1); setA(shift(op >> 5, getA())); return;
		case 0x1A: in(1); setA(getA() + 1); return;
		case 0x3A: in(1); setA(getA() - 1); return;
		case 0x06: case 0x26: case 0x46: case 0x66: case 0xC6: case 0xE6: a = mode(0x05, 1); goto rmw;
		case 0x0E: case 0x2E: case 0x4E: case 0x6E: case 0xCE: case 0xEE: a = mode(0x0D, 1); goto rmw;
		case 0x16: case 0x36: case 0x56: case 0x76: case 0xD6: case 0xF6: a = mode(0x15, 1); goto rmw;
		case 0x1E: case 0x3E: case 0x5E: case 0x7E: case 0xDE: case 0xFE: a = mode(0x1D, 1);
		rmw: v = get(a); in(1); put(a, shift(op >> 5, v)); return;
		case 0x24: v = get(mode(0x05, 0)); goto bit;
		case 0x2C: v = get(mode(0x0D, 0)); goto bit;
		case 0x34: v = get(mode(0x15, 0)); goto bit;
		case 0x3C: v = get(mode(0x1D, 0));
		bit: Z = !(getA() & v); N = v >> (M ? 7 : 15) & 1; V = v >> (M ? 6 : 14) & 1; return;
		case 0x64: put(mode(0x05, 1), 0); return;
		case 0x74: put(mode(0x15, 1), 0); return;
		case 0x9C: put(mode(0x0D, 1), 0); return;
		case 0x9E: put(mode(0x1D, 1), 0); return;
		case 0xA0: Y = f16(); nz(Y, 1); return;
		case 0xA2: X = f16(); nz(X, 1); return;
		case 0xA4: Y = r16(mode(0x05, 0)); nz(Y, 1); return;
		case 0xA6: X = r16(mode(0x05, 0)); nz(X, 1); return;
		case 0xAC: Y = r16(mode(0x0D, 0)); nz(Y, 1); return;
		case 0xAE: X = r16(mode(0x0D, 0)); nz(X, 1); return;
		case 0xBC: Y = r16(mode(0x1D, 0)); nz(Y, 1); return;
		case 0xBE: X = r16(mode(0x19, 0)); nz(X, 1); return;
		case 0x84: w16(mode(0x05, 1), Y); return;
		case 0x86: w16(mode(0x05, 1), X); return;
		case 0x8C: w16(mode(0x0D, 1), Y); return;
		case 0x8E: w16(mode(0x0D, 1), X); return;
		case 0xC0: cmp(Y, f16(), 1); return;
		case 0xE0: cmp(X, f16(), 1); return;
		case 0xC4: cmp(Y, r16(mode(0x05, 0)), 1); return;
		case 0xE4: cmp(X, r16(mode(0x05, 0)), 1); return;
		case 0xCC: cmp(Y, r16(mode(0x0D, 0)), 1); return;
		case 0xEC: cmp(X, r16(mode(0x0D, 0)), 1); return;
		case 0xC8: in(1); Y = (Y + 1) & 0xFFFF; nz(Y, 1); return;
		case 0x88: in(1); Y = (Y - 1) & 0xFFFF; nz(Y, 1); return;
		case 0xE8: in(1); X = (X + 1) & 0xFFFF; nz(X, 1); return;
		case 0xCA: in(1); X = (X - 1) & 0xFFFF; nz(X, 1); return;
		case 0xAA: in(1); X = C; nz(X, 1); return;
		case 0xA8: in(1); Y = C; nz(Y, 1); return;
		case 0x8A: in(1); setA(X); return;
		case 0x98: in(1); setA(Y); return;
		case 0x9B: in(1); Y = X; nz(Y, 1); return;
		case 0xBB: in(1); X = Y; nz(X, 1); return;
		case 0xEB: in(2); C = (C >> 8 | C << 8) & 0xFFFF; nz(C & 0xFF, 0); return;
		case 0x18: in(1); CY = 0; return;
		case 0x38: in(1); CY = 1; return;
		case 0xEA: in(1); return;
		case 0xC2: v = f8(); in(1); if (v & 0x20) M = 0; if (v & 1) CY = 0; return;
		case 0xE2: v = f8(); in(1); if (v & 0x20) M = 1; if (v & 1) CY = 1; return;
		case 0x10: branch(!N); return;
		case 0x30: branch(N); return;
		case 0x50: branch(!V); return;
		case 0x70: branch(V); return;
		case 0x80: branch(1); return;
		case 0x90: branch(!CY); return;
		case 0xB0: branch(CY); return;
		case 0xD0: branch(!Z); return;
		case 0xF0: branch(Z); return;
		case 0x4C: PC = f16(); return;
		case 0x6C: a = f16(); PC = r16z(a); return;
		case 0x20: a = f16(); in(1); push16((PC - 1) & 0xFFFF); PC = a; return;
		case 0x22: a = f16(); in(1); push(PB); v = f8(); push16((PC - 1) & 0xFFFF); PB = v; PC = a; return;
		case 0x6B: in(2); PC = (pull16() + 1) & 0xFFFF; PB = pull(); return;
		case 0x60: in(3); PC = (pull16() + 1) & 0xFFFF; return;
		case 0x48: in(1); if (M) push(C & 255); else push16(C); return;
		case 0x68: in(2); setA(M ? pull() : pull16()); return;
		case 0xDA: in(1); push16(X); return;
		case 0xFA: in(2); X = pull16(); nz(X, 1); return;
		case 0x5A: in(1); push16(Y); return;
		case 0x7A: in(2); Y = pull16(); nz(Y, 1); return;
		case 0x08: in(1); push(flags()); return;
		case 0x28: in(2); v = pull(); N = v >> 7 & 1; V = v >> 6 & 1; M = v >> 5 & 1; Z = v >> 1 & 1; CY = v & 1; return;
		case 0xD4: a = dp(); push16(r16z(a)); return;
		case 0xF4: push16(f16()); return;
	}
	fprintf(stderr, "opcode %02X at %02X:%04X\n", op, PB, PC - 1);
	fault = 4;
}
/* the tables of the other banks are elsewhere here (translate.py's OVERLAYS, moves.txt): the pointers to them that the
   objects keep */
static struct { int bank; uint32_t first, end; int by; } table_moves[64]; static int table_moves_count;
static uint32_t moved(int bank, uint32_t at)
{
	for (int i = 0; i < table_moves_count; i++) if (table_moves[i].bank == bank && at >= table_moves[i].first && at < table_moves[i].end) return at + (uint32_t)table_moves[i].by;
	return at;
}
static void move_pointers(uint8_t *work)
{
	for (uint32_t o = 0xD40; o < 0x16A0; o += 0x60)
	{
		const int bank = rom[FIXED_ROM + (o < 0xF80 ? 0x7596 : o < 0x1280 ? 0x73D1 : o < 0x1640 ? 0x74FA : 0x75CB) + (int8_t)work[o + 1]];
		for (int k = 0x2A; k <= 0x48; k += k == 0x32 ? 6 : k == 0x38 ? 16 : 4)
		{
			if ((k == 0x2E && bank != 31) || (k == 0x32 && (bank != 30 || (work[o + 1] != 232 && work[o + 1] != 233 && work[o + 1] != 42))) || (k == 0x38 && (bank != 21 || work[o + 1] != 253))) continue;      /* (an actor's script, a scripted object's, a door's) */
			const uint32_t at = moved(bank, (uint32_t)(work[o + (uint32_t)k] << 8 | work[o + (uint32_t)k + 1]));
			work[o + (uint32_t)k] = (uint8_t)(at >> 8);
		}
		if (bank == 22 && o >= 0x1280 && work[o + 1] == 6) work[o + 0x3E] = (uint8_t)(moved(bank, (uint32_t)(work[o + 0x3E] << 8 | work[o + 0x3F])) >> 8);      /* (what a shaken tree lets fall) */
		if (bank == 26 && work[o + 1] == 254) work[o + 0x2C] = (uint8_t)(moved(bank, (uint32_t)(work[o + 0x2C] << 8 | work[o + 0x2D])) >> 8);      /* (the head of the dream's boss's chain: its path) */
	}
}
/* the actors' places in their scripts (2E) */
static void move_scripts(uint8_t *work)
{
	for (uint32_t o = 0xA40; o < 0x1700; o += 0x60) for (int k = 0x2A; k <= 0x2E; k += 4)
		work[o + (uint32_t)k] = (uint8_t)(moved(31, (uint32_t)(work[o + (uint32_t)k] << 8 | work[o + (uint32_t)k + 1])) >> 8);
}
/* the results' places in their texts, in the bonus rounds (43), whose objects have other things where the scripts' are */
static void move_texts(uint8_t *work)
{
	for (uint32_t o = 0xF80; o < 0x1280; o += 0xC0) work[o + 0x43] = (uint8_t)(moved(16, (uint32_t)(work[o + 0x43] << 8 | work[o + 0x44])) >> 8);
}
static void move_players_scripts(uint8_t *work)
{
	/* (and whoever else it moves: their own code, of other banks, has no pointer there) */
	for (uint32_t o = 0xA40; o < 0x1640; o += o < 0xD40 ? 0xC0 : 0x60) if (o < 0xD40 || rom[FIXED_ROM + (o < 0xF80 ? 0x7596 : o < 0x1280 ? 0x73D1 : 0x74FA) + (int8_t)work[o + 1]] != 31) work[o + 0x2E] = (uint8_t)(moved(31, (uint32_t)(work[o + 0x2E] << 8 | work[o + 0x2F])) >> 8);
}
#ifndef STAGE_7
#define STAGE_7 0
#endif

#ifndef STAGE_5
#define STAGE_5 0     /* (type 32 is the bear in the fifth stage) */
#endif
static uint32_t trail[1024];      /* the last places run (-v) */
static int stopped(void) { const long at = (long)(PB << 16 | PC); for (int i = 0; i < 16; i++) if (STOPPED[i] && at == STOPPED[i]) return 1; return 0; }
static uint32_t big(const uint8_t *p) { return p[0] << 8 | p[1]; }
static uint8_t seen(uint32_t a)      /* the arcade's RAM as the translated code left it */
{
	if (a >= 0x4800 && a < 0x4900) return iram[a - 0x4800];
	return ram[a];
}
int main(int argc, char **argv)
{
	FILE *f = fopen(argv[1], "rb");
	long value; char name[128];
	const int verbose = argc > 4 && !strcmp(argv[argc - 1], "-v");
	/* (the cases before a frame are not looked at: those of the scenes before the stage, make.py) */
	const uint32_t from = getenv("CHECK_FROM") ? (uint32_t)atoi(getenv("CHECK_FROM")) : 0;
	const char *routine = argc > 4 && argv[4][0] != '-' ? argv[4] : NULL;
	long direct = -1;
	const int every = argc > 4 && (!strcmp(argv[4], "-every") || !strcmp(argv[argc - 1], "-every"));
	const int scripts = routine && (!strcmp(routine, "stage_1_events") || !strcmp(routine, "stage_2_events") || !strcmp(routine, "story_stage_2_end") || !strcmp(routine, "story_stage_1_end"));
	const int shades = routine && (!strcmp(routine, "stage_over") || !strcmp(routine, "stage_players_exit"));
	const int moves = routine && !strcmp(routine, "move_objects");
	const int plays = routine && !strcmp(routine, "player_run_all");
	const int spawns = routine && !strcmp(routine, "spawn_stage_objects");
	static uint8_t program[0x80000];
	const int animates = routine && !strcmp(routine, "animate_enemy");
	uint64_t total = 0, worst = 0, arcade = 0; uint32_t cases = 0, good = 0, trapped = 0, bad = 0, foreign = 0;
	fseek(f, 0, SEEK_END); rom_size = ftell(f); rewind(f); rom = malloc((size_t)rom_size); fread(rom, 1, (size_t)rom_size, f); fclose(f);
	f = fopen(argv[2], "r");
	while (fscanf(f, "al %lx .%127s\n", &value, name) == 2)
	{
		if (routine && !strcmp(name, routine)) direct = value;
		if (!strcmp(name, "ARCADE_PAGE")) PAGE = value;
		if (!strcmp(name, "TRAPPED")) TRAPPED = value;
		if (!strcmp(name, "FIXED_ROM")) FIXED_ROM = value;
		if (!strcmp(name, "ANIMATION_LIST")) LISTS = value & 0x3FFFFF;
		if (!strcmp(name, "WINDOW_ROM")) WINDOW_ROM = value;
		if (!strncmp(name, "stopped_", 8) && stops < 16) STOPPED[stops++] = value;      /* (a unit each) */
	}
	fclose(f);
	{
		char path[1024]; snprintf(path, sizeof(path), "%s", argv[1]); char *end = strrchr(path, '/');
		snprintf(end ? end + 1 : path, 64, "moves.txt");
		if (!(f = fopen(path, "r"))) { fprintf(stderr, "no %s\n", path); return 2; }
		while (fscanf(f, "%d %x %x %d", &table_moves[table_moves_count].bank, &table_moves[table_moves_count].first, &table_moves[table_moves_count].end, &table_moves[table_moves_count].by) == 4) table_moves_count++;
		fclose(f);
	}
	if (spawns)      /* program.bin, beside the image */
	{
		char path[1024]; snprintf(path, sizeof(path), "%s", argv[1]); char *end = strrchr(path, '/');
		snprintf(end ? end + 1 : path, 64, "program.bin");
		if (!(f = fopen(path, "rb")) || fread(program, 1, sizeof(program), f) != sizeof(program)) { fprintf(stderr, "no %s\n", path); return 2; }
		fclose(f);
	}
	f = fopen(argv[3], "rb");
	uint32_t head[3];
	/* -list FILE: the capture is of the file's routines, each case's place in its head */
	static char listed[0x80000 / 8][48]; static long labels[0x80000 / 8]; static uint32_t places[0x80000 / 8]; static uint32_t good_of[0x80000 / 8], bad_of[0x80000 / 8]; int count = 0;
	const int list = argc > 5 && !strcmp(argv[4], "-list");
	if (list)
	{
		FILE *g = fopen(argv[5], "r");
		while (fscanf(g, "%x %47s", &places[count], listed[count]) == 2) count++;
		fclose(g); g = fopen(argv[2], "r");
		while (fscanf(g, "al %lx .%127s\n", &value, name) == 2) for (int i = 0; i < count; i++) if (!strcmp(name, listed[i])) labels[i] = value;
		fclose(g);
	}
	const int phases = list && strstr(argv[5], ".phases") != NULL;      /* (a later stage's phases: the actors' scripts, and nothing left out) */
	int which = 0;
	static uint32_t trace[1 << 20]; static uint8_t pre[STATE], post[STATE];
	while (fread(head, 4, 3, f) == 3)
	{
		fread(trace, 4, head[2], f); fread(pre, 1, STATE, f); fread(post, 1, STATE, f);
		const uint32_t x = big(pre + 2), u = big(pre + 6), s = big(pre + 8), type = x >= 0x4000 && x < 0x6000 ? pre[12 + x - 0x4000 + 1] : 0;
		static const uint8_t goon[] = { 0, 2, 3, 22, 29, 31, 37, 44, 63, 233, 235 };
		const int known = x >= 0x5280 ? x < 0x5640 || type == 0 : x >= 0x4F80 ? memchr(goon, (int)type, sizeof(goon)) != NULL : type == 10;
		if (head[0] < from) { foreign++; continue; }
		if (phases && strstr(argv[5], "bonus")) { move_texts(pre + 12); move_texts(post + 12); }
		else if (scripts || phases) { move_scripts(pre + 12); move_scripts(post + 12); }
		else
		{
			move_pointers(pre + 12); move_pointers(post + 12);
			if (x == 0x5640 && type == 3) { move_players_scripts(pre + 12); move_players_scripts(post + 12); }     /* (an event of actors) */
		}
		if (animates ? (!rom[LISTS + 2 * pre[12 + x - 0x4000 + 4]] && !rom[LISTS + 2 * pre[12 + x - 0x4000 + 4] + 1]) : !routine && !every && !list && !known) { foreign++; continue; }
		if (list) { for (which = 0; which < count && places[which] != head[1]; which++) { } if (which == count || !labels[which]) { foreign++; continue; } direct = labels[which]; }
		memset(ram, 0xEE, sizeof(ram));
		memcpy(ram + 0x4000, pre + 12, 0x2000);
		memset(iram, 0xEE, sizeof(iram)); memcpy(iram, pre + 12 + 0x800, 0x100);
		memset(ram, 0, 0x100);          /* (0031: an arcade slip) */
		memset(ram + 0x4800, 0xEE, 0x100);
		memset(ram + 0x2700, 0, 0x1800);    /* no sprite records */
		memcpy(ram + 0x3F00, pre + 12 + 0x2000, 0x100);
		memcpy(ram + 0x8000, rom + FIXED_ROM, 0x8000);
		if (spawns) memcpy(ram + 0x6000, program + 27 * 0x2000, 0x2000);     /* (the stages' lists) */
		else memcpy(ram + 0x6000, rom + WINDOW_ROM, 0x2000);
		C = big(pre); X = x; Y = u; iram[0x30] = pre[5]; iram[0x31] = pre[4];
		S = 0x2F0; D = PAGE; DB = 0x40; PB = direct >= 0 ? (uint32_t)direct >> 16 : u == 0xF457 ? 0x86 : 0x80; M = 1; N = V = Z = CY = 0; fault = 0;
		push16(0xFFFE);
		const uint32_t entry = (u + (uint32_t)(int8_t)(C >> 8)) & 0xFFFF;
		PC = direct >= 0 ? (uint32_t)direct & 0xFFFF : ram[entry] | (uint32_t)ram[entry + 1] << 8;
		clocks = 0;
		uint64_t steps = 0;
		while (PC != 0xFFFF && !stopped() && !fault && steps < 200000) { trail[steps++ & 1023] = PB << 16 | PC; step(); }
		cases++; arcade += head[2];
		if (stopped())
		{
			trapped++;
			if (verbose) printf("trap: frame %u type %u at %02X%02X%02X, character %02X animation %02X\n", head[0], type, ram[TRAPPED + 2], ram[TRAPPED + 1], ram[TRAPPED],
				pre[12 + x - 0x4000 + 4], pre[12 + x - 0x4000 + 5]);
			continue;
		}
		total += clocks; if (clocks > worst) worst = clocks;
		const int camera = phases && !strcmp(listed[which], "cemetery_scroll_update");
		int differences = 0; char text[400] = ""; size_t at = 0;
		if (fault || PC != 0xFFFF) { differences = 1; at += (size_t)snprintf(text + at, sizeof(text) - at, " fault %d at %04X", fault, PC); }
		else
		{
			for (uint32_t a = 0x4000; a < 0x6000; a++)
			{
				/* the palette's effects are left out (by_hand.s): what they count with. And the players' tables are 1000 lower
				   in the window (translate.py, MOVED): the pointer a second sprite (4AA0 and each C0 on) keeps at 64 - 60 */
				/* (the cemetery's camera is the console's own, own_3.s: the arcade's variables of it, and its scratch) */
				if (camera && (a == 0x4866 || a == 0x4892 || a == 0x489C || a == 0x489D || a == 0x48A5 || (a >= 0x48A9 && a < 0x48E8) || (a >= 0x48F0 && a < 0x4900))) continue;
				if (plays && (a == 0x487F || (a >= 0x48E8 && a < 0x48EB))) continue;
				if ((shades || type == 31 || (every && (type == 5 || type == 25 || (type == 32 && STAGE_5) || (type == 55 && x < 0x5280 && STAGE_7)))) && (a == 0x487F || a == 0x487E || (a >= x + 0x53 && a < x + 0x57) || (a >= 0x48E8 && a < (shades ? 0x48FC : 0x48F0)))) continue;      /* (boss_shade_by_vitality's own) */
				if (shades && (a == 0x487F || a == 0x48F0 || a == 0x48F1)) continue;
				if (type == 22 && a >= x + 0x1C && a < x + 0x23) continue;      /* (its setup runs into its routines' addresses) */
				if (plays && a >= 0x4AA4 && a < 0x4D40 && (a - 0x4AA4) % 0xC0 == 0 && post[12 + a - 0x4000] >= 0x7D && post[12 + a - 0x4000] < 0x80
					&& seen(a) == post[12 + a - 0x4000] - 0x10) continue;
				if ((spawns && a == 0x480E) || (moves && a >= 0x48F4 && a < 0x4900) || (animates && a >= 0x480E && a < 0x4900) || (a >= 0x482A && a < 0x4836) || (a >= 0x5C00 && a < s)) continue;    /* its own bytes; the stack below */
				if (seen(a) != post[12 + a - 0x4000] && differences++ < 8)
					at += (size_t)snprintf(text + at, sizeof(text) - at, " %04X %02X not %02X", a, seen(a), post[12 + a - 0x4000]);
			}
			for (uint32_t a = 0; a < 0x100; a++)
				if (ram[0x3F00 + a] != post[12 + 0x2000 + a] && differences++ < 8)
					at += (size_t)snprintf(text + at, sizeof(text) - at, " 18%02X %02X not %02X", a, ram[0x3F00 + a], post[12 + 0x2000 + a]);
			if (!routine && !list && X != big(post + 2)) { differences++; at += (size_t)snprintf(text + at, sizeof(text) - at, " X %04X not %04X", X, big(post + 2)); }
			if (S != 0x2F0) { differences++; at += (size_t)snprintf(text + at, sizeof(text) - at, " S %04X", S); }
		}
		if (list && !phases && differences && pre[12 + 0x80E] != 20 && !(pre[12 + 0x80E] == 21 && strstr(listed[which], "fat_goon")) && !(pre[12 + 0x80E] == 23 && type == 2)) { foreign++; continue; }    /* (an enemy of another bank read its own tables in the window) */
		if (differences) bad_of[which]++; else good_of[which]++;
		if (differences) { bad++; if (verbose || bad <= 12) printf("frame %u type %u X %04X:%s\n", head[0], type, x, text); }
		else good++;
		if (verbose && (fault || ((every || phases) && differences))) { printf("trail:"); for (int i = 1024; i > 0; i--) if (steps >= (uint64_t)i) printf(" %06X", trail[(steps - (uint64_t)i) & 1023]); printf(" S %04X X %04X Y %04X C %04X\n", S, X, Y, C); }
	}
	printf("%s: %u updates, %u the same, %u different, %u stopped at code not translated (%u of other enemies left out)\n", argv[3], cases, good, bad, trapped, foreign);
	for (int i = 0; i < count; i++) if (good_of[i] || bad_of[i]) printf("routine %s: %u the same, %u different\n", listed[i], good_of[i], bad_of[i]);
	if (cases > trapped)
		printf("  clocks an update: %.0f mean, %llu most; arcade instructions %.0f\n", (double)total / (cases - trapped), (unsigned long long)worst, (double)arcade / cases);
	return bad != 0;
}
