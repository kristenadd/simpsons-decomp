/* layers: the arcade's picture taken apart, frame by frame, for reel.cpp.
   layers ASSETS SCRIPT FIRST LAST: runs the project's own game (runtime/, src/) with a script and writes to stdout, for each
   frame from FIRST to LAST, a 'frame_head' and four pictures of 320 x 224 pens (FFFF: seen through): the text layer, A, B,
   the sprites; then a byte a pixel, the layers a sprite's pixel is behind (1 the lowest, 2, 4 the nearest one). */
#include "../../../runtime/src/video.c"
#include "game/game.h"
#include "simpsons/program.h"
#include "simpsons/script.h"
#include <stdio.h>
#include <stdlib.h>
#include "layers.h"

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
		for (int i = 0; i < COLOURS; i++) head.palette[i] = palette_colour(i) & 0x7FFF;
		head.background = (uint16_t)(16 * 32 * (simpsons_board.priority[9] & 3));
		for (int map = 0; map < 3; map++)
		{
			const layer *own = &g_layers[map]; head.priority[map] = simpsons_board.priority[2 + map] & 0x3F;
			head.x[map] = (uint16_t)wrap(-effective_rowscroll(own, 0, own->flipped), MAP_WIDTH);
			head.y[map] = (uint16_t)wrap(CLIP_TOP - effective_colscroll(own, 0, own->flipped), MAP_HEIGHT);
			for (int i = 1; i < own->rows; i++) if (own->rowscroll[i] != own->rowscroll[0]) head.uneven |= 1 << map;
			for (int i = 1; i < own->cols; i++) if (own->colscroll[i] != own->colscroll[0]) head.uneven |= 8 << map;
		}
		fwrite(&head, sizeof(head), 1, stdout);
		for (int map = 0; map < 3; map++) { empty(); draw_layer(map, 1); put(0xFFFF); }
		/* the sprites alone, over nothing: with every layer's bit set in turn, whether that layer hides them */
		empty(); draw_sprites(); put(0xFFFF);
		static uint16_t all[BITMAP_HEIGHT * BITMAP_WIDTH]; memcpy(all, g_bitmap, sizeof(all)); memset(g_behind, 0, sizeof(g_behind));
		for (int bit = 1; bit < 8; bit <<= 1)
		{
			empty(); memset(g_priority, bit, sizeof(g_priority)); draw_sprites();
			for (int i = 0; i < BITMAP_HEIGHT * BITMAP_WIDTH; i++) if (all[i] != 0xFFFF && g_bitmap[i] == 0xFFFF) g_behind[i] |= bit;
		}
		for (int y = 0; y < 224; y++) fwrite(&g_behind[(CLIP_TOP + y) * BITMAP_WIDTH], 1, 320, stdout);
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
