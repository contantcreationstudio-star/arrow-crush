class_name WorldCard
extends Button
## Home's way into the level map: a card in the colours of the player's world, its prop
## peeking over the top edge, how far the world is, and a little trail - the pictures just
## finished, the level to play now and the next ones still locked.

const TITLE_FONT := preload("res://theme/fonts/LuckiestGuy-Regular.ttf")
const LOCK := preload("res://icons/ic_lock.svg")
const MAP := preload("res://icons/ic_map.svg")
const MASCOT := preload("res://icons/fx/mascot_happy.png")
const GOLD := Color("#fbbf24")
const GOLD_LIP := Color("#b45309")
const GOLD_TEXT := Color("#7c2d12")
const HEIGHT := 250.0
const NODES := 5
const NODE := 76.0
const TRAIL_Y := 146.0       # top of the dark strip with the trail
const TEXT_X := 168.0        # right of the prop


## `font` = Home's heavy text font, `width` = the card's width.
func setup(level: int, width: float, font: Font) -> WorldCard:
	var w := Worlds.of(level)
	var info: Dictionary = Worlds.LIST[w]
	var bottom: Color = info.bottom
	custom_minimum_size = Vector2(width, HEIGHT)
	size = custom_minimum_size
	pivot_offset = size * 0.5
	focus_mode = Control.FOCUS_NONE
	var box := GameSkin.box(bottom, bottom.darkened(0.4), 38, 10)
	box.shadow_size = 14
	for st in ["normal", "hover", "pressed", "focus"]:
		add_theme_stylebox_override(st, box)
	button_down.connect(func() -> void: create_tween().tween_property(self, "scale", Vector2.ONE * 0.97, 0.07))
	button_up.connect(func() -> void: create_tween().tween_property(self, "scale", Vector2.ONE, 0.18).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT))

	# Face: world gradient and soft light from the top left, clipped to the round corners.
	var face := _panel(self, Rect2(0, 0, width, HEIGHT - 10.0), bottom, 36)
	face.clip_children = CanvasItem.CLIP_CHILDREN_AND_DRAW
	var g := Gradient.new()
	g.set_color(0, info.top)
	g.set_color(1, bottom)
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.fill_from = Vector2(0.2, 0)
	gt.fill_to = Vector2(0.45, 1)
	var fill := _tex(face, gt, Rect2(Vector2.ZERO, face.size))
	fill.stretch_mode = TextureRect.STRETCH_SCALE
	var glow := Control.new()
	glow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	glow.draw.connect(func() -> void:
		for r in [150.0, 112.0, 76.0]:
			glow.draw_circle(Vector2(88, 70), r, Color(1, 1, 1, 0.1), true, -1.0, true))
	face.add_child(glow)
	_panel(face, Rect2(16, 8, width - 32.0, 26), Color(1, 1, 1, 0.2), 13)
	_panel(face, Rect2(14, TRAIL_Y, width - 28.0, HEIGHT - 10.0 - TRAIL_Y - 12.0), Color(bottom.darkened(0.55), 0.5), 28)

	# The world's prop, swaying a little.
	var prop := _tex(self, load("res://icons/fx/world_%02d.png" % (w + 1)), Rect2(10, -30, 156, 172))
	prop.pivot_offset = Vector2(78, 160)
	var sway := prop.create_tween().set_loops()
	sway.tween_property(prop, "rotation", 0.035, 1.6).set_trans(Tween.TRANS_SINE)
	sway.tween_property(prop, "rotation", -0.035, 1.6).set_trans(Tween.TRANS_SINE)

	var room := width - TEXT_X - 132.0   # up to the map button
	var tag := _text("WORLD %d" % (w + 1), 22, font)
	tag.position = Vector2(TEXT_X, 10)
	tag.modulate.a = 0.9
	var name_text := Worlds.name_of(w)
	var px := 44
	while px > 26 and TITLE_FONT.get_string_size(name_text, HORIZONTAL_ALIGNMENT_LEFT, -1, px).x > room:
		px -= 1
	var title := _text(name_text, px, TITLE_FONT)
	title.add_theme_color_override("font_outline_color", bottom.darkened(0.5))
	title.add_theme_constant_override("outline_size", 10)
	title.position = Vector2(TEXT_X, 45)

	# How far through this world (the newest world may be shorter).
	var first := Worlds.first_level(w)
	var total := clampi(GameData.MAX_LEVELS - first + 1, 1, Worlds.LEVELS_PER_WORLD)
	var done := clampi(GameData.unlocked_level - first, 0, total)
	var count := _text("%d/%d" % [done, total], 24, font)
	var count_w := 78.0
	count.position = Vector2(TEXT_X + room - count_w + 6.0, 95)
	var bar := Rect2(TEXT_X, 101, room - count_w - 6.0, 20)
	_panel(self, bar, Color(0, 0, 0, 0.28), 10)
	if done > 0:
		bar.size.x = maxf(20.0, bar.size.x * done / float(total))
		_panel(self, bar, GOLD, 10)
		_panel(self, Rect2(bar.position + Vector2(8, 4), Vector2(maxf(4.0, bar.size.x - 16.0), 5)), Color(1, 1, 1, 0.5), 3)

	# Map button (the whole card opens the map; this only says so).
	var key := _panel(self, Rect2(width - 116.0, 26, 96, 96), Color.WHITE, 30)
	key.add_theme_stylebox_override("panel", GameSkin.box(Color("#fff8e1"), Color("#e2b04a"), 30, 8))
	_tex(key, MAP, Rect2(13, 8, 70, 70))
	_trail(level, width, font)
	return self


func _trail(level: int, width: float, font: Font) -> void:
	var from := clampi(level - 2, 1, GameData.MAX_LEVELS - NODES + 1)
	var step := (width - 28.0 - 28.0 - NODE) / (NODES - 1)
	var y := TRAIL_Y + 41.0
	var dots := Control.new()
	dots.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dots.draw.connect(func() -> void:
		for i in NODES - 1:
			var gone := from + i < level
			for k in 4:
				var x := 28.0 + NODE + i * step + (step - NODE) * (k + 0.5) / 4.0
				dots.draw_circle(Vector2(x, y), 4.5 if gone else 3.5, GOLD if gone else Color(1, 1, 1, 0.45), true, -1.0, true))
	add_child(dots)
	for i in NODES:
		var n := from + i
		var now := n == level
		var at := Rect2(28.0 + i * step, y - NODE * 0.5, NODE, NODE)
		if now:
			at = at.grow(5.0)
		var tile := _panel(self, at, Color.WHITE, 22)
		if now:
			tile.add_theme_stylebox_override("panel", GameSkin.box(GOLD, GOLD_LIP, 24, 8))
			GameSkin.add_gloss(tile, 10)
			var num := _text(str(n), 38 if n < 100 else 32, TITLE_FONT, tile)
			num.add_theme_color_override("font_color", GOLD_TEXT)
			num.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			num.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			num.size = at.size - Vector2(0, 2)
			_tex(tile, MASCOT, Rect2(at.size.x - 30.0, -22, 46, 46))
			tile.pivot_offset = at.size * 0.5
			var pulse := tile.create_tween().set_loops()
			pulse.tween_property(tile, "scale", Vector2.ONE * 1.07, 0.6).set_trans(Tween.TRANS_SINE)
			pulse.tween_property(tile, "scale", Vector2.ONE, 0.6).set_trans(Tween.TRANS_SINE)
		elif n < level:
			tile.add_theme_stylebox_override("panel", GameSkin.box(Color("#fffdf5"), Color("#d8cbe8"), 22, 6))
			if LevelArt.has(n):
				_tex(tile, LevelArt.thumb(n), Rect2(9, 6, NODE - 18.0, NODE - 18.0))
		else:
			tile.add_theme_stylebox_override("panel", GameSkin.box(Color(1, 1, 1, 0.24), Color(0, 0, 0, 0.18), 22, 6))
			(tile.get_theme_stylebox("panel") as StyleBoxFlat).shadow_size = 0
			_tex(tile, LOCK, Rect2(14, 5, 48, 48)).modulate.a = 0.9
			var num := _text(str(n), 18, font, tile)
			num.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			num.size.x = NODE
			num.position.y = 47


func _panel(parent: Control, r: Rect2, color: Color, radius: int) -> Panel:
	var p := Panel.new()
	var box := StyleBoxFlat.new()
	box.bg_color = color
	box.set_corner_radius_all(radius)
	box.anti_aliasing = true
	p.add_theme_stylebox_override("panel", box)
	p.position = r.position
	p.size = r.size
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(p)
	return p


func _tex(parent: Control, tex: Texture2D, r: Rect2) -> TextureRect:
	var t := TextureRect.new()
	t.texture = tex
	t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	t.position = r.position
	t.size = r.size
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(t)
	return t


func _text(s: String, px: int, font: Font, parent: Control = self) -> Label:
	var l := Label.new()
	l.text = s
	l.add_theme_font_override("font", font)
	l.add_theme_font_size_override("font_size", px)
	l.add_theme_color_override("font_color", Color.WHITE)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(l)
	return l
