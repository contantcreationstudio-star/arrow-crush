class_name LevelPlan
extends RefCounted
## Hand-planned levels: the one challenge each of them is about. Comes from
## ArrowCrush_Level_Plan.xlsx through tools/build_levels.py. A level that is not in the plan
## gets its challenge by number (LevelGenerator). What the arrows draw: LevelArt.

const ENABLED := true   # false = every level exactly as before the plan
const PATH := "res://data/level_plan.txt"

static var _plan := _load()


static func _load() -> Dictionary:
	if not ENABLED or not FileAccess.file_exists(PATH):
		return {}
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(PATH))
	return data if data is Dictionary else {}


static func has(level: int) -> bool:
	return _plan.has(str(level))


static func kind(level: int) -> String:
	return str(_plan[str(level)].kind) if has(level) else ""


## Only the level's own challenge is on the board. Nothing moves or crushes on its own here
## (no creep, no magnet - see LevelGenerator): with them a level could solve itself in two
## taps, and the player never felt they had worked anything out.
static func features(level: int) -> Dictionary:
	var f := _pieces(level)
	f.creep = 0
	return f


static func _pieces(level: int) -> Dictionary:
	var more := int(level / 10.0)
	match kind(level):
		"balloons": return {"balloons": 3 + more, "balloon_layers": 1}
		"crates": return {"crates": 3 + more, "crate_layers": 1}
		"targets": return {"targets": 2 + int(level >= 15)}
		"ice": return {"ice": 2 + more, "ice_layers": 1}
		"golden": return {"golden": 1}
		"boss": return {"golden": 1, "crates": 3 + more, "crate_layers": 1}
	return {}


## A limit only where it is the challenge: "few moves", "clock", the boss - and Hard levels
## (even ones after 10) count moves, or they would not be hard.
static func goal(level: int) -> LevelGenerator.Goal:
	match kind(level):
		"moves": return LevelGenerator.Goal.MOVES
		"clock": return LevelGenerator.Goal.TIME
		"boss": return LevelGenerator.Goal.BOTH
	return LevelGenerator.Goal.MOVES if level > 10 and level % 2 == 0 else LevelGenerator.Goal.FREE
