/* what layers.c writes before a frame's pictures */
#include <stdint.h>
typedef struct
{
	uint32_t number; uint8_t state[16];         /* the frame; the arcade's 4800-480F: what the game is doing */
	uint16_t x[3], y[3];                        /* the text layer's, A's and B's scroll: the map's pixel at the screen's first */
	uint16_t uneven, background;                /* a layer's rows (1, 2, 4) or columns (8...) scroll apart; the background's pen */
	uint8_t priority[4];                        /* the layers' (a low one is near) */
	int32_t sound_count; uint16_t sounds[8];    /* the commands to the sound board */
	int32_t lines;                              /* A's lines are torn apart (below) */
	uint16_t palette[4096];                     /* and the same in the shade */
} frame_head;
