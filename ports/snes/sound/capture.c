/* capture: what the arcade's sound program tells its chips for a sound command, for convert_sound.py.
   capture ASSETS SECONDS COMMAND LOG [WAV]: the command (hexadecimal, the word the game sends) to the game's own sound
   board (runtime/src/sound_board.c), and for SECONDS every write to the YM2151 ("F time register value") and the K053260
   ("P time register value"), the time in clocks of 3.579545 MHz since the command; the mix as a WAV if asked, mono at the chips' rate, or in stereo
   with a sixth argument (msu.py's).
   With COMMAND "-" LOG is instead what to play on the chips alone, in the same form, and the WAV is what they make, at the mix's level. */
#include "simpsons/ym2151.h"
#include "simpsons/k053260.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static void fm_write(simpsons_ym2151 *chip, int offset, uint8_t data);
static void pcm_write(simpsons_k053260 *chip, int offset, uint8_t data);
#define simpsons_ym2151_write fm_write
#define simpsons_k053260_write pcm_write
#include "../../../runtime/src/sound_board.c"
#undef simpsons_ym2151_write
#undef simpsons_k053260_write
#include "game/assets.h"
#include "game/data.h"
static FILE *g_log; static uint64_t g_from; static uint8_t g_register;
static void fm_write(simpsons_ym2151 *chip, int offset, uint8_t data)
{
	if (g_log && offset && g_register != 0x12 && g_register != 0x14) fprintf(g_log, "F %llu %02X %02X\n", (unsigned long long)(sound_cpu_access() - g_from), g_register, data);
	if (!offset) g_register = data;
	simpsons_ym2151_write(chip, offset, data);
}
static void pcm_write(simpsons_k053260 *chip, int offset, uint8_t data)
{
	if (g_log) fprintf(g_log, "P %llu %02X %02X\n", (unsigned long long)(sound_cpu_access() - g_from), offset, data);
	simpsons_k053260_write(chip, offset, data);
}
static void put(FILE *f, uint32_t v, int n) { while (n--) { fputc((int)(v & 255), f); v >>= 8; } }
static void wav(const char *path, const int16_t *data, size_t count, int channels)
{
	FILE *f = fopen(path, "wb"); const uint32_t rate = SIMPSONS_SOUND_CLOCK / 64;
	fwrite("RIFF", 1, 4, f); put(f, (uint32_t)(36 + 2 * count), 4); fwrite("WAVEfmt ", 1, 8, f); put(f, 16, 4); put(f, 1, 2); put(f, (uint32_t)channels, 2); put(f, rate, 4); put(f, 2 * channels * rate, 4); put(f, 2 * (uint32_t)channels, 2); put(f, 16, 2);
	fwrite("data", 1, 4, f); put(f, (uint32_t)(2 * count), 4); fwrite(data, 2, count, f); fclose(f);
}
int main(int argc, char **argv)
{
	const double seconds = atof(argv[2]);
	const int channels = argc > 6 ? 2 : 1; const size_t most = (size_t)(seconds * 56000 + 1000) * (size_t)channels;
	int16_t *mono = malloc(most * 2); size_t count = 0;
	simpsons_reset();
	const char *folder = argv[1];
	const game_assets_memory into[GAME_ASSETS_REGIONS] = {
		{ NULL, NULL }, { NULL, NULL }, { game_tiles, NULL }, { game_sprites, NULL }, { game_samples, NULL },
		{ game_eeprom, NULL }
	};
	const char *problem = game_assets_load_into(folder, into);
	if (problem) { fprintf(stderr, "%s\n", problem); return 1; }
	simpsons_version = (uint8_t)game_assets_set();
	simpsons_sound_data = game_assets_sound_at;
	if ((problem = simpsons_sound_init()) != NULL) { fprintf(stderr, "%s\n", problem); return 1; }
	if (!strcmp(argv[3], "-"))
	{
		FILE *in = fopen(argv[4], "r"); char kind; unsigned long long at = 0; unsigned r, v; const size_t total = (size_t)(seconds * SIMPSONS_SOUND_CLOCK / 64);
		int more = fscanf(in, " %c %llu %x %x", &kind, &at, &r, &v) == 4;
		for (; count < total; count++)
		{
			while (more && at <= count * 64)
			{
				if (kind == 'F') { simpsons_ym2151_write(&simpsons_sound.fm, 0, (uint8_t)r); simpsons_ym2151_write(&simpsons_sound.fm, 1, (uint8_t)v); }
				else simpsons_k053260_write(&simpsons_sound.pcm, (int)r, (uint8_t)v);
				more = fscanf(in, " %c %llu %x %x", &kind, &at, &r, &v) == 4;
			}
			int32_t fm[2], pcm[2]; simpsons_ym2151_generate(&simpsons_sound.fm, fm); simpsons_k053260_generate(&simpsons_sound.pcm, pcm);
			const int32_t sum = (2 * fm[0] + pcm[0] + pcm[1]) / 4; mono[count] = (int16_t)(sum < -32768 ? -32768 : sum > 32767 ? 32767 : sum);
		}
		fclose(in); wav(argv[5], mono, count, 1); return 0;
	}
	uint64_t cycles = 0; const uint64_t frame = SIMPSONS_CPU_CLOCK / 60;
	for (int i = 0; i < 90; i++) { cycles += frame; simpsons_board.cycles = cycles; simpsons_sound_end_frame(cycles); }
	const unsigned command = (unsigned)strtoul(argv[3], NULL, 16);
	simpsons_board.sound_ports[0] = (uint8_t)(command >> 8); simpsons_board.sound_ports[1] = (uint8_t)command;
	simpsons_sound_irq(); g_log = fopen(argv[4], "w"); g_from = sound_z80_time(cycles);
	for (int i = 0; i < (int)(seconds * 60); i++)
	{
		cycles += frame; simpsons_board.cycles = cycles; simpsons_sound_end_frame(cycles);
		size_t n; const int16_t *mix = simpsons_sound_mix(&n);
		if (channels == 2) { if (count + n < most) for (size_t k = 0; k < n; k++) mono[count++] = mix[k]; }
		else if (count + n / 2 < most) for (size_t k = 0; k < n; k += 2) mono[count++] = (int16_t)((mix[k] + mix[k + 1]) / 2);
	}
	fclose(g_log); if (argc > 5) wav(argv[5], mono, count, channels);
	return 0;
}
