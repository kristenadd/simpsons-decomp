/**
 *    Name:        scenes/story_1.c
 *    Description: story 1: the opening
 *    Version:     0.1.0
 *    Created:     06-11-2026
 *    Modified:    30-12-2026
 *    Author:      Sebastian Toyos
 *
 *    The Simpsons (arcade, Konami 1991): the game's 053248 program decompiled into C by
 *    tools/decompile.py, with the names of symbols.txt.
 */
#include "game.h"

/* Story 1, the opening: runs its part; carry set when a part has ended and the next one starts. */
void story_1_4p(uint16_t controls_port)
{
	uint16_t scene_steps = 0;
	uint8_t scene_step = 0, part_done = 0, discarded_read = 0, old_scene_state = 0, discarded_read_2 = 0;

	scene_steps = story_1_states_ADDRESS;
	scene_step = io_read8(scene_state);
	switch ((int8_t)(uint8_t)((uint32_t)scene_step << 1))
	{
	case 0:
		story_1_set_up_street_4p_2pj(controls_port);
		break;
	case 2:
		story_1_street_4p_2pj(controls_port);
		break;
	case 4:
		story_1_redraw_4p_2p(scene_steps);
		break;
	case 6:
		story_1_rise_4p(controls_port);
		break;
	case 8:
		story_1_pan_4p(controls_port);
		break;
	case 10:
		story_1_end_4p(controls_port);
		break;
	case 12:
		story_1_rise_start_4p_2pj();
		break;
	case 14:
		story_1_rise_slow_down_4p(controls_port);
		break;
	case 16:
		story_1_rise_coast_4p();
		break;
	case 18:
		story_1_pan_right_4p_2pj(scene_steps);
		break;
	case 20:
		story_1_pan_wait_4p(scene_steps);
		break;
	case 22:
		story_1_end_start();
		break;
	case 24:
		story_1_end_sounds_4p_2pj();
		break;
	case 26:
	case 30:
	case 34:
	case 38:
		story_1_hide_text();
		break;
	case 28:
	case 32:
	case 36:
	case 40:
		story_1_show_text_4p_2pj();
		break;
	case 42:
		story_1_finish_4p(scene_steps);
		break;
	case 44:
		story_1_marge_4p(scene_steps);
		break;
	case 46:
		story_1_homer_4p(scene_steps);
		break;
	case 48:
		story_1_bart_4p_2p(scene_steps);
		break;
	case 50:
		story_1_lisa_4p(scene_steps);
		break;
	case 52:
		story_1_marge_walks_in_4p();
		break;
	case 54:
	case 60:
	case 64:
	case 68:
		story_1_character_done();
		break;
	case 56:
		story_1_homer_walks_in_4p();
		break;
	case 58:
		story_1_homer_stops(scene_steps);
		break;
	case 62:
		story_1_bart_walks_in_4p();
		break;
	case 66:
		story_1_lisa_walks_in_4p();
		break;
	case 70:
		story_1_smithers_4p(scene_steps);
		break;
	case 72:
		story_1_first_goon_4p(scene_steps);
		break;
	case 74:
		story_1_second_goon_4p(scene_steps);
		break;
	case 76:
		story_1_smithers_runs_in_4p();
		break;
	case 78:
		story_1_smithers_collide_4p(scene_steps);
		break;
	case 80:
		story_1_smithers_drop_4p(scene_steps);
		break;
	case 82:
		story_1_smithers_run_off_4p(scene_steps);
		break;
	case 84:
		story_1_smithers_gone();
		break;
	case 86:
		story_1_first_goon_appears_4p();
		break;
	case 88:
	case 96:
		story_1_goon_start_running(scene_steps);
		break;
	case 90:
	case 98:
		story_1_goon_run_off_4p(scene_steps);
		break;
	case 92:
	case 100:
		story_1_goon_gone();
		break;
	case 94:
		story_1_second_goon_appears_4p();
		break;
	case 102:
		story_1_text_appears_4p();
		break;
	case 104:
		story_1_text_sound_4p_2pj(scene_steps);
		break;
	case 106:
		story_1_text_goes(scene_steps);
		break;
	case 108:
		story_1_text_gone();
		break;
	case 110:
		story_1_dropped_object_fall_4p_2pj(scene_steps);
		break;
	case 112:
		story_1_dropped_object_gone(scene_steps);
		break;
	}
	part_done = io_read8(scene_wait);
	if (part_done == 0u)
		return;
	discarded_read = io_read8(scene_wait);
	io_write8(scene_wait, 0u);
	old_scene_state = io_read8(scene_state);
	io_write8(scene_state, old_scene_state + 1u);
	discarded_read_2 = io_read8(scene_substate);
	io_write8(scene_substate, 0u);
}

/* Story 1, the opening: runs its part; carry set when a part has ended and the next one starts. */
void story_1_2pa(uint16_t controls_port, uint16_t d)
{
	uint16_t scene_steps = 0;
	uint8_t scene_step = 0, part_done = 0, discarded_read = 0, old_scene_state = 0, discarded_read_2 = 0;

	scene_steps = story_1_states_ADDRESS_2pa;
	scene_step = io_read8(scene_state);
	switch ((int8_t)(uint8_t)((uint32_t)scene_step << 1))
	{
	case 0:
		story_1_set_up_street_2pa(controls_port, &scene_steps, &d);
		break;
	case 2:
		story_1_street_2pa(controls_port, &scene_steps, &d);
		break;
	case 4:
		story_1_redraw_2pa(&scene_steps, &d);
		break;
	case 6:
		story_1_rise_2pa(controls_port, &scene_steps, &d);
		break;
	case 8:
		story_1_pan_2pa(controls_port, &scene_steps, &d);
		break;
	case 10:
		story_1_end_2pa(controls_port, &scene_steps, &d);
		break;
	case 12:
		story_1_rise_start_2pa();
		break;
	case 14:
		story_1_rise_slow_down_2pa(controls_port);
		break;
	case 16:
		story_1_rise_coast_2pa((uint8_t)d);
		break;
	case 18:
		story_1_pan_right_2pa(&scene_steps, &d);
		break;
	case 20:
		story_1_pan_wait_2pa(&scene_steps, &d);
		break;
	case 22:
		story_1_end_start();
		break;
	case 24:
		story_1_end_sounds_2pa();
		break;
	case 26:
	case 30:
	case 34:
	case 38:
		story_1_hide_text();
		break;
	case 28:
	case 32:
	case 36:
	case 40:
		story_1_show_text_2pa(d);
		break;
	case 42:
		story_1_finish_2pa(&scene_steps, &d);
		break;
	case 44:
		story_1_marge_2pa(&scene_steps, &d);
		break;
	case 46:
		story_1_homer_2pa(&scene_steps, &d);
		break;
	case 48:
		story_1_bart_2pa(&scene_steps, &d);
		break;
	case 50:
		story_1_lisa_2pa(&scene_steps, &d);
		break;
	case 52:
		story_1_marge_walks_in_2pa(&scene_steps, &d);
		break;
	case 54:
	case 60:
	case 64:
	case 68:
		story_1_character_done();
		break;
	case 56:
		story_1_homer_walks_in_2pa(&scene_steps, &d);
		break;
	case 58:
		story_1_homer_stops(scene_steps);
		break;
	case 62:
		story_1_bart_walks_in_2pa(&scene_steps, &d);
		break;
	case 66:
		story_1_lisa_walks_in_2pa(&scene_steps, &d);
		break;
	case 70:
		story_1_smithers_2pa(&scene_steps, &d);
		break;
	case 72:
		story_1_first_goon_2pa(&scene_steps, &d);
		break;
	case 74:
		story_1_second_goon_2pa(&scene_steps, &d);
		break;
	case 76:
		story_1_smithers_runs_in_2pa(&scene_steps, &d);
		break;
	case 78:
		story_1_smithers_collide_2pa(scene_steps);
		break;
	case 80:
		story_1_smithers_drop_2pa(scene_steps, d);
		break;
	case 82:
		story_1_smithers_run_off_2pa(scene_steps);
		break;
	case 84:
		story_1_smithers_gone();
		break;
	case 86:
		story_1_first_goon_appears_2pa(&scene_steps, &d);
		break;
	case 88:
	case 96:
		story_1_goon_start_running(scene_steps);
		break;
	case 90:
	case 98:
		story_1_goon_run_off_2pa(scene_steps);
		break;
	case 92:
	case 100:
		story_1_goon_gone();
		break;
	case 94:
		story_1_second_goon_appears_2pa(&scene_steps, &d);
		break;
	case 102:
		story_1_text_appears_2pa(&scene_steps, &d);
		break;
	case 104:
		story_1_text_sound_2pa(scene_steps, d);
		break;
	case 106:
		story_1_text_goes(scene_steps);
		break;
	case 108:
		story_1_text_gone();
		break;
	case 110:
		story_1_dropped_object_fall_2pa(scene_steps);
		break;
	case 112:
		story_1_dropped_object_gone(scene_steps);
		break;
	}
	part_done = io_read8(scene_wait);
	if (part_done == 0u)
		return;
	discarded_read = io_read8(scene_wait);
	io_write8(scene_wait, 0u);
	old_scene_state = io_read8(scene_state);
	io_write8(scene_state, old_scene_state + 1u);
	discarded_read_2 = io_read8(scene_substate);
	io_write8(scene_substate, 0u);
}

/* Story 1's first part: the stage 1 street (scene 82) drawn, its palettes, sounds 9100 and 4600, and two
   objects (kind 04 animation 08, kind 0F animation 16); B0 frames. */
uint16_t story_1_set_up_street_4p(uint16_t palette_job)
{
	uint16_t command = 0, ignored16 = 0, ignored16_2 = 0, layer_and_columns = 0, record = 0, request = 0, scroll_x = 0, scroll_y = 0, street_object = 0;
	uint8_t old_part_done = 0;

	scroll_x = 0u;
	vector_set_scroll_x(scroll_x);
	scroll_y = 0x10u;
	vector_set_scroll_y(scroll_y);
	palette_request_kind = 1u;
	request = 0xE81u;
	palette_job = vector_palette_request(palette_job, request);
	palette_request_kind = 1u;
	request = 0x805u;
	vector_palette_request(palette_job, request);
	command = 0x9100u;
	vector_queue_sound_4p(command);
	command = 0x4600u;
	vector_queue_sound_4p(command);
	io_write8(colour_bases_back_sprites_fixed, 0x3Fu);
	io_write8(colour_bases_layers_a_b, 0x36u);
	map_scene = 0x82u;
	map_area = 0u;
	vector_set_layer_modes();
	layer_and_columns = 0x2Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
	layer_and_columns = 0x12Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
	io_write8(colour_bases_back_sprites_fixed, 0x13u);
	io_write8(colour_bases_layers_a_b, 0x2Cu);
	record = story_1_street_object_start_1_ADDRESS;
	story_put_object_4p(record);
	record = story_1_street_object_start_2_ADDRESS;
	street_object = story_put_object_4p(record);
	io_write8(scene_short_wait, 0xB0u);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	return street_object;
}

/* Story 1's first part: the stage 1 street (scene 82) drawn, its palettes, sounds 9100 and 4600, and two
   objects (kind 04 animation 08, kind 0F animation 16); B0 frames. */
uint16_t story_1_set_up_street_2pj(uint16_t palette_job)
{
	uint32_t zero = 0, negative = 0, overflow = 0, carry = 0;
	uint16_t command = 0, ignored16 = 0, ignored16_2 = 0, layer_and_columns = 0, record = 0, request = 0, scroll_x = 0, scroll_y = 0, street_object = 0;
	uint8_t old_part_done = 0;

	scroll_x = 0u;
	vector_set_scroll_x(scroll_x);
	scroll_y = 0x10u;
	vector_set_scroll_y(scroll_y);
	palette_request_kind = 1u;
	request = 0xE81u;
	palette_job = vector_palette_request(palette_job, request);
	palette_request_kind = 1u;
	request = 0x805u;
	vector_palette_request(palette_job, request);
	command = 0x9100u;
	vector_queue_sound_2pj(command, &zero, &negative, &overflow, &carry);
	command = 0x4600u;
	vector_queue_sound_2pj(command, &zero, &negative, &overflow, &carry);
	io_write8(colour_bases_back_sprites_fixed, 0x3Fu);
	io_write8(colour_bases_layers_a_b, 0x36u);
	map_scene = 0x82u;
	map_area = 0u;
	vector_set_layer_modes();
	layer_and_columns = 0x2Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
	layer_and_columns = 0x12Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
	io_write8(colour_bases_back_sprites_fixed, 0x13u);
	io_write8(colour_bases_layers_a_b, 0x2Cu);
	record = story_1_street_object_start_1_ADDRESS_2pj;
	story_put_object_4p(record);
	record = story_1_street_object_start_2_ADDRESS_2pj;
	street_object = story_put_object_4p(record);
	io_write8(scene_short_wait, 0xB0u);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	return street_object;
}

/* Story 1's first part: the stage 1 street (scene 82) drawn, its palettes, sounds 9100 and 4600, and two
   objects (kind 04 animation 08, kind 0F animation 16); B0 frames. */
void story_1_set_up_street_2pa(uint16_t palette_job, uint16_t *p_street_object, uint16_t *p_d)
{
	uint8_t b = 0;
	uint16_t command = 0, d = 0, ignored16 = 0, ignored16_2 = 0, ignored16_3 = 0, layer_and_columns = 0, record = 0, request = 0, scroll_x = 0, scroll_y = 0, street_object = 0;
	uint8_t old_part_done = 0;

	scroll_x = 0u;
	vector_set_scroll_x(scroll_x);
	scroll_y = 0x10u;
	vector_set_scroll_y(scroll_y);
	palette_request_kind = 1u;
	request = 0xE81u;
	palette_job = vector_palette_request(palette_job, request);
	palette_request_kind = 1u;
	request = 0x805u;
	vector_palette_request(palette_job, request);
	command = 0x9100u;
	vector_queue_sound_4p(command);
	command = 0x4600u;
	vector_queue_sound_4p(command);
	io_write8(colour_bases_back_sprites_fixed, 0x3Fu);
	io_write8(colour_bases_layers_a_b, 0x36u);
	map_scene = 0x82u;
	map_area = 0u;
	vector_set_layer_modes();
	layer_and_columns = 0x2Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
	layer_and_columns = 0x12Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
	io_write8(colour_bases_back_sprites_fixed, 0x13u);
	io_write8(colour_bases_layers_a_b, 0x2Cu);
	record = story_1_street_object_start_1_ADDRESS_2pa;
	story_put_object_2pa(record, &ignored16, &ignored16_3);
	record = story_1_street_object_start_2_ADDRESS_2pa;
	story_put_object_2pa(record, &street_object, &d);
	b = (uint8_t)d;
	io_write8(scene_short_wait, 0xB0u);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	d = 0xB000u | b;
	*p_street_object = street_object;
	*p_d = d;
}

/* Story 1's street: the family walks in from the right, Smithers runs in, stops, lets something fall and
   runs off to the right with his two goons, and a text shows; after B0 frames (or a button) the story's
   scene 81 is drawn with palette effect 3, sound 3F25, a text (kind 0E animation 25) and a screen shake,
   for 50 frames. */
uint16_t story_1_street_4p(uint16_t palette_job)
{
	uint32_t skipped = 0;
	uint8_t b = 0;
	uint16_t command = 0, effect_job = 0, ignored16 = 0, ignored16_2 = 0, layer_and_columns = 0, object = 0, record = 0, request = 0, wait = 0, x = 0;
	uint8_t street_wait = 0, old_part_done = 0;

	wait = 0x4000u | b;
	vector_check_skip_4p(wait, &ignored16, &skipped);
	if (skipped == 0u)
	{
		street_wait = io_read8(scene_short_wait);
		io_write8(scene_short_wait, street_wait - 1u);
		if (street_wait != 1u)
		{
			story_1_family_4p();
			story_1_runners_4p();
			story_1_text_4p();
			x = story_1_dropped_object_4p();
			return x;
		}
	}
	palette_request_kind = 1u;
	request = 0xF05u;
	vector_palette_request(palette_job, request);
	io_write8(colour_bases_back_sprites_fixed, 0x3Fu);
	io_write8(colour_bases_layers_a_b, 0x36u);
	layer_a_scroll_x = 0xFFF0u;
	layer_a_scroll_y = 0u;
	map_scene = 0x81u;
	map_area = 0u;
	vector_set_layer_modes();
	layer_and_columns = 0x2Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &effect_job);
	vector_clear_layer_b();
	io_write8(colour_bases_back_sprites_fixed, 0x13u);
	io_write8(colour_bases_layers_a_b, 0x2Cu);
	skip_wait = 0u;
	palette_request_kind = 2u;
	request = 3u;
	effect_job = vector_palette_request(effect_job, request);
	io_write16(scene_second_wait, effect_job);
	command = 0x3F25u;
	vector_queue_sound_4p(command);
	vector_clear_objects_4p(&ignored16, &ignored16_2);
	record = story_1_street_text_start_ADDRESS;
	object = story_put_object_4p(record);
	OBJECT(object)->y_speed = 0x180;
	screen_shake_on = 1u;
	screen_shake_kind = 1u;
	io_write8(scene_short_wait, 0x50u);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	return object;
}

/* Story 1's street: the family walks in from the right, Smithers runs in, stops, lets something fall and
   runs off to the right with his two goons, and a text shows; after B0 frames (or a button) the story's
   scene 81 is drawn with palette effect 3, sound 3F25, a text (kind 0E animation 25) and a screen shake,
   for 50 frames. */
uint16_t story_1_street_2pj(uint16_t palette_job)
{
	uint32_t zero = 0, negative = 0, overflow = 0, skipped = 0;
	uint8_t b = 0;
	uint16_t command = 0, effect_job = 0, ignored16 = 0, ignored16_2 = 0, layer_and_columns = 0, object = 0, record = 0, request = 0, wait = 0, x = 0;
	uint8_t street_wait = 0, old_part_done = 0;

	wait = 0x4000u | b;
	vector_check_skip_4p(wait, &ignored16, &skipped);
	if (skipped == 0u)
	{
		street_wait = io_read8(scene_short_wait);
		io_write8(scene_short_wait, street_wait - 1u);
		if (street_wait != 1u)
		{
			story_1_family_4p();
			story_1_runners_4p();
			story_1_text_4p();
			x = story_1_dropped_object_4p();
			return x;
		}
	}
	palette_request_kind = 1u;
	request = 0xF05u;
	vector_palette_request(palette_job, request);
	io_write8(colour_bases_back_sprites_fixed, 0x3Fu);
	io_write8(colour_bases_layers_a_b, 0x36u);
	layer_a_scroll_x = 0xFFF0u;
	layer_a_scroll_y = 0u;
	map_scene = 0x81u;
	map_area = 0u;
	vector_set_layer_modes();
	layer_and_columns = 0x2Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &effect_job);
	vector_clear_layer_b();
	io_write8(colour_bases_back_sprites_fixed, 0x13u);
	io_write8(colour_bases_layers_a_b, 0x2Cu);
	skip_wait = 0u;
	palette_request_kind = 2u;
	request = 3u;
	effect_job = vector_palette_request(effect_job, request);
	io_write16(scene_second_wait, effect_job);
	command = 0x3F25u;
	vector_queue_sound_2pj(command, &zero, &negative, &overflow, &skipped);
	vector_clear_objects_4p(&ignored16, &ignored16_2);
	record = story_1_street_text_start_ADDRESS_2pj;
	object = story_put_object_4p(record);
	OBJECT(object)->y_speed = 0x180;
	screen_shake_on = 1u;
	screen_shake_kind = 1u;
	io_write8(scene_short_wait, 0x50u);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	return object;
}

/* Story 1's street: the family walks in from the right, Smithers runs in, stops, lets something fall and
   runs off to the right with his two goons, and a text shows; after B0 frames (or a button) the story's
   scene 81 is drawn with palette effect 3, sound 3F25, a text (kind 0E animation 25) and a screen shake,
   for 50 frames. */
void story_1_street_2pa(uint16_t palette_job, uint16_t *p_object, uint16_t *p_d)
{
	uint8_t d = (uint8_t)*p_d;
	uint32_t skipped = 0;
	uint8_t a = 0, b = 0;
	uint16_t command = 0, d_2 = 0, effect_job = 0, ignored16 = 0, ignored16_2 = 0, ignored16_3 = 0, layer_and_columns = 0, object = 0, record = 0, request = 0;
	uint8_t street_wait = 0, old_part_done = 0;

	d_2 = (d & 0xFFu) | 0x4000u;
	vector_check_skip_2pa(&ignored16, &d_2, &skipped);
	if (skipped == 0u)
	{
		street_wait = io_read8(scene_short_wait);
		io_write8(scene_short_wait, street_wait - 1u);
		if (street_wait != 1u)
		{
			d_2 = story_1_family_2pa(d_2);
			d_2 = story_1_runners_2pa((uint8_t)d_2);
			d_2 = story_1_text_2pa(d_2);
			story_1_dropped_object_2pa(&object, &d_2);
			a = (uint8_t)(d_2 >> 8);
			b = (uint8_t)d_2;
			d_2 = ((uint32_t)a << 8) | b;
			*p_object = object;
			*p_d = d_2;
			return;
		}
	}
	palette_request_kind = 1u;
	request = 0xF05u;
	vector_palette_request(palette_job, request);
	io_write8(colour_bases_back_sprites_fixed, 0x3Fu);
	io_write8(colour_bases_layers_a_b, 0x36u);
	layer_a_scroll_x = 0xFFF0u;
	layer_a_scroll_y = 0u;
	map_scene = 0x81u;
	map_area = 0u;
	vector_set_layer_modes();
	layer_and_columns = 0x2Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &effect_job);
	vector_clear_layer_b();
	io_write8(colour_bases_back_sprites_fixed, 0x13u);
	io_write8(colour_bases_layers_a_b, 0x2Cu);
	skip_wait = 0u;
	palette_request_kind = 2u;
	request = 3u;
	effect_job = vector_palette_request(effect_job, request);
	io_write16(scene_second_wait, effect_job);
	command = 0x3F25u;
	vector_queue_sound_4p(command);
	vector_clear_objects_2pa(&ignored16, &ignored16_2, &ignored16_3);
	record = story_1_street_text_start_ADDRESS_2pa;
	story_put_object_2pa(record, &object, &ignored16_3);
	OBJECT(object)->y_speed = 0x180;
	screen_shake_on = 1u;
	screen_shake_kind = 1u;
	io_write8(scene_short_wait, 0x50u);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	d_2 = 0x5080u;
	*p_object = object;
	*p_d = d_2;
}

/* Story 1, after 50 frames (or a button): stops the palette effect, draws both layers at their new
   places and shows the text again. */
uint16_t story_1_redraw_4p(uint16_t scene_steps)
{
	uint32_t skipped = 0;
	uint8_t b = 0;
	uint16_t ignored16 = 0, ignored16_2 = 0, layer_and_columns = 0, record = 0, wait = 0;
	uint8_t street_wait = 0, old_part_done = 0;
	uint16_t effect_job = 0;

	wait = 0x4000u | b;
	vector_check_skip_4p(wait, &scene_steps, &skipped);
	if (skipped == 0u)
	{
		street_wait = io_read8(scene_short_wait);
		io_write8(scene_short_wait, street_wait - 1u);
		if (street_wait != 1u)
			return scene_steps;
	}
	effect_job = io_read16(scene_second_wait);
	mem_write8(effect_job, 0u);
	layer_b_scroll_x = 0xFFF0u;
	layer_b_scroll_y = 0u;
	map_area = 0u;
	io_write8(colour_bases_back_sprites_fixed, 0x3Fu);
	io_write8(colour_bases_layers_a_b, 0x36u);
	layer_and_columns = 0x124u;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
	layer_b_scroll_x = 0xF0u;
	layer_a_scroll_x = 0x10u;
	layer_a_scroll_y = 0x200u;
	map_area = 1u;
	layer_and_columns = 0x2Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
	io_write8(colour_bases_back_sprites_fixed, 0x13u);
	io_write8(colour_bases_layers_a_b, 0x2Cu);
	vector_clear_objects_4p(&ignored16, &ignored16_2);
	record = story_1_redraw_text_start_ADDRESS_4p;
	scene_steps = story_put_object_4p(record);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	return scene_steps;
}

/* Story 1, after 50 frames (or a button): stops the palette effect, draws both layers at their new
   places and shows the text again. */
uint16_t story_1_redraw_2p(uint16_t scene_steps)
{
	uint32_t skipped = 0;
	uint8_t b = 0;
	uint16_t ignored16 = 0, ignored16_2 = 0, layer_and_columns = 0, record = 0, wait = 0;
	uint8_t street_wait = 0, old_part_done = 0;
	uint16_t effect_job = 0;

	wait = 0x4000u | b;
	vector_check_skip_4p(wait, &scene_steps, &skipped);
	if (skipped == 0u)
	{
		street_wait = io_read8(scene_short_wait);
		io_write8(scene_short_wait, street_wait - 1u);
		if (street_wait != 1u)
			return scene_steps;
	}
	effect_job = io_read16(scene_second_wait);
	mem_write8(effect_job, 0u);
	layer_b_scroll_x = 0u;
	layer_b_scroll_y = 0u;
	map_area = 0u;
	io_write8(colour_bases_back_sprites_fixed, 0x3Fu);
	io_write8(colour_bases_layers_a_b, 0x36u);
	layer_and_columns = 0x124u;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
	layer_b_scroll_x = 0xF0u;
	layer_a_scroll_x = 0x10u;
	layer_a_scroll_y = 0x200u;
	map_area = 1u;
	layer_and_columns = 0x2Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
	io_write8(colour_bases_back_sprites_fixed, 0x13u);
	io_write8(colour_bases_layers_a_b, 0x2Cu);
	vector_clear_objects_4p(&ignored16, &ignored16_2);
	record = story_1_redraw_text_start_ADDRESS;
	scene_steps = story_put_object_4p(record);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	return scene_steps;
}

/* Story 1, after 50 frames (or a button): stops the palette effect, draws both layers at their new
   places and shows the text again. */
void story_1_redraw_2pa(uint16_t *p_scene_steps, uint16_t *p_d)
{
	uint16_t scene_steps = (uint16_t)*p_scene_steps;
	uint8_t d = (uint8_t)*p_d;
	uint32_t skipped = 0;
	uint8_t a = 0, b = 0;
	uint16_t d_2 = 0, ignored16 = 0, ignored16_2 = 0, ignored16_3 = 0, layer_and_columns = 0, record = 0;
	uint8_t old_part_done = 0, street_wait = 0;
	uint16_t effect_job = 0;

	d_2 = (d & 0xFFu) | 0x4000u;
	vector_check_skip_2pa(&scene_steps, &d_2, &skipped);
	a = (uint8_t)(d_2 >> 8);
	b = (uint8_t)d_2;
	if (skipped)
	{
		effect_job = io_read16(scene_second_wait);
		mem_write8(effect_job, 0u);
		layer_b_scroll_x = 0u;
		layer_b_scroll_y = 0u;
		map_area = 0u;
		io_write8(colour_bases_back_sprites_fixed, 0x3Fu);
		io_write8(colour_bases_layers_a_b, 0x36u);
		layer_and_columns = 0x124u;
		vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
		layer_b_scroll_x = 0xF0u;
		layer_a_scroll_x = 0x10u;
		layer_a_scroll_y = 0x200u;
		map_area = 1u;
		layer_and_columns = 0x2Cu;
		vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
		io_write8(colour_bases_back_sprites_fixed, 0x13u);
		io_write8(colour_bases_layers_a_b, 0x2Cu);
		vector_clear_objects_2pa(&ignored16, &ignored16_2, &ignored16_3);
		record = story_1_redraw_text_start_ADDRESS_2pa;
		story_put_object_2pa(record, &scene_steps, &d_2);
		a = (uint8_t)(d_2 >> 8);
		b = (uint8_t)d_2;
		old_part_done = io_read8(scene_wait);
		io_write8(scene_wait, old_part_done + 1u);
	}
	else
	{
		street_wait = io_read8(scene_short_wait);
		io_write8(scene_short_wait, street_wait - 1u);
		if (street_wait == 1u)
		{
			effect_job = io_read16(scene_second_wait);
			mem_write8(effect_job, 0u);
			layer_b_scroll_x = 0u;
			layer_b_scroll_y = 0u;
			map_area = 0u;
			io_write8(colour_bases_back_sprites_fixed, 0x3Fu);
			io_write8(colour_bases_layers_a_b, 0x36u);
			layer_and_columns = 0x124u;
			vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
			layer_b_scroll_x = 0xF0u;
			layer_a_scroll_x = 0x10u;
			layer_a_scroll_y = 0x200u;
			map_area = 1u;
			layer_and_columns = 0x2Cu;
			vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
			io_write8(colour_bases_back_sprites_fixed, 0x13u);
			io_write8(colour_bases_layers_a_b, 0x2Cu);
			vector_clear_objects_2pa(&ignored16, &ignored16_2, &ignored16_3);
			record = story_1_redraw_text_start_ADDRESS_2pa;
			story_put_object_2pa(record, &scene_steps, &d_2);
			a = (uint8_t)(d_2 >> 8);
			b = (uint8_t)d_2;
			old_part_done = io_read8(scene_wait);
			io_write8(scene_wait, old_part_done + 1u);
		}
	}
	d_2 = ((uint32_t)a << 8) | b;
	*p_scene_steps = scene_steps;
	*p_d = d_2;
}

/* Story 1's rising part: runs its step (18E1); a button skips to the last part. */
uint16_t story_1_rise_4p(uint16_t controls_port)
{
	uint32_t skipped = 0;
	uint16_t steps = 0, wait = 0;
	uint8_t old_scene_state = 0, scene_substep = 0;

	for (;;)
	{
		wait = 0x4000u;
		vector_check_skip_4p(wait, &steps, &skipped);
		if (skipped)
		{
			old_scene_state = io_read8(scene_state);
			io_write8(scene_state, old_scene_state + 1u);
			return story_1_last_view_4p();
		}
		steps = story_1_rise_steps_ADDRESS;
		scene_substep = io_read8(scene_substate);
		switch ((int8_t)(uint8_t)((uint32_t)scene_substep << 1))
		{
		case 0:
			story_1_rise_start_4p_2pj();
			return steps;
		case 2:
			story_1_rise_slow_down_4p(controls_port);
			return steps;
		case 4:
			story_1_rise_coast_4p();
			return steps;
		case 6:
			return story_1_pan_right_4p_2pj(steps);
		case 8:
			return story_1_pan_wait_4p(steps);
		case 10:
			story_1_end_start();
			return steps;
		case 12:
			story_1_end_sounds_4p_2pj();
			return steps;
		case 14:
		case 18:
		case 22:
		case 26:
			story_1_hide_text();
			return steps;
		case 16:
		case 20:
		case 24:
		case 28:
			story_1_show_text_4p_2pj();
			return steps;
		case 30:
			return story_1_finish_4p(steps);
		case 32:
			return story_1_marge_4p(steps);
		case 34:
			return story_1_homer_4p(steps);
		case 36:
			return story_1_bart_4p_2p(steps);
		case 38:
			return story_1_lisa_4p(steps);
		case 40:
			return story_1_marge_walks_in_4p();
		case 42:
		case 48:
		case 52:
		case 56:
			story_1_character_done();
			return steps;
		case 44:
			return story_1_homer_walks_in_4p();
		case 46:
			story_1_homer_stops(steps);
			return steps;
		case 50:
			return story_1_bart_walks_in_4p();
		case 54:
			return story_1_lisa_walks_in_4p();
		case 58:
			return story_1_smithers_4p(steps);
		case 60:
			return story_1_first_goon_4p(steps);
		case 62:
			return story_1_second_goon_4p(steps);
		case 64:
			return story_1_smithers_runs_in_4p();
		case 66:
			story_1_smithers_collide_4p(steps);
			return steps;
		case 68:
			story_1_smithers_drop_4p(steps);
			return steps;
		case 70:
			story_1_smithers_run_off_4p(steps);
			return steps;
		case 72:
			story_1_smithers_gone();
			return steps;
		case 74:
			return story_1_first_goon_appears_4p();
		case 76:
		case 84:
			story_1_goon_start_running(steps);
			return steps;
		case 78:
		case 86:
			story_1_goon_run_off_4p(steps);
			return steps;
		case 80:
		case 88:
			story_1_goon_gone();
			return steps;
		case 82:
			return story_1_second_goon_appears_4p();
		case 90:
			return story_1_text_appears_4p();
		case 92:
			story_1_text_sound_4p_2pj(steps);
			return steps;
		case 94:
			story_1_text_goes(steps);
			return steps;
		case 96:
			story_1_text_gone();
			return steps;
		case 98:
			story_1_dropped_object_fall_4p_2pj(steps);
			return steps;
		case 100:
			break;
		case -12:
			return story_1_set_up_street_4p_2pj(controls_port);
		case -10:
			return story_1_street_4p_2pj(controls_port);
		case -8:
			return story_1_redraw_4p_2p(steps);
		case -6:
			continue;
		case -4:
			return story_1_pan_4p(controls_port);
		case -2:
			return story_1_end_4p(controls_port);
		}
		break;
	}
	story_1_dropped_object_gone(steps);
	return steps;
}

/* Story 1's rising part: runs its step (18E1); a button skips to the last part. */
void story_1_rise_2pa(uint16_t controls_port, uint16_t *p_steps, uint16_t *p_d)
{
	uint16_t d = (uint16_t)*p_d;
	uint32_t skipped = 0;
	uint8_t a = 0;
	uint16_t d_2 = 0, ignored16 = 0, steps = 0, x = 0;
	uint8_t old_scene_state = 0, scene_substep = 0;

	for (;;)
	{
		d = (d & 0xFFu) | 0x4000u;
		vector_check_skip_2pa(&ignored16, &d, &skipped);
		if (skipped)
		{
			old_scene_state = io_read8(scene_state);
			io_write8(scene_state, old_scene_state + 1u);
			*p_steps = x;
			*p_d = d_2;
			story_1_last_view_2pa(p_steps, p_d);
			return;
		}
		steps = story_1_rise_steps_ADDRESS_2pa;
		scene_substep = io_read8(scene_substate);
		a = (uint32_t)scene_substep << 1;
		switch ((int8_t)a)
		{
		case 0:
			d_2 = story_1_rise_start_2pa();
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 2:
			d_2 = story_1_rise_slow_down_2pa(controls_port);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 4:
			d = story_1_rise_coast_2pa((uint8_t)d);
			*p_steps = steps;
			*p_d = d;
			return;
		case 6:
			*p_steps = steps;
			*p_d = d_2;
			story_1_pan_right_2pa(p_steps, p_d);
			return;
		case 8:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			*p_steps = steps;
			*p_d = d_2;
			story_1_pan_wait_2pa(p_steps, p_d);
			return;
		case 10:
			story_1_end_start();
			*p_steps = steps;
			*p_d = d;
			return;
		case 12:
			d_2 = story_1_end_sounds_2pa();
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 14:
		case 18:
		case 22:
		case 26:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_hide_text();
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 16:
		case 20:
		case 24:
		case 28:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			d_2 = story_1_show_text_2pa(d_2);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 30:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			*p_steps = steps;
			*p_d = d_2;
			story_1_finish_2pa(p_steps, p_d);
			return;
		case 32:
			*p_steps = steps;
			*p_d = d;
			story_1_marge_2pa(p_steps, p_d);
			return;
		case 34:
			*p_steps = steps;
			*p_d = d;
			story_1_homer_2pa(p_steps, p_d);
			return;
		case 36:
			*p_steps = steps;
			*p_d = d;
			story_1_bart_2pa(p_steps, p_d);
			return;
		case 38:
			*p_steps = steps;
			*p_d = d;
			story_1_lisa_2pa(p_steps, p_d);
			return;
		case 40:
			*p_steps = x;
			*p_d = d_2;
			story_1_marge_walks_in_2pa(p_steps, p_d);
			return;
		case 42:
		case 48:
		case 52:
		case 56:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_character_done();
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 44:
			*p_steps = x;
			*p_d = d_2;
			story_1_homer_walks_in_2pa(p_steps, p_d);
			return;
		case 46:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_homer_stops(steps);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 50:
			*p_steps = x;
			*p_d = d_2;
			story_1_bart_walks_in_2pa(p_steps, p_d);
			return;
		case 54:
			*p_steps = x;
			*p_d = d_2;
			story_1_lisa_walks_in_2pa(p_steps, p_d);
			return;
		case 58:
			*p_steps = steps;
			*p_d = d;
			story_1_smithers_2pa(p_steps, p_d);
			return;
		case 60:
			*p_steps = steps;
			*p_d = d;
			story_1_first_goon_2pa(p_steps, p_d);
			return;
		case 62:
			*p_steps = steps;
			*p_d = d;
			story_1_second_goon_2pa(p_steps, p_d);
			return;
		case 64:
			*p_steps = x;
			*p_d = d_2;
			story_1_smithers_runs_in_2pa(p_steps, p_d);
			return;
		case 66:
			d_2 = story_1_smithers_collide_2pa(steps);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 68:
			d = story_1_smithers_drop_2pa(steps, d);
			*p_steps = steps;
			*p_d = d;
			return;
		case 70:
			d_2 = story_1_smithers_run_off_2pa(steps);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 72:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_smithers_gone();
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 74:
			*p_steps = x;
			*p_d = d_2;
			story_1_first_goon_appears_2pa(p_steps, p_d);
			return;
		case 76:
		case 84:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_start_running(steps);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 78:
		case 86:
			d_2 = story_1_goon_run_off_2pa(steps);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 80:
		case 88:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_gone();
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 82:
			*p_steps = x;
			*p_d = d_2;
			story_1_second_goon_appears_2pa(p_steps, p_d);
			return;
		case 90:
			*p_steps = x;
			*p_d = d_2;
			story_1_text_appears_2pa(p_steps, p_d);
			return;
		case 92:
			d = story_1_text_sound_2pa(steps, d);
			*p_steps = steps;
			*p_d = d;
			return;
		case 94:
			story_1_text_goes(steps);
			*p_steps = steps;
			*p_d = d;
			return;
		case 96:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_text_gone();
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 98:
			d_2 = story_1_dropped_object_fall_2pa(steps);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 100:
			break;
		case -12:
			*p_steps = x;
			*p_d = d_2;
			story_1_set_up_street_2pa(controls_port, p_steps, p_d);
			return;
		case -10:
			*p_steps = x;
			*p_d = d;
			story_1_street_2pa(controls_port, p_steps, p_d);
			return;
		case -8:
			*p_steps = steps;
			*p_d = d;
			story_1_redraw_2pa(p_steps, p_d);
			return;
		case -6:
			continue;
		case -4:
			*p_steps = x;
			*p_d = d;
			story_1_pan_2pa(controls_port, p_steps, p_d);
			return;
		case -2:
			*p_steps = x;
			*p_d = d;
			story_1_end_2pa(controls_port, p_steps, p_d);
			return;
		}
		break;
	}
	story_1_dropped_object_gone(steps);
	*p_steps = steps;
	*p_d = d;
}

/* Its step 0: layer A's y offset 0, a scroll speed of FA00, queues sound 0101. */
void story_1_rise_start_4p(void)
{
	uint16_t command = 0;
	uint8_t old_scene_substate = 0;

	layer_a_offset_y = 0u;
	io_write16(scene_layer_a_speed, 0xFA00u);
	layer_a_edges_on = 1u;
	layer_rows_on = 1u;
	draw_all_layer_edges = 1u;
	command = 0x101u;
	vector_queue_sound_4p(command);
	old_scene_substate = io_read8(scene_substate);
	io_write8(scene_substate, old_scene_substate + 1u);
}

/* Its step 0: layer A's y offset 0, a scroll speed of FA00, queues sound 0101. */
void story_1_rise_start_2pj(void)
{
	uint32_t zero = 0, negative = 0, overflow = 0, carry = 0;
	uint16_t command = 0;
	uint8_t old_scene_substate = 0;

	layer_a_offset_y = 0u;
	io_write16(scene_layer_a_speed, 0xFA00u);
	layer_a_edges_on = 1u;
	layer_rows_on = 1u;
	draw_all_layer_edges = 1u;
	command = 0x101u;
	vector_queue_sound_2pj(command, &zero, &negative, &overflow, &carry);
	old_scene_substate = io_read8(scene_substate);
	io_write8(scene_substate, old_scene_substate + 1u);
}

/* Its step 0: layer A's y offset 0, a scroll speed of FA00, queues sound 0101. */
uint16_t story_1_rise_start_2pa(void)
{
	uint8_t a = 0;
	uint16_t command = 0, d = 0;
	uint8_t old_scene_substate = 0;

	layer_a_offset_y = 0u;
	io_write16(scene_layer_a_speed, 0xFA00u);
	layer_a_edges_on = 1u;
	layer_rows_on = 1u;
	draw_all_layer_edges = 1u;
	command = 0x101u;
	a = 1u;
	vector_queue_sound_4p(command);
	old_scene_substate = io_read8(scene_substate);
	io_write8(scene_substate, old_scene_substate + 1u);
	d = 1u | ((uint32_t)a << 8);
	return d;
}

/* Its step 1: layer A scrolls with the speed slowing down while the text rises; when the speed has run
   out, palette effect 4 and 98 frames more. */
void story_1_rise_slow_down_4p(uint16_t palette_job)
{
	uint8_t speed_high = 0;
	uint16_t request = 0;
	uint8_t old_scene_substate = 0;
	uint16_t rise_speed = 0, new_rise_speed = 0;

	OBJECT(OBJECT_ADDRESS(14))->z_speed = 0x70;
	rise_speed = io_read16(scene_layer_a_speed);
	new_rise_speed = rise_speed + 0xAu;
	speed_high = (uint8_t)(new_rise_speed >> 8);
	io_write16(scene_layer_a_speed, ((uint32_t)speed_high << 8) | (new_rise_speed & 0xFFu));
	if (speed_high != 0u)
	{
		story_1_scroll_layer_a_4p();
		return;
	}
	palette_request_kind = 2u;
	request = 4u;
	vector_palette_request(palette_job, request);
	io_write8(scene_short_wait, 0x98u);
	layer_a_offset_y = 0xE0u;
	old_scene_substate = io_read8(scene_substate);
	io_write8(scene_substate, old_scene_substate + 1u);
}

/* Its step 1: layer A scrolls with the speed slowing down while the text rises; when the speed has run
   out, palette effect 4 and 98 frames more. */
uint16_t story_1_rise_slow_down_2pa(uint16_t palette_job)
{
	uint8_t speed_high = 0;
	uint16_t d = 0, request = 0;
	uint8_t old_scene_substate = 0;
	uint16_t rise_speed = 0, new_rise_speed = 0;

	OBJECT(OBJECT_ADDRESS(14))->z_speed = 0x70;
	rise_speed = io_read16(scene_layer_a_speed);
	new_rise_speed = rise_speed + 0xAu;
	speed_high = (uint8_t)(new_rise_speed >> 8);
	io_write16(scene_layer_a_speed, ((uint32_t)speed_high << 8) | (new_rise_speed & 0xFFu));
	if (speed_high != 0u)
		return story_1_scroll_layer_a_2pa();
	palette_request_kind = 2u;
	request = 4u;
	vector_palette_request(palette_job, request);
	io_write8(scene_short_wait, 0x98u);
	d = 0xE0u;
	layer_a_offset_y = 0xE0u;
	old_scene_substate = io_read8(scene_substate);
	io_write8(scene_substate, old_scene_substate + 1u);
	return d;
}

/* Its step 2: for 98 frames layer A scrolls the other way, the text sinking; then the part ends. */
void story_1_rise_coast_4p(void)
{
	uint8_t coast_wait = 0, old_part_done = 0;
	uint16_t rise_speed = 0;

	coast_wait = io_read8(scene_short_wait);
	io_write8(scene_short_wait, coast_wait - 1u);
	if (coast_wait != 1u)
	{
		rise_speed = io_read16(scene_layer_a_speed);
		io_write16(scene_layer_a_speed, rise_speed + 0xAu);
		OBJECT(OBJECT_ADDRESS(14))->z_speed = -0x60;
		story_1_scroll_layer_a_4p();
		return;
	}
	layer_a_edges_on = 0u;
	layer_rows_on = 0u;
	draw_all_layer_edges = 0u;
	io_write8(scene_short_wait, 0x18u);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
}

/* Its step 2: for 98 frames layer A scrolls the other way, the text sinking; then the part ends. */
uint16_t story_1_rise_coast_2pa(uint8_t d)
{
	uint16_t d_2 = 0;
	uint8_t coast_wait = 0, old_part_done = 0;
	uint16_t rise_speed = 0;

	coast_wait = io_read8(scene_short_wait);
	io_write8(scene_short_wait, coast_wait - 1u);
	if (coast_wait != 1u)
	{
		rise_speed = io_read16(scene_layer_a_speed);
		io_write16(scene_layer_a_speed, rise_speed + 0xAu);
		OBJECT(OBJECT_ADDRESS(14))->z_speed = -0x60;
		return story_1_scroll_layer_a_2pa();
	}
	layer_a_edges_on = 0u;
	layer_rows_on = 0u;
	draw_all_layer_edges = 0u;
	d_2 = (d & 0xFFu) | 0x1800u;
	io_write8(scene_short_wait, d_2 >> 8);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	return d_2;
}

/* Moves layer A's y scroll by the story's scroll speed (18E5). */
void story_1_scroll_layer_a_4p(void)
{
	uint32_t carry = 0;
	uint8_t rise_speed_high = 0;
	uint16_t layer_a_y_low = 0, rise_speed = 0, old_layer_a_y_low = 0, new_layer_a_y_low = 0;

	layer_a_y_low = AT16(layer_a_scroll_y, -1);
	rise_speed = io_read16(scene_layer_a_speed);
	old_layer_a_y_low = layer_a_y_low;
	new_layer_a_y_low = old_layer_a_y_low + rise_speed;
	carry = (uint16_t)(old_layer_a_y_low + rise_speed) < old_layer_a_y_low;
	AT16(layer_a_scroll_y, -1) = new_layer_a_y_low;
	rise_speed_high = io_read8(scene_layer_a_speed);
	layer_a_scroll_y = (layer_a_scroll_y & 0xFFu) | ((((uint16_t)(int8_t)rise_speed_high >> 8) + (uint8_t)(layer_a_scroll_y >> 8u) + carry & 0xFFu) << 8u);
}

/* Moves layer A's y scroll by the story's scroll speed (18E5). */
uint16_t story_1_scroll_layer_a_2pa(void)
{
	uint32_t carry = 0;
	uint8_t a = 0;
	uint16_t d = 0;
	uint8_t rise_speed_high = 0;
	uint16_t layer_a_y_low = 0, rise_speed = 0, old_layer_a_y_low = 0, new_layer_a_y_low = 0, t1 = 0;

	layer_a_y_low = AT16(layer_a_scroll_y, -1);
	rise_speed = io_read16(scene_layer_a_speed);
	old_layer_a_y_low = layer_a_y_low;
	new_layer_a_y_low = old_layer_a_y_low + rise_speed;
	carry = (uint16_t)(old_layer_a_y_low + rise_speed) < old_layer_a_y_low;
	AT16(layer_a_scroll_y, -1) = new_layer_a_y_low;
	rise_speed_high = io_read8(scene_layer_a_speed);
	t1 = (int8_t)rise_speed_high;
	a = (t1 >> 8) + (uint8_t)(layer_a_scroll_y >> 8u) + carry;
	layer_a_scroll_y = (layer_a_scroll_y & 0xFFu) | ((a & 0xFFu) << 8u);
	d = ((uint32_t)a << 8) | (uint8_t)t1;
	return d;
}

/* Story 1's panning part: runs its step (18E1). */
uint16_t story_1_pan_4p(uint16_t controls_port)
{
	uint16_t steps = 0;
	uint8_t scene_substep = 0;

	for (;;)
	{
		steps = story_1_pan_steps_ADDRESS;
		scene_substep = io_read8(scene_substate);
		switch ((int8_t)(uint8_t)((uint32_t)scene_substep << 1))
		{
		case 0:
			return story_1_pan_right_4p_2pj(steps);
		case 2:
			return story_1_pan_wait_4p(steps);
		case 4:
			story_1_end_start();
			return steps;
		case 6:
			story_1_end_sounds_4p_2pj();
			return steps;
		case 8:
		case 12:
		case 16:
		case 20:
			story_1_hide_text();
			return steps;
		case 10:
		case 14:
		case 18:
		case 22:
			story_1_show_text_4p_2pj();
			return steps;
		case 24:
			return story_1_finish_4p(steps);
		case 26:
			return story_1_marge_4p(steps);
		case 28:
			return story_1_homer_4p(steps);
		case 30:
			return story_1_bart_4p_2p(steps);
		case 32:
			return story_1_lisa_4p(steps);
		case 34:
			return story_1_marge_walks_in_4p();
		case 36:
		case 42:
		case 46:
		case 50:
			story_1_character_done();
			return steps;
		case 38:
			return story_1_homer_walks_in_4p();
		case 40:
			story_1_homer_stops(steps);
			return steps;
		case 44:
			return story_1_bart_walks_in_4p();
		case 48:
			return story_1_lisa_walks_in_4p();
		case 52:
			return story_1_smithers_4p(steps);
		case 54:
			return story_1_first_goon_4p(steps);
		case 56:
			return story_1_second_goon_4p(steps);
		case 58:
			return story_1_smithers_runs_in_4p();
		case 60:
			story_1_smithers_collide_4p(steps);
			return steps;
		case 62:
			story_1_smithers_drop_4p(steps);
			return steps;
		case 64:
			story_1_smithers_run_off_4p(steps);
			return steps;
		case 66:
			story_1_smithers_gone();
			return steps;
		case 68:
			return story_1_first_goon_appears_4p();
		case 70:
		case 78:
			story_1_goon_start_running(steps);
			return steps;
		case 72:
		case 80:
			story_1_goon_run_off_4p(steps);
			return steps;
		case 74:
		case 82:
			story_1_goon_gone();
			return steps;
		case 76:
			return story_1_second_goon_appears_4p();
		case 84:
			return story_1_text_appears_4p();
		case 86:
			story_1_text_sound_4p_2pj(steps);
			return steps;
		case 88:
			story_1_text_goes(steps);
			return steps;
		case 90:
			story_1_text_gone();
			return steps;
		case 92:
			story_1_dropped_object_fall_4p_2pj(steps);
			return steps;
		case 94:
			break;
		case -18:
			return story_1_set_up_street_4p_2pj(controls_port);
		case -16:
			return story_1_street_4p_2pj(controls_port);
		case -14:
			return story_1_redraw_4p_2p(steps);
		case -12:
			return story_1_rise_4p(controls_port);
		case -10:
			continue;
		case -8:
			return story_1_end_4p(controls_port);
		case -6:
			story_1_rise_start_4p_2pj();
			return steps;
		case -4:
			story_1_rise_slow_down_4p(controls_port);
			return steps;
		case -2:
			story_1_rise_coast_4p();
			return steps;
		}
		break;
	}
	story_1_dropped_object_gone(steps);
	return steps;
}

/* Story 1's panning part: runs its step (18E1). */
void story_1_pan_2pa(uint16_t controls_port, uint16_t *p_steps, uint16_t *p_d)
{
	uint16_t d = (uint16_t)*p_d;
	uint8_t a = 0;
	uint16_t steps = 0;
	uint8_t scene_substep = 0;

	for (;;)
	{
		steps = story_1_pan_steps_ADDRESS_2pa;
		scene_substep = io_read8(scene_substate);
		a = (uint32_t)scene_substep << 1;
		switch ((int8_t)a)
		{
		case 0:
			story_1_pan_right_2pa(&steps, &d);
			break;
		case 2:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_pan_wait_2pa(&steps, &d);
			break;
		case 4:
			story_1_end_start();
			break;
		case 6:
			d = story_1_end_sounds_2pa();
			break;
		case 8:
		case 12:
		case 16:
		case 20:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_hide_text();
			break;
		case 10:
		case 14:
		case 18:
		case 22:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			d = story_1_show_text_2pa(d);
			break;
		case 24:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_finish_2pa(&steps, &d);
			break;
		case 26:
			story_1_marge_2pa(&steps, &d);
			break;
		case 28:
			story_1_homer_2pa(&steps, &d);
			break;
		case 30:
			story_1_bart_2pa(&steps, &d);
			break;
		case 32:
			story_1_lisa_2pa(&steps, &d);
			break;
		case 34:
			story_1_marge_walks_in_2pa(&steps, &d);
			break;
		case 36:
		case 42:
		case 46:
		case 50:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_character_done();
			break;
		case 38:
			story_1_homer_walks_in_2pa(&steps, &d);
			break;
		case 40:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_homer_stops(steps);
			break;
		case 44:
			story_1_bart_walks_in_2pa(&steps, &d);
			break;
		case 48:
			story_1_lisa_walks_in_2pa(&steps, &d);
			break;
		case 52:
			story_1_smithers_2pa(&steps, &d);
			break;
		case 54:
			story_1_first_goon_2pa(&steps, &d);
			break;
		case 56:
			story_1_second_goon_2pa(&steps, &d);
			break;
		case 58:
			story_1_smithers_runs_in_2pa(&steps, &d);
			break;
		case 60:
			d = story_1_smithers_collide_2pa(steps);
			break;
		case 62:
			d = story_1_smithers_drop_2pa(steps, d);
			break;
		case 64:
			d = story_1_smithers_run_off_2pa(steps);
			break;
		case 66:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_smithers_gone();
			break;
		case 68:
			story_1_first_goon_appears_2pa(&steps, &d);
			break;
		case 70:
		case 78:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_start_running(steps);
			break;
		case 72:
		case 80:
			d = story_1_goon_run_off_2pa(steps);
			break;
		case 74:
		case 82:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_gone();
			break;
		case 76:
			story_1_second_goon_appears_2pa(&steps, &d);
			break;
		case 84:
			story_1_text_appears_2pa(&steps, &d);
			break;
		case 86:
			d = story_1_text_sound_2pa(steps, d);
			break;
		case 88:
			story_1_text_goes(steps);
			break;
		case 90:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_text_gone();
			break;
		case 92:
			d = story_1_dropped_object_fall_2pa(steps);
			break;
		case 94:
			story_1_dropped_object_gone(steps);
			break;
		case -18:
			story_1_set_up_street_2pa(controls_port, &steps, &d);
			break;
		case -16:
			story_1_street_2pa(controls_port, &steps, &d);
			break;
		case -14:
			story_1_redraw_2pa(&steps, &d);
			break;
		case -12:
			story_1_rise_2pa(controls_port, &steps, &d);
			break;
		case -10:
			continue;
		case -8:
			story_1_end_2pa(controls_port, &steps, &d);
			break;
		case -6:
			d = story_1_rise_start_2pa();
			break;
		case -4:
			d = story_1_rise_slow_down_2pa(controls_port);
			break;
		case -2:
			d = story_1_rise_coast_2pa((uint8_t)d);
			break;
		}
		break;
	}
	*p_steps = steps;
	*p_d = d;
}

/* Its step 0: layer B scrolls 10 pixels a frame; then a text (kind 0E animation 26) with sound 4400, for
   40 frames. */
uint16_t story_1_pan_right_4p(uint16_t scene_steps)
{
	uint32_t carry = 0;
	uint16_t command = 0, object = 0, record = 0;
	uint8_t pan_wait = 0, old_scene_substate = 0;
	uint16_t layer_b_x_low = 0, old_layer_b_x_low = 0;

	pan_wait = io_read8(scene_short_wait);
	io_write8(scene_short_wait, pan_wait - 1u);
	if (pan_wait == 1u)
	{
		record = story_1_pan_text_start_ADDRESS;
		object = story_put_object_4p(record);
		OBJECT(object)->z_speed = 0;
		command = 0x4400u;
		vector_queue_sound_4p(command);
		io_write8(scene_short_wait, 0x40u);
		old_scene_substate = io_read8(scene_substate);
		io_write8(scene_substate, old_scene_substate + 1u);
		return object;
	}
	layer_b_x_low = AT16(layer_b_scroll_x, -1);
	old_layer_b_x_low = layer_b_x_low;
	carry = (uint16_t)(old_layer_b_x_low + 0xA00u) < old_layer_b_x_low;
	AT16(layer_b_scroll_x, -1) = old_layer_b_x_low + 0xA00u;
	layer_b_scroll_x = (layer_b_scroll_x & 0xFFu) | ((0u + (uint8_t)(layer_b_scroll_x >> 8u) + carry & 0xFFu) << 8u);
	return scene_steps;
}

/* Its step 0: layer B scrolls 10 pixels a frame; then a text (kind 0E animation 26) with sound 4400, for
   40 frames. */
uint16_t story_1_pan_right_2pj(uint16_t scene_steps)
{
	uint32_t zero = 0, negative = 0, overflow = 0, carry = 0;
	uint16_t command = 0, object = 0, record = 0;
	uint8_t pan_wait = 0, old_scene_substate = 0;
	uint16_t layer_b_x_low = 0, old_layer_b_x_low = 0;

	pan_wait = io_read8(scene_short_wait);
	io_write8(scene_short_wait, pan_wait - 1u);
	if (pan_wait == 1u)
	{
		record = story_1_pan_text_start_ADDRESS_2pj;
		object = story_put_object_4p(record);
		OBJECT(object)->z_speed = 0;
		command = 0x4400u;
		vector_queue_sound_2pj(command, &zero, &negative, &overflow, &carry);
		io_write8(scene_short_wait, 0x40u);
		old_scene_substate = io_read8(scene_substate);
		io_write8(scene_substate, old_scene_substate + 1u);
		return object;
	}
	layer_b_x_low = AT16(layer_b_scroll_x, -1);
	old_layer_b_x_low = layer_b_x_low;
	carry = (uint16_t)(old_layer_b_x_low + 0xA00u) < old_layer_b_x_low;
	AT16(layer_b_scroll_x, -1) = old_layer_b_x_low + 0xA00u;
	layer_b_scroll_x = (layer_b_scroll_x & 0xFFu) | ((0u + (uint8_t)(layer_b_scroll_x >> 8u) + carry & 0xFFu) << 8u);
	return scene_steps;
}

/* Its step 0: layer B scrolls 10 pixels a frame; then a text (kind 0E animation 26) with sound 4400, for
   40 frames. */
void story_1_pan_right_2pa(uint16_t *p_scene_steps, uint16_t *p_d)
{
	uint16_t scene_steps = (uint16_t)*p_scene_steps;
	uint32_t carry = 0;
	uint8_t a = 0, b = 0;
	uint16_t command = 0, d = 0, ignored16 = 0, record = 0;
	uint8_t pan_wait = 0, old_scene_substate = 0;
	uint16_t layer_b_x_low = 0, old_layer_b_x_low = 0, t1 = 0;

	pan_wait = io_read8(scene_short_wait);
	io_write8(scene_short_wait, pan_wait - 1u);
	if (pan_wait == 1u)
	{
		record = story_1_pan_text_start_ADDRESS_2pa;
		story_put_object_2pa(record, &scene_steps, &ignored16);
		OBJECT(scene_steps)->z_speed = 0;
		b = 0u;
		command = 0x4400u;
		vector_queue_sound_4p(command);
		io_write8(scene_short_wait, 0x40u);
		old_scene_substate = io_read8(scene_substate);
		io_write8(scene_substate, old_scene_substate + 1u);
		d = 0x4000u | b;
	}
	else
	{
		layer_b_x_low = AT16(layer_b_scroll_x, -1);
		old_layer_b_x_low = layer_b_x_low;
		carry = (uint16_t)(old_layer_b_x_low + 0xA00u) < old_layer_b_x_low;
		AT16(layer_b_scroll_x, -1) = old_layer_b_x_low + 0xA00u;
		t1 = 0xAu;
		a = (t1 >> 8) + (uint8_t)(layer_b_scroll_x >> 8u) + carry;
		layer_b_scroll_x = (layer_b_scroll_x & 0xFFu) | ((a & 0xFFu) << 8u);
		d = ((uint32_t)a << 8) | t1;
	}
	*p_scene_steps = scene_steps;
	*p_d = d;
}

/* Its step 1: waits, then redraws for the last part. */
uint16_t story_1_pan_wait_4p(uint16_t scene_steps)
{
	uint8_t pan_wait = 0;

	pan_wait = io_read8(scene_short_wait);
	io_write8(scene_short_wait, pan_wait - 1u);
	if (pan_wait == 1u)
		return story_1_last_view_4p();
	return scene_steps;
}

/* Its step 1: waits, then redraws for the last part. */
void story_1_pan_wait_2pa(uint16_t *p_scene_steps, uint16_t *p_d)
{
	uint16_t scene_steps = (uint16_t)*p_scene_steps;
	uint16_t d = (uint16_t)*p_d;
	uint8_t pan_wait = 0;

	pan_wait = io_read8(scene_short_wait);
	io_write8(scene_short_wait, pan_wait - 1u);
	if (pan_wait == 1u)
		story_1_last_view_2pa(&scene_steps, &d);
	*p_scene_steps = scene_steps;
	*p_d = d;
}

/* Draws both layers at x 0110 and shows the last text (kind 0E animation 27); the part ends. */
uint16_t story_1_last_view_4p(void)
{
	uint16_t ignored16 = 0, ignored16_2 = 0, layer_and_columns = 0, record = 0, text_object = 0;
	uint8_t old_part_done = 0;

	layer_a_scroll_x = 0x110u;
	layer_a_scroll_y = 0u;
	layer_b_scroll_x = 0x110u;
	layer_b_scroll_y = 0u;
	io_write8(colour_bases_back_sprites_fixed, 0x3Fu);
	io_write8(colour_bases_layers_a_b, 0x36u);
	map_area = 0u;
	layer_and_columns = 0x2Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
	layer_and_columns = 0x12Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
	io_write8(colour_bases_back_sprites_fixed, 0x13u);
	io_write8(colour_bases_layers_a_b, 0x2Cu);
	vector_clear_objects_4p(&ignored16, &ignored16_2);
	record = story_1_last_view_text_start_ADDRESS;
	text_object = story_put_object_4p(record);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	return text_object;
}

/* Draws both layers at x 0110 and shows the last text (kind 0E animation 27); the part ends. */
void story_1_last_view_2pa(uint16_t *p_text_object, uint16_t *p_d)
{
	uint8_t a = 0, b = 0;
	uint16_t d = 0, ignored16 = 0, ignored16_2 = 0, ignored16_3 = 0, layer_and_columns = 0, record = 0, text_object = 0;
	uint8_t old_part_done = 0;

	layer_a_scroll_x = 0x110u;
	layer_a_scroll_y = 0u;
	layer_b_scroll_x = 0x110u;
	layer_b_scroll_y = 0u;
	io_write8(colour_bases_back_sprites_fixed, 0x3Fu);
	io_write8(colour_bases_layers_a_b, 0x36u);
	map_area = 0u;
	layer_and_columns = 0x2Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
	layer_and_columns = 0x12Cu;
	vector_draw_layer_strips(layer_and_columns, &ignored16, &ignored16_2);
	io_write8(colour_bases_back_sprites_fixed, 0x13u);
	io_write8(colour_bases_layers_a_b, 0x2Cu);
	vector_clear_objects_2pa(&ignored16, &ignored16_2, &ignored16_3);
	record = story_1_last_view_text_start_ADDRESS_2pa;
	story_put_object_2pa(record, &text_object, &d);
	a = (uint8_t)(d >> 8);
	b = (uint8_t)d;
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	d = ((uint32_t)a << 8) | b;
	*p_text_object = text_object;
	*p_d = d;
}

/* Story 1's last part: runs its step (18E1); a button ends the story. */
uint16_t story_1_end_4p(uint16_t controls_port)
{
	uint32_t skipped = 0;
	uint16_t ignored16 = 0, steps = 0, wait = 0, x = 0;
	uint8_t scene_substep = 0, old_part_done = 0;

	for (;;)
	{
		wait = 0x4000u;
		vector_check_skip_4p(wait, &steps, &skipped);
		if (skipped)
			break;
		steps = story_1_end_steps_ADDRESS;
		scene_substep = io_read8(scene_substate);
		switch ((int8_t)(uint8_t)((uint32_t)scene_substep << 1))
		{
		case 0:
			story_1_end_start();
			return steps;
		case 2:
			story_1_end_sounds_4p_2pj();
			return steps;
		case 4:
		case 8:
		case 12:
		case 16:
			story_1_hide_text();
			return steps;
		case 6:
		case 10:
		case 14:
		case 18:
			story_1_show_text_4p_2pj();
			return steps;
		case 20:
			return story_1_finish_4p(steps);
		case 22:
			return story_1_marge_4p(steps);
		case 24:
			return story_1_homer_4p(steps);
		case 26:
			return story_1_bart_4p_2p(steps);
		case 28:
			return story_1_lisa_4p(steps);
		case 30:
			return story_1_marge_walks_in_4p();
		case 32:
		case 38:
		case 42:
		case 46:
			story_1_character_done();
			return steps;
		case 34:
			return story_1_homer_walks_in_4p();
		case 36:
			story_1_homer_stops(steps);
			return steps;
		case 40:
			return story_1_bart_walks_in_4p();
		case 44:
			return story_1_lisa_walks_in_4p();
		case 48:
			return story_1_smithers_4p(steps);
		case 50:
			return story_1_first_goon_4p(steps);
		case 52:
			return story_1_second_goon_4p(steps);
		case 54:
			return story_1_smithers_runs_in_4p();
		case 56:
			story_1_smithers_collide_4p(steps);
			return steps;
		case 58:
			story_1_smithers_drop_4p(steps);
			return steps;
		case 60:
			story_1_smithers_run_off_4p(steps);
			return steps;
		case 62:
			story_1_smithers_gone();
			return steps;
		case 64:
			return story_1_first_goon_appears_4p();
		case 66:
		case 74:
			story_1_goon_start_running(steps);
			return steps;
		case 68:
		case 76:
			story_1_goon_run_off_4p(steps);
			return steps;
		case 70:
		case 78:
			story_1_goon_gone();
			return steps;
		case 72:
			return story_1_second_goon_appears_4p();
		case 80:
			return story_1_text_appears_4p();
		case 82:
			story_1_text_sound_4p_2pj(steps);
			return steps;
		case 84:
			story_1_text_goes(steps);
			return steps;
		case 86:
			story_1_text_gone();
			return steps;
		case 88:
			story_1_dropped_object_fall_4p_2pj(steps);
			return steps;
		case 90:
			story_1_dropped_object_gone(steps);
			return steps;
		case -22:
			return story_1_set_up_street_4p_2pj(controls_port);
		case -20:
			return story_1_street_4p_2pj(controls_port);
		case -18:
			return story_1_redraw_4p_2p(steps);
		case -16:
			return story_1_rise_4p(controls_port);
		case -14:
			return story_1_pan_4p(controls_port);
		case -12:
			continue;
		case -10:
			story_1_rise_start_4p_2pj();
			return steps;
		case -8:
			story_1_rise_slow_down_4p(controls_port);
			return steps;
		case -6:
			story_1_rise_coast_4p();
			return steps;
		case -4:
			return story_1_pan_right_4p_2pj(steps);
		case -2:
			return story_1_pan_wait_4p(steps);
		}
	}
	scene_running = 0u;
	vector_clear_objects_4p(&x, &ignored16);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	return x;
}

/* Story 1's last part: runs its step (18E1); a button ends the story. */
void story_1_end_2pa(uint16_t controls_port, uint16_t *p_steps, uint16_t *p_d)
{
	uint16_t d = (uint16_t)*p_d;
	uint32_t skipped = 0;
	uint8_t a = 0;
	uint16_t d_2 = 0, ignored16 = 0, ignored16_2 = 0, steps = 0, x = 0;
	uint8_t scene_substep = 0, old_part_done = 0;

	for (;;)
	{
		d = (d & 0xFFu) | 0x4000u;
		vector_check_skip_2pa(&ignored16, &d, &skipped);
		if (skipped)
			break;
		steps = story_1_end_steps_ADDRESS_2pa;
		scene_substep = io_read8(scene_substate);
		a = (uint32_t)scene_substep << 1;
		switch ((int8_t)a)
		{
		case 0:
			story_1_end_start();
			*p_steps = steps;
			*p_d = d;
			return;
		case 2:
			d_2 = story_1_end_sounds_2pa();
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 4:
		case 8:
		case 12:
		case 16:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_hide_text();
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 6:
		case 10:
		case 14:
		case 18:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			d_2 = story_1_show_text_2pa(d_2);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 20:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			*p_steps = steps;
			*p_d = d_2;
			story_1_finish_2pa(p_steps, p_d);
			return;
		case 22:
			*p_steps = steps;
			*p_d = d;
			story_1_marge_2pa(p_steps, p_d);
			return;
		case 24:
			*p_steps = steps;
			*p_d = d;
			story_1_homer_2pa(p_steps, p_d);
			return;
		case 26:
			*p_steps = steps;
			*p_d = d;
			story_1_bart_2pa(p_steps, p_d);
			return;
		case 28:
			*p_steps = steps;
			*p_d = d;
			story_1_lisa_2pa(p_steps, p_d);
			return;
		case 30:
			*p_steps = x;
			*p_d = d_2;
			story_1_marge_walks_in_2pa(p_steps, p_d);
			return;
		case 32:
		case 38:
		case 42:
		case 46:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_character_done();
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 34:
			*p_steps = x;
			*p_d = d_2;
			story_1_homer_walks_in_2pa(p_steps, p_d);
			return;
		case 36:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_homer_stops(steps);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 40:
			*p_steps = x;
			*p_d = d_2;
			story_1_bart_walks_in_2pa(p_steps, p_d);
			return;
		case 44:
			*p_steps = x;
			*p_d = d_2;
			story_1_lisa_walks_in_2pa(p_steps, p_d);
			return;
		case 48:
			*p_steps = steps;
			*p_d = d;
			story_1_smithers_2pa(p_steps, p_d);
			return;
		case 50:
			*p_steps = steps;
			*p_d = d;
			story_1_first_goon_2pa(p_steps, p_d);
			return;
		case 52:
			*p_steps = steps;
			*p_d = d;
			story_1_second_goon_2pa(p_steps, p_d);
			return;
		case 54:
			*p_steps = x;
			*p_d = d_2;
			story_1_smithers_runs_in_2pa(p_steps, p_d);
			return;
		case 56:
			d_2 = story_1_smithers_collide_2pa(steps);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 58:
			d = story_1_smithers_drop_2pa(steps, d);
			*p_steps = steps;
			*p_d = d;
			return;
		case 60:
			d_2 = story_1_smithers_run_off_2pa(steps);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 62:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_smithers_gone();
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 64:
			*p_steps = x;
			*p_d = d_2;
			story_1_first_goon_appears_2pa(p_steps, p_d);
			return;
		case 66:
		case 74:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_start_running(steps);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 68:
		case 76:
			d_2 = story_1_goon_run_off_2pa(steps);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 70:
		case 78:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_gone();
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 72:
			*p_steps = x;
			*p_d = d_2;
			story_1_second_goon_appears_2pa(p_steps, p_d);
			return;
		case 80:
			*p_steps = x;
			*p_d = d_2;
			story_1_text_appears_2pa(p_steps, p_d);
			return;
		case 82:
			d = story_1_text_sound_2pa(steps, d);
			*p_steps = steps;
			*p_d = d;
			return;
		case 84:
			story_1_text_goes(steps);
			*p_steps = steps;
			*p_d = d;
			return;
		case 86:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_text_gone();
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 88:
			d_2 = story_1_dropped_object_fall_2pa(steps);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case 90:
			story_1_dropped_object_gone(steps);
			*p_steps = steps;
			*p_d = d;
			return;
		case -22:
			*p_steps = x;
			*p_d = d_2;
			story_1_set_up_street_2pa(controls_port, p_steps, p_d);
			return;
		case -20:
			*p_steps = x;
			*p_d = d;
			story_1_street_2pa(controls_port, p_steps, p_d);
			return;
		case -18:
			*p_steps = steps;
			*p_d = d;
			story_1_redraw_2pa(p_steps, p_d);
			return;
		case -16:
			*p_steps = x;
			*p_d = d;
			story_1_rise_2pa(controls_port, p_steps, p_d);
			return;
		case -14:
			*p_steps = x;
			*p_d = d;
			story_1_pan_2pa(controls_port, p_steps, p_d);
			return;
		case -12:
			continue;
		case -10:
			d_2 = story_1_rise_start_2pa();
			*p_steps = steps;
			*p_d = d_2;
			return;
		case -8:
			d_2 = story_1_rise_slow_down_2pa(controls_port);
			*p_steps = steps;
			*p_d = d_2;
			return;
		case -6:
			d = story_1_rise_coast_2pa((uint8_t)d);
			*p_steps = steps;
			*p_d = d;
			return;
		case -4:
			*p_steps = steps;
			*p_d = d_2;
			story_1_pan_right_2pa(p_steps, p_d);
			return;
		case -2:
			d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
			*p_steps = steps;
			*p_d = d_2;
			story_1_pan_wait_2pa(p_steps, p_d);
			return;
		}
	}
	scene_running = 0u;
	vector_clear_objects_2pa(&x, &ignored16_2, &d_2);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	*p_steps = x;
	*p_d = d_2;
}

/* Its first step: a wait of 20 frames. */
void story_1_end_start(void)
{
	uint8_t old_scene_substate = 0;

	io_write8(scene_short_wait, 0x20u);
	old_scene_substate = io_read8(scene_substate);
	io_write8(scene_substate, old_scene_substate + 1u);
}

/* Its second step: queues sounds 3F09-3F0B and waits 38 frames. */
void story_1_end_sounds_4p(void)
{
	uint16_t command = 0;
	uint8_t old_scene_substate = 0;

	io_write8(scene_short_wait, 0x38u);
	command = 0x3F09u;
	vector_queue_sound_4p(command);
	command = 0x3F0Au;
	vector_queue_sound_4p(command);
	command = 0x3F0Bu;
	vector_queue_sound_4p(command);
	old_scene_substate = io_read8(scene_substate);
	io_write8(scene_substate, old_scene_substate + 1u);
}

/* Its second step: queues sounds 3F09-3F0B and waits 38 frames. */
void story_1_end_sounds_2pj(void)
{
	uint32_t zero = 0, negative = 0, overflow = 0, carry = 0;
	uint16_t command = 0;
	uint8_t old_scene_substate = 0;

	io_write8(scene_short_wait, 0x38u);
	command = 0x3F09u;
	vector_queue_sound_2pj(command, &zero, &negative, &overflow, &carry);
	command = 0x3F0Au;
	vector_queue_sound_2pj(command, &zero, &negative, &overflow, &carry);
	command = 0x3F0Bu;
	vector_queue_sound_2pj(command, &zero, &negative, &overflow, &carry);
	old_scene_substate = io_read8(scene_substate);
	io_write8(scene_substate, old_scene_substate + 1u);
}

/* Its second step: queues sounds 3F09-3F0B and waits 38 frames. */
uint16_t story_1_end_sounds_2pa(void)
{
	uint8_t a = 0;
	uint16_t command = 0, d = 0;
	uint8_t old_scene_substate = 0;

	io_write8(scene_short_wait, 0x38u);
	command = 0x3F09u;
	vector_queue_sound_4p(command);
	command = 0x3F0Au;
	vector_queue_sound_4p(command);
	command = 0x3F0Bu;
	a = 0x3Fu;
	vector_queue_sound_4p(command);
	old_scene_substate = io_read8(scene_substate);
	io_write8(scene_substate, old_scene_substate + 1u);
	d = 0xBu | ((uint32_t)a << 8);
	return d;
}

/* Hides the text after its wait, for 8 frames. */
void story_1_hide_text(void)
{
	uint8_t caption_wait = 0, old_scene_substate = 0;

	caption_wait = io_read8(scene_short_wait);
	io_write8(scene_short_wait, caption_wait - 1u);
	if (caption_wait == 1u)
	{
		OBJECT(OBJECT_ADDRESS(14))->flags = 4u;
		io_write8(scene_short_wait, 8u);
		old_scene_substate = io_read8(scene_substate);
		io_write8(scene_substate, old_scene_substate + 1u);
	}
}

/* Shows the text again with sound 4A00 after its wait, for 8 frames (80 the last time): the text blinks
   four times. */
void story_1_show_text_4p(void)
{
	uint8_t next_wait = 0;
	uint16_t command = 0;
	uint8_t caption_wait = 0, substate_now = 0, old_scene_substate = 0;

	caption_wait = io_read8(scene_short_wait);
	io_write8(scene_short_wait, caption_wait - 1u);
	if (caption_wait != 1u)
		return;
	command = 0x4A00u;
	vector_queue_sound_4p(command);
	OBJECT(OBJECT_ADDRESS(14))->flags = 0x80u;
	next_wait = 8u;
	substate_now = io_read8(scene_substate);
	if (substate_now == 9u)
		next_wait = 0x80u;
	io_write8(scene_short_wait, next_wait);
	old_scene_substate = io_read8(scene_substate);
	io_write8(scene_substate, old_scene_substate + 1u);
}

/* Shows the text again with sound 4A00 after its wait, for 8 frames (80 the last time): the text blinks
   four times. */
void story_1_show_text_2pj(void)
{
	uint32_t zero = 0, negative = 0, overflow = 0, carry = 0;
	uint8_t next_wait = 0;
	uint16_t command = 0;
	uint8_t caption_wait = 0, substate_now = 0, old_scene_substate = 0;

	caption_wait = io_read8(scene_short_wait);
	io_write8(scene_short_wait, caption_wait - 1u);
	if (caption_wait != 1u)
		return;
	command = 0x4A00u;
	vector_queue_sound_2pj(command, &zero, &negative, &overflow, &carry);
	OBJECT(OBJECT_ADDRESS(14))->flags = 0x80u;
	next_wait = 8u;
	substate_now = io_read8(scene_substate);
	if (substate_now == 9u)
		next_wait = 0x80u;
	io_write8(scene_short_wait, next_wait);
	old_scene_substate = io_read8(scene_substate);
	io_write8(scene_substate, old_scene_substate + 1u);
}

/* Shows the text again with sound 4A00 after its wait, for 8 frames (80 the last time): the text blinks
   four times. */
uint16_t story_1_show_text_2pa(uint16_t d)
{
	uint8_t a = 0, next_wait = 0;
	uint16_t command = 0, d_2 = 0;
	uint8_t caption_wait = 0, substate_now = 0, old_scene_substate = 0;

	a = (uint8_t)(d >> 8);
	next_wait = (uint8_t)d;
	caption_wait = io_read8(scene_short_wait);
	io_write8(scene_short_wait, caption_wait - 1u);
	if (caption_wait != 1u)
	{
		d_2 = ((uint32_t)a << 8) | next_wait;
		return d_2;
	}
	command = 0x4A00u;
	vector_queue_sound_4p(command);
	OBJECT(OBJECT_ADDRESS(14))->flags = 0x80u;
	next_wait = 8u;
	substate_now = io_read8(scene_substate);
	a = substate_now;
	if (a == 9u)
		next_wait = 0x80u;
	io_write8(scene_short_wait, next_wait);
	old_scene_substate = io_read8(scene_substate);
	io_write8(scene_substate, old_scene_substate + 1u);
	d_2 = ((uint32_t)a << 8) | next_wait;
	return d_2;
}

/* After the last wait the story ends: the objects cleared, direct page 72 cleared. */
uint16_t story_1_finish_4p(uint16_t scene_steps)
{
	uint16_t ignored16 = 0;
	uint8_t finish_wait = 0, old_part_done = 0;

	finish_wait = io_read8(scene_short_wait);
	io_write8(scene_short_wait, finish_wait - 1u);
	if (finish_wait != 1u)
		return scene_steps;
	scene_running = 0u;
	vector_clear_objects_4p(&scene_steps, &ignored16);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	return scene_steps;
}

/* After the last wait the story ends: the objects cleared, direct page 72 cleared. */
void story_1_finish_2pa(uint16_t *p_scene_steps, uint16_t *p_d)
{
	uint16_t scene_steps = (uint16_t)*p_scene_steps;
	uint16_t d = (uint16_t)*p_d;
	uint16_t d_2 = 0, ignored16 = 0, x = 0;
	uint8_t finish_wait = 0, old_part_done = 0;

	finish_wait = io_read8(scene_short_wait);
	io_write8(scene_short_wait, finish_wait - 1u);
	if (finish_wait != 1u)
		return;
	scene_running = 0u;
	vector_clear_objects_2pa(&x, &ignored16, &d_2);
	old_part_done = io_read8(scene_wait);
	io_write8(scene_wait, old_part_done + 1u);
	*p_scene_steps = x;
	*p_d = d_2;
}

/* Runs the script of each of the four players' objects (their field 01 the step). */
void story_1_family_4p(void)
{
	uint16_t family_scripts = 0, object = 0;
	uint8_t family_member = 0;

	object = OBJECT_ADDRESS(0);
	family_member = 0u;
	do
	{
		family_scripts = story_1_family_scripts_ADDRESS;
		switch ((int8_t)(uint8_t)((uint32_t)family_member << 1))
		{
		case 0:
			object = story_1_marge_4p(object);
			break;
		case 2:
			object = story_1_homer_4p(object);
			break;
		case 4:
			object = story_1_bart_4p_2p(object);
			break;
		case 6:
			object = story_1_lisa_4p(object);
			break;
		case 8:
			object = story_1_marge_walks_in_4p();
			break;
		case 10:
		case 16:
		case 20:
		case 24:
			story_1_character_done();
			break;
		case 12:
			object = story_1_homer_walks_in_4p();
			break;
		case 14:
			story_1_homer_stops(object);
			break;
		case 18:
			object = story_1_bart_walks_in_4p();
			break;
		case 22:
			object = story_1_lisa_walks_in_4p();
			break;
		case 26:
			object = story_1_smithers_4p(object);
			break;
		case 28:
			object = story_1_first_goon_4p(object);
			break;
		case 30:
			object = story_1_second_goon_4p(object);
			break;
		case 32:
			object = story_1_smithers_runs_in_4p();
			break;
		case 34:
			story_1_smithers_collide_4p(object);
			break;
		case 36:
			story_1_smithers_drop_4p(object);
			break;
		case 38:
			story_1_smithers_run_off_4p(object);
			break;
		case 40:
			story_1_smithers_gone();
			break;
		case 42:
			object = story_1_first_goon_appears_4p();
			break;
		case 44:
		case 52:
			story_1_goon_start_running(object);
			break;
		case 46:
		case 54:
			story_1_goon_run_off_4p(object);
			break;
		case 48:
		case 56:
			story_1_goon_gone();
			break;
		case 50:
			object = story_1_second_goon_appears_4p();
			break;
		case 58:
			object = story_1_text_appears_4p();
			break;
		case 60:
			story_1_text_sound_4p_2pj(object);
			break;
		case 62:
			story_1_text_goes(object);
			break;
		case 64:
			story_1_text_gone();
			break;
		case 66:
			story_1_dropped_object_fall_4p_2pj(object);
			break;
		case 68:
			story_1_dropped_object_gone(object);
			break;
		case -44:
			object = story_1_set_up_street_4p_2pj(family_scripts);
			break;
		case -42:
			object = story_1_street_4p_2pj(family_scripts);
			break;
		case -40:
			object = story_1_redraw_4p_2p(object);
			break;
		case -38:
			object = story_1_rise_4p(family_scripts);
			break;
		case -36:
			object = story_1_pan_4p(family_scripts);
			break;
		case -34:
			object = story_1_end_4p(family_scripts);
			break;
		case -32:
			story_1_rise_start_4p_2pj();
			break;
		case -30:
			story_1_rise_slow_down_4p(family_scripts);
			break;
		case -28:
			story_1_rise_coast_4p();
			break;
		case -26:
			object = story_1_pan_right_4p_2pj(object);
			break;
		case -24:
			object = story_1_pan_wait_4p(object);
			break;
		case -22:
			story_1_end_start();
			break;
		case -20:
			story_1_end_sounds_4p_2pj();
			break;
		case -18:
		case -14:
		case -10:
		case -6:
			story_1_hide_text();
			break;
		case -16:
		case -12:
		case -8:
		case -4:
			story_1_show_text_4p_2pj();
			break;
		case -2:
			object = story_1_finish_4p(object);
			break;
		}
		object += 0xC0u;
		family_member = family_member + 1u;
	} while (family_member != 4u);
}

/* Runs the script of each of the four players' objects (their field 01 the step). */
uint16_t story_1_family_2pa(uint16_t d)
{
	uint16_t d_2 = 0, family_scripts = 0, object = 0;
	uint8_t family_member = 0;

	object = OBJECT_ADDRESS(0);
	family_member = 0u;
	do
	{
		family_scripts = story_1_family_scripts_ADDRESS_2pa;
		switch ((int8_t)(uint8_t)((uint32_t)family_member << 1))
		{
		case 0:
			story_1_marge_2pa(&object, &d);
			break;
		case 2:
			story_1_homer_2pa(&object, &d);
			break;
		case 4:
			story_1_bart_2pa(&object, &d);
			break;
		case 6:
			story_1_lisa_2pa(&object, &d);
			break;
		case 8:
			story_1_marge_walks_in_2pa(&object, &d);
			break;
		case 10:
		case 16:
		case 20:
		case 24:
			story_1_character_done();
			break;
		case 12:
			story_1_homer_walks_in_2pa(&object, &d);
			break;
		case 14:
			story_1_homer_stops(object);
			break;
		case 18:
			story_1_bart_walks_in_2pa(&object, &d);
			break;
		case 22:
			story_1_lisa_walks_in_2pa(&object, &d);
			break;
		case 26:
			story_1_smithers_2pa(&object, &d);
			break;
		case 28:
			story_1_first_goon_2pa(&object, &d);
			break;
		case 30:
			story_1_second_goon_2pa(&object, &d);
			break;
		case 32:
			story_1_smithers_runs_in_2pa(&object, &d);
			break;
		case 34:
			d = story_1_smithers_collide_2pa(object);
			break;
		case 36:
			d = story_1_smithers_drop_2pa(object, d);
			break;
		case 38:
			d = story_1_smithers_run_off_2pa(object);
			break;
		case 40:
			story_1_smithers_gone();
			break;
		case 42:
			story_1_first_goon_appears_2pa(&object, &d);
			break;
		case 44:
		case 52:
			story_1_goon_start_running(object);
			break;
		case 46:
		case 54:
			d = story_1_goon_run_off_2pa(object);
			break;
		case 48:
		case 56:
			story_1_goon_gone();
			break;
		case 50:
			story_1_second_goon_appears_2pa(&object, &d);
			break;
		case 58:
			story_1_text_appears_2pa(&object, &d);
			break;
		case 60:
			d = story_1_text_sound_2pa(object, d);
			break;
		case 62:
			story_1_text_goes(object);
			break;
		case 64:
			story_1_text_gone();
			break;
		case 66:
			d = story_1_dropped_object_fall_2pa(object);
			break;
		case 68:
			story_1_dropped_object_gone(object);
			break;
		case -44:
			story_1_set_up_street_2pa(family_scripts, &object, &d);
			break;
		case -42:
			story_1_street_2pa(family_scripts, &object, &d);
			break;
		case -40:
			story_1_redraw_2pa(&object, &d);
			break;
		case -38:
			story_1_rise_2pa(family_scripts, &object, &d);
			break;
		case -36:
			story_1_pan_2pa(family_scripts, &object, &d);
			break;
		case -34:
			story_1_end_2pa(family_scripts, &object, &d);
			break;
		case -32:
			d = story_1_rise_start_2pa();
			break;
		case -30:
			d = story_1_rise_slow_down_2pa(family_scripts);
			break;
		case -28:
			d = story_1_rise_coast_2pa((uint8_t)d);
			break;
		case -26:
			story_1_pan_right_2pa(&object, &d);
			break;
		case -24:
			story_1_pan_wait_2pa(&object, &d);
			break;
		case -22:
			story_1_end_start();
			break;
		case -20:
			d = story_1_end_sounds_2pa();
			break;
		case -18:
		case -14:
		case -10:
		case -6:
			story_1_hide_text();
			break;
		case -16:
		case -12:
		case -8:
		case -4:
			d = story_1_show_text_2pa(d);
			break;
		case -2:
			story_1_finish_2pa(&object, &d);
			break;
		}
		object += 0xC0u;
		family_member = family_member + 1u;
	} while (family_member != 4u);
	d_2 = (d & 0xFFu) | ((uint32_t)family_member << 8);
	return d_2;
}

/* Marge's slot (4A40), shown with kind 11 (the maggie set): runs its step. */
uint16_t story_1_marge_4p(uint16_t object)
{
	uint16_t steps = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_marge_steps_ADDRESS;
		type = OBJECT(object)->type;
		switch ((int8_t)(uint8_t)((uint32_t)type << 1))
		{
		case 0:
			return story_1_marge_walks_in_4p();
		case 2:
		case 8:
		case 12:
		case 16:
			story_1_character_done();
			return object;
		case 4:
			return story_1_homer_walks_in_4p();
		case 6:
			story_1_homer_stops(object);
			return object;
		case 10:
			return story_1_bart_walks_in_4p();
		case 14:
			return story_1_lisa_walks_in_4p();
		case 18:
			return story_1_smithers_4p(object);
		case 20:
			return story_1_first_goon_4p(object);
		case 22:
			return story_1_second_goon_4p(object);
		case 24:
			return story_1_smithers_runs_in_4p();
		case 26:
			story_1_smithers_collide_4p(object);
			return object;
		case 28:
			story_1_smithers_drop_4p(object);
			return object;
		case 30:
			story_1_smithers_run_off_4p(object);
			return object;
		case 32:
			story_1_smithers_gone();
			return object;
		case 34:
			return story_1_first_goon_appears_4p();
		case 36:
		case 44:
			story_1_goon_start_running(object);
			return object;
		case 38:
		case 46:
			story_1_goon_run_off_4p(object);
			return object;
		case 40:
		case 48:
			story_1_goon_gone();
			return object;
		case 42:
			return story_1_second_goon_appears_4p();
		case 50:
			return story_1_text_appears_4p();
		case 52:
			story_1_text_sound_4p_2pj(object);
			return object;
		case 54:
			story_1_text_goes(object);
			return object;
		case 56:
			story_1_text_gone();
			return object;
		case 58:
			story_1_dropped_object_fall_4p_2pj(object);
			return object;
		case 60:
			break;
		case -52:
			return story_1_set_up_street_4p_2pj(steps);
		case -50:
			return story_1_street_4p_2pj(steps);
		case -48:
			return story_1_redraw_4p_2p(object);
		case -46:
			return story_1_rise_4p(steps);
		case -44:
			return story_1_pan_4p(steps);
		case -42:
			return story_1_end_4p(steps);
		case -40:
			story_1_rise_start_4p_2pj();
			return object;
		case -38:
			story_1_rise_slow_down_4p(steps);
			return object;
		case -36:
			story_1_rise_coast_4p();
			return object;
		case -34:
			return story_1_pan_right_4p_2pj(object);
		case -32:
			return story_1_pan_wait_4p(object);
		case -30:
			story_1_end_start();
			return object;
		case -28:
			story_1_end_sounds_4p_2pj();
			return object;
		case -26:
		case -22:
		case -18:
		case -14:
			story_1_hide_text();
			return object;
		case -24:
		case -20:
		case -16:
		case -12:
			story_1_show_text_4p_2pj();
			return object;
		case -10:
			return story_1_finish_4p(object);
		case -8:
			continue;
		case -6:
			return story_1_homer_4p(object);
		case -4:
			return story_1_bart_4p_2p(object);
		case -2:
			return story_1_lisa_4p(object);
		}
		break;
	}
	story_1_dropped_object_gone(object);
	return object;
}

/* Marge's slot (4A40), shown with kind 11 (the maggie set): runs its step. */
void story_1_marge_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t object = (uint16_t)*p_object;
	uint16_t d = (uint16_t)*p_d;
	uint8_t a = 0;
	uint16_t steps = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_marge_steps_ADDRESS_2pa;
		type = OBJECT(object)->type;
		a = (uint32_t)type << 1;
		switch ((int8_t)a)
		{
		case 0:
			story_1_marge_walks_in_2pa(&object, &d);
			break;
		case 2:
		case 8:
		case 12:
		case 16:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_character_done();
			break;
		case 4:
			story_1_homer_walks_in_2pa(&object, &d);
			break;
		case 6:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_homer_stops(object);
			break;
		case 10:
			story_1_bart_walks_in_2pa(&object, &d);
			break;
		case 14:
			story_1_lisa_walks_in_2pa(&object, &d);
			break;
		case 18:
			story_1_smithers_2pa(&object, &d);
			break;
		case 20:
			story_1_first_goon_2pa(&object, &d);
			break;
		case 22:
			story_1_second_goon_2pa(&object, &d);
			break;
		case 24:
			story_1_smithers_runs_in_2pa(&object, &d);
			break;
		case 26:
			d = story_1_smithers_collide_2pa(object);
			break;
		case 28:
			d = story_1_smithers_drop_2pa(object, d);
			break;
		case 30:
			d = story_1_smithers_run_off_2pa(object);
			break;
		case 32:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_smithers_gone();
			break;
		case 34:
			story_1_first_goon_appears_2pa(&object, &d);
			break;
		case 36:
		case 44:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_start_running(object);
			break;
		case 38:
		case 46:
			d = story_1_goon_run_off_2pa(object);
			break;
		case 40:
		case 48:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_gone();
			break;
		case 42:
			story_1_second_goon_appears_2pa(&object, &d);
			break;
		case 50:
			story_1_text_appears_2pa(&object, &d);
			break;
		case 52:
			d = story_1_text_sound_2pa(object, d);
			break;
		case 54:
			story_1_text_goes(object);
			break;
		case 56:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_text_gone();
			break;
		case 58:
			d = story_1_dropped_object_fall_2pa(object);
			break;
		case 60:
			story_1_dropped_object_gone(object);
			break;
		case -52:
			story_1_set_up_street_2pa(steps, &object, &d);
			break;
		case -50:
			story_1_street_2pa(steps, &object, &d);
			break;
		case -48:
			story_1_redraw_2pa(&object, &d);
			break;
		case -46:
			story_1_rise_2pa(steps, &object, &d);
			break;
		case -44:
			story_1_pan_2pa(steps, &object, &d);
			break;
		case -42:
			story_1_end_2pa(steps, &object, &d);
			break;
		case -40:
			d = story_1_rise_start_2pa();
			break;
		case -38:
			d = story_1_rise_slow_down_2pa(steps);
			break;
		case -36:
			d = story_1_rise_coast_2pa((uint8_t)d);
			break;
		case -34:
			story_1_pan_right_2pa(&object, &d);
			break;
		case -32:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_pan_wait_2pa(&object, &d);
			break;
		case -30:
			story_1_end_start();
			break;
		case -28:
			d = story_1_end_sounds_2pa();
			break;
		case -26:
		case -22:
		case -18:
		case -14:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_hide_text();
			break;
		case -24:
		case -20:
		case -16:
		case -12:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			d = story_1_show_text_2pa(d);
			break;
		case -10:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_finish_2pa(&object, &d);
			break;
		case -8:
			continue;
		case -6:
			story_1_homer_2pa(&object, &d);
			break;
		case -4:
			story_1_bart_2pa(&object, &d);
			break;
		case -2:
			story_1_lisa_2pa(&object, &d);
			break;
		}
		break;
	}
	*p_object = object;
	*p_d = d;
}

/* Puts her in at the right, walking left. */
uint16_t story_1_marge_walks_in_4p(void)
{
	uint16_t object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_marge_start_ADDRESS;
	object = story_put_object_4p(record);
	OBJECT(object)->attributes = 0x40u;
	OBJECT(object)->x_speed = -0x100;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	return object;
}

/* Puts her in at the right, walking left. */
void story_1_marge_walks_in_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t d = 0, ignored16 = 0, object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_marge_start_ADDRESS_2pa;
	story_put_object_2pa(record, &object, &ignored16);
	OBJECT(object)->attributes = 0x40u;
	d = 0xFF00u;
	OBJECT(object)->x_speed = -0x100;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	*p_object = object;
	*p_d = d;
}

/* Homer (4B00): runs his step. */
uint16_t story_1_homer_4p(uint16_t object)
{
	uint16_t steps = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_homer_steps_ADDRESS;
		type = OBJECT(object)->type;
		switch ((int8_t)(uint8_t)((uint32_t)type << 1))
		{
		case 0:
			return story_1_homer_walks_in_4p();
		case 2:
			story_1_homer_stops(object);
			return object;
		case -2:
		case 4:
		case 8:
		case 12:
			story_1_character_done();
			return object;
		case 6:
			return story_1_bart_walks_in_4p();
		case 10:
			return story_1_lisa_walks_in_4p();
		case 14:
			return story_1_smithers_4p(object);
		case 16:
			return story_1_first_goon_4p(object);
		case 18:
			return story_1_second_goon_4p(object);
		case 20:
			return story_1_smithers_runs_in_4p();
		case 22:
			story_1_smithers_collide_4p(object);
			return object;
		case 24:
			story_1_smithers_drop_4p(object);
			return object;
		case 26:
			story_1_smithers_run_off_4p(object);
			return object;
		case 28:
			story_1_smithers_gone();
			return object;
		case 30:
			return story_1_first_goon_appears_4p();
		case 32:
		case 40:
			story_1_goon_start_running(object);
			return object;
		case 34:
		case 42:
			story_1_goon_run_off_4p(object);
			return object;
		case 36:
		case 44:
			story_1_goon_gone();
			return object;
		case 38:
			return story_1_second_goon_appears_4p();
		case 46:
			return story_1_text_appears_4p();
		case 48:
			story_1_text_sound_4p_2pj(object);
			return object;
		case 50:
			story_1_text_goes(object);
			return object;
		case 52:
			story_1_text_gone();
			return object;
		case 54:
			story_1_dropped_object_fall_4p_2pj(object);
			return object;
		case 56:
			break;
		case -56:
			return story_1_set_up_street_4p_2pj(steps);
		case -54:
			return story_1_street_4p_2pj(steps);
		case -52:
			return story_1_redraw_4p_2p(object);
		case -50:
			return story_1_rise_4p(steps);
		case -48:
			return story_1_pan_4p(steps);
		case -46:
			return story_1_end_4p(steps);
		case -44:
			story_1_rise_start_4p_2pj();
			return object;
		case -42:
			story_1_rise_slow_down_4p(steps);
			return object;
		case -40:
			story_1_rise_coast_4p();
			return object;
		case -38:
			return story_1_pan_right_4p_2pj(object);
		case -36:
			return story_1_pan_wait_4p(object);
		case -34:
			story_1_end_start();
			return object;
		case -32:
			story_1_end_sounds_4p_2pj();
			return object;
		case -30:
		case -26:
		case -22:
		case -18:
			story_1_hide_text();
			return object;
		case -28:
		case -24:
		case -20:
		case -16:
			story_1_show_text_4p_2pj();
			return object;
		case -14:
			return story_1_finish_4p(object);
		case -12:
			return story_1_marge_4p(object);
		case -10:
			continue;
		case -8:
			return story_1_bart_4p_2p(object);
		case -6:
			return story_1_lisa_4p(object);
		case -4:
			return story_1_marge_walks_in_4p();
		}
		break;
	}
	story_1_dropped_object_gone(object);
	return object;
}

/* Homer (4B00): runs his step. */
void story_1_homer_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t object = (uint16_t)*p_object;
	uint16_t d = (uint16_t)*p_d;
	uint8_t a = 0;
	uint16_t steps = 0, y = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_homer_steps_ADDRESS_2pa;
		type = OBJECT(object)->type;
		a = (uint32_t)type << 1;
		switch ((int8_t)a)
		{
		case 0:
			story_1_homer_walks_in_2pa(&object, &d);
			break;
		case 2:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_homer_stops(object);
			break;
		case -2:
		case 4:
		case 8:
		case 12:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_character_done();
			break;
		case 6:
			story_1_bart_walks_in_2pa(&object, &d);
			break;
		case 10:
			story_1_lisa_walks_in_2pa(&object, &d);
			break;
		case 14:
			story_1_smithers_2pa(&object, &d);
			break;
		case 16:
			story_1_first_goon_2pa(&object, &d);
			break;
		case 18:
			story_1_second_goon_2pa(&object, &d);
			break;
		case 20:
			story_1_smithers_runs_in_2pa(&object, &d);
			break;
		case 22:
			d = story_1_smithers_collide_2pa(object);
			break;
		case 24:
			d = story_1_smithers_drop_2pa(object, d);
			break;
		case 26:
			d = story_1_smithers_run_off_2pa(object);
			break;
		case 28:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_smithers_gone();
			break;
		case 30:
			story_1_first_goon_appears_2pa(&object, &d);
			break;
		case 32:
		case 40:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_start_running(object);
			break;
		case 34:
		case 42:
			d = story_1_goon_run_off_2pa(object);
			break;
		case 36:
		case 44:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_gone();
			break;
		case 38:
			story_1_second_goon_appears_2pa(&object, &d);
			break;
		case 46:
			story_1_text_appears_2pa(&object, &d);
			break;
		case 48:
			d = story_1_text_sound_2pa(object, d);
			break;
		case 50:
			story_1_text_goes(object);
			break;
		case 52:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_text_gone();
			break;
		case 54:
			d = story_1_dropped_object_fall_2pa(object);
			break;
		case 56:
			story_1_dropped_object_gone(object);
			break;
		case -102:
			y = (uint16_t)leftover_y;
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			d = sub_07C204(object, y, d);
			break;
		case -56:
			story_1_set_up_street_2pa(steps, &object, &d);
			break;
		case -54:
			story_1_street_2pa(steps, &object, &d);
			break;
		case -52:
			story_1_redraw_2pa(&object, &d);
			break;
		case -50:
			story_1_rise_2pa(steps, &object, &d);
			break;
		case -48:
			story_1_pan_2pa(steps, &object, &d);
			break;
		case -46:
			story_1_end_2pa(steps, &object, &d);
			break;
		case -44:
			d = story_1_rise_start_2pa();
			break;
		case -42:
			d = story_1_rise_slow_down_2pa(steps);
			break;
		case -40:
			d = story_1_rise_coast_2pa((uint8_t)d);
			break;
		case -38:
			story_1_pan_right_2pa(&object, &d);
			break;
		case -36:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_pan_wait_2pa(&object, &d);
			break;
		case -34:
			story_1_end_start();
			break;
		case -32:
			d = story_1_end_sounds_2pa();
			break;
		case -30:
		case -26:
		case -22:
		case -18:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_hide_text();
			break;
		case -28:
		case -24:
		case -20:
		case -16:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			d = story_1_show_text_2pa(d);
			break;
		case -14:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_finish_2pa(&object, &d);
			break;
		case -12:
			story_1_marge_2pa(&object, &d);
			break;
		case -10:
			continue;
		case -8:
			story_1_bart_2pa(&object, &d);
			break;
		case -6:
			story_1_lisa_2pa(&object, &d);
			break;
		case -4:
			story_1_marge_walks_in_2pa(&object, &d);
			break;
		}
		break;
	}
	*p_object = object;
	*p_d = d;
}

/* Puts him in at the right, walking left for A8 frames. */
uint16_t story_1_homer_walks_in_4p(void)
{
	uint16_t object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_homer_start_ADDRESS;
	object = story_put_object_4p(record);
	OBJECT(object)->attributes = 0x40u;
	OBJECT(object)->x_speed = -0x100;
	OBJECT(object)->action = 0xA8u;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	return object;
}

/* Puts him in at the right, walking left for A8 frames. */
void story_1_homer_walks_in_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t d = 0, ignored16 = 0, object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_homer_start_ADDRESS_2pa;
	story_put_object_2pa(record, &object, &ignored16);
	OBJECT(object)->attributes = 0x40u;
	OBJECT(object)->x_speed = -0x100;
	OBJECT(object)->action = 0xA8u;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	d = 0xA800u;
	*p_object = object;
	*p_d = d;
}

/* After his walk stops with animation D1. */
void story_1_homer_stops(uint16_t object)
{
	uint8_t action = 0, type = 0;

	action = OBJECT(object)->action;
	OBJECT(object)->action = action - 1u;
	if (action == 1u)
	{
		OBJECT(object)->animation = 0xD1u;
		OBJECT(object)->x_speed = 0;
		type = OBJECT(object)->type;
		OBJECT(object)->type = type + 1u;
	}
}

/* Bart (4BC0): runs his step. */
uint16_t story_1_bart_4p(uint16_t object)
{
	uint16_t steps = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_bart_steps_ADDRESS_4p;
		type = OBJECT(object)->type;
		switch ((int8_t)(uint8_t)((uint32_t)type << 1))
		{
		case 0:
			return story_1_bart_walks_in_4p();
		case -8:
		case -2:
		case 2:
		case 6:
			story_1_character_done();
			return object;
		case 4:
			return story_1_lisa_walks_in_4p();
		case 8:
			return story_1_smithers_4p(object);
		case 10:
			return story_1_first_goon_4p(object);
		case 12:
			return story_1_second_goon_4p(object);
		case 14:
			return story_1_smithers_runs_in_4p();
		case 16:
			story_1_smithers_collide_4p(object);
			return object;
		case 18:
			story_1_smithers_drop_4p(object);
			return object;
		case 20:
			story_1_smithers_run_off_4p(object);
			return object;
		case 22:
			story_1_smithers_gone();
			return object;
		case 24:
			return story_1_first_goon_appears_4p();
		case 26:
		case 34:
			story_1_goon_start_running(object);
			return object;
		case 28:
		case 36:
			story_1_goon_run_off_4p(object);
			return object;
		case 30:
		case 38:
			story_1_goon_gone();
			return object;
		case 32:
			return story_1_second_goon_appears_4p();
		case 40:
			return story_1_text_appears_4p();
		case 42:
			story_1_text_sound_4p(object);
			return object;
		case 44:
			story_1_text_goes(object);
			return object;
		case 46:
			story_1_text_gone();
			return object;
		case 48:
			story_1_dropped_object_fall_4p(object);
			return object;
		case 50:
			break;
		case 104:
			story_1_bart_steps_overrun();
			return object;
		case -62:
			return story_1_set_up_street_4p(steps);
		case -60:
			return story_1_street_4p(steps);
		case -58:
			return story_1_redraw_4p(object);
		case -56:
			return story_1_rise_4p(steps);
		case -54:
			return story_1_pan_4p(steps);
		case -52:
			return story_1_end_4p(steps);
		case -50:
			story_1_rise_start_4p();
			return object;
		case -48:
			story_1_rise_slow_down_4p(steps);
			return object;
		case -46:
			story_1_rise_coast_4p();
			return object;
		case -44:
			return story_1_pan_right_4p(object);
		case -42:
			return story_1_pan_wait_4p(object);
		case -40:
			story_1_end_start();
			return object;
		case -38:
			story_1_end_sounds_4p();
			return object;
		case -36:
		case -32:
		case -28:
		case -24:
			story_1_hide_text();
			return object;
		case -34:
		case -30:
		case -26:
		case -22:
			story_1_show_text_4p();
			return object;
		case -20:
			return story_1_finish_4p(object);
		case -18:
			return story_1_marge_4p(object);
		case -16:
			return story_1_homer_4p(object);
		case -14:
			continue;
		case -12:
			return story_1_lisa_4p(object);
		case -10:
			return story_1_marge_walks_in_4p();
		case -6:
			return story_1_homer_walks_in_4p();
		case -4:
			story_1_homer_stops(object);
			return object;
		}
		break;
	}
	story_1_dropped_object_gone(object);
	return object;
}

/* Bart (4BC0): runs his step. */
uint16_t story_1_bart_2p(uint16_t object)
{
	uint16_t steps = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_bart_steps_ADDRESS;
		type = OBJECT(object)->type;
		switch ((int8_t)(uint8_t)((uint32_t)type << 1))
		{
		case 0:
			return story_1_bart_walks_in_4p();
		case -8:
		case -2:
		case 2:
		case 6:
			story_1_character_done();
			return object;
		case 4:
			return story_1_lisa_walks_in_4p();
		case 8:
			return story_1_smithers_4p(object);
		case 10:
			return story_1_first_goon_4p(object);
		case 12:
			return story_1_second_goon_4p(object);
		case 14:
			return story_1_smithers_runs_in_4p();
		case 16:
			story_1_smithers_collide_4p(object);
			return object;
		case 18:
			story_1_smithers_drop_4p(object);
			return object;
		case 20:
			story_1_smithers_run_off_4p(object);
			return object;
		case 22:
			story_1_smithers_gone();
			return object;
		case 24:
			return story_1_first_goon_appears_4p();
		case 26:
		case 34:
			story_1_goon_start_running(object);
			return object;
		case 28:
		case 36:
			story_1_goon_run_off_4p(object);
			return object;
		case 30:
		case 38:
			story_1_goon_gone();
			return object;
		case 32:
			return story_1_second_goon_appears_4p();
		case 40:
			return story_1_text_appears_4p();
		case 42:
			story_1_text_sound_4p_2pj(object);
			return object;
		case 44:
			story_1_text_goes(object);
			return object;
		case 46:
			story_1_text_gone();
			return object;
		case 48:
			story_1_dropped_object_fall_4p_2pj(object);
			return object;
		case 50:
			break;
		case -62:
			return story_1_set_up_street_4p_2pj(steps);
		case -60:
			return story_1_street_4p_2pj(steps);
		case -58:
			return story_1_redraw_2p(object);
		case -56:
			return story_1_rise_4p(steps);
		case -54:
			return story_1_pan_4p(steps);
		case -52:
			return story_1_end_4p(steps);
		case -50:
			story_1_rise_start_4p_2pj();
			return object;
		case -48:
			story_1_rise_slow_down_4p(steps);
			return object;
		case -46:
			story_1_rise_coast_4p();
			return object;
		case -44:
			return story_1_pan_right_4p_2pj(object);
		case -42:
			return story_1_pan_wait_4p(object);
		case -40:
			story_1_end_start();
			return object;
		case -38:
			story_1_end_sounds_4p_2pj();
			return object;
		case -36:
		case -32:
		case -28:
		case -24:
			story_1_hide_text();
			return object;
		case -34:
		case -30:
		case -26:
		case -22:
			story_1_show_text_4p_2pj();
			return object;
		case -20:
			return story_1_finish_4p(object);
		case -18:
			return story_1_marge_4p(object);
		case -16:
			return story_1_homer_4p(object);
		case -14:
			continue;
		case -12:
			return story_1_lisa_4p(object);
		case -10:
			return story_1_marge_walks_in_4p();
		case -6:
			return story_1_homer_walks_in_4p();
		case -4:
			story_1_homer_stops(object);
			return object;
		}
		break;
	}
	story_1_dropped_object_gone(object);
	return object;
}

/* Bart (4BC0): runs his step. */
void story_1_bart_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t object = (uint16_t)*p_object;
	uint16_t d = (uint16_t)*p_d;
	uint8_t a = 0;
	uint16_t steps = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_bart_steps_ADDRESS_2pa;
		type = OBJECT(object)->type;
		a = (uint32_t)type << 1;
		switch ((int8_t)a)
		{
		case 0:
			story_1_bart_walks_in_2pa(&object, &d);
			break;
		case -8:
		case -2:
		case 2:
		case 6:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_character_done();
			break;
		case 4:
			story_1_lisa_walks_in_2pa(&object, &d);
			break;
		case 8:
			story_1_smithers_2pa(&object, &d);
			break;
		case 10:
			story_1_first_goon_2pa(&object, &d);
			break;
		case 12:
			story_1_second_goon_2pa(&object, &d);
			break;
		case 14:
			story_1_smithers_runs_in_2pa(&object, &d);
			break;
		case 16:
			d = story_1_smithers_collide_2pa(object);
			break;
		case 18:
			d = story_1_smithers_drop_2pa(object, d);
			break;
		case 20:
			d = story_1_smithers_run_off_2pa(object);
			break;
		case 22:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_smithers_gone();
			break;
		case 24:
			story_1_first_goon_appears_2pa(&object, &d);
			break;
		case 26:
		case 34:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_start_running(object);
			break;
		case 28:
		case 36:
			d = story_1_goon_run_off_2pa(object);
			break;
		case 30:
		case 38:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_gone();
			break;
		case 32:
			story_1_second_goon_appears_2pa(&object, &d);
			break;
		case 40:
			story_1_text_appears_2pa(&object, &d);
			break;
		case 42:
			d = story_1_text_sound_2pa(object, d);
			break;
		case 44:
			story_1_text_goes(object);
			break;
		case 46:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_text_gone();
			break;
		case 48:
			d = story_1_dropped_object_fall_2pa(object);
			break;
		case 50:
			story_1_dropped_object_gone(object);
			break;
		case -62:
			story_1_set_up_street_2pa(steps, &object, &d);
			break;
		case -60:
			story_1_street_2pa(steps, &object, &d);
			break;
		case -58:
			story_1_redraw_2pa(&object, &d);
			break;
		case -56:
			story_1_rise_2pa(steps, &object, &d);
			break;
		case -54:
			story_1_pan_2pa(steps, &object, &d);
			break;
		case -52:
			story_1_end_2pa(steps, &object, &d);
			break;
		case -50:
			d = story_1_rise_start_2pa();
			break;
		case -48:
			d = story_1_rise_slow_down_2pa(steps);
			break;
		case -46:
			d = story_1_rise_coast_2pa((uint8_t)d);
			break;
		case -44:
			story_1_pan_right_2pa(&object, &d);
			break;
		case -42:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_pan_wait_2pa(&object, &d);
			break;
		case -40:
			story_1_end_start();
			break;
		case -38:
			d = story_1_end_sounds_2pa();
			break;
		case -36:
		case -32:
		case -28:
		case -24:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_hide_text();
			break;
		case -34:
		case -30:
		case -26:
		case -22:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			d = story_1_show_text_2pa(d);
			break;
		case -20:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_finish_2pa(&object, &d);
			break;
		case -18:
			story_1_marge_2pa(&object, &d);
			break;
		case -16:
			story_1_homer_2pa(&object, &d);
			break;
		case -14:
			continue;
		case -12:
			story_1_lisa_2pa(&object, &d);
			break;
		case -10:
			story_1_marge_walks_in_2pa(&object, &d);
			break;
		case -6:
			story_1_homer_walks_in_2pa(&object, &d);
			break;
		case -4:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_homer_stops(object);
			break;
		}
		break;
	}
	*p_object = object;
	*p_d = d;
}

/* Puts him in at the right, walking left. */
uint16_t story_1_bart_walks_in_4p(void)
{
	uint16_t object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_bart_start_ADDRESS;
	object = story_put_object_4p(record);
	OBJECT(object)->attributes = 0x40u;
	OBJECT(object)->x_speed = -0x100;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	return object;
}

/* Puts him in at the right, walking left. */
void story_1_bart_walks_in_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t d = 0, ignored16 = 0, object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_bart_start_ADDRESS_2pa;
	story_put_object_2pa(record, &object, &ignored16);
	OBJECT(object)->attributes = 0x40u;
	d = 0xFF00u;
	OBJECT(object)->x_speed = -0x100;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	*p_object = object;
	*p_d = d;
}

/* Lisa (4C80): runs her step. */
uint16_t story_1_lisa_4p(uint16_t object)
{
	uint16_t steps = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_lisa_steps_ADDRESS;
		type = OBJECT(object)->type;
		switch ((int8_t)(uint8_t)((uint32_t)type << 1))
		{
		case 0:
			return story_1_lisa_walks_in_4p();
		case -12:
		case -6:
		case -2:
		case 2:
			story_1_character_done();
			return object;
		case 4:
			return story_1_smithers_4p(object);
		case 6:
			return story_1_first_goon_4p(object);
		case 8:
			return story_1_second_goon_4p(object);
		case 10:
			return story_1_smithers_runs_in_4p();
		case 12:
			story_1_smithers_collide_4p(object);
			return object;
		case 14:
			story_1_smithers_drop_4p(object);
			return object;
		case 16:
			story_1_smithers_run_off_4p(object);
			return object;
		case 18:
			story_1_smithers_gone();
			return object;
		case 20:
			return story_1_first_goon_appears_4p();
		case 22:
		case 30:
			story_1_goon_start_running(object);
			return object;
		case 24:
		case 32:
			story_1_goon_run_off_4p(object);
			return object;
		case 26:
		case 34:
			story_1_goon_gone();
			return object;
		case 28:
			return story_1_second_goon_appears_4p();
		case 36:
			return story_1_text_appears_4p();
		case 38:
			story_1_text_sound_4p_2pj(object);
			return object;
		case 40:
			story_1_text_goes(object);
			return object;
		case 42:
			story_1_text_gone();
			return object;
		case 44:
			story_1_dropped_object_fall_4p_2pj(object);
			return object;
		case 46:
			break;
		case -66:
			return story_1_set_up_street_4p_2pj(steps);
		case -64:
			return story_1_street_4p_2pj(steps);
		case -62:
			return story_1_redraw_4p_2p(object);
		case -60:
			return story_1_rise_4p(steps);
		case -58:
			return story_1_pan_4p(steps);
		case -56:
			return story_1_end_4p(steps);
		case -54:
			story_1_rise_start_4p_2pj();
			return object;
		case -52:
			story_1_rise_slow_down_4p(steps);
			return object;
		case -50:
			story_1_rise_coast_4p();
			return object;
		case -48:
			return story_1_pan_right_4p_2pj(object);
		case -46:
			return story_1_pan_wait_4p(object);
		case -44:
			story_1_end_start();
			return object;
		case -42:
			story_1_end_sounds_4p_2pj();
			return object;
		case -40:
		case -36:
		case -32:
		case -28:
			story_1_hide_text();
			return object;
		case -38:
		case -34:
		case -30:
		case -26:
			story_1_show_text_4p_2pj();
			return object;
		case -24:
			return story_1_finish_4p(object);
		case -22:
			return story_1_marge_4p(object);
		case -20:
			return story_1_homer_4p(object);
		case -18:
			return story_1_bart_4p_2p(object);
		case -16:
			continue;
		case -14:
			return story_1_marge_walks_in_4p();
		case -10:
			return story_1_homer_walks_in_4p();
		case -8:
			story_1_homer_stops(object);
			return object;
		case -4:
			return story_1_bart_walks_in_4p();
		}
		break;
	}
	story_1_dropped_object_gone(object);
	return object;
}

/* Lisa (4C80): runs her step. */
void story_1_lisa_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t object = (uint16_t)*p_object;
	uint16_t d = (uint16_t)*p_d;
	uint8_t a = 0;
	uint16_t steps = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_lisa_steps_ADDRESS_2pa;
		type = OBJECT(object)->type;
		a = (uint32_t)type << 1;
		switch ((int8_t)a)
		{
		case 0:
			story_1_lisa_walks_in_2pa(&object, &d);
			break;
		case -12:
		case -6:
		case -2:
		case 2:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_character_done();
			break;
		case 4:
			story_1_smithers_2pa(&object, &d);
			break;
		case 6:
			story_1_first_goon_2pa(&object, &d);
			break;
		case 8:
			story_1_second_goon_2pa(&object, &d);
			break;
		case 10:
			story_1_smithers_runs_in_2pa(&object, &d);
			break;
		case 12:
			d = story_1_smithers_collide_2pa(object);
			break;
		case 14:
			d = story_1_smithers_drop_2pa(object, d);
			break;
		case 16:
			d = story_1_smithers_run_off_2pa(object);
			break;
		case 18:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_smithers_gone();
			break;
		case 20:
			story_1_first_goon_appears_2pa(&object, &d);
			break;
		case 22:
		case 30:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_start_running(object);
			break;
		case 24:
		case 32:
			d = story_1_goon_run_off_2pa(object);
			break;
		case 26:
		case 34:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_gone();
			break;
		case 28:
			story_1_second_goon_appears_2pa(&object, &d);
			break;
		case 36:
			story_1_text_appears_2pa(&object, &d);
			break;
		case 38:
			d = story_1_text_sound_2pa(object, d);
			break;
		case 40:
			story_1_text_goes(object);
			break;
		case 42:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_text_gone();
			break;
		case 44:
			d = story_1_dropped_object_fall_2pa(object);
			break;
		case 46:
			story_1_dropped_object_gone(object);
			break;
		case -66:
			story_1_set_up_street_2pa(steps, &object, &d);
			break;
		case -64:
			story_1_street_2pa(steps, &object, &d);
			break;
		case -62:
			story_1_redraw_2pa(&object, &d);
			break;
		case -60:
			story_1_rise_2pa(steps, &object, &d);
			break;
		case -58:
			story_1_pan_2pa(steps, &object, &d);
			break;
		case -56:
			story_1_end_2pa(steps, &object, &d);
			break;
		case -54:
			d = story_1_rise_start_2pa();
			break;
		case -52:
			d = story_1_rise_slow_down_2pa(steps);
			break;
		case -50:
			d = story_1_rise_coast_2pa((uint8_t)d);
			break;
		case -48:
			story_1_pan_right_2pa(&object, &d);
			break;
		case -46:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_pan_wait_2pa(&object, &d);
			break;
		case -44:
			story_1_end_start();
			break;
		case -42:
			d = story_1_end_sounds_2pa();
			break;
		case -40:
		case -36:
		case -32:
		case -28:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_hide_text();
			break;
		case -38:
		case -34:
		case -30:
		case -26:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			d = story_1_show_text_2pa(d);
			break;
		case -24:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_finish_2pa(&object, &d);
			break;
		case -22:
			story_1_marge_2pa(&object, &d);
			break;
		case -20:
			story_1_homer_2pa(&object, &d);
			break;
		case -18:
			story_1_bart_2pa(&object, &d);
			break;
		case -16:
			continue;
		case -14:
			story_1_marge_walks_in_2pa(&object, &d);
			break;
		case -10:
			story_1_homer_walks_in_2pa(&object, &d);
			break;
		case -8:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_homer_stops(object);
			break;
		case -4:
			story_1_bart_walks_in_2pa(&object, &d);
			break;
		}
		break;
	}
	*p_object = object;
	*p_d = d;
}

/* Puts her in at the right, walking left. */
uint16_t story_1_lisa_walks_in_4p(void)
{
	uint16_t object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_lisa_start_ADDRESS;
	object = story_put_object_4p(record);
	OBJECT(object)->attributes = 0x40u;
	OBJECT(object)->x_speed = -0x100;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	return object;
}

/* Puts her in at the right, walking left. */
void story_1_lisa_walks_in_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t d = 0, ignored16 = 0, object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_lisa_start_ADDRESS_2pa;
	story_put_object_2pa(record, &object, &ignored16);
	OBJECT(object)->attributes = 0x40u;
	d = 0xFF00u;
	OBJECT(object)->x_speed = -0x100;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	*p_object = object;
	*p_d = d;
}

/* A story character's script has ended: nothing more. */
void story_1_character_done(void)
{
}

/* Runs Smithers' and his two goons' scripts (4FE0, 5040, 50A0), each facing the way it moves. */
void story_1_runners_4p(void)
{
	uint8_t attributes = 0;
	uint16_t object = 0, runner_scripts = 0;
	uint8_t runner_number = 0;
	uint8_t attributes_2 = 0, x_speed = 0;

	object = OBJECT_ADDRESS(15);
	runner_number = 0u;
	do
	{
		runner_scripts = story_1_runner_scripts_ADDRESS;
		switch ((int8_t)(uint8_t)((uint32_t)runner_number << 1))
		{
		case 0:
			object = story_1_smithers_4p(object);
			break;
		case 2:
			object = story_1_first_goon_4p(object);
			break;
		case 4:
			object = story_1_second_goon_4p(object);
			break;
		case 6:
			object = story_1_smithers_runs_in_4p();
			break;
		case 8:
			story_1_smithers_collide_4p(object);
			break;
		case 10:
			story_1_smithers_drop_4p(object);
			break;
		case 12:
			story_1_smithers_run_off_4p(object);
			break;
		case 14:
			story_1_smithers_gone();
			break;
		case 16:
			object = story_1_first_goon_appears_4p();
			break;
		case 18:
		case 26:
			story_1_goon_start_running(object);
			break;
		case 20:
		case 28:
			story_1_goon_run_off_4p(object);
			break;
		case 22:
		case 30:
			story_1_goon_gone();
			break;
		case 24:
			object = story_1_second_goon_appears_4p();
			break;
		case 32:
			object = story_1_text_appears_4p();
			break;
		case 34:
			story_1_text_sound_4p_2pj(object);
			break;
		case 36:
			story_1_text_goes(object);
			break;
		case 38:
			story_1_text_gone();
			break;
		case 40:
			story_1_dropped_object_fall_4p_2pj(object);
			break;
		case 42:
			story_1_dropped_object_gone(object);
			break;
		case -70:
			object = story_1_set_up_street_4p_2pj(runner_scripts);
			break;
		case -68:
			object = story_1_street_4p_2pj(runner_scripts);
			break;
		case -66:
			object = story_1_redraw_4p_2p(object);
			break;
		case -64:
			object = story_1_rise_4p(runner_scripts);
			break;
		case -62:
			object = story_1_pan_4p(runner_scripts);
			break;
		case -60:
			object = story_1_end_4p(runner_scripts);
			break;
		case -58:
			story_1_rise_start_4p_2pj();
			break;
		case -56:
			story_1_rise_slow_down_4p(runner_scripts);
			break;
		case -54:
			story_1_rise_coast_4p();
			break;
		case -52:
			object = story_1_pan_right_4p_2pj(object);
			break;
		case -50:
			object = story_1_pan_wait_4p(object);
			break;
		case -48:
			story_1_end_start();
			break;
		case -46:
			story_1_end_sounds_4p_2pj();
			break;
		case -44:
		case -40:
		case -36:
		case -32:
			story_1_hide_text();
			break;
		case -42:
		case -38:
		case -34:
		case -30:
			story_1_show_text_4p_2pj();
			break;
		case -28:
			object = story_1_finish_4p(object);
			break;
		case -26:
			object = story_1_marge_4p(object);
			break;
		case -24:
			object = story_1_homer_4p(object);
			break;
		case -22:
			object = story_1_bart_4p_2p(object);
			break;
		case -20:
			object = story_1_lisa_4p(object);
			break;
		case -18:
			object = story_1_marge_walks_in_4p();
			break;
		case -16:
		case -10:
		case -6:
		case -2:
			story_1_character_done();
			break;
		case -14:
			object = story_1_homer_walks_in_4p();
			break;
		case -12:
			story_1_homer_stops(object);
			break;
		case -8:
			object = story_1_bart_walks_in_4p();
			break;
		case -4:
			object = story_1_lisa_walks_in_4p();
			break;
		}
		attributes_2 = OBJECT(object)->attributes;
		attributes = attributes_2 & 0xBFu;
		x_speed = (uint8_t)(OBJECT(object)->x_speed >> 8u);
		if ((int8_t)x_speed < 0)
			attributes |= 0x40u;
		OBJECT(object)->attributes = attributes;
		object += 0x60u;
		runner_number = runner_number + 1u;
	} while (runner_number != 3u);
}

/* Runs Smithers' and his two goons' scripts (4FE0, 5040, 50A0), each facing the way it moves. */
uint16_t story_1_runners_2pa(uint8_t d)
{
	uint8_t a = 0, attributes = 0, b = 0;
	uint16_t d_2 = 0, object = 0, runner_scripts = 0;
	uint8_t runner_number = 0;
	uint8_t attributes_2 = 0, x_speed = 0;

	b = (uint8_t)d;
	object = OBJECT_ADDRESS(15);
	runner_number = 0u;
	do
	{
		runner_scripts = story_1_runner_scripts_ADDRESS_2pa;
		a = (uint32_t)runner_number << 1;
		d_2 = b;
		switch ((int8_t)a)
		{
		case 0:
			story_1_smithers_2pa(&object, &d_2);
			break;
		case 2:
			story_1_first_goon_2pa(&object, &d_2);
			break;
		case 4:
			story_1_second_goon_2pa(&object, &d_2);
			break;
		case 6:
			story_1_smithers_runs_in_2pa(&object, &d_2);
			break;
		case 8:
			story_1_smithers_collide_2pa(object);
			break;
		case 10:
			story_1_smithers_drop_2pa(object, d_2);
			break;
		case 12:
			story_1_smithers_run_off_2pa(object);
			break;
		case 14:
			story_1_smithers_gone();
			break;
		case 16:
			story_1_first_goon_appears_2pa(&object, &d_2);
			break;
		case 18:
		case 26:
			story_1_goon_start_running(object);
			break;
		case 20:
		case 28:
			story_1_goon_run_off_2pa(object);
			break;
		case 22:
		case 30:
			story_1_goon_gone();
			break;
		case 24:
			story_1_second_goon_appears_2pa(&object, &d_2);
			break;
		case 32:
			story_1_text_appears_2pa(&object, &d_2);
			break;
		case 34:
			story_1_text_sound_2pa(object, d_2);
			break;
		case 36:
			story_1_text_goes(object);
			break;
		case 38:
			story_1_text_gone();
			break;
		case 40:
			story_1_dropped_object_fall_2pa(object);
			break;
		case 42:
			story_1_dropped_object_gone(object);
			break;
		case -70:
			story_1_set_up_street_2pa(runner_scripts, &object, &d_2);
			break;
		case -68:
			story_1_street_2pa(runner_scripts, &object, &d_2);
			break;
		case -66:
			story_1_redraw_2pa(&object, &d_2);
			break;
		case -64:
			story_1_rise_2pa(runner_scripts, &object, &d_2);
			break;
		case -62:
			story_1_pan_2pa(runner_scripts, &object, &d_2);
			break;
		case -60:
			story_1_end_2pa(runner_scripts, &object, &d_2);
			break;
		case -58:
			story_1_rise_start_2pa();
			break;
		case -56:
			story_1_rise_slow_down_2pa(runner_scripts);
			break;
		case -54:
			story_1_rise_coast_2pa((uint8_t)d_2);
			break;
		case -52:
			story_1_pan_right_2pa(&object, &d_2);
			break;
		case -50:
			story_1_pan_wait_2pa(&object, &d_2);
			break;
		case -48:
			story_1_end_start();
			break;
		case -46:
			story_1_end_sounds_2pa();
			break;
		case -44:
		case -40:
		case -36:
		case -32:
			story_1_hide_text();
			break;
		case -42:
		case -38:
		case -34:
		case -30:
			story_1_show_text_2pa(d_2);
			break;
		case -28:
			story_1_finish_2pa(&object, &d_2);
			break;
		case -26:
			story_1_marge_2pa(&object, &d_2);
			break;
		case -24:
			story_1_homer_2pa(&object, &d_2);
			break;
		case -22:
			story_1_bart_2pa(&object, &d_2);
			break;
		case -20:
			story_1_lisa_2pa(&object, &d_2);
			break;
		case -18:
			story_1_marge_walks_in_2pa(&object, &d_2);
			break;
		case -16:
		case -10:
		case -6:
		case -2:
			story_1_character_done();
			break;
		case -14:
			story_1_homer_walks_in_2pa(&object, &d_2);
			break;
		case -12:
			story_1_homer_stops(object);
			break;
		case -8:
			story_1_bart_walks_in_2pa(&object, &d_2);
			break;
		case -4:
			story_1_lisa_walks_in_2pa(&object, &d_2);
			break;
		}
		attributes_2 = OBJECT(object)->attributes;
		attributes = attributes_2 & 0xBFu;
		x_speed = (uint8_t)(OBJECT(object)->x_speed >> 8u);
		b = x_speed;
		if ((int8_t)x_speed < 0)
			attributes |= 0x40u;
		OBJECT(object)->attributes = attributes;
		object += 0x60u;
		runner_number = runner_number + 1u;
	} while (runner_number != 3u);
	d_2 = ((uint32_t)runner_number << 8) | b;
	return d_2;
}

/* Smithers (kind 9C): runs his step. */
uint16_t story_1_smithers_4p(uint16_t object)
{
	uint16_t steps = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_smithers_steps_ADDRESS;
		type = OBJECT(object)->type;
		switch ((int8_t)(uint8_t)((uint32_t)type << 1))
		{
		case 0:
			return story_1_smithers_runs_in_4p();
		case 2:
			story_1_smithers_collide_4p(object);
			return object;
		case 4:
			story_1_smithers_drop_4p(object);
			return object;
		case 6:
			story_1_smithers_run_off_4p(object);
			return object;
		case 8:
			story_1_smithers_gone();
			return object;
		case 10:
			return story_1_first_goon_appears_4p();
		case 12:
		case 20:
			story_1_goon_start_running(object);
			return object;
		case 14:
		case 22:
			story_1_goon_run_off_4p(object);
			return object;
		case 16:
		case 24:
			story_1_goon_gone();
			return object;
		case 18:
			return story_1_second_goon_appears_4p();
		case 26:
			return story_1_text_appears_4p();
		case 28:
			story_1_text_sound_4p_2pj(object);
			return object;
		case 30:
			story_1_text_goes(object);
			return object;
		case 32:
			story_1_text_gone();
			return object;
		case 34:
			story_1_dropped_object_fall_4p_2pj(object);
			return object;
		case 36:
			break;
		case -76:
			return story_1_set_up_street_4p_2pj(steps);
		case -74:
			return story_1_street_4p_2pj(steps);
		case -72:
			return story_1_redraw_4p_2p(object);
		case -70:
			return story_1_rise_4p(steps);
		case -68:
			return story_1_pan_4p(steps);
		case -66:
			return story_1_end_4p(steps);
		case -64:
			story_1_rise_start_4p_2pj();
			return object;
		case -62:
			story_1_rise_slow_down_4p(steps);
			return object;
		case -60:
			story_1_rise_coast_4p();
			return object;
		case -58:
			return story_1_pan_right_4p_2pj(object);
		case -56:
			return story_1_pan_wait_4p(object);
		case -54:
			story_1_end_start();
			return object;
		case -52:
			story_1_end_sounds_4p_2pj();
			return object;
		case -50:
		case -46:
		case -42:
		case -38:
			story_1_hide_text();
			return object;
		case -48:
		case -44:
		case -40:
		case -36:
			story_1_show_text_4p_2pj();
			return object;
		case -34:
			return story_1_finish_4p(object);
		case -32:
			return story_1_marge_4p(object);
		case -30:
			return story_1_homer_4p(object);
		case -28:
			return story_1_bart_4p_2p(object);
		case -26:
			return story_1_lisa_4p(object);
		case -24:
			return story_1_marge_walks_in_4p();
		case -22:
		case -16:
		case -12:
		case -8:
			story_1_character_done();
			return object;
		case -20:
			return story_1_homer_walks_in_4p();
		case -18:
			story_1_homer_stops(object);
			return object;
		case -14:
			return story_1_bart_walks_in_4p();
		case -10:
			return story_1_lisa_walks_in_4p();
		case -6:
			continue;
		case -4:
			return story_1_first_goon_4p(object);
		case -2:
			return story_1_second_goon_4p(object);
		}
		break;
	}
	story_1_dropped_object_gone(object);
	return object;
}

/* Smithers (kind 9C): runs his step. */
void story_1_smithers_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t object = (uint16_t)*p_object;
	uint16_t d = (uint16_t)*p_d;
	uint8_t a = 0;
	uint16_t steps = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_smithers_steps_ADDRESS_2pa;
		type = OBJECT(object)->type;
		a = (uint32_t)type << 1;
		switch ((int8_t)a)
		{
		case 0:
			story_1_smithers_runs_in_2pa(&object, &d);
			break;
		case 2:
			d = story_1_smithers_collide_2pa(object);
			break;
		case 4:
			d = story_1_smithers_drop_2pa(object, d);
			break;
		case 6:
			d = story_1_smithers_run_off_2pa(object);
			break;
		case 8:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_smithers_gone();
			break;
		case 10:
			story_1_first_goon_appears_2pa(&object, &d);
			break;
		case 12:
		case 20:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_start_running(object);
			break;
		case 14:
		case 22:
			d = story_1_goon_run_off_2pa(object);
			break;
		case 16:
		case 24:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_gone();
			break;
		case 18:
			story_1_second_goon_appears_2pa(&object, &d);
			break;
		case 26:
			story_1_text_appears_2pa(&object, &d);
			break;
		case 28:
			d = story_1_text_sound_2pa(object, d);
			break;
		case 30:
			story_1_text_goes(object);
			break;
		case 32:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_text_gone();
			break;
		case 34:
			d = story_1_dropped_object_fall_2pa(object);
			break;
		case 36:
			story_1_dropped_object_gone(object);
			break;
		case -76:
			story_1_set_up_street_2pa(steps, &object, &d);
			break;
		case -74:
			story_1_street_2pa(steps, &object, &d);
			break;
		case -72:
			story_1_redraw_2pa(&object, &d);
			break;
		case -70:
			story_1_rise_2pa(steps, &object, &d);
			break;
		case -68:
			story_1_pan_2pa(steps, &object, &d);
			break;
		case -66:
			story_1_end_2pa(steps, &object, &d);
			break;
		case -64:
			d = story_1_rise_start_2pa();
			break;
		case -62:
			d = story_1_rise_slow_down_2pa(steps);
			break;
		case -60:
			d = story_1_rise_coast_2pa((uint8_t)d);
			break;
		case -58:
			story_1_pan_right_2pa(&object, &d);
			break;
		case -56:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_pan_wait_2pa(&object, &d);
			break;
		case -54:
			story_1_end_start();
			break;
		case -52:
			d = story_1_end_sounds_2pa();
			break;
		case -50:
		case -46:
		case -42:
		case -38:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_hide_text();
			break;
		case -48:
		case -44:
		case -40:
		case -36:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			d = story_1_show_text_2pa(d);
			break;
		case -34:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_finish_2pa(&object, &d);
			break;
		case -32:
			story_1_marge_2pa(&object, &d);
			break;
		case -30:
			story_1_homer_2pa(&object, &d);
			break;
		case -28:
			story_1_bart_2pa(&object, &d);
			break;
		case -26:
			story_1_lisa_2pa(&object, &d);
			break;
		case -24:
			story_1_marge_walks_in_2pa(&object, &d);
			break;
		case -22:
		case -16:
		case -12:
		case -8:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_character_done();
			break;
		case -20:
			story_1_homer_walks_in_2pa(&object, &d);
			break;
		case -18:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_homer_stops(object);
			break;
		case -14:
			story_1_bart_walks_in_2pa(&object, &d);
			break;
		case -10:
			story_1_lisa_walks_in_2pa(&object, &d);
			break;
		case -6:
			continue;
		case -4:
			story_1_first_goon_2pa(&object, &d);
			break;
		case -2:
			story_1_second_goon_2pa(&object, &d);
			break;
		}
		break;
	}
	*p_object = object;
	*p_d = d;
}

/* Puts him in running left fast. */
uint16_t story_1_smithers_runs_in_4p(void)
{
	uint16_t object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_smithers_start_ADDRESS;
	object = story_put_object_4p(record);
	OBJECT(object)->x_speed = -0x200;
	OBJECT(object)->action_step = 0xA0u;
	OBJECT(object)->attributes = 0x60u;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	return object;
}

/* Puts him in running left fast. */
void story_1_smithers_runs_in_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t d = 0, ignored16 = 0, object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_smithers_start_ADDRESS_2pa;
	story_put_object_2pa(record, &object, &ignored16);
	OBJECT(object)->x_speed = -0x200;
	OBJECT(object)->action_step = 0xA0u;
	OBJECT(object)->attributes = 0x60u;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	d = 0x6000u;
	*p_object = object;
	*p_d = d;
}

/* At x A0 stops with animation 8D, a little further back. */
void story_1_smithers_collide_4p(uint16_t object)
{
	uint8_t type = 0;
	uint16_t smithers_x = 0, smithers_y = 0;

	smithers_x = OBJECT(object)->x;
	if ((int16_t)smithers_x <= 0xA0)
	{
		OBJECT(object)->animation = 0x8Du;
		OBJECT(object)->attributes = 0x88u;
		OBJECT(object)->x_speed = 0;
		smithers_y = OBJECT(object)->y;
		OBJECT(object)->y = smithers_y - 8u;
		type = OBJECT(object)->type;
		OBJECT(object)->type = type + 1u;
	}
}

/* At x A0 stops with animation 8D, a little further back. */
uint16_t story_1_smithers_collide_2pa(uint16_t object)
{
	uint16_t d = 0;
	uint8_t type = 0;
	uint16_t smithers_x = 0, smithers_y = 0;

	smithers_x = OBJECT(object)->x;
	d = smithers_x;
	if ((int16_t)d <= 0xA0)
	{
		OBJECT(object)->animation = 0x8Du;
		OBJECT(object)->attributes = 0x88u;
		OBJECT(object)->x_speed = 0;
		smithers_y = OBJECT(object)->y;
		d = smithers_y - 8u;
		OBJECT(object)->y = d;
		type = OBJECT(object)->type;
		OBJECT(object)->type = type + 1u;
	}
	return d;
}

/* At the animation's end lets go of an object (kind 9C animation 09) and shows animation 80. */
void story_1_smithers_drop_4p(uint16_t object)
{
	uint16_t record = 0;
	uint16_t saved_object = 0;
	uint8_t animation_flags = 0, type = 0;

	animation_flags = OBJECT(object)->animation_flags;
	if ((animation_flags & 1u) == 0u)
		return;
	OBJECT(object)->attributes = 0u;
	record = story_1_smithers_drop_start_ADDRESS;
	saved_object = object;
	story_put_object_4p(record);
	object = saved_object;
	OBJECT(object)->animation = 0x80u;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
}

/* At the animation's end lets go of an object (kind 9C animation 09) and shows animation 80. */
uint16_t story_1_smithers_drop_2pa(uint16_t object, uint16_t d)
{
	uint8_t a = 0;
	uint16_t d_2 = 0, ignored16 = 0, record = 0;
	uint16_t saved_object = 0;
	uint8_t animation_flags = 0, t1 = 0, type = 0;

	animation_flags = OBJECT(object)->animation_flags;
	t1 = animation_flags & 1u;
	a = t1;
	if (t1 == 0u)
	{
		d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
		return d_2;
	}
	OBJECT(object)->attributes = 0u;
	record = story_1_smithers_drop_start_ADDRESS_2pa;
	saved_object = object;
	story_put_object_2pa(record, &ignored16, &d);
	object = saved_object;
	a = 0x80u;
	OBJECT(object)->animation = 0x80u;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
	return d_2;
}

/* Runs off along a curve (his direction, field 29, turning by 2 a frame), then straight right. */
void story_1_smithers_run_off_4p(uint16_t object)
{
	uint8_t action_step = 0;
	uint16_t heading = 0;
	uint8_t action_step_2 = 0, old_heading = 0, type = 0;

	action_step_2 = OBJECT(object)->action_step;
	old_heading = action_step_2;
	action_step = old_heading + 2u;
	OBJECT(object)->action_step = action_step;
	if ((uint8_t)(old_heading + 2u) < old_heading)
	{
		OBJECT(object)->x_speed = 0x200;
		OBJECT(object)->y_speed = 0;
		type = OBJECT(object)->type;
		OBJECT(object)->type = type + 1u;
		return;
	}
	heading = ((uint32_t)action_step << 8) | 0x40u;
	vector_set_speed_by_direction_4p(object, heading);
}

/* Runs off along a curve (his direction, field 29, turning by 2 a frame), then straight right. */
uint16_t story_1_smithers_run_off_2pa(uint16_t object)
{
	uint8_t action_step = 0;
	uint16_t d = 0, heading = 0;
	uint8_t action_step_2 = 0, old_heading = 0, type = 0;

	action_step_2 = OBJECT(object)->action_step;
	old_heading = action_step_2;
	action_step = old_heading + 2u;
	OBJECT(object)->action_step = action_step;
	if (old_heading <= (uint8_t)(old_heading + 2u))
	{
		heading = ((uint32_t)action_step << 8) | 0x40u;
		return vector_set_speed_by_direction_2pa(object, heading);
	}
	OBJECT(object)->x_speed = 0x200;
	OBJECT(object)->y_speed = 0;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	d = 0u;
	return d;
}

/* Smithers' script has ended: nothing more. */
void story_1_smithers_gone(void)
{
}

/* The first of Smithers' goons (5040): runs its step. */
uint16_t story_1_first_goon_4p(uint16_t object)
{
	uint16_t steps = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_first_goon_steps_ADDRESS;
		type = OBJECT(object)->type;
		switch ((int8_t)(uint8_t)((uint32_t)type << 1))
		{
		case 0:
			return story_1_first_goon_appears_4p();
		case 2:
		case 10:
			story_1_goon_start_running(object);
			return object;
		case 4:
		case 12:
			story_1_goon_run_off_4p(object);
			return object;
		case 6:
		case 14:
			story_1_goon_gone();
			return object;
		case 8:
			return story_1_second_goon_appears_4p();
		case 16:
			return story_1_text_appears_4p();
		case 18:
			story_1_text_sound_4p_2pj(object);
			return object;
		case 20:
			story_1_text_goes(object);
			return object;
		case 22:
			story_1_text_gone();
			return object;
		case 24:
			story_1_dropped_object_fall_4p_2pj(object);
			return object;
		case 26:
			break;
		case -86:
			return story_1_set_up_street_4p_2pj(steps);
		case -84:
			return story_1_street_4p_2pj(steps);
		case -82:
			return story_1_redraw_4p_2p(object);
		case -80:
			return story_1_rise_4p(steps);
		case -78:
			return story_1_pan_4p(steps);
		case -76:
			return story_1_end_4p(steps);
		case -74:
			story_1_rise_start_4p_2pj();
			return object;
		case -72:
			story_1_rise_slow_down_4p(steps);
			return object;
		case -70:
			story_1_rise_coast_4p();
			return object;
		case -68:
			return story_1_pan_right_4p_2pj(object);
		case -66:
			return story_1_pan_wait_4p(object);
		case -64:
			story_1_end_start();
			return object;
		case -62:
			story_1_end_sounds_4p_2pj();
			return object;
		case -60:
		case -56:
		case -52:
		case -48:
			story_1_hide_text();
			return object;
		case -58:
		case -54:
		case -50:
		case -46:
			story_1_show_text_4p_2pj();
			return object;
		case -44:
			return story_1_finish_4p(object);
		case -42:
			return story_1_marge_4p(object);
		case -40:
			return story_1_homer_4p(object);
		case -38:
			return story_1_bart_4p_2p(object);
		case -36:
			return story_1_lisa_4p(object);
		case -34:
			return story_1_marge_walks_in_4p();
		case -32:
		case -26:
		case -22:
		case -18:
			story_1_character_done();
			return object;
		case -30:
			return story_1_homer_walks_in_4p();
		case -28:
			story_1_homer_stops(object);
			return object;
		case -24:
			return story_1_bart_walks_in_4p();
		case -20:
			return story_1_lisa_walks_in_4p();
		case -16:
			return story_1_smithers_4p(object);
		case -14:
			continue;
		case -12:
			return story_1_second_goon_4p(object);
		case -10:
			return story_1_smithers_runs_in_4p();
		case -8:
			story_1_smithers_collide_4p(object);
			return object;
		case -6:
			story_1_smithers_drop_4p(object);
			return object;
		case -4:
			story_1_smithers_run_off_4p(object);
			return object;
		case -2:
			story_1_smithers_gone();
			return object;
		}
		break;
	}
	story_1_dropped_object_gone(object);
	return object;
}

/* The first of Smithers' goons (5040): runs its step. */
void story_1_first_goon_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t object = (uint16_t)*p_object;
	uint16_t d = (uint16_t)*p_d;
	uint8_t a = 0;
	uint16_t steps = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_first_goon_steps_ADDRESS_2pa;
		type = OBJECT(object)->type;
		a = (uint32_t)type << 1;
		switch ((int8_t)a)
		{
		case 0:
			story_1_first_goon_appears_2pa(&object, &d);
			break;
		case 2:
		case 10:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_start_running(object);
			break;
		case 4:
		case 12:
			d = story_1_goon_run_off_2pa(object);
			break;
		case 6:
		case 14:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_gone();
			break;
		case 8:
			story_1_second_goon_appears_2pa(&object, &d);
			break;
		case 16:
			story_1_text_appears_2pa(&object, &d);
			break;
		case 18:
			d = story_1_text_sound_2pa(object, d);
			break;
		case 20:
			story_1_text_goes(object);
			break;
		case 22:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_text_gone();
			break;
		case 24:
			d = story_1_dropped_object_fall_2pa(object);
			break;
		case 26:
			story_1_dropped_object_gone(object);
			break;
		case -86:
			story_1_set_up_street_2pa(steps, &object, &d);
			break;
		case -84:
			story_1_street_2pa(steps, &object, &d);
			break;
		case -82:
			story_1_redraw_2pa(&object, &d);
			break;
		case -80:
			story_1_rise_2pa(steps, &object, &d);
			break;
		case -78:
			story_1_pan_2pa(steps, &object, &d);
			break;
		case -76:
			story_1_end_2pa(steps, &object, &d);
			break;
		case -74:
			d = story_1_rise_start_2pa();
			break;
		case -72:
			d = story_1_rise_slow_down_2pa(steps);
			break;
		case -70:
			d = story_1_rise_coast_2pa((uint8_t)d);
			break;
		case -68:
			story_1_pan_right_2pa(&object, &d);
			break;
		case -66:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_pan_wait_2pa(&object, &d);
			break;
		case -64:
			story_1_end_start();
			break;
		case -62:
			d = story_1_end_sounds_2pa();
			break;
		case -60:
		case -56:
		case -52:
		case -48:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_hide_text();
			break;
		case -58:
		case -54:
		case -50:
		case -46:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			d = story_1_show_text_2pa(d);
			break;
		case -44:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_finish_2pa(&object, &d);
			break;
		case -42:
			story_1_marge_2pa(&object, &d);
			break;
		case -40:
			story_1_homer_2pa(&object, &d);
			break;
		case -38:
			story_1_bart_2pa(&object, &d);
			break;
		case -36:
			story_1_lisa_2pa(&object, &d);
			break;
		case -34:
			story_1_marge_walks_in_2pa(&object, &d);
			break;
		case -32:
		case -26:
		case -22:
		case -18:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_character_done();
			break;
		case -30:
			story_1_homer_walks_in_2pa(&object, &d);
			break;
		case -28:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_homer_stops(object);
			break;
		case -24:
			story_1_bart_walks_in_2pa(&object, &d);
			break;
		case -20:
			story_1_lisa_walks_in_2pa(&object, &d);
			break;
		case -16:
			story_1_smithers_2pa(&object, &d);
			break;
		case -14:
			continue;
		case -12:
			story_1_second_goon_2pa(&object, &d);
			break;
		case -10:
			story_1_smithers_runs_in_2pa(&object, &d);
			break;
		case -8:
			d = story_1_smithers_collide_2pa(object);
			break;
		case -6:
			d = story_1_smithers_drop_2pa(object, d);
			break;
		case -4:
			d = story_1_smithers_run_off_2pa(object);
			break;
		case -2:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_smithers_gone();
			break;
		}
		break;
	}
	*p_object = object;
	*p_d = d;
}

/* Puts it in standing, to wait 60 frames and set off to the direction A0. */
uint16_t story_1_first_goon_appears_4p(void)
{
	uint16_t object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_first_goon_start_ADDRESS;
	object = story_put_object_4p(record);
	OBJECT(object)->action = 0x60u;
	OBJECT(object)->action_step = 0xA0u;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	return object;
}

/* Puts it in standing, to wait 60 frames and set off to the direction A0. */
void story_1_first_goon_appears_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t d = 0, object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_first_goon_start_ADDRESS_2pa;
	story_put_object_2pa(record, &object, &d);
	OBJECT(object)->action = 0x60u;
	OBJECT(object)->action_step = 0xA0u;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	d = (d & 0xFFu) | 0xA000u;
	*p_object = object;
	*p_d = d;
}

/* The second of Smithers' goons (50A0): runs its step. */
uint16_t story_1_second_goon_4p(uint16_t object)
{
	uint16_t steps = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_second_goon_steps_ADDRESS;
		type = OBJECT(object)->type;
		switch ((int8_t)(uint8_t)((uint32_t)type << 1))
		{
		case 0:
			return story_1_second_goon_appears_4p();
		case -6:
		case 2:
			story_1_goon_start_running(object);
			return object;
		case -4:
		case 4:
			story_1_goon_run_off_4p(object);
			return object;
		case -2:
		case 6:
			story_1_goon_gone();
			return object;
		case 8:
			return story_1_text_appears_4p();
		case 10:
			story_1_text_sound_4p_2pj(object);
			return object;
		case 12:
			story_1_text_goes(object);
			return object;
		case 14:
			story_1_text_gone();
			return object;
		case 16:
			story_1_dropped_object_fall_4p_2pj(object);
			return object;
		case 18:
			break;
		case -94:
			return story_1_set_up_street_4p_2pj(steps);
		case -92:
			return story_1_street_4p_2pj(steps);
		case -90:
			return story_1_redraw_4p_2p(object);
		case -88:
			return story_1_rise_4p(steps);
		case -86:
			return story_1_pan_4p(steps);
		case -84:
			return story_1_end_4p(steps);
		case -82:
			story_1_rise_start_4p_2pj();
			return object;
		case -80:
			story_1_rise_slow_down_4p(steps);
			return object;
		case -78:
			story_1_rise_coast_4p();
			return object;
		case -76:
			return story_1_pan_right_4p_2pj(object);
		case -74:
			return story_1_pan_wait_4p(object);
		case -72:
			story_1_end_start();
			return object;
		case -70:
			story_1_end_sounds_4p_2pj();
			return object;
		case -68:
		case -64:
		case -60:
		case -56:
			story_1_hide_text();
			return object;
		case -66:
		case -62:
		case -58:
		case -54:
			story_1_show_text_4p_2pj();
			return object;
		case -52:
			return story_1_finish_4p(object);
		case -50:
			return story_1_marge_4p(object);
		case -48:
			return story_1_homer_4p(object);
		case -46:
			return story_1_bart_4p_2p(object);
		case -44:
			return story_1_lisa_4p(object);
		case -42:
			return story_1_marge_walks_in_4p();
		case -40:
		case -34:
		case -30:
		case -26:
			story_1_character_done();
			return object;
		case -38:
			return story_1_homer_walks_in_4p();
		case -36:
			story_1_homer_stops(object);
			return object;
		case -32:
			return story_1_bart_walks_in_4p();
		case -28:
			return story_1_lisa_walks_in_4p();
		case -24:
			return story_1_smithers_4p(object);
		case -22:
			return story_1_first_goon_4p(object);
		case -20:
			continue;
		case -18:
			return story_1_smithers_runs_in_4p();
		case -16:
			story_1_smithers_collide_4p(object);
			return object;
		case -14:
			story_1_smithers_drop_4p(object);
			return object;
		case -12:
			story_1_smithers_run_off_4p(object);
			return object;
		case -10:
			story_1_smithers_gone();
			return object;
		case -8:
			return story_1_first_goon_appears_4p();
		}
		break;
	}
	story_1_dropped_object_gone(object);
	return object;
}

/* The second of Smithers' goons (50A0): runs its step. */
void story_1_second_goon_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t object = (uint16_t)*p_object;
	uint16_t d = (uint16_t)*p_d;
	uint8_t a = 0;
	uint16_t steps = 0;
	uint8_t type = 0;

	for (;;)
	{
		steps = story_1_second_goon_steps_ADDRESS_2pa;
		type = OBJECT(object)->type;
		a = (uint32_t)type << 1;
		switch ((int8_t)a)
		{
		case 0:
			story_1_second_goon_appears_2pa(&object, &d);
			break;
		case -6:
		case 2:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_start_running(object);
			break;
		case -4:
		case 4:
			d = story_1_goon_run_off_2pa(object);
			break;
		case -2:
		case 6:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_gone();
			break;
		case 8:
			story_1_text_appears_2pa(&object, &d);
			break;
		case 10:
			d = story_1_text_sound_2pa(object, d);
			break;
		case 12:
			story_1_text_goes(object);
			break;
		case 14:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_text_gone();
			break;
		case 16:
			d = story_1_dropped_object_fall_2pa(object);
			break;
		case 18:
			story_1_dropped_object_gone(object);
			break;
		case -94:
			story_1_set_up_street_2pa(steps, &object, &d);
			break;
		case -92:
			story_1_street_2pa(steps, &object, &d);
			break;
		case -90:
			story_1_redraw_2pa(&object, &d);
			break;
		case -88:
			story_1_rise_2pa(steps, &object, &d);
			break;
		case -86:
			story_1_pan_2pa(steps, &object, &d);
			break;
		case -84:
			story_1_end_2pa(steps, &object, &d);
			break;
		case -82:
			d = story_1_rise_start_2pa();
			break;
		case -80:
			d = story_1_rise_slow_down_2pa(steps);
			break;
		case -78:
			d = story_1_rise_coast_2pa((uint8_t)d);
			break;
		case -76:
			story_1_pan_right_2pa(&object, &d);
			break;
		case -74:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_pan_wait_2pa(&object, &d);
			break;
		case -72:
			story_1_end_start();
			break;
		case -70:
			d = story_1_end_sounds_2pa();
			break;
		case -68:
		case -64:
		case -60:
		case -56:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_hide_text();
			break;
		case -66:
		case -62:
		case -58:
		case -54:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			d = story_1_show_text_2pa(d);
			break;
		case -52:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_finish_2pa(&object, &d);
			break;
		case -50:
			story_1_marge_2pa(&object, &d);
			break;
		case -48:
			story_1_homer_2pa(&object, &d);
			break;
		case -46:
			story_1_bart_2pa(&object, &d);
			break;
		case -44:
			story_1_lisa_2pa(&object, &d);
			break;
		case -42:
			story_1_marge_walks_in_2pa(&object, &d);
			break;
		case -40:
		case -34:
		case -30:
		case -26:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_character_done();
			break;
		case -38:
			story_1_homer_walks_in_2pa(&object, &d);
			break;
		case -36:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_homer_stops(object);
			break;
		case -32:
			story_1_bart_walks_in_2pa(&object, &d);
			break;
		case -28:
			story_1_lisa_walks_in_2pa(&object, &d);
			break;
		case -24:
			story_1_smithers_2pa(&object, &d);
			break;
		case -22:
			story_1_first_goon_2pa(&object, &d);
			break;
		case -20:
			continue;
		case -18:
			story_1_smithers_runs_in_2pa(&object, &d);
			break;
		case -16:
			d = story_1_smithers_collide_2pa(object);
			break;
		case -14:
			d = story_1_smithers_drop_2pa(object, d);
			break;
		case -12:
			d = story_1_smithers_run_off_2pa(object);
			break;
		case -10:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_smithers_gone();
			break;
		case -8:
			story_1_first_goon_appears_2pa(&object, &d);
			break;
		}
		break;
	}
	*p_object = object;
	*p_d = d;
}

/* Puts it in standing, to wait 60 frames and set off to the direction 80. */
uint16_t story_1_second_goon_appears_4p(void)
{
	uint16_t object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_second_goon_start_ADDRESS;
	object = story_put_object_4p(record);
	OBJECT(object)->action = 0x60u;
	OBJECT(object)->action_step = 0x80u;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	return object;
}

/* Puts it in standing, to wait 60 frames and set off to the direction 80. */
void story_1_second_goon_appears_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t d = 0, object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_second_goon_start_ADDRESS_2pa;
	story_put_object_2pa(record, &object, &d);
	OBJECT(object)->action = 0x60u;
	OBJECT(object)->action_step = 0x80u;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	d = (d & 0xFFu) | 0x8000u;
	*p_object = object;
	*p_d = d;
}

/* After its wait starts running (animation 90). */
void story_1_goon_start_running(uint16_t object)
{
	uint8_t action = 0, type = 0;

	action = OBJECT(object)->action;
	OBJECT(object)->action = action - 1u;
	if (action == 1u)
	{
		OBJECT(object)->animation = 0x90u;
		type = OBJECT(object)->type;
		OBJECT(object)->type = type + 1u;
	}
}

/* Runs off along a curve (its direction turning by 2 a frame), then straight right. */
void story_1_goon_run_off_4p(uint16_t object)
{
	uint8_t action_step = 0;
	uint16_t heading = 0;
	uint8_t action_step_2 = 0, old_heading = 0, type = 0;

	action_step_2 = OBJECT(object)->action_step;
	old_heading = action_step_2;
	action_step = old_heading + 2u;
	OBJECT(object)->action_step = action_step;
	if ((uint8_t)(old_heading + 2u) < old_heading)
	{
		OBJECT(object)->x_speed = 0x200;
		OBJECT(object)->y_speed = 0;
		type = OBJECT(object)->type;
		OBJECT(object)->type = type + 1u;
		return;
	}
	heading = ((uint32_t)action_step << 8) | 0x20u;
	vector_set_speed_by_direction_4p(object, heading);
}

/* Runs off along a curve (its direction turning by 2 a frame), then straight right. */
uint16_t story_1_goon_run_off_2pa(uint16_t object)
{
	uint8_t action_step = 0;
	uint16_t d = 0, heading = 0;
	uint8_t action_step_2 = 0, old_heading = 0, type = 0;

	action_step_2 = OBJECT(object)->action_step;
	old_heading = action_step_2;
	action_step = old_heading + 2u;
	OBJECT(object)->action_step = action_step;
	if (old_heading <= (uint8_t)(old_heading + 2u))
	{
		heading = ((uint32_t)action_step << 8) | 0x20u;
		return vector_set_speed_by_direction_2pa(object, heading);
	}
	OBJECT(object)->x_speed = 0x200;
	OBJECT(object)->y_speed = 0;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	d = 0u;
	return d;
}

/* A goon's script has ended: nothing more. */
void story_1_goon_gone(void)
{
}

/* The story's text (4F80): runs its step. */
void story_1_text_4p(void)
{
	uint16_t text_object = 0, text_steps = 0;

	text_steps = story_1_text_steps_ADDRESS;
	text_object = OBJECT_ADDRESS(14);
	switch ((int8_t)(uint8_t)((uint32_t)OBJECT(OBJECT_ADDRESS(14))->type << 1))
	{
	case 0:
		story_1_text_appears_4p();
		return;
	case 2:
		story_1_text_sound_4p_2pj(text_object);
		return;
	case 4:
		story_1_text_goes(text_object);
		return;
	case 6:
		story_1_text_gone();
		return;
	case 8:
		story_1_dropped_object_fall_4p_2pj(text_object);
		return;
	case 10:
		story_1_dropped_object_gone(text_object);
		return;
	case -102:
		story_1_set_up_street_4p_2pj(text_steps);
		return;
	case -100:
		story_1_street_4p_2pj(text_steps);
		return;
	case -98:
		story_1_redraw_4p_2p(text_object);
		return;
	case -96:
		story_1_rise_4p(text_steps);
		return;
	case -94:
		story_1_pan_4p(text_steps);
		return;
	case -92:
		story_1_end_4p(text_steps);
		return;
	case -90:
		story_1_rise_start_4p_2pj();
		return;
	case -88:
		story_1_rise_slow_down_4p(text_steps);
		return;
	case -86:
		story_1_rise_coast_4p();
		return;
	case -84:
		story_1_pan_right_4p_2pj(text_object);
		return;
	case -82:
		story_1_pan_wait_4p(text_object);
		return;
	case -80:
		story_1_end_start();
		return;
	case -78:
		story_1_end_sounds_4p_2pj();
		return;
	case -76:
	case -72:
	case -68:
	case -64:
		story_1_hide_text();
		return;
	case -74:
	case -70:
	case -66:
	case -62:
		story_1_show_text_4p_2pj();
		return;
	case -60:
		story_1_finish_4p(text_object);
		return;
	case -58:
		story_1_marge_4p(text_object);
		return;
	case -56:
		story_1_homer_4p(text_object);
		return;
	case -54:
		story_1_bart_4p_2p(text_object);
		return;
	case -52:
		story_1_lisa_4p(text_object);
		return;
	case -50:
		story_1_marge_walks_in_4p();
		return;
	case -48:
	case -42:
	case -38:
	case -34:
		story_1_character_done();
		return;
	case -46:
		story_1_homer_walks_in_4p();
		return;
	case -44:
		story_1_homer_stops(text_object);
		return;
	case -40:
		story_1_bart_walks_in_4p();
		return;
	case -36:
		story_1_lisa_walks_in_4p();
		return;
	case -32:
		story_1_smithers_4p(text_object);
		return;
	case -30:
		story_1_first_goon_4p(text_object);
		return;
	case -28:
		story_1_second_goon_4p(text_object);
		return;
	case -26:
		story_1_smithers_runs_in_4p();
		return;
	case -24:
		story_1_smithers_collide_4p(text_object);
		return;
	case -22:
		story_1_smithers_drop_4p(text_object);
		return;
	case -20:
		story_1_smithers_run_off_4p(text_object);
		return;
	case -18:
		story_1_smithers_gone();
		return;
	case -16:
		story_1_first_goon_appears_4p();
		return;
	case -14:
	case -6:
		story_1_goon_start_running(text_object);
		return;
	case -12:
	case -4:
		story_1_goon_run_off_4p(text_object);
		return;
	case -10:
	case -2:
		story_1_goon_gone();
		return;
	case -8:
		story_1_second_goon_appears_4p();
		return;
	}
}

/* The story's text (4F80): runs its step. */
uint16_t story_1_text_2pa(uint16_t d)
{
	uint8_t a = 0;
	uint16_t d_2 = 0, ignored16 = 0, text_object = 0, text_steps = 0;

	text_steps = story_1_text_steps_ADDRESS_2pa;
	text_object = OBJECT_ADDRESS(14);
	a = (uint32_t)OBJECT(OBJECT_ADDRESS(14))->type << 1;
	switch ((int8_t)a)
	{
	case 0:
		story_1_text_appears_2pa(&ignored16, &d_2);
		return d_2;
	case 2:
		return story_1_text_sound_2pa(text_object, d);
	case 4:
		story_1_text_goes(text_object);
		return d;
	case 6:
		d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
		story_1_text_gone();
		return d_2;
	case 8:
		return story_1_dropped_object_fall_2pa(text_object);
	case 10:
		story_1_dropped_object_gone(text_object);
		return d;
	case -102:
		story_1_set_up_street_2pa(text_steps, &ignored16, &d_2);
		return d_2;
	case -100:
		story_1_street_2pa(text_steps, &ignored16, &d);
		return d;
	case -98:
		story_1_redraw_2pa(&ignored16, &d);
		return d;
	case -96:
		story_1_rise_2pa(text_steps, &ignored16, &d);
		return d;
	case -94:
		story_1_pan_2pa(text_steps, &ignored16, &d);
		return d;
	case -92:
		story_1_end_2pa(text_steps, &ignored16, &d);
		return d;
	case -90:
		return story_1_rise_start_2pa();
	case -88:
		return story_1_rise_slow_down_2pa(text_steps);
	case -86:
		return story_1_rise_coast_2pa((uint8_t)d);
	case -84:
		story_1_pan_right_2pa(&ignored16, &d_2);
		return d_2;
	case -82:
		d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
		story_1_pan_wait_2pa(&ignored16, &d_2);
		return d_2;
	case -80:
		story_1_end_start();
		return d;
	case -78:
		return story_1_end_sounds_2pa();
	case -76:
	case -72:
	case -68:
	case -64:
		d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
		story_1_hide_text();
		return d_2;
	case -74:
	case -70:
	case -66:
	case -62:
		d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
		return story_1_show_text_2pa(d_2);
	case -60:
		d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
		story_1_finish_2pa(&ignored16, &d_2);
		return d_2;
	case -58:
		story_1_marge_2pa(&text_object, &d);
		return d;
	case -56:
		story_1_homer_2pa(&text_object, &d);
		return d;
	case -54:
		story_1_bart_2pa(&text_object, &d);
		return d;
	case -52:
		story_1_lisa_2pa(&text_object, &d);
		return d;
	case -50:
		story_1_marge_walks_in_2pa(&ignored16, &d_2);
		return d_2;
	case -48:
	case -42:
	case -38:
	case -34:
		d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
		story_1_character_done();
		return d_2;
	case -46:
		story_1_homer_walks_in_2pa(&ignored16, &d_2);
		return d_2;
	case -44:
		d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
		story_1_homer_stops(text_object);
		return d_2;
	case -40:
		story_1_bart_walks_in_2pa(&ignored16, &d_2);
		return d_2;
	case -36:
		story_1_lisa_walks_in_2pa(&ignored16, &d_2);
		return d_2;
	case -32:
		story_1_smithers_2pa(&text_object, &d);
		return d;
	case -30:
		story_1_first_goon_2pa(&text_object, &d);
		return d;
	case -28:
		story_1_second_goon_2pa(&text_object, &d);
		return d;
	case -26:
		story_1_smithers_runs_in_2pa(&ignored16, &d_2);
		return d_2;
	case -24:
		return story_1_smithers_collide_2pa(text_object);
	case -22:
		return story_1_smithers_drop_2pa(text_object, d);
	case -20:
		return story_1_smithers_run_off_2pa(text_object);
	case -18:
		d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
		story_1_smithers_gone();
		return d_2;
	case -16:
		story_1_first_goon_appears_2pa(&ignored16, &d_2);
		return d_2;
	case -14:
	case -6:
		d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
		story_1_goon_start_running(text_object);
		return d_2;
	case -12:
	case -4:
		return story_1_goon_run_off_2pa(text_object);
	case -10:
	case -2:
		d_2 = (d & 0xFFu) | ((uint32_t)a << 8);
		story_1_goon_gone();
		return d_2;
	case -8:
		story_1_second_goon_appears_2pa(&ignored16, &d_2);
		return d_2;
	}
	unreachable();
}

/* Puts in a text (kind 0E animation 28) for 20 frames. */
uint16_t story_1_text_appears_4p(void)
{
	uint16_t object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_text_start_ADDRESS;
	object = story_put_object_4p(record);
	OBJECT(object)->action = 0x20u;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	return object;
}

/* Puts in a text (kind 0E animation 28) for 20 frames. */
void story_1_text_appears_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t d = 0, object = 0, record = 0;
	uint8_t type = 0;

	record = story_1_text_start_ADDRESS_2pa;
	story_put_object_2pa(record, &object, &d);
	OBJECT(object)->action = 0x20u;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	d = (d & 0xFFu) | 0x2000u;
	*p_object = object;
	*p_d = d;
}

/* Sets its field 06 bit 6; after 20 frames queues sound 5900. */
void story_1_text_sound_4p(uint16_t object)
{
	uint16_t command = 0;
	uint8_t animation_flags = 0, action = 0, type = 0;

	animation_flags = OBJECT(object)->animation_flags;
	OBJECT(object)->animation_flags = animation_flags | 0x40u;
	action = OBJECT(object)->action;
	OBJECT(object)->action = action - 1u;
	if (action != 1u)
		return;
	command = 0x5900u;
	vector_queue_sound_4p(command);
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
}

/* Sets its field 06 bit 6; after 20 frames queues sound 5900. */
void story_1_text_sound_2pj(uint16_t object)
{
	uint32_t zero = 0, negative = 0, overflow = 0, carry = 0;
	uint16_t command = 0;
	uint8_t animation_flags = 0, action = 0, type = 0;

	animation_flags = OBJECT(object)->animation_flags;
	OBJECT(object)->animation_flags = animation_flags | 0x40u;
	action = OBJECT(object)->action;
	OBJECT(object)->action = action - 1u;
	if (action != 1u)
		return;
	command = 0x5900u;
	vector_queue_sound_2pj(command, &zero, &negative, &overflow, &carry);
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
}

/* Sets its field 06 bit 6; after 20 frames queues sound 5900. */
uint16_t story_1_text_sound_2pa(uint16_t object, uint16_t d)
{
	uint8_t animation_flags = 0;
	uint16_t d_2 = 0;
	uint8_t animation_flags_2 = 0, action = 0, type = 0;

	animation_flags_2 = OBJECT(object)->animation_flags;
	animation_flags = animation_flags_2 | 0x40u;
	OBJECT(object)->animation_flags = animation_flags;
	action = OBJECT(object)->action;
	OBJECT(object)->action = action - 1u;
	if (action != 1u)
	{
		d_2 = (d & 0xFFu) | ((uint32_t)animation_flags << 8);
		return d_2;
	}
	d = 0x5900u;
	animation_flags = 0x59u;
	vector_queue_sound_4p(d);
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	d_2 = (d & 0xFFu) | ((uint32_t)animation_flags << 8);
	return d_2;
}

/* The text is gone at its animation's end. */
void story_1_text_goes(uint16_t object)
{
	uint8_t animation_flags = 0, type = 0;

	animation_flags = OBJECT(object)->animation_flags;
	if ((animation_flags & 1u) != 0u)
	{
		OBJECT(object)->flags = 0u;
		type = OBJECT(object)->type;
		OBJECT(object)->type = type + 1u;
	}
}

/* The text's script has ended: nothing more. */
void story_1_text_gone(void)
{
}

/* What Smithers lets go of (4D40), while it is there: runs its step. */
uint16_t story_1_dropped_object_4p(void)
{
	uint16_t object = 0, steps = 0;
	uint8_t type = 0;

	object = OBJECT_ADDRESS(8);
	if (OBJECT(OBJECT_ADDRESS(8))->flags == 0u)
		return object;
	steps = story_1_dropped_object_steps_ADDRESS;
	type = OBJECT(object)->type;
	switch ((int8_t)(uint8_t)((uint32_t)type << 1))
	{
	case 0:
		story_1_dropped_object_fall_4p_2pj(object);
		return object;
	case 2:
		story_1_dropped_object_gone(object);
		return object;
	case -110:
		return story_1_set_up_street_4p_2pj(steps);
	case -108:
		return story_1_street_4p_2pj(steps);
	case -106:
		return story_1_redraw_4p_2p(object);
	case -104:
		return story_1_rise_4p(steps);
	case -102:
		return story_1_pan_4p(steps);
	case -100:
		return story_1_end_4p(steps);
	case -98:
		story_1_rise_start_4p_2pj();
		return object;
	case -96:
		story_1_rise_slow_down_4p(steps);
		return object;
	case -94:
		story_1_rise_coast_4p();
		return object;
	case -92:
		return story_1_pan_right_4p_2pj(object);
	case -90:
		return story_1_pan_wait_4p(object);
	case -88:
		story_1_end_start();
		return object;
	case -86:
		story_1_end_sounds_4p_2pj();
		return object;
	case -84:
	case -80:
	case -76:
	case -72:
		story_1_hide_text();
		return object;
	case -82:
	case -78:
	case -74:
	case -70:
		story_1_show_text_4p_2pj();
		return object;
	case -68:
		return story_1_finish_4p(object);
	case -66:
		return story_1_marge_4p(object);
	case -64:
		return story_1_homer_4p(object);
	case -62:
		return story_1_bart_4p_2p(object);
	case -60:
		return story_1_lisa_4p(object);
	case -58:
		return story_1_marge_walks_in_4p();
	case -56:
	case -50:
	case -46:
	case -42:
		story_1_character_done();
		return object;
	case -54:
		return story_1_homer_walks_in_4p();
	case -52:
		story_1_homer_stops(object);
		return object;
	case -48:
		return story_1_bart_walks_in_4p();
	case -44:
		return story_1_lisa_walks_in_4p();
	case -40:
		return story_1_smithers_4p(object);
	case -38:
		return story_1_first_goon_4p(object);
	case -36:
		return story_1_second_goon_4p(object);
	case -34:
		return story_1_smithers_runs_in_4p();
	case -32:
		story_1_smithers_collide_4p(object);
		return object;
	case -30:
		story_1_smithers_drop_4p(object);
		return object;
	case -28:
		story_1_smithers_run_off_4p(object);
		return object;
	case -26:
		story_1_smithers_gone();
		return object;
	case -24:
		return story_1_first_goon_appears_4p();
	case -22:
	case -14:
		story_1_goon_start_running(object);
		return object;
	case -20:
	case -12:
		story_1_goon_run_off_4p(object);
		return object;
	case -18:
	case -10:
		story_1_goon_gone();
		return object;
	case -16:
		return story_1_second_goon_appears_4p();
	case -8:
		return story_1_text_appears_4p();
	case -6:
		story_1_text_sound_4p_2pj(object);
		return object;
	case -4:
		story_1_text_goes(object);
		return object;
	case -2:
		story_1_text_gone();
		return object;
	}
	unreachable();
}

/* What Smithers lets go of (4D40), while it is there: runs its step. */
void story_1_dropped_object_2pa(uint16_t *p_object, uint16_t *p_d)
{
	uint16_t d = (uint16_t)*p_d;
	uint8_t a = 0;
	uint16_t object = 0, steps = 0;
	uint8_t flags = 0, type = 0;

	object = OBJECT_ADDRESS(8);
	flags = OBJECT(OBJECT_ADDRESS(8))->flags;
	a = flags;
	if (flags == 0u)
		d = (d & 0xFFu) | ((uint32_t)a << 8);
	else
	{
		steps = story_1_dropped_object_steps_ADDRESS_2pa;
		type = OBJECT(object)->type;
		a = (uint32_t)type << 1;
		switch ((int8_t)a)
		{
		case 0:
			d = story_1_dropped_object_fall_2pa(object);
			break;
		case 2:
			story_1_dropped_object_gone(object);
			break;
		case -110:
			story_1_set_up_street_2pa(steps, &object, &d);
			break;
		case -108:
			story_1_street_2pa(steps, &object, &d);
			break;
		case -106:
			story_1_redraw_2pa(&object, &d);
			break;
		case -104:
			story_1_rise_2pa(steps, &object, &d);
			break;
		case -102:
			story_1_pan_2pa(steps, &object, &d);
			break;
		case -100:
			story_1_end_2pa(steps, &object, &d);
			break;
		case -98:
			d = story_1_rise_start_2pa();
			break;
		case -96:
			d = story_1_rise_slow_down_2pa(steps);
			break;
		case -94:
			d = story_1_rise_coast_2pa((uint8_t)d);
			break;
		case -92:
			story_1_pan_right_2pa(&object, &d);
			break;
		case -90:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_pan_wait_2pa(&object, &d);
			break;
		case -88:
			story_1_end_start();
			break;
		case -86:
			d = story_1_end_sounds_2pa();
			break;
		case -84:
		case -80:
		case -76:
		case -72:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_hide_text();
			break;
		case -82:
		case -78:
		case -74:
		case -70:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			d = story_1_show_text_2pa(d);
			break;
		case -68:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_finish_2pa(&object, &d);
			break;
		case -66:
			story_1_marge_2pa(&object, &d);
			break;
		case -64:
			story_1_homer_2pa(&object, &d);
			break;
		case -62:
			story_1_bart_2pa(&object, &d);
			break;
		case -60:
			story_1_lisa_2pa(&object, &d);
			break;
		case -58:
			story_1_marge_walks_in_2pa(&object, &d);
			break;
		case -56:
		case -50:
		case -46:
		case -42:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_character_done();
			break;
		case -54:
			story_1_homer_walks_in_2pa(&object, &d);
			break;
		case -52:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_homer_stops(object);
			break;
		case -48:
			story_1_bart_walks_in_2pa(&object, &d);
			break;
		case -44:
			story_1_lisa_walks_in_2pa(&object, &d);
			break;
		case -40:
			story_1_smithers_2pa(&object, &d);
			break;
		case -38:
			story_1_first_goon_2pa(&object, &d);
			break;
		case -36:
			story_1_second_goon_2pa(&object, &d);
			break;
		case -34:
			story_1_smithers_runs_in_2pa(&object, &d);
			break;
		case -32:
			d = story_1_smithers_collide_2pa(object);
			break;
		case -30:
			d = story_1_smithers_drop_2pa(object, d);
			break;
		case -28:
			d = story_1_smithers_run_off_2pa(object);
			break;
		case -26:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_smithers_gone();
			break;
		case -24:
			story_1_first_goon_appears_2pa(&object, &d);
			break;
		case -22:
		case -14:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_start_running(object);
			break;
		case -20:
		case -12:
			d = story_1_goon_run_off_2pa(object);
			break;
		case -18:
		case -10:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_goon_gone();
			break;
		case -16:
			story_1_second_goon_appears_2pa(&object, &d);
			break;
		case -8:
			story_1_text_appears_2pa(&object, &d);
			break;
		case -6:
			d = story_1_text_sound_2pa(object, d);
			break;
		case -4:
			story_1_text_goes(object);
			break;
		case -2:
			d = (d & 0xFFu) | ((uint32_t)a << 8);
			story_1_text_gone();
			break;
		}
	}
	*p_object = object;
	*p_d = d;
}

/* Falls with gravity; landing, crashes (animation 8A, sound 6F00). */
void story_1_dropped_object_fall_4p(uint16_t object)
{
	uint32_t landed = 0;
	uint16_t command = 0, ignored16 = 0;
	uint8_t type = 0;

	vector_apply_gravity(object, &ignored16, &landed);
	if (landed == 0u)
		return;
	command = 0x6F00u;
	vector_queue_sound_4p(command);
	OBJECT(object)->animation = 0x8Au;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
}

/* Falls with gravity; landing, crashes (animation 8A, sound 6F00). */
void story_1_dropped_object_fall_2pj(uint16_t object)
{
	uint32_t zero = 0, negative = 0, overflow = 0, landed = 0;
	uint16_t command = 0, ignored16 = 0;
	uint8_t type = 0;

	vector_apply_gravity(object, &ignored16, &landed);
	if (landed == 0u)
		return;
	command = 0x6F00u;
	vector_queue_sound_2pj(command, &zero, &negative, &overflow, &landed);
	OBJECT(object)->animation = 0x8Au;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
}

/* Falls with gravity; landing, crashes (animation 8A, sound 6F00). */
uint16_t story_1_dropped_object_fall_2pa(uint16_t object)
{
	uint32_t landed = 0;
	uint8_t a = 0;
	uint16_t d = 0;
	uint8_t type = 0;

	vector_apply_gravity(object, &d, &landed);
	a = (uint8_t)(d >> 8);
	if (landed == 0u)
	{
		d = (d & 0xFFu) | ((uint32_t)a << 8);
		return d;
	}
	d = 0x6F00u;
	vector_queue_sound_4p(d);
	a = 0x8Au;
	OBJECT(object)->animation = 0x8Au;
	type = OBJECT(object)->type;
	OBJECT(object)->type = type + 1u;
	d = (d & 0xFFu) | ((uint32_t)a << 8);
	return d;
}

/* Gone at its animation's end. */
void story_1_dropped_object_gone(uint16_t object)
{
	uint8_t animation_flags = 0;

	animation_flags = OBJECT(object)->animation_flags;
	if ((animation_flags & 1u) != 0u)
		OBJECT(object)->flags = 0u;
}

/* Puts in an object from a story record at U: its address, kind, animation, x, y and z; leaves it in X. */
uint16_t story_put_object_4p(uint16_t record)
{
	uint16_t object = 0;
	uint16_t object_at = 0, kind_at = 0, animation_at = 0, x_at = 0, placed_x = 0, y_at = 0, placed_y = 0, placed_z = 0;

	object_at = record;
	object = STORY_OBJECT_START(object_at)->object;
	OBJECT(object)->animation_flags = 0x80u;
	OBJECT(object)->flags = 0x80u;
	kind_at = object_at + 2u;
	OBJECT(object)->kind = STORY_OBJECT_START(kind_at - 0x2u)->kind;
	animation_at = kind_at + 1u;
	OBJECT(object)->animation = STORY_OBJECT_START(animation_at - 0x3u)->animation | 0x80u;
	x_at = animation_at + 1u;
	placed_x = STORY_OBJECT_START(x_at - 0x4u)->x;
	OBJECT(object)->x = placed_x;
	y_at = x_at + 2u;
	placed_y = STORY_OBJECT_START(y_at - 0x6u)->y;
	OBJECT(object)->y = placed_y;
	placed_z = STORY_OBJECT_START(y_at - 0x6u)->z;
	OBJECT(object)->z = placed_z;
	return object;
}

/* Puts in an object from a story record at U: its address, kind, animation, x, y and z; leaves it in X. */
void story_put_object_2pa(uint16_t record, uint16_t *p_object, uint16_t *p_d)
{
	uint16_t d = 0, object = 0;
	uint16_t object_at = 0, kind_at = 0, animation_at = 0, x_at = 0, placed_x = 0, y_at = 0, placed_y = 0, placed_z = 0;

	object_at = record;
	object = STORY_OBJECT_START(object_at)->object;
	OBJECT(object)->animation_flags = 0x80u;
	OBJECT(object)->flags = 0x80u;
	kind_at = object_at + 2u;
	OBJECT(object)->kind = STORY_OBJECT_START(kind_at - 0x2u)->kind;
	animation_at = kind_at + 1u;
	OBJECT(object)->animation = STORY_OBJECT_START(animation_at - 0x3u)->animation | 0x80u;
	x_at = animation_at + 1u;
	placed_x = STORY_OBJECT_START(x_at - 0x4u)->x;
	OBJECT(object)->x = placed_x;
	y_at = x_at + 2u;
	placed_y = STORY_OBJECT_START(y_at - 0x6u)->y;
	OBJECT(object)->y = placed_y;
	placed_z = STORY_OBJECT_START(y_at - 0x6u)->z;
	d = placed_z;
	OBJECT(object)->z = ((uint32_t)(placed_z >> 8) << 8) | (d & 0xFFu);
	*p_object = object;
	*p_d = d;
}
