/**
 *    Name:        game/skip.c
 *    Description: whether a player's button skips what is on (a story)
 *    Version:     0.1.0
 *    Created:     06-11-2026
 *    Modified:    30-12-2026
 *    Author:      Sebastian Toyos
 *
 *    The Simpsons (arcade, Konami 1991): the game's 053248 program decompiled into C by
 *    tools/decompile.py, with the names of symbols.txt.
 */
#include "game.h"

/* After waiting A frames, whether a player in the game newly presses attack or jump (carry), which skips
   a story. */
void check_skip_4p(uint16_t wait, uint16_t *p_presses_addresses, uint32_t *p_skipped)
{
	uint16_t presses_addresses = (uint16_t)*p_presses_addresses;
	uint32_t skipped = *p_skipped;
	uint8_t player_bits = 0;

	if (skip_wait <= wait >> 8)
	{
		skip_wait++;
		skipped = 0u;
	}
	else
	{
		skip_player = 0u;
		player_bits = players_playing;
		for (;;)
		{
			if (skip_player == 4u)
			{
				skipped = 0u;
				break;
			}
			if ((player_bits & 1u) != 0u)
			{
				presses_addresses = player_presses_ADDRESS;
				if ((BYTE_VARIABLE(player_presses[(int8_t)((uint8_t)((uint32_t)skip_player << 1)) / 2])->value & 0x30u) != 0u)
				{
					skip_wait = 0u;
					skipped = 1u;
					break;
				}
			}
			player_bits = player_bits >> 1;
			skip_player++;
		}
	}
	*p_presses_addresses = presses_addresses;
	*p_skipped = skipped;
}

/* After waiting A frames, whether a player in the game newly presses attack or jump (carry), which skips
   a story. */
void check_skip_2pa(uint16_t *p_presses_addresses, uint16_t *p_wait, uint32_t *p_skipped)
{
	uint16_t presses_addresses = (uint16_t)*p_presses_addresses;
	uint16_t wait = (uint16_t)*p_wait;
	uint32_t skipped = *p_skipped;
	uint8_t a = 0, player_bits = 0;
	uint8_t t1 = 0;

	player_bits = (uint8_t)wait;
	if (skip_wait <= wait >> 8)
	{
		skip_wait++;
		skipped = 0u;
		wait = player_bits;
	}
	else
	{
		skip_player = 0u;
		player_bits = players_playing;
		for (;;)
		{
			if (skip_player == 4u)
			{
				skipped = 0u;
				wait = player_bits;
				break;
			}
			if ((player_bits & 1u) != 0u)
			{
				presses_addresses = player_presses_ADDRESS_2pa;
				t1 = BYTE_VARIABLE(player_presses[(int8_t)((uint8_t)((uint32_t)skip_player << 1)) / 2])->value & 0x30u;
				a = t1;
				if (t1 != 0u)
				{
					skip_wait = 0u;
					skipped = 1u;
					wait = ((uint32_t)(uint8_t)~a << 8) | player_bits;
					break;
				}
			}
			player_bits = player_bits >> 1;
			skip_player++;
		}
	}
	*p_presses_addresses = presses_addresses;
	*p_wait = wait;
	*p_skipped = skipped;
}
