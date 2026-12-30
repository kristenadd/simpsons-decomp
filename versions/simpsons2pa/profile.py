"""
Name:        profile.py
Description: the 2 Players Asia version's (simpsons2pa) own places for the tools, in place of the base's in tools/game_profile.py

A tool run with --set simpsons2pa takes these instead of the base's (game_profile.own_values), and tools/match_version.py
--from simpsons2p checks that each is where the 2 players World version's went in this one (game_profile.version_places).
"""
# where the program waits for its next frame (the main loop with no job, the boot waiting for the FIRQ, then for the
# test switch to be let go: runtime/include/simpsons/frame.h's), and where the IRQ handler takes the DMA's FIRQ
FRAME_WAITS = (0x0784B5, 0x078317, 0x078371)
FIRQ_POINT = 0x078A8D
# the boot's ROM test's sum, which the board gives (runtime/src/board_code.c), and where the game goes on after it
REPLACED_CODE = {0x078955: ("sum_rom_bytes", 0x078967)}
# the boot's LDA #$48; PUSHS A; PULLS DP
DIRECT_PAGE_SET = 0x07821B
# the sprite engine (draw_object) reading the animation set index at 6000 of the bank animation_sets gives
WINDOW_ELEMENTS = {0x0795E8: {0x6000: "animation_set_index"}}
# the data walk's places (tools/data_walk.py): the engines, the fixed program's text printer, the stories' operations
# and loop (bank 1F, where the base has them), the routines that take a record in a register
DATA_ENGINES = ((0x079601, 0x079938), (0x07C201, 0x07C590), (0x07B778, 0x07BA4C), (0x07BBB7, 0x07BBFA),
                (0x07C5B3, 0x07C6AF))
FIXED_PRINTER = (0x078EAE, 0x078EC5, 0x078EDE)
STORY_OPERATIONS = 0x03F000
STORY_LOOP = (0x03E67C, 0x03E67F)
RECORD_ROUTINES = (0x07CD91, 0x07CE16, 0x0277D6, 0x07C6E9, 0x07C6FD)
# the sound program is the base's (the 072-e03 Z80 chip), so its places are the base's too
SOUND_HANDLER_SETTERS = (0x0C33,)
SOUND_DATA_READERS = (0x0359, 0x0366, 0x0368, 0x03D0, 0x03D2, 0x495D, 0x0C76, 0x0C80, 0x0C87, 0x0C8C, 0x0C93, 0x0C9A,
                      0x0CA1, 0x0CAB, 0x0CB2, 0x0CB7, 0x0CBE, 0x0CC5, 0x0CCC, 0x0CD6, 0x0CDD, 0x0CE2, 0x0CE9, 0x0CF0,
                      0x0CF7, 0x0D01, 0x0D08, 0x0D0D, 0x0D14, 0x0D1B, 0x0D22)
# the program coverage.py takes what is left after a bank's pieces from: the World version's
EARLIER_SET = "simpsons2p"
