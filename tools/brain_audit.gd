extends SceneTree
## PC tool (Brain Engine, step 1): plays every level with bot players and reports how much
## thinking each level really needs. Read-only: saves nothing but the report.
##   Godot --headless --path . --script res://tools/brain_audit.gd [-- from to runs strong]
## "strong" builds the levels a strong player gets (deep Hard levels, GameData.style_for).
## Writes build/brain_audit.csv.
##
## Bots: BrainBots' tapper (random taps that do not bump) and planner, plus the old greedy
## crush estimate. A level needs a brain when the tapper mostly loses but the planner wins;
## planner_win must be 1 on every level (the goal is always reachable).
## Deep levels: crushfirst_win (the best of many crush-first games reaches the goal) should be
## 0 - only the deep planner, which looks ahead, may win.

func _init() -> void:
	var args := OS.get_cmdline_user_args()
	var from := int(args[0]) if args.size() > 0 else 1
	var to := int(args[1]) if args.size() > 1 else 100
	var runs := int(args[2]) if args.size() > 2 else 60
	var style := {"deep": true} if args.size() > 3 and args[3] == "strong" else {}
	var deep_n := 0
	var deep_cf := 0
	var deep_pl := 0
	var gd: Node = load("res://scripts/GameData.gd").new()
	var csv := FileAccess.open("res://build/brain_audit.csv", FileAccess.WRITE)
	csv.store_line("level,tier,difficulty,arrows,goal_crush,crush_max,planner_best,moves,tapper_win,greedy_win,planner_win,deep,crushfirst_win,plan,taps,clock")
	var by_tier := {}
	var gen_ms := 0
	var gen_sum := 0
	for lv in range(from, to + 1):
		var d: float = gd.base_difficulty(lv)
		var t0 := Time.get_ticks_msec()
		var data := LevelGenerator.generate(lv, d, style, LevelGenerator.features_for(lv))
		gen_ms = maxi(gen_ms, Time.get_ticks_msec() - t0)
		gen_sum += Time.get_ticks_msec() - t0
		var r := measure(lv, data, gd, runs)
		var tier: int = gd.level_tier(lv)
		var taps: int = int(data.brain.best[1]) + int(data.hits)
		var clock: float = data.clock if LevelGenerator.goal_for(lv) != LevelGenerator.Goal.MOVES else 0.0
		csv.store_line("%d,%d,%.2f,%d,%d,%d,%d,%d,%.2f,%d,%d,%d,%d,%s,%d,%.0f" % [lv, tier, d, data.arrows.size(), r.goal,
			r.crush_max, r.planner_best, r.moves, r.tapper, int(r.greedy), int(r.planner), int(data.deep), int(r.crushfirst),
			data.plan, taps, clock])
		if data.deep:
			deep_n += 1
			deep_cf += int(r.crushfirst)
			deep_pl += int(r.planner)
		if not by_tier.has(tier):
			by_tier[tier] = {"n": 0, "tapper": 0.0, "greedy": 0, "planner": 0, "easy": 0, "arrows": 0, "min_arrows": 999,
				"spare": 0, "spare_n": 0, "spt": 0.0, "spt_n": 0}
		var s: Dictionary = by_tier[tier]
		s.n += 1
		s.tapper += r.tapper
		s.greedy += int(r.greedy)
		s.planner += int(r.planner)
		s.easy += int(r.tapper >= 0.5)
		s.arrows += data.arrows.size()
		s.min_arrows = mini(s.min_arrows, data.arrows.size())
		if int(data.moves) > 0:
			s.spare += int(data.moves) - taps
			s.spare_n += 1
		if clock > 0.0:
			s.spt += clock / maxf(1.0, taps)
			s.spt_n += 1
	csv.close()
	for t: int in [0, 1, 2, 3]:
		if not by_tier.has(t):
			continue
		var s: Dictionary = by_tier[t]
		print("%-10s %3d levels | tapper wins %3d%% | greedy wins %3d%% | planner wins %3d%% | no-brain levels (tapper >= 50%%) %d" % [
			LevelGenerator.TIER_NAMES[t], s.n, roundi(100.0 * s.tapper / s.n), roundi(100.0 * s.greedy / s.n),
			roundi(100.0 * s.planner / s.n), s.easy])
		print("           arrows avg %d (min %d) | spare moves avg %.1f | clock %.1f s per needed tap" % [s.arrows / s.n,
			s.min_arrows, float(s.spare) / maxi(1, s.spare_n), s.spt / maxi(1, s.spt_n)])
	print("deep levels %d | crush-first player wins %d | deep planner wins %d" % [deep_n, deep_cf, deep_pl])
	print("level build time: avg %d ms, slowest %d ms" % [gen_sum / maxi(1, to - from + 1), gen_ms])
	quit()


## Plays one level's final board with fresh bot runs (another seed than the generator's,
## so the check is honest) under the goal and moves the generator chose.
static func measure(lv: int, data: Dictionary, gd: Node, runs: int) -> Dictionary:
	var colors := LevelGenerator._crush_colors(data.colors, data.get("links", []), data.get("ice", {}))
	var ev := BrainBots.evaluate(data.arrows, colors, data.cols, data.rows, data.get("mirrors", {}),
		data.get("prisms", []), lv * 31337 + 1, runs, maxi(20, runs / 2))
	var goal: int = data.crush_goal
	var moves: int = data.moves if int(data.moves) > 0 else 1 << 30
	var greedy := LevelGenerator.estimate_crushes(data.arrows, colors, data.cols, data.rows,
		data.get("mirrors", {}), data.get("prisms", []))
	var top: Array = ev.top
	var planner: bool = ev.best[0] >= goal and ev.best[1] <= moves
	var best: int = ev.best[0]
	if data.deep:
		var line := BrainBots.deep_search(BrainBots.pack(data.arrows, colors, data.cols, data.rows,
			data.get("mirrors", {}), data.get("prisms", [])), BrainBots.DEEP_WIDTH, lv * 7 + 3)
		planner = line.crushed >= goal and line.taps <= moves
		best = line.crushed
	return {"goal": goal, "crush_max": data.crush_max, "moves": mini(moves, 9999),
		"tapper": BrainBots.tapper_rate(ev, goal, moves), "greedy": greedy >= goal,
		"planner": planner, "planner_best": best,
		"crushfirst": top[0] >= goal and top[1] <= moves}
