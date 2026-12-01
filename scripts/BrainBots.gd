class_name BrainBots
extends RefCounted
## Brain Engine: bot players that measure how much thinking a board really needs, so a
## level's goal can be set from play instead of from its size or number.
##
##   tapper  - taps any arrow that will not bump, at random: a player who does not think.
##   planner - smart rollouts (biggest crush first, else the escape that opens a crush,
##             now and then a random tap to explore other orders); the best line is kept.
##
## The level's crush goal and move limit come from the planner's best line, so a goal is
## always reachable. The goal is then raised until the tapper wins only as often as the
## level's difficulty allows (target_rate). A board whose crushes happen no matter the
## order cannot get there; LevelGenerator then tries other colourings and keeps the one
## where order matters most.
##
## Rules as LevelGenerator's simulator: escape, same-colour crush + domino chains, prisms,
## golden, mirrors; links and frozen arrows never crush (pass _crush_colors). Creep and
## magnet are left out - they only add crushes, so the phone is never harder than this.

const TAPPER_RUNS := 32
const PLANNER_RUNS := 24


## How often a non-thinking tapper may still win, by difficulty (0..1):
## Easy ~80%, Normal ~50%, Hard ~20%, Super Hard ~6%.
static func target_rate(d: float) -> float:
	const PTS := [[0.0, 0.85], [0.25, 0.6], [0.5, 0.25], [0.75, 0.08], [1.0, 0.03]]
	for k in range(1, PTS.size()):
		if d <= PTS[k][0]:
			var t: float = (d - PTS[k - 1][0]) / (PTS[k][0] - PTS[k - 1][0])
			return lerpf(PTS[k - 1][1], PTS[k][1], t)
	return 0.03


## Spare moves on top of the planner's line: about +30% on easy boards, 1 on the hardest.
static func move_slack(taps: int, d: float) -> int:
	return 1 + roundi(taps * 0.35 * pow(1.0 - clampf(d, 0.0, 1.0), 2.0))


## Plays the board with both bots. Returns {best: [crushed, taps] - a line a careful player
## finds regularly (reached by the top quarter of planner runs, not one lucky run),
## top: the single best planner line, tapper: Array of [crushed, taps] per run}.
static func evaluate(arrows: Array, colors: Array, cols: int, rows: int, mirrors: Dictionary,
		prisms: Array, seed: int, tapper_runs: int = TAPPER_RUNS, planner_runs: int = PLANNER_RUNS) -> Dictionary:
	var ctx := pack(arrows, colors, cols, rows, mirrors, prisms)
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	var plans: Array = []
	for k in planner_runs:
		plans.append(play(ctx, "planner_pure" if k == 0 else "planner", rng))
	# Most crushes first; same crushes, fewer taps first.
	plans.sort_custom(func(x: Array, y: Array) -> bool: return x[0] > y[0] or (x[0] == y[0] and x[1] < y[1]))
	var steady: int = plans[mini(plans.size() - 1, planner_runs / 4)][0]
	var taps := 1 << 30
	for p: Array in plans:
		if p[0] >= steady:
			taps = mini(taps, p[1])
	var tapper: Array = []
	for k in tapper_runs:
		tapper.append(play(ctx, "tapper", rng))
	return {"best": [steady, taps], "top": plans[0], "tapper": tapper}


## Share of tapper runs that reach `goal` crushes within `moves` taps.
static func tapper_rate(ev: Dictionary, goal: int, moves: int) -> float:
	var runs: Array = ev.tapper
	if runs.is_empty():
		return 0.0
	var wins := 0
	for r: Array in runs:
		if r[0] >= goal and r[1] <= moves:
			wins += 1
	return float(wins) / runs.size()


## The lowest crush goal (from `floor_goal` up to the planner's best) at which the tapper
## wins no more than `target` of the time. The planner's best when even that is too easy.
static func goal_for_rate(ev: Dictionary, moves: int, target: float, floor_goal: int) -> int:
	var top: int = ev.best[0]
	for g in range(mini(floor_goal, top), top + 1):
		if tapper_rate(ev, g, moves) <= target:
			return g
	return top


## One full game by a bot on a packed board (see pack). Returns [crushed, taps].
## Every arrow's tap result is kept and only redone for arrows a tap can affect.
static func play(ctx: Dictionary, bot: String, rng: RandomNumberGenerator) -> Array:
	var n: int = ctx.n
	var watch := _watch(ctx)
	var occ: PackedInt32Array = ctx.occ.duplicate()
	var res: Array = []
	for i in n:
		res.append(_ptap(ctx, occ, i))
	var crushed := 0
	var taps := 0
	while true:
		var options: Array = []
		var crush_best: Array = []
		for r in res:
			if r == null or (r as Array).is_empty():
				continue
			options.append(r)
			if (r as Array).size() >= 2 and (r as Array).size() > crush_best.size():
				crush_best = r
		if options.is_empty():
			break
		var pick: Array
		if bot == "tapper":
			pick = options[rng.randi() % options.size()]
		elif not crush_best.is_empty() and (bot == "planner_pure" or rng.randf() < 0.85):
			pick = crush_best
		elif bot == "planner_pure" or rng.randf() < 0.6:
			pick = _opener(ctx, options, res, occ)
		else:
			pick = options[rng.randi() % options.size()]
		taps += 1
		if pick.size() >= 2:
			crushed += pick.size()
		_apply(ctx, watch, occ, res, pick)
	return [crushed, taps]


## Removes the arrows of one tap and redoes the tap results it can change.
static func _apply(ctx: Dictionary, watch: Dictionary, occ: PackedInt32Array, res: Array, pick: Array) -> void:
	var gone := {}
	var redo := {}
	for j: int in pick:
		res[j] = null
		gone[j] = true
		for id in ctx.cells[j]:
			occ[id] = -1
			for w: int in watch.get(id, []):
				redo[w] = true
	for k in res.size():
		var r = res[k]
		if r == null or redo.has(k):
			continue
		for m: int in r:
			if gone.has(m) or redo.has(m):
				redo[k] = true
				break
	for k: int in redo:
		if res[k] != null:
			res[k] = _ptap(ctx, occ, k)


## cell -> arrows whose lane runs through it (built once per board).
static func _watch(ctx: Dictionary) -> Dictionary:
	if ctx.has("watch"):
		return ctx.watch
	var watch := {}
	for i in ctx.n:
		for id in ctx.lanes[i]:
			if not watch.has(id):
				watch[id] = []
			watch[id].append(i)
	ctx.watch = watch
	return watch


## Of the escapes on offer, the one whose leaving lets the most arrows crush.
static func _opener(ctx: Dictionary, options: Array, res: Array, occ: PackedInt32Array) -> Array:
	var pick: Array = options[0]
	var most := -1
	for o: Array in options:
		if o.size() != 1:
			continue
		var f: int = o[0]
		var opens := 0
		for j in res.size():
			if res[j] == null or j == f or _phit(ctx, occ, j, []) != f:
				continue
			var nxt := _phit(ctx, occ, j, [f])
			if nxt >= 0 and _pcrush(ctx, j, nxt):
				opens += 1
		if opens > most:
			most = opens
			pick = o
	return pick


# --- Deep planner (beam search) ---------------------------------------------------------------
# The crush-first player always takes the biggest crush on offer. On a "deep" board that
# loses: the best line holds a crush back, or first flies out the arrow that lines up a
# longer domino. The deep planner looks ahead by keeping the `width` most promising game
# states at every tap (beam search) instead of one. Packed arrays keep it quick on phones.

const DEEP_WIDTH := 8


## Beam width for a board: 8 game states on normal boards, fewer on huge ones (60+ arrows)
## so a level still builds quickly on a phone.
static func deep_width(arrows: int) -> int:
	return clampi(roundi(300.0 / maxf(1.0, arrows)), 4, DEEP_WIDTH)


## Board in packed form for the deep planner (and the in-game deep hint).
static func pack(arrows: Array, colors: Array, cols: int, rows: int, mirrors: Dictionary, prisms: Array) -> Dictionary:
	var n := arrows.size()
	var cells: Array[PackedInt32Array] = []
	var lanes: Array[PackedInt32Array] = []
	for a: Array in arrows:
		var ids := PackedInt32Array()
		for c: Vector2i in a:
			ids.append(c.y * cols + c.x)
		cells.append(ids)
		var lane := PackedInt32Array()
		for c: Vector2i in LevelGenerator.trace(a[-1], a[-1] - a[-2], mirrors, cols, rows).cells:
			if c.x >= 0 and c.y >= 0 and c.x < cols and c.y < rows:
				lane.append(c.y * cols + c.x)
		lanes.append(lane)
	var col := PackedInt32Array()
	for i in n:
		col.append(int(colors[i]))
	var pr := PackedByteArray()
	pr.resize(n)
	for i: int in prisms:
		pr[i] = 1
	var occ := PackedInt32Array()
	occ.resize(cols * rows)
	occ.fill(-1)
	for i in n:
		for id in cells[i]:
			occ[id] = i
	return {"n": n, "cells": cells, "lanes": lanes, "colors": col, "prism": pr, "occ": occ}


## Best line the deep planner finds: {crushed, taps, line: arrow indices in tap order}.
## Each state keeps every arrow's tap result; after a tap only the arrows it can affect are
## worked out again (their lane crosses a freed cell, or their result ran through one).
static func deep_search(ctx: Dictionary, width: int = DEEP_WIDTH, seed: int = 1) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed
	var n: int = ctx.n
	var watch := _watch(ctx)
	var occ0: PackedInt32Array = ctx.occ
	var res0: Array = []
	for i in n:
		res0.append(_ptap(ctx, occ0, i))
	var beam: Array = [{"occ": occ0, "res": res0, "left": n, "crushed": 0, "taps": 0, "line": []}]
	var best := {"crushed": -1, "taps": 1 << 30, "line": []}
	while not beam.is_empty():
		var children: Array = []
		var seen := {}
		for st: Dictionary in beam:
			var res: Array = st.res
			var any := false
			for i in n:
				var o = res[i]
				if o == null or (o as Array).is_empty():
					continue
				any = true
				var pick: Array = o
				var occ: PackedInt32Array = st.occ.duplicate()
				var freed: Array = []
				for j: int in pick:
					for id in ctx.cells[j]:
						occ[id] = -1
						freed.append(id)
				var got: int = st.crushed + (pick.size() if pick.size() >= 2 else 0)
				var key := hash(occ)
				if seen.has(key) and seen[key] >= got:
					continue
				seen[key] = got
				var cres: Array = res.duplicate()
				var gone := {}
				for j: int in pick:
					cres[j] = null
					gone[j] = true
				var redo := {}
				for id in freed:
					for w: int in watch.get(id, []):
						if cres[w] != null:
							redo[w] = true
				for k in n:
					var r = cres[k]
					if r == null or redo.has(k):
						continue
					for m: int in r:
						if gone.has(m) or redo.has(m):
							redo[k] = true
							break
				for k: int in redo:
					cres[k] = _ptap(ctx, occ, k)
				# Promise: crushes banked + crushes on offer now (a crush held back still counts).
				var offer := 0
				for r in cres:
					if r != null and (r as Array).size() >= 2:
						offer += (r as Array).size()
				var line: Array = st.line.duplicate()
				line.append(i)
				children.append({"occ": occ, "res": cres, "left": st.left - pick.size(), "crushed": got,
					"taps": st.taps + 1, "line": line,
					"score": got + 0.5 * offer - 0.15 * (st.taps + 1) + rng.randf() * 0.05})
			if not any:
				if st.crushed > best.crushed or (st.crushed == best.crushed and st.taps < best.taps):
					best = {"crushed": st.crushed, "taps": st.taps, "line": st.line}
		children.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return x.score > y.score)
		beam = children.slice(0, width)
	return best


## Every tap that does not bump, as the arrows it removes.
static func _poptions(ctx: Dictionary, occ: PackedInt32Array, alive: PackedByteArray) -> Array:
	var out: Array = []
	for i in alive.size():
		if alive[i] == 0:
			continue
		var r := _ptap(ctx, occ, i)
		if not r.is_empty():
			out.append(r)
	return out


static func _ptap(ctx: Dictionary, occ: PackedInt32Array, i: int) -> Array:
	var hit := _phit(ctx, occ, i, [])
	if hit == -1:
		return [i]
	if hit == -2 or not _pcrush(ctx, i, hit):
		return []
	var removed := [i, hit]
	var cur := hit
	while true:
		var nxt := _phit(ctx, occ, cur, removed)
		if nxt < 0 or not _pcrush(ctx, cur, nxt):
			break
		removed.append(nxt)
		cur = nxt
	return removed


static func _phit(ctx: Dictionary, occ: PackedInt32Array, i: int, gone: Array) -> int:
	for id in ctx.lanes[i]:
		var o := occ[id]
		if o >= 0 and not gone.has(o):
			return -2 if o == i else o
	return -1


static func _pcrush(ctx: Dictionary, a: int, b: int) -> bool:
	var ca: int = ctx.colors[a]
	var cb: int = ctx.colors[b]
	if ca == LevelGenerator.GOLD or cb == LevelGenerator.GOLD:
		return false
	return ca == cb or ctx.prism[b] == 1
