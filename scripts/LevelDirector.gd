class_name LevelDirector
extends RefCounted
## Decides what kind of board each level is, on top of GameData's Easy/Normal/Hard rhythm:
##   giant  - level 10, then x5 levels (15, 25, 35 ...): one or more huge spiral arrows
##            (ArrowPatterns); on 35, 55, 75 ... the whole board is a giant arrow, too.
##            Huge arrows eat the board, leaving few arrows, so they are a "wow" on the
##            easy breathers (odd levels), never the hard beats.
##   dense  - x6 and x0 levels (16, 20, 26, 30 ...): a packed board with no gaps - lots of
##            arrows, so the Hard / Super Hard beats are big puzzles.
##   normal - the rest, built as before.


static func plan_for(level: int) -> String:
	if LevelPlan.has(level):
		return "dense" if LevelPlan.kind(level) == "boss" else "normal"
	if level == 10 or (level >= 15 and level % 10 == 5):
		return "giant"
	if level >= 16 and (level % 10 == 6 or level % 10 == 0):
		return "dense"
	return "normal"


## Giant levels where the board itself is shaped like a big arrow.
static func giant_board(level: int) -> bool:
	return plan_for(level) == "giant" and level >= 30 and (level / 10) % 2 == 1


## Spirals for a giant level: [count, radius, longest length]. Level 10 gets a small taste.
static func spirals_for(level: int, cols: int, d: float) -> Vector3i:
	if level < 20:
		return Vector3i(1, 3, 40)
	if giant_board(level):
		return Vector3i(1, 3, 45)  # inside the big arrow's shaft
	if cols >= 16 and d >= 0.6:
		return Vector3i(2, 3, 45)
	return Vector3i(1, 4, 60)
