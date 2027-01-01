/* layers: the arcade's picture taken apart, frame by frame, for reel.cpp.
   layers ASSETS SCRIPT FIRST LAST: runs the project's own game (runtime/, src/) with a script and writes to stdout, for each
   frame from FIRST to LAST, a 'frame_head' and four pictures of 320 x 224 pens (FFFF: seen through): the text layer, A, B,
   the sprites; then a byte a pixel, the layers a sprite's pixel is behind (1 the lowest, 2, 4 the nearest one).
   As the television is tuned each of A's lines has a scroll of its own, every other one half a map away. Then the head's
   'lines' is set, A is as it would be without, and a fifth picture has what is half a map away. */
#include "../../../runtime/src/video.c"
#include "game/game.h"
#include "simpsons/program.h"
#include "simpsons/script.h"
#include <stdio.h>
#include <stdlib.h>
#include "layers.h"
#define TORN_X 496          /* where A is when it is whole */

static uint64_t g_first, g_last; static simpsons_script *g_script; static uint32_t g_irqs; static uint8_t g_behind[BITMAP_HEIGHT * BITMAP_WIDTH];
static uint16_t g_sounds[8]; static int g_sound_count;

static void put(uint16_t clear)
{
	static uint16_t out[224 * 320];
	for (int i = 0; i < 224 * 320; i++) { const uint16_t pen = g_bitmap[(CLIP_TOP + i / 320) * BITMAP_WIDTH + i % 320]; out[i] = pen == clear ? 0xFFFF : pen; }
	fwrite(out, 2, 224 * 320, stdout);
}
static void empty(void) { for (int i = 0; i < BITMAP_HEIGHT * BITMAP_WIDTH; i++) g_bitmap[i] = 0xFFFF; memset(g_priority, 0, sizeof(g_priority)); }

static void frame_done(void)
{
	const uint64_t number = simpsons_board.frame;
	simpsons_script_apply(g_script, number); game_end_frame();
	if (simpsons_board.sound_irqs != g_irqs)
	{
		g_irqs = simpsons_board.sound_irqs;
		if (g_sound_count < 8) g_sounds[g_sound_count++] = (uint16_t)(simpsons_board.sound_ports[0] << 8 | simpsons_board.sound_ports[1]);
	}
	if (number >= g_first && number <= g_last)
	{
		frame_head head; memset(&head, 0, sizeof(head)); head.number = (uint32_t)number;
		for (int i = 0; i < 16; i++) head.state[i] = *simpsons_work_ram_byte((uint16_t)(0x4800 + i));
		memcpy(head.sounds, g_sounds, sizeof(g_sounds)); head.sound_count = g_sound_count; g_sound_count = 0;
		for (int i = 0; i < COLOURS; i++)
		{
			const int own = head.palette[i] = palette_colour(i) & 0x7FFF; head.palette[COLOURS + i] = 0;
			for (int k = 0; k < 15; k += 5) head.palette[COLOURS + i] |= (uint16_t)((int)((own >> k & 31) * SHADOW_FACTOR + 0.5f) << k);
		}
		head.background = (uint16_t)(16 * 32 * (simpsons_board.priority[9] & 3));
		for (int map = 0; map < 3; map++)
		{
			const layer *own = &g_layers[map]; head.priority[map] = simpsons_board.priority[2 + map] & 0x3F;
			head.x[map] = (uint16_t)wrap(-effective_rowscroll(own, 0, own->flipped), MAP_WIDTH);
			head.y[map] = (uint16_t)wrap(CLIP_TOP - effective_colscroll(own, 0, own->flipped), MAP_HEIGHT);
			for (int i = 1; i < own->rows; i++) if (own->rowscroll[i] != own->rowscroll[0]) head.uneven |= 1 << map;
			for (int i = 1; i < own->cols; i++) if (own->colscroll[i] != own->colscroll[0]) head.uneven |= 8 << map;
		}
		layer *torn = &g_layers[1]; static int own_rows[MAP_HEIGHT]; memcpy(own_rows, torn->rowscroll, sizeof(own_rows));
		if ((head.lines = head.uneven == 2))
		{
			head.uneven = 0; const int by = head.x[1] - TORN_X;
			for (int i = 0; i < torn->rows; i++) torn->rowscroll[i] = own_rows[0] + (torn->flipped ? by : -by);
			if (wrap(-effective_rowscroll(torn, 0, torn->flipped), MAP_WIDTH) != TORN_X) { fprintf(stderr, "layers: the torn lines\n"); exit(1); }
			head.x[1] = TORN_X;
		}
		fwrite(&head, sizeof(head), 1, stdout);
		static uint16_t under[BITMAP_HEIGHT * BITMAP_WIDTH];        /* what a sprite's shade falls on: B, or A, or nothing */
		for (int i = 0; i < BITMAP_HEIGHT * BITMAP_WIDTH; i++) under[i] = head.background;
		for (int map = 0; map < 3; map++)
		{
			empty(); draw_layer(map, 1); put(0xFFFF);
			if (map) for (int i = 0; i < BITMAP_HEIGHT * BITMAP_WIDTH; i++) if (g_bitmap[i] != 0xFFFF) under[i] = g_bitmap[i];
		}
		/* the sprites alone, over nothing: with every layer's bit set in turn, whether that layer hides them */
		static uint16_t all[BITMAP_HEIGHT * BITMAP_WIDTH];
		empty(); draw_sprites(); memcpy(all, g_bitmap, sizeof(all));
		for (int i = 0; i < BITMAP_HEIGHT * BITMAP_WIDTH; i++) g_bitmap[i] = 0;
		memset(g_priority, 0, sizeof(g_priority)); draw_sprites();
		for (int i = 0; i < BITMAP_HEIGHT * BITMAP_WIDTH; i++) if (all[i] == 0xFFFF && g_bitmap[i] == COLOURS) all[i] = under[i] + COLOURS;
		memcpy(g_bitmap, all, sizeof(all)); put(0xFFFF);
	 memset(g_behind, 0, sizeof(g_behind));
		for (int bit = 1; bit < 8; bit <<= 1)
		{
			empty(); memset(g_priority, bit, sizeof(g_priority)); draw_sprites();
			for (int i = 0; i < BITMAP_HEIGHT * BITMAP_WIDTH; i++) if (all[i] < COLOURS && g_bitmap[i] == 0xFFFF) g_behind[i] |= bit;
		}
		for (int y = 0; y < 224; y++) fwrite(&g_behind[(CLIP_TOP + y) * BITMAP_WIDTH], 1, 320, stdout);
		if (head.lines) { for (int i = 0; i < torn->rows; i++) torn->rowscroll[i] += 256; empty(); draw_layer(1, 1); put(0xFFFF); }
		memcpy(torn->rowscroll, own_rows, sizeof(own_rows));
	}
	if (number >= g_last) { fflush(stdout); exit(0); }
}

int main(int argc, char **argv)
{
	char error[256]; const char *problem;
	if (argc != 5) return 1;
	g_first = strtoull(argv[3], NULL, 10); g_last = strtoull(argv[4], NULL, 10);
	if ((problem = game_load(argv[1])) || (problem = game_reset(false, true))) { fprintf(stderr, "%s: %s\n", argv[1], problem); return 1; }
	if (!(g_script = simpsons_script_load(argv[2], error, sizeof(error)))) { fprintf(stderr, "%s\n", error); return 1; }
	simpsons_script_apply(g_script, 0); game_frame_done = frame_done; program_run(); return 3;
}
