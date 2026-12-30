"""
Name:        profile.py
Description: the 2 Players World, set 2 version's (simpsons2p2) own places for the tools, in place of the base's in tools/game_profile.py

A tool run with --set simpsons2p2 takes these instead of the base's (game_profile.own_values), and tools/match_version.py
--from simpsons2p checks that each is where the 2 players World version's went in this one (game_profile.version_places).
"""
# where the program waits for its next frame (the main loop with no job, the boot waiting for the FIRQ, then for the
# test switch to be let go: runtime/include/simpsons/frame.h's), and where the IRQ handler takes the DMA's FIRQ
FRAME_WAITS = (0x0784B6, 0x078317, 0x07836E)
FIRQ_POINT = 0x078A7F
# the boot's ROM test's sum, which the board gives (runtime/src/board_code.c), and where the game goes on after it
REPLACED_CODE = {0x07894F: ("sum_rom_bytes", 0x078961)}
# the boot's LDA #$48; PUSHS A; PULLS DP
DIRECT_PAGE_SET = 0x07821B
# the sprite engine (draw_object) reading the animation set index at 6000 of the bank animation_sets gives
WINDOW_ELEMENTS = {0x0795DA: {0x6000: "animation_set_index"}}
# the data walk's places (tools/data_walk.py): the engines, the fixed program's text printer, the stories' operations
# and loop (bank 1F, where the base has them), the routines that take a record in a register
DATA_ENGINES = ((0x0795F3, 0x07992A), (0x07C1F5, 0x07C584), (0x07B76C, 0x07BA40), (0x07BBAB, 0x07BBEE),
                (0x07C5A7, 0x07C6A3))
FIXED_PRINTER = (0x078EA0, 0x078EB7, 0x078ED0)
STORY_OPERATIONS = 0x03F000
STORY_LOOP = (0x03E67C, 0x03E67F)
RECORD_ROUTINES = (0x07CD85, 0x07CE0A, 0x0277D6, 0x07C6DD, 0x07C6F1)
# the sound program's (the 072-g03 Z80 chip, another revision of the driver): the routine that sets a channel's
# handler, and the instructions that read the music, which --reads checks the sound data walk against
SOUND_HANDLER_SETTERS = (0x0CBD,)
SOUND_DATA_READERS = (0x0359, 0x0366, 0x0368, 0x03D0, 0x03D2, 0x49F7, 0x0D00, 0x0D0A, 0x0D11, 0x0D16, 0x0D1D, 0x0D24,
                      0x0D2B, 0x0D35, 0x0D3C, 0x0D41, 0x0D48, 0x0D4F, 0x0D56, 0x0D60, 0x0D67, 0x0D6C, 0x0D73, 0x0D7A,
                      0x0D81, 0x0D8B, 0x0D92, 0x0D97, 0x0D9E, 0x0DA5, 0x0DAC)
# the program coverage.py takes what is left after a bank's pieces from: the World version's
EARLIER_SET = "simpsons2p"
