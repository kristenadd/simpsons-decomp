/* wave: a piece of a WAV (mono, 16 bits) as the Super Nintendo's compressed samples (BRR: 16 samples in 9 bytes), for convert_sound.py.
   Reads jobs from the standard input, a line each: IN.wav OUT.brr RATE FROM COUNT PEAK GROW LOOP FADE
     RATE   the samples per second to make; FROM the second it starts at; COUNT its samples, a multiple of 16
     PEAK   the highest value it is brought to, 0 to keep its own (the gain it took is written out)
     GROW   the envelope is undone by exp(GROW * seconds) (the console's own envelope puts it back)
     LOOP   the last LOOP samples repeat for ever (their end runs into what comes before them), 0 for none
     FADE   the last FADE samples fade out
   Writes "gain error" for each: the gain, and the error's level against the sound's, in dB. */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static double *g_in; static long g_count; static double g_rate; static char g_name[1024];
static void load(const char *path)
{
	unsigned char h[44]; FILE *f;
	if (!strcmp(path, g_name)) return;
	if (!(f = fopen(path, "rb")) || fread(h, 1, 44, f) != 44) { fprintf(stderr, "%s\n", path); exit(1); }
	const uint32_t bytes = h[40] | h[41] << 8 | h[42] << 16 | (uint32_t)h[43] << 24;
	int16_t *data = malloc(bytes); g_count = (long)fread(data, 2, bytes / 2, f); fclose(f);
	g_rate = h[24] | h[25] << 8 | h[26] << 16; g_in = realloc(g_in, (size_t)(g_count + 1) * sizeof(double));
	for (long i = 0; i < g_count; i++) g_in[i] = data[i];
	free(data); snprintf(g_name, sizeof(g_name), "%s", path);
}
/* the sound at a second, through a windowed sinc that keeps what both rates hold */
static double at(double seconds, double rate)
{
	const double low = (rate < g_rate ? rate : g_rate) * 0.47 / g_rate, place = seconds * g_rate, half = 12 / (2 * low);
	double sum = 0, weights = 0;
	for (long i = (long)ceil(place - half); i <= (long)floor(place + half); i++)
	{
		const double d = i - place, x = 2 * M_PI * low * d, w = (fabs(x) < 1e-9 ? 1 : sin(x) / x) * (0.5 + 0.5 * cos(M_PI * d / half));
		weights += w; if (i >= 0 && i < g_count) sum += w * g_in[i];
	}
	return weights ? sum / weights : 0;
}
static int decode(int filter, int shift, int nibble, int p1, int p2half)
{
	int s = (nibble << shift) >> 1;
	switch (filter)
	{
	case 1: s += p1 >> 1; s += -p1 >> 5; break;
	case 2: s += p1; s -= p2half; s += p2half >> 4; s += (p1 * -3) >> 6; break;
	case 3: s += p1; s -= p2half; s += (p1 * -13) >> 7; s += (p2half * 3) >> 4; break;
	default: break;
	}
	s = s < -32768 ? -32768 : s > 32767 ? 32767 : s;
	return (int16_t)(s * 2);
}
int main(void)
{
	char in[1024], out[1024]; double rate, from, peak, grow; long count, loop, fade;
	while (scanf(" %1023s %1023s %lf %lf %ld %lf %lf %ld %ld", in, out, &rate, &from, &count, &peak, &grow, &loop, &fade) == 9)
	{
		load(in); if (count & 15 || loop & 15) { fprintf(stderr, "%s: not whole blocks\n", out); return 1; }
		double *raw = calloc((size_t)count + 2, sizeof(double)), *s = calloc((size_t)count, sizeof(double)), high = 0;
		for (long i = -1; i <= count; i++) { const double t = i / rate; if (i >= 0 || loop) { const double v = at(from + t, rate) * exp(grow * t); if (i >= 0 && i <= count) raw[i] = v; } }
		for (long i = 0; i < loop; i++) { const long a = count - loop + i; const double w = (double)(i + 1) / loop; if (a - loop >= 0) raw[a] = raw[a] * (1 - w) + raw[a - loop] * w; }
		for (long i = 0; i < fade; i++) raw[count - 1 - i] *= (double)i / fade;
		if (loop) raw[count] = raw[count - loop]; else raw[count] = 0;
		/* the console's interpolation dulls the highs: they are raised before */
		for (long i = 0; i < count; i++) { const double b = i ? raw[i - 1] : 0; s[i] = 1.44 * raw[i] - 0.22 * (b + raw[i + 1]); if (fabs(s[i]) > high) high = fabs(s[i]); }
		const double gain = peak > 0 && high > 0 ? peak / high : 1;
		FILE *f = fopen(out, "wb"); int p1 = 0, p2 = 0; double noise = 0, sound = 1e-9;
		for (long b = 0; b < count; b += 16)
		{
			double best = 1e300; unsigned char block[9] = { 0 }; int e1 = 0, e2 = 0;
			const int plain = b == 0 || (loop && b == count - loop);
			for (int filter = 0; filter < (plain ? 1 : 4); filter++)
				for (int shift = 0; shift <= 12; shift++)
				{
					int a1 = p1, a2 = p2; double error = 0; unsigned char try[9] = { 0 }; try[0] = (unsigned char)(shift << 4 | filter << 2);
					for (int i = 0; i < 16 && error < best; i++)
					{
						const double want = s[b + i] * gain; const int zero = decode(filter, shift, 0, a1, a2 >> 1);
						int guess = (int)lround((want - zero) / (double)(1 << shift)), chosen = 0; double least = 1e300; int value = 0;
						for (int g = guess - 1; g <= guess + 1; g++)
						{
							const int n = g < -8 ? -8 : g > 7 ? 7 : g, v = decode(filter, shift, n, a1, a2 >> 1); const double d = (v - want) * (v - want);
							if (d < least) { least = d; chosen = n; value = v; }
						}
						error += least; try[1 + i / 2] |= (unsigned char)((chosen & 15) << (i & 1 ? 0 : 4)); a2 = a1; a1 = value;
					}
					if (error < best) { best = error; memcpy(block, try, 9); e1 = a1; e2 = a2; }
				}
			p1 = e1; p2 = e2; noise += best; for (int i = 0; i < 16; i++) sound += s[b + i] * gain * s[b + i] * gain;
			if (b + 16 >= count) block[0] |= loop ? 3 : 1;
			fwrite(block, 1, 9, f);
		}
		fclose(f); printf("%.6f %.1f\n", gain, 10 * log10((noise + 1e-9) / sound)); free(raw); free(s);
	}
	return 0;
}
