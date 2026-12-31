/*
Name:        notes.c
Description: packs a song's notes (convert_sound.py) as sound.s unpacks them: a byte of 8 flags, the lowest first, then what they tell
             of: 1 a byte as it is, 0 two bytes: how far back (12 bits, the low byte first) and, in the last 4, how many less 3

Usage: sound_notes WINDOW [more] < bytes > packed; with "more" the flags have to come out even
*/
#include <stdio.h>
#include <stdlib.h>
#define MOST 18
static unsigned char in[1 << 20], out[1 << 21];
static int length_at[1 << 20], from_at[1 << 20], taken[1 << 20], cost[(1 << 20) + 1];
int main(int argc, char **argv)
{
	const int window = argc > 1 ? atoi(argv[1]) : 0, size = (int)fread(in, 1, sizeof(in), stdin);
	for (int at = 0; at < size; at++)
		for (int from = at > window ? at - window : 0; from < at && length_at[at] < MOST; from++)
		{
			int length = 0;
			while (length < MOST && at + length < size && in[from + length] == in[at + length]) length++;
			if (length > length_at[at]) { length_at[at] = length; from_at[at] = from; }
		}
	/* the cheapest way to the end */
	for (int at = size - 1; at >= 0; at--)
	{
		cost[at] = cost[at + 1] + 9; taken[at] = 1;
		for (int length = 3; length <= length_at[at]; length++)
			if (cost[at + length] + 17 < cost[at]) { cost[at] = cost[at + length] + 17; taken[at] = length; }
	}
	/* the last flags are to be used up, as what comes after these bytes begins with new ones: some copies leave their last byte to
	   a token of its own */
	int tokens = 0;
	for (int at = 0; at < size; at += taken[at]) tokens++;
	for (int at = 0; at < size && tokens % 8; at += taken[at])
		if (taken[at] > 3) { taken[at + taken[at] - 1] = 1; taken[at]--; tokens++; }
	if (tokens % 8 && argc > 2) { fprintf(stderr, "notes.c: %d flags are left over\n", 8 - tokens % 8); return 1; }
	int made = 0, flags = 0, bit = 8;
	for (int at = 0; at < size; at += taken[at])
	{
		if (bit == 8) { flags = made++; out[flags] = 0; bit = 0; }
		if (taken[at] == 1) { out[flags] |= 1 << bit; out[made++] = in[at]; }
		else
		{
			const int back = at - from_at[at];
			out[made++] = back & 255; out[made++] = back >> 8 | (taken[at] - 3) << 4;
		}
		bit++;
	}
	fwrite(out, 1, (size_t)made, stdout);
	return 0;
}
