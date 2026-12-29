class_name LevelArt
extends RefCounted
## The picture every level is made of: 700 levels, 700 different pictures, none used twice.
## The board has the picture's own shape; its arrows stay inside one part of it (ear, wheel,
## leaf...) and wear that part's colour, so the arrows themselves draw the picture. Nothing
## is ever drawn behind them. Data: tools/level_pictures/make_data.py -> data/level_art.txt
## (1-500: pictures from Microsoft Fluent Emoji, MIT; 501-700: our own drawings and Google's
## Noto Emoji, Apache 2.0 - licences in data/).

const PATH := "res://data/level_art.txt"
const TWEAKS := "res://data/level_tweaks.txt"
## Share of arrows that dodge an easy same-colour chain: on the easiest / from Hard levels on.
const CHAIN_BREAK := Vector2(0.15, 0.72)
const EYE := Color("#26203f")

static var _all := _load(PATH)
static var _tweaks := _load(TWEAKS)


static func _load(path: String) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	return data if data is Dictionary else {}


static func has(level: int) -> bool:
	return _all.has(str(level))


## What the arrows of this level draw ("" = no picture).
static func title(level: int) -> String:
	return str(_all[str(level)].n) if has(level) else ""


## {cols, rows, zone: {cell: part}, tones: [[arrow colour index light -> dark] per part]}
static func board(level: int) -> Dictionary:
	var r: Dictionary = _all[str(level)]
	var cells: String = r.g
	var w := int(r.w)
	var zone := {}
	for i in cells.length():
		if cells[i] != ".":
			zone[Vector2i(i % w, i / w)] = int(cells[i])
	var tones: Array = []
	for s: Array in r.s:
		var t: Array[int] = []
		for i: float in s:
			t.append(int(i))
		tones.append(t)
	return {"level": level, "cols": w, "rows": int(r.h), "zone": zone, "tones": tones}


## Arrow colours of the level (up to 6).
static func palette(level: int) -> Array[Color]:
	return _colors(_all[str(level)].p)


## The picture as it is painted when its arrows leave: {cell: colour}.
static func paint(level: int) -> Dictionary:
	var r: Dictionary = _all[str(level)]
	var cs := _colors(r.c)
	var out := board(level).zone as Dictionary
	for c: Vector2i in out:
		out[c] = cs[out[c]]
	return out


static func _colors(list: Array) -> Array[Color]:
	var out: Array[Color] = []
	for hex: String in list:
		out.append(Color(hex))
	return out


## 0, or the number of another build of this level that plays better than the first one
## (found on the PC by tools/tune_levels.gd, so the phone never has to search).
static func tweak(level: int) -> int:
	return int(_tweaks.get(str(level), 0))


## Eyes, seeds: Vector3(x, y, radius) in cells.
static func eyes(level: int) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for e: Array in _all[str(level)].e:
		out.append(Vector3(e[0], e[1], e[2]))
	return out


## Draws the eyes on `ci`; `cell` = size of one cell, `off` = the board's top-left corner,
## `ring` = a light rim, so the dark eyes show on a dark board.
static func draw_eyes(ci: CanvasItem, list: Array[Vector3], cell: float, off := Vector2.ZERO, ring := false) -> void:
	for e in list:
		var at := off + Vector2(e.x, e.y) * cell
		var r := e.z * cell * 0.92
		if ring:
			ci.draw_circle(at, r * 1.14, Color("#e2e0f5"), true, -1.0, true)
		ci.draw_circle(at, r, EYE, true, -1.0, true)
		ci.draw_circle(at + Vector2(-0.3, -0.34) * r, r * 0.33, Color.WHITE, true, -1.0, true)


## White silhouette with smooth edges (the curtain's title picture).
static func silhouette(level: int) -> Texture2D:
	var r: Dictionary = _all[str(level)]
	var w := int(r.w)
	var h := int(r.h)
	var cells: String = r.g
	var img := Image.create_empty(w + 2, h + 2, false, Image.FORMAT_RGBA8)
	img.fill(Color(1, 1, 1, 0))
	for i in cells.length():
		if cells[i] != ".":
			img.set_pixel(i % w + 1, i / w + 1, Color.WHITE)
	var k := 128.0 / maxf(img.get_width(), img.get_height())
	img.resize(maxi(1, roundi(img.get_width() * k)), maxi(1, roundi(img.get_height() * k)), Image.INTERPOLATE_CUBIC)
	for y in img.get_height():
		for x in img.get_width():
			img.set_pixel(x, y, Color(1, 1, 1, clampf((img.get_pixel(x, y).a - 0.35) / 0.3, 0.0, 1.0)))
	return ImageTexture.create_from_image(img)


static var _thumbs := {}   # level -> Texture2D


## The finished picture as a small sticker (map tiles, Home): its tiles with thin seams
## and a white edge. Kept once made.
static func thumb(level: int) -> Texture2D:
	if _thumbs.has(level):
		return _thumbs[level]
	var r: Dictionary = _all[str(level)]
	var w := int(r.w)
	var cells: String = r.g
	var cs := _colors(r.c)
	var k := clampi(roundi(150.0 / maxf(w, r.h)), 4, 12)   # px per picture cell
	var img := Image.create_empty(w * k + 8, int(r.h) * k + 8, false, Image.FORMAT_RGBA8)
	for i in cells.length():
		if cells[i] != ".":
			img.fill_rect(Rect2i(i % w * k, i / w * k, k + 8, k + 8), Color.WHITE)
	for i in cells.length():
		if cells[i] != ".":
			var at := Vector2i(i % w * k + 4, i / w * k + 4)
			var col := cs[int(cells[i])]
			img.fill_rect(Rect2i(at, Vector2i(k, k)), col.darkened(0.1))
			img.fill_rect(Rect2i(at, Vector2i(k - 1, k - 1)), col)
	for e in eyes(level):
		var mid := Vector2(e.x, e.y) * k + Vector2(4, 4)
		var rad := e.z * k * 0.92
		for y in range(int(mid.y - rad), int(mid.y + rad) + 1):
			for x in range(int(mid.x - rad), int(mid.x + rad) + 1):
				var p := Vector2(x + 0.5, y + 0.5)
				if p.distance_to(mid) <= rad and Rect2i(Vector2i.ZERO, img.get_size()).has_point(Vector2i(x, y)):
					img.set_pixel(x, y, Color.WHITE if p.distance_to(mid - Vector2(0.3, 0.34) * rad) < rad * 0.36 else EYE)
	img.generate_mipmaps()
	_thumbs[level] = ImageTexture.create_from_image(img)
	return _thumbs[level]


# --- Building the arrows --------------------------------------------------------------------

## Tiles the picture with arrows that never cross from one part into another.
static func tiles(zone: Dictionary, parts: int, len_range: Vector2i, rng: RandomNumberGenerator) -> Array:
	var out: Array = []
	# The outline first, cut where one part ends and the next begins.
	var seg := Vector2i(clampi(len_range.x + 3, 5, 9), clampi(len_range.y, 8, 18))
	for a: Array in LevelGenerator._contour_arrows(zone, 1, seg, rng):
		var part: Array[Vector2i] = []
		for c: Vector2i in a:
			if not part.is_empty() and zone[part[-1]] != zone[c]:
				if part.size() >= 2:
					out.append(part)
				part = []
			part.append(c)
		if part.size() >= 2:
			out.append(part)
	for z in parts:
		out = LevelGenerator._tile(_only(zone, zone, z), len_range, rng, 0.25, out)
	return out


## Fills the gaps dropped arrows left, each with its own part's arrows, as long as the
## board stays solvable.
static func refill(arrows: Array, zone: Dictionary, parts: int, cols: int, rows: int, mirrors: Dictionary,
		rng: RandomNumberGenerator) -> void:
	for again in 6:
		var gaps := {}
		for c: Vector2i in zone:
			if not mirrors.has(c):
				gaps[c] = true
		for a: Array in arrows:
			for c: Vector2i in a:
				gaps.erase(c)
		if gaps.size() < 2:
			return
		var added := false
		for z in parts:
			for a: Array in LevelGenerator._tile(_only(gaps, zone, z), Vector2i(2, 5 if again < 3 else 2), rng):
				for flip in 2:
					arrows.append(a)
					if LevelGenerator._solvable(arrows, cols, rows, mirrors):
						added = true
						break
					arrows.pop_back()
					a.reverse()
		if not added and again >= 3:
			return


static func _only(cells: Dictionary, zone: Dictionary, part: int) -> Dictionary:
	var out := {}
	for c: Vector2i in cells:
		if zone[c] == part:
			out[c] = true
	return out


## Every arrow wears its part's colour: the darkest tone along the part's edge, lighter ones
## inside. That alone would hand out long same-colour chains, so the harder the level (`d`),
## the more arrows take another tone of their part instead, one the arrows in their lane do
## not have. `variant` gives the level builder other colourings to choose from. Returns the
## tones each arrow may have.
static func color(arrows: Array, colors: Array[int], art: Dictionary, mirrors: Dictionary, rng: RandomNumberGenerator,
		d: float, variant: int) -> Array:
	var zone: Dictionary = art.zone
	var owner := {}
	var allowed: Array = []
	for i in arrows.size():
		for c: Vector2i in arrows[i]:
			owner[c] = i
		var part: int = zone[arrows[i][0]]
		var t: Array[int] = art.tones[part]
		allowed.append(t)
		var rim := 0
		for c: Vector2i in arrows[i]:
			for dir: Vector2i in LevelGenerator.DIRS:
				if zone.get(c + dir, -1) != part:
					rim += 1
					break
		var k := t.size() - 1
		if rim * 2 < arrows[i].size():
			k = 0 if t.size() < 3 else rng.randi_range(0, 1)
		colors[i] = t[k]
	# Who meets whom: the first arrow in a lane counts most, later ones may become the first.
	var meets: Array = []
	for i in arrows.size():
		meets.append({})
	for i in arrows.size():
		var a: Array = arrows[i]
		var weight := 3.0
		for c: Vector2i in LevelGenerator.trace(a[-1], a[-1] - a[-2], mirrors, art.cols, art.rows).cells:
			var j: int = owner.get(c, i)
			if j == i or meets[i].has(j):
				continue
			meets[i][j] = weight
			meets[j][i] = maxf(weight, meets[j].get(i, 0.0))
			weight = 1.0
	# Other builds also try fewer and more chains.
	var shift: float = [0.0, -0.2, 0.2, -0.35, 0.35][tweak(int(art.level)) % 5]
	var mix := shift + clampf(CHAIN_BREAK.x + (CHAIN_BREAK.y - CHAIN_BREAK.x) * d / 0.6, 0.0, 1.0) - 0.08 * variant
	for i in arrows.size():
		var t: Array[int] = allowed[i]
		if t.size() < 2 or rng.randf() > mix:
			continue
		var best := INF
		var pick := colors[i]
		for k in t:
			var clash := 0.0 if k == colors[i] else 0.6  # the tidy tone wins a tie
			for j: int in meets[i]:
				if colors[j] == k:
					clash += meets[i][j]
			if clash < best:
				best = clash
				pick = k
		colors[i] = pick
	return allowed
