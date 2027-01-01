"""
Name:        capture.py
Description: captures of the arcade's own routines for check.c: the RAM and registers before and after a call

Usage: python ports/snes/translate/capture.py [NAME ...]     (default: all, a minute and a half, 1.8 GB in
build/snes/translated; NAME: those with it in their names)

The reference (kref) with a hook before each instruction, built from a patched copy of kref_053248.cpp in
build/snes/capture; tools/core is not touched. Needs kref built with CMake and ninja. One call in EVERY is kept, and
each that reaches an instruction for the first time. The files hold the game's RAM: they stay in build/.
"""
import os
import re
import shlex
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "build" / "snes" / "translated"
WORK = ROOT / "build" / "snes" / "capture"
ARGUMENTS = sys.argv[1:]        # (translate.load changes them)
SOURCE = ROOT / "tools/core/konami/reference/kref_053248.cpp"
UPDATE = ("7C7E3", "7C7E5")     # the call of an enemy's update, and where it returns
# file: (script, frames, one call in, (call, return)[, the first frame])
CAPTURES = {
    "stage1": ("stage1", 13000, 40, UPDATE),
    "two": ("two_players", None, 40, UPDATE),
    "join": ("join", 11000, 25, UPDATE),
    "one_player": ("one_player", 9000, 25, UPDATE),
    "one_player_homer": ("one_player_homer", 9000, 25, UPDATE),
    "one_player_lisa": ("one_player_lisa", 9000, 25, UPDATE),
    "stage2": ("stage2", 12000, 25, UPDATE),
    "stage4": ("stage4", 12000, 25, UPDATE),
    "stage7": ("stage7", 12000, 25, UPDATE),
    "join.share_out_attackers": ("join", 9000, 9, ("7C7AC", "7C7AF")),
    "join.move_objects": ("join", 9000, 9, ("7935C", "7935F")),
    "join.animate_enemy": ("join", 9000, 9, ("7937F", "79381")),
    "stage2.animate_enemy": ("stage2", 9000, 9, ("7937F", "79381")),
    "one_player_homer.animate_enemy": ("one_player_homer", 9000, 29, ("7937F", "79381")),
}
# the players' update and the collisions, in every script: the stages 2 to 8 were kept out while the translator was written
PLAYERS, COLLISIONS = ("7B0C2", "7B0C5"), ("7B0A4", "7B0A7")
for _script, _frames in (("stage1", 13000), ("two_players", 9000), ("join", 11000), ("one_player", 9000),
                         ("one_player_homer", 9000), ("one_player_lisa", 9000), ("one_player_bart", 9000)):
    CAPTURES[f"{_script}.player_run_all"] = (_script, _frames, 7, PLAYERS)
    CAPTURES[f"{_script}.check_collisions"] = (_script, _frames, 7, COLLISIONS)
for _stage in range(2, 9):
    CAPTURES[f"stage{_stage}.player_run_all"] = (f"stage{_stage}", 12000, 5, PLAYERS)
    CAPTURES[f"stage{_stage}.check_collisions"] = (f"stage{_stage}", 12000, 5, COLLISIONS)
    CAPTURES[f"stage{_stage}.spawn_stage_objects"] = (f"stage{_stage}", 12000, 9, ("7B0A7", "7B0AA"))
    CAPTURES[f"stage{_stage}.players_update_second_sprites"] = (f"stage{_stage}", 12000, 9, ("7B0D1", "7B0D4"))
# what the goons throw and the holds of the scroll
for _script, _frames in (("stage1", 13000), ("two_players", 9000), ("join", 11000), ("one_player", 9000),
                         ("one_player_homer", 9000), ("one_player_lisa", 9000), ("one_player_bart", 9000)):
    CAPTURES[f"{_script}.spawn_stage_objects"] = (_script, _frames, 9, ("7B0A7", "7B0AA"))
    CAPTURES[f"{_script}.players_update_second_sprites"] = (_script, _frames, 9, ("7B0D1", "7B0D4"))
    CAPTURES[f"{_script}.children"] = (_script, _frames, 3, ("7C857", "7C859"))
    CAPTURES[f"{_script}.events"] = (_script, _frames, 3, ("7C886", "7C888"))
# the moves the goons of the scene seldom take: each routine alone, as any enemy of the game calls it
SHARED_MOVES = """
    goon_quick_strike_2 goon_quick_strike_2_swing goon_jump_up_or_grab goon_jump_attack_land goon_back_off
    goon_back_off_start goon_strike_and_run goon_strike_and_run_swing goon_strike_and_run_hit
    goon_approach_strike goon_approach_until_close goon_approach_strike_hit goon_approach_strike_recover
    goon_run_through_end enemy_react_with_pits enemy_react_with_walls enemy_go_straight
    enemy_walk_to_target_side enemy_walk_to_target_side_step enemy_line_up_near_target enemy_line_up_near_start
    enemy_line_up_near_in_depth enemy_line_up_near_in_x enemy_wait_while_target_down enemy_stand_still
    enemy_wander enemy_wander_start enemy_wander_walk enemy_wander_rest enemy_pace_end enemy_defeated_forward
    enemy_defeated_forward_start enemy_defeated_fly enemy_defeated_shrink enemy_defeated_backward
    enemy_defeated_backward_start enemy_pit enemy_pit_start enemy_pit_fall enemy_hurt_start enemy_hurt_recover
    enemy_hurt_fall_defeated enemy_hurt_lie_defeated enemy_hurt_vanish enemy_hurt_fall enemy_hurt_get_up
    goon_run_through unused_goon_wait_by_rank goon_striker enemy_wander_turn enemy_defeated_launch enemy_become_goon
    fat_goon_walk_up_strike_update fat_goon_body_slam_update fat_goon_strike_update fat_goon_reach_strike_update
    fat_goon_bump_update fat_goon_heavy_strike_update fat_goon_idle_action_update fat_goon_back_off_update
    fat_goon_grab_update fat_goon_thrower_update fat_goon_setup fat_goon_start fat_goon_grabber_setup
    fat_goon_grabber_start fat_goon_puncher_setup fat_goon_puncher_start fat_goon_jumper_setup fat_goon_jumper_start
    fat_goon_bump_wind_up fat_goon_bump_move fat_goon_bump_stop fat_goon_bump_end fat_goon_walk_up
    fat_goon_walk_up_to_target fat_goon_walk_up_swing fat_goon_walk_up_hit fat_goon_strike_recover fat_goon_strike_end
    fat_goon_body_slam_wind_up fat_goon_body_slam_jump fat_goon_body_slam_fall fat_goon_body_slam_bounce
    fat_goon_body_slam_end fat_goon_strike_wind_up fat_goon_strike_swing fat_goon_strike_hit fat_goon_reach_strike_swing
    fat_goon_reach_strike_hit fat_goon_action_wait fat_goon_heavy_strike_swing fat_goon_heavy_strike_hit
    fat_goon_grab_approach fat_goon_grab fat_goon_squeeze fat_goon_squeeze_again fat_goon_back_off fat_goon_back_off_end
""".split()
# the scenery, and stage 1's phases: its opening's actors, its boss (from the frame he comes at), its end
for _script, _frames in (("stage1", 11400), ("two_players", 9000), ("join", 11000), ("one_player_homer", 9000),
                         ("one_player_bart", 9000)):
    CAPTURES[f"{_script}.scenery"] = (_script, _frames, 5, ("7C824", "7C826"))
    CAPTURES[f"{_script}.stage_1_events"] = (_script, 2200, 1, ("7B084", "7B086"))
    CAPTURES[f"{_script}.rank_update"] = (_script, _frames, 20, ("7B0A1", "7B0A4"))
# stage 2's, from its title to its end (KRUSTYLAND: what is checked with SNES_STAGE=2)
for _script in ("stage2",):
    CAPTURES[f"{_script}.scenery"] = (_script, 17300, 5, ("7C824", "7C826"), 2560)
    CAPTURES[f"{_script}.children"] = (_script, 17300, 5, ("7C857", "7C859"), 2560)
    CAPTURES[f"{_script}.events"] = (_script, 17300, 3, ("7C886", "7C888"), 2560)
    CAPTURES[f"{_script}.boss"] = (_script, 17300, 3, UPDATE, 12000)
    CAPTURES[f"{_script}.stage_2_events"] = (_script, 2820, 1, ("7B084", "7B086"), 2560)
    CAPTURES[f"{_script}.rank_update"] = (_script, 17000, 20, ("7B0A1", "7B0A4"), 2560)
    CAPTURES[f"{_script}.player_run_all_late"] = (_script, 17300, 9, PLAYERS, 12000)
CAPTURES["stage2.stage_over"] = ("stage2", 17300, 1, ("7B126", "7B135"), 16000)
CAPTURES["stage2.stage_players_exit"] = ("stage2", 17300, 1, ("7B136", "7B165"), 16000)
CAPTURES["stage2.story_stage_2_end"] = ("stage2", 17300, 1, ("7A3AF", "7A3B2"), 16000)
CAPTURES["stage2.stage_2_end"] = ("stage2", 17300, 1, ("7A3DB", "7A3DE"), 16000)
# a later stage's, from its title to its end: every enemy, what is thrown, the scenery, the events, and the routines of
# its phases alone, by name
PHASES = {3: "stage_3_forest_events stage_3_cemetery_events cemetery_scroll_update clear_enemy_objects "
             "clear_list_1_objects stage_over story_stage_3_end",
          4: "stage_4_events stage_over clear_enemy_objects story_stage_4_end",
          5: "stage_5_events stage_over clear_enemy_objects story_stage_5_end stage_5_end",
          6: "stage_6_events stage_over clear_enemy_objects stage_6_end stage_6_wake",
          7: "stage_7_events stage_over clear_enemy_objects stage_7_scene story_stage_7_end stage_7_end stage_7_next_part",
          8: "stage_8_events stage_over clear_enemy_objects stage_8_start story_burns_robot_entrance story_stage_8_end stage_8_end"}
for _stage, _routines in PHASES.items():
    _script, _end = f"stage{_stage}", (11400, 17300, 25554, 23500, 24970, 24440, 25712, 30180)[_stage - 1]      # (stage 6's: the bonus round follows)
    CAPTURES[f"{_script}.enemies"] = (_script, _end, 25, UPDATE, 2560)
    CAPTURES[f"{_script}.scenery"] = (_script, _end, 9, ("7C824", "7C826"), 2560)
    CAPTURES[f"{_script}.children"] = (_script, _end, 5, ("7C857", "7C859"), 2560)
    CAPTURES[f"{_script}.events"] = (_script, _end, 5, ("7C886", "7C888"), 2560)
    CAPTURES[f"{_script}.rank_update"] = (_script, _end, 20, ("7B0A1", "7B0A4"), 2560)
    CAPTURES[f"{_script}.player_run_all_late"] = (_script, _end, 9, PLAYERS, 12000)
    CAPTURES[f"{_script}.check_collisions_late"] = (_script, _end, 9, COLLISIONS, 12000)
    CAPTURES[f"{_script}.animate_enemy"] = (_script, _end, 29, ("7937F", "79381"), 2560)
    CAPTURES[f"{_script}.phases"] = (_script, _end, 9, _routines.split(), 2560)
# the bonus rounds, which stage 4's program has (bonus.txt)
for _number, _end in ((1, 4100), (2, 4300)):
    CAPTURES[f"stage4_bonus{_number}.phases"] = (f"bonus{_number}", _end, 1, f"bonus_{_number}_intro bonus_{_number}_contest".split())
CAPTURES["stage1.boss"] = ("stage1", 11400, 1, UPDATE, 9150)
CAPTURES["stage1.stage_over"] = ("stage1", 11400, 1, ("7B126", "7B135"))
CAPTURES["stage1.stage_players_exit"] = ("stage1", 11400, 1, ("7B136", "7B165"))
CAPTURES["stage1.story_stage_1_end"] = ("stage1", 11400, 1, ("7A178", "7A17B"))
CAPTURES["stage1.stage_1_end"] = ("stage1", 11400, 1, ("7A18C", "7A18F"))
CAPTURES["stage1.children_late"] = ("stage1", 11400, 2, ("7C857", "7C859"), 9150)
CAPTURES["stage1.player_run_all_late"] = ("stage1", 11400, 3, PLAYERS, 9150)
for _stage in range(1, 9):
    CAPTURES[f"stage{_stage}.shared_moves"] = (f"stage{_stage}", 14000, 20, None)
LENGTHS = 11400, 17300, 26500, 23500, 26000, 25500, 27000, 45000     # the stages' scripts, until the next step
HOOK = r"""
// (capture.py) a case: frame, first place, places run, those places, then the state before and after:
// D X Y U S CC, the work RAM, tile RAM 1800-18FF, words high byte first
struct Capture
{
	FILE *file = getenv("CAP") ? fopen(getenv("CAP"), "wb") : nullptr;
	uint32_t call = file ? strtoul(getenv("CAP_CALL"), nullptr, 16) : 0, back = file ? strtoul(getenv("CAP_RET"), nullptr, 16) : 0;
	uint32_t every = file ? atoi(getenv("CAP_EVERY")) : 1, calls = 0;
	uint32_t entry = 0, from = getenv("CAP_FROM") ? atoi(getenv("CAP_FROM")) : 0;
	std::vector<uint8_t> entries = std::vector<uint8_t>(getenv("CAP_LIST") ? 0x80000 : 0);    // (or the routines of a list, each to its return)
	bool inside = false, reached = false;
	uint16_t stack = 0;
	std::vector<uint8_t> before, seen = std::vector<uint8_t>(0x80000);
	std::vector<uint32_t> places;

	Capture()
	{
		if (entries.empty()) return;
		FILE *list = fopen(getenv("CAP_LIST"), "r");
		unsigned place;
		while (fscanf(list, "%x %*s", &place) == 1) entries[place] = 1;
		fclose(list);
	}
	std::vector<uint8_t> state()
	{
		std::vector<uint8_t> o;
		for (uint16_t v : { uint16_t(g_cpu->d()), uint16_t(g_cpu->x()), uint16_t(g_cpu->y()), uint16_t(g_cpu->u()),
				uint16_t(g_cpu->s()), uint16_t(g_cpu->cc()) })
		{
			o.push_back(v >> 8);
			o.push_back(v & 255);
		}
		for (int i = 0; i < 0x2000; i++) o.push_back(*simpsons_work_ram_byte(uint16_t(0x4000 + i)));
		for (int i = 0; i < 0x100; i++) o.push_back(simpsons_board.tile_ram[0x1800 + i]);
		return o;
	}

	// CAP_SEEN=FILE: which places run from the frame CAP_FROM on, a word a line, with the first frame of each
	std::vector<uint32_t> ran = std::vector<uint32_t>(getenv("CAP_SEEN") ? 0x80000 : 0);
	~Capture()
	{
		if (ran.empty()) return;
		FILE *out = fopen(getenv("CAP_SEEN"), "w");
		for (uint32_t place = 0; place < 0x80000; place++) if (ran[place]) fprintf(out, "%06X %u\n", place, ran[place]);
		fclose(out);
	}

	void at(uint32_t place)
	{
		if (!ran.empty() && !ran[place] && uint32_t(simpsons_board.frame) >= strtoul(getenv("CAP_FROM"), nullptr, 10)) ran[place] = simpsons_board.frame;
		if (!file || (!inside && uint32_t(simpsons_board.frame) < from)) return;
		if (inside && (entries.empty() ? place == back && g_cpu->s() == stack : g_cpu->s() == uint16_t(stack + 2)))
		{
			inside = false;
			if (reached || calls % every == 0)
			{
				const std::vector<uint8_t> after = state();
				const uint32_t head[3] = { uint32_t(simpsons_board.frame), entry ? entry : places.empty() ? 0 : places[0], uint32_t(places.size()) };
				fwrite(head, 4, 3, file);
				fwrite(places.data(), 4, places.size(), file);
				fwrite(before.data(), 1, before.size(), file);
				fwrite(after.data(), 1, after.size(), file);
			}
			calls++;
		}
		if (inside)
		{
			places.push_back(place);
			if (!seen[place]) seen[place] = reached = true;
		}
		if (entries.empty() ? place == call : entries[place] && !inside)
		{
			inside = true;
			reached = !entries.empty() && entries[place] <= 40 && entries[place]++ <= 40;    // (the first of each routine)
			entry = entries.empty() ? 0 : place;
			stack = g_cpu->s();
			places.clear();
			before = state();
		}
	}
} g_capture;
"""


def build():
    """The reference with the hook"""
    ninja = next((path.parent for path in sorted((ROOT / "build").glob("*/build.ninja"))), None)
    if not ninja:
        raise SystemExit("no build/*/build.ninja: build the project first (README.md)")
    source = SOURCE.read_text(encoding="utf-8").split("\n")
    define = source.index("void on_instruction(offs_t pc)")
    use = source.index("\tg_instructions++;", define) + 1
    source[use:use] = ["\tg_capture.at(place);"]
    source[define:define] = HOOK.split("\n")
    WORK.mkdir(parents=True, exist_ok=True)
    patched = WORK / SOURCE.name
    patched.write_text("\n".join(source), encoding="utf-8")
    commands = subprocess.run(["ninja", "-C", str(ninja), "-t", "commands", "kref"], check=True, capture_output=True,
                              text=True).stdout.splitlines()
    compile_ = next(line for line in commands if re.search(r"-c \S*kref_053248\.cpp$", line))
    link = commands[-1]
    unit = re.search(r"-o (\S+\.o)", compile_)[1]
    words = shlex.split(compile_)
    words = [str(WORK / "kref.o") if word == unit else str(patched) if word.endswith(SOURCE.name) else
             str(WORK / "kref.d") if word.endswith(".o.d") else word for word in words]
    subprocess.run(words + ["-I", str(SOURCE.parent)], cwd=ninja, check=True)
    words = [word for word in shlex.split(link) if word not in (":", "&&")]
    words = [str(WORK / "kref.o") if word == unit else word for word in words]
    words[words.index("-o") + 1] = str(WORK / "kref")
    subprocess.run(words, cwd=ninja, check=True)


def capture(name):
    script, frames, every, places, *start = CAPTURES[name]
    listed = {"CAP_LIST": str(OUT / f"{name}.txt" if places else OUT / "shared_moves.txt")} if not isinstance(places, tuple) else {}
    call, back = ("0", "0") if listed else places
    command = [str(WORK / "kref"), "--rom", str(ROOT / "rom/simpsons2p.zip"), "--script",
               str(ROOT / f"tests/controls/simpsons2p/{script}.txt")] + (["--frames", str(frames)] if frames else [])
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL, env=dict(
        os.environ, CAP=str(OUT / f"{name}.cap"), CAP_CALL=call, CAP_RET=back, CAP_EVERY=str(every), CAP_FROM=str(start[0] if start else 0), **listed))
    return name


def seen(jobs):
    """seen.py's question: which places a script runs, [(script, first frame, frames)]"""
    def run(job):
        script, first, frames = job
        subprocess.run([str(WORK / "kref"), "--rom", str(ROOT / "rom/simpsons2p.zip"), "--script", str(ROOT / f"tests/controls/simpsons2p/{script}.txt"),
                        "--frames", str(frames)], check=True, stdout=subprocess.DEVNULL,
                       env=dict(os.environ, CAP_SEEN=str(OUT / f"{script}.seen"), CAP_FROM=str(first)))
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
        list(pool.map(run, jobs))


if __name__ == "__main__":
    build()
    if "--seen" in sys.argv:    # (every stage's, from where it begins)
        sys.exit(seen([(f"stage{stage}", 1700 if stage == 1 else 2572, frames) for stage, frames in enumerate(LENGTHS, 1)]))
    OUT.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import translate
    places = {name: place for place, name in translate.load()[2].items()}
    (OUT / "shared_moves.txt").write_text("".join(f"{places[name]:06X} {name}\n" for name in SHARED_MOVES))
    for name, (_, _, _, routines, *_) in CAPTURES.items():
        if isinstance(routines, list):
            (OUT / f"{name}.txt").write_text("".join(f"{places[routine]:06X} {routine}\n" for routine in routines))
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
        for done in pool.map(capture, [name for name in CAPTURES
                                       if not ARGUMENTS or any(part in name for part in ARGUMENTS)]):
            print(f"{done}.cap: {(OUT / f'{done}.cap').stat().st_size >> 20} MB")
