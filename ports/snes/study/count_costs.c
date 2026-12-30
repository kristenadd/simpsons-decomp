/* count_costs COSTS FRAMES_OUT FUNCTIONS_OUT < kref --order: each frame's instructions, clocks (cost_model.py) and clocks
   by group of functions (speed.py's, tuned), and each function's. Reads "FRAME PLACE D=.... X=.... Y=.... U=....", as kref writes it. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define PLACES 0x80000
static uint32_t mechanical[PLACES], tuned[PLACES], byte_cost[PLACES], owner[PLACES];
static uint64_t function_count[PLACES], function_mechanical[PLACES], function_tuned[PLACES];
static uint8_t group[PLACES];

#define GROUPS 4

int main(int argc, char **argv)
{
	char line[160], name[96];
	unsigned place, m, t, b, f, flag;
	uint64_t frame = UINT64_MAX, count = 0, sum_m = 0, sum_t = 0, sums[GROUPS] = { 0 }, unpriced = 0;
	FILE *costs = fopen(argv[1], "r"), *frames = fopen(argv[2], "w"), *functions = fopen(argv[3], "w");

	if (argc < 4 || !costs || !frames || !functions)
		return 1;
	while (fgets(line, sizeof(line), costs))
		if (sscanf(line, "%x %u %u %u %x %95s %u", &place, &m, &t, &b, &f, name, &flag) == 7 && place < PLACES)
		{
			mechanical[place] = m; tuned[place] = t; byte_cost[place] = b; owner[place] = f; group[place] = (uint8_t)(flag % GROUPS);
		}
	while (fgets(line, sizeof(line), stdin))
	{
		char *at;
		const uint64_t now = strtoull(line, &at, 10);
		uint32_t extra = 0;

		place = (unsigned)strtoul(at, &at, 16);
		if (now != frame)
		{
			if (frame != UINT64_MAX)
			{
				fprintf(frames, "%llu %llu %llu %llu", (unsigned long long)frame, (unsigned long long)count,
					(unsigned long long)sum_m, (unsigned long long)sum_t);
				for (int i = 0; i < GROUPS; i++)
					fprintf(frames, " %llu", (unsigned long long)sums[i]);
				fputc('\n', frames);
			}
			frame = now;
			count = sum_m = sum_t = 0;
			memset(sums, 0, sizeof(sums));
		}
		if (place >= PLACES || !tuned[place])
		{
			unpriced += place >= PLACES || !owner[place];
			continue;
		}
		if (byte_cost[place])
		{
			const char *u = strstr(at, "U=");
			extra = u ? byte_cost[place] * (uint32_t)strtoul(u + 2, NULL, 16) : 0;
		}
		count++;
		sum_m += mechanical[place] + extra;
		sum_t += tuned[place] + extra;
		sums[group[place]] += tuned[place] + extra;
		f = owner[place];
		function_count[f]++;
		function_mechanical[f] += mechanical[place] + extra;
		function_tuned[f] += tuned[place] + extra;
	}
	for (f = 0; f < PLACES; f++)
		if (function_count[f])
			fprintf(functions, "%06X %llu %llu %llu\n", f, (unsigned long long)function_count[f],
				(unsigned long long)function_mechanical[f], (unsigned long long)function_tuned[f]);
	fprintf(functions, "unpriced %llu\n", (unsigned long long)unpriced);
	return 0;
}
