extends SceneTree
## PC tool: builds picture levels, scores how they play (bots, tools/brain_audit.gd) and, where
## the first build is too easy, too hard, thin or slow, looks for a better one (LevelArt.tweak).
##   Godot --headless --path . --script res://tools/tune_levels.gd -- <from> <to> <step> <seconds>
## Prints "T,level,tweak,score,first score,arrows,goal,taps,tapper,planner,ms,fill"; collect the tweaks > 0 into
## data/level_tweaks.txt as {"level": tweak}.

const TRIES := 10

func _init() -> void:
	go.call_deferred()


func go() -> void:
	await process_frame
	var audit = load("res://tools/brain_audit.gd")
	var gd: Node = load("res://scripts/GameData.gd").new()
	var a := OS.get_cmdline_user_args()
	var t0 := Time.get_ticks_msec()
	var lv := int(a[0])
	while lv <= int(a[1]) and Time.get_ticks_msec() - t0 < int(a[3]) * 1000:
		var best := []
		var first := 0.0
		for k in TRIES:
			LevelArt._tweaks[str(lv)] = k
			var r := score(audit, gd, lv)
			if k == 0:
				first = r[0]
			if best.is_empty() or r[0] < best[1] - 0.01:
				best = [k] + r
			if best[1] <= 0.0:
				break
		print("T,%d,%d,%.2f,%.2f,%d,%d,%d,%.2f,%d,%d,%.2f" % [lv, best[0], best[1], first, best[2], best[3], best[4], best[5],
			best[6], best[7], best[8]])
		lv += int(a[2])
	print("NEXT ", lv)
	quit()


## 0 = plays as its tier should; every flaw adds to it.
func score(audit: Variant, gd: Node, lv: int) -> Array:
	var d: float = gd.base_difficulty(lv)
	var t := Time.get_ticks_msec()
	var x := LevelGenerator.generate(lv, d, {}, LevelGenerator.features_for(lv))
	t = Time.get_ticks_msec() - t
	var r: Dictionary = audit.measure(lv, x, gd, 40)
	var cells := 0
	for q: Array in x.arrows:
		cells += q.size()
	var fill: float = float(cells + x.crates.size() + x.balloons.size()) / x.mask.size()
	var target := BrainBots.target_rate(d)
	var bad: float = maxf(0.0, r.tapper - target - 0.15) * 5.0 + maxf(0.0, 0.86 - fill) * 10.0
	if not r.planner:
		bad += 3.0  # the goal must always be in reach
	var least: int = [5, 6, 8, 10][gd.level_tier(lv)]
	bad += maxf(0.0, least - int(x.crush_goal)) * 0.4
	bad += maxf(0.0, x.brain.best[1] - 55.0) * 0.05  # endless levels tire
	bad += maxf(0.0, t - 900.0) / 600.0
	return [bad, x.arrows.size(), x.crush_goal, x.brain.best[1], r.tapper, int(r.planner), t, fill]
