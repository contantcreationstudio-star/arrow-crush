class_name BrainDashboard
extends RefCounted
## The Crush Brain dashboard (OptionsScreen page "brain", opened from the Me tab or Options).
## Shows the player's own profile (CrushBrain / GameData.brain): Brain level and rank, a tip,
## the four meters, the last levels as a chart and a few records. Everything shown is worked
## out on this phone from this phone's play; nothing is sent anywhere.

const VIOLET := Color("#7c3aed")
const VIOLET_DARK := Color("#4c1d95")
const CARD_LIP := Color("#c4b5fd")
const WIN := Color("#22c55e")
const LOSS := Color("#f87171")
const METERS := [
	["planning", "Planning", Color("#7c3aed"), "Dodging traps, winning Brain levels"],
	["speed", "Speed", Color("#f59e0b"), "How quickly you find your moves"],
	["accuracy", "Accuracy", Color("#2563eb"), "Taps that don't bump"],
	["grit", "Grit", Color("#16a34a"), "Coming back after a loss, few hints"],
]

static var _fonts := {}


## Fills `content` with the dashboard.
static func build(content: VBoxContainer) -> void:
	var brain: Dictionary = GameData.brain
	content.add_child(_hero(brain))
	content.add_child(_advice(brain))
	content.add_child(_section("YOUR BRAIN METERS"))
	content.add_child(_meters(brain))
	content.add_child(_section("LAST %d LEVELS" % CrushBrain.RECENT))
	content.add_child(_chart_card(brain))
	content.add_child(_section("RECORDS"))
	content.add_child(_records(brain))
	var note := _label("Your Crush Brain lives only on this phone.\nNothing is ever sent anywhere.", 22, Look.c("muted"), 700)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	content.add_child(note)


# --- Cards ---------------------------------------------------------------------------------------

## Violet hero: brain badge, Brain level, rank and XP to the next rank.
static func _hero(brain: Dictionary) -> Control:
	var card := PanelContainer.new()
	var box := _box(VIOLET, 34)
	box.border_width_bottom = 10
	box.border_color = VIOLET_DARK
	box.set_content_margin_all(30)
	card.add_theme_stylebox_override("panel", box)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 18)
	card.add_child(v)
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 26)
	v.add_child(top)
	var badge := PanelContainer.new()
	var bb := _box(Color(1, 1, 1, 0.18), 60)
	badge.add_theme_stylebox_override("panel", bb)
	badge.custom_minimum_size = Vector2(120, 120)
	badge.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var icon := TextureRect.new()
	icon.texture = load("res://icons/opt_brain.svg")
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.custom_minimum_size = Vector2(84, 84)
	badge.add_child(icon)
	top.add_child(badge)
	var names := VBoxContainer.new()
	names.alignment = BoxContainer.ALIGNMENT_CENTER
	names.add_theme_constant_override("separation", -4)
	names.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(names)
	names.add_child(_label("CRUSH BRAIN", 24, Color(1, 1, 1, 0.75), 900))
	names.add_child(_label("Brain Lv. %d" % CrushBrain.brain_level(brain), 56, Color.WHITE, 900))
	var r := CrushBrain.rank(brain)
	var chip := PanelContainer.new()
	var cb := _box(Color("#fbbf24"), 22)
	cb.content_margin_left = 18
	cb.content_margin_right = 18
	cb.content_margin_top = 4
	cb.content_margin_bottom = 4
	chip.add_theme_stylebox_override("panel", cb)
	chip.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	chip.add_child(_label(r.name, 26, Color("#7c2d12"), 900))
	names.add_child(chip)
	# XP bar to the next rank.
	var frac := 1.0
	var caption := "%d XP · top rank!" % r.xp
	if int(r.to) > 0:
		frac = float(r.xp - r.from) / float(r.to - r.from)
		caption = "%d / %d XP · next: %s" % [r.xp, r.to, CrushBrain.RANKS[r.index + 1][0]]
	v.add_child(_bar(frac, Color("#fbbf24"), Color(1, 1, 1, 0.22), 26))
	v.add_child(_label(caption, 24, Color(1, 1, 1, 0.85), 800))
	return card


## "Crush Brain says": one line about how the player plays.
static func _advice(brain: Dictionary) -> Control:
	var card := _white_card()
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 20)
	card.add_child(h)
	var stripe := ColorRect.new()
	stripe.color = VIOLET
	stripe.custom_minimum_size = Vector2(8, 0)
	h.add_child(stripe)
	var v := VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_theme_constant_override("separation", 6)
	h.add_child(v)
	v.add_child(_label("CRUSH BRAIN SAYS", 22, VIOLET, 900))
	var tip := _label(CrushBrain.advice(brain), 28, Look.c("text"), 700)
	tip.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(tip)
	return card


## Four meters, filling up when the page opens.
static func _meters(brain: Dictionary) -> Control:
	var card := _white_card()
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 26)
	card.add_child(v)
	var m := CrushBrain.meters(brain)
	var fresh: bool = brain.get("history", []).is_empty()
	for row: Array in METERS:
		var value: int = m[row[0]]
		var box := VBoxContainer.new()
		box.add_theme_constant_override("separation", 6)
		v.add_child(box)
		var head := HBoxContainer.new()
		box.add_child(head)
		var name := _label(row[1], 32, Look.c("text"), 900)
		name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		head.add_child(name)
		var word := "-" if fresh else CrushBrain.meter_word(value)
		head.add_child(_label(word + "   ", 24, row[2], 900))
		head.add_child(_label("--" if fresh else str(value), 34, Look.c("text"), 900))
		box.add_child(_bar(0.0 if fresh else value / 100.0, row[2], Color("#ede9fe"), 22, true))
		box.add_child(_label(row[3], 21, Look.c("muted"), 700))
	return card


static func _chart_card(brain: Dictionary) -> Control:
	var card := _white_card()
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 14)
	card.add_child(v)
	var hist: Array = brain.get("history", [])
	if hist.is_empty():
		var empty := _label("Play a level and it shows up here!", 26, Look.c("muted"), 800)
		empty.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		empty.custom_minimum_size = Vector2(0, 120)
		empty.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		v.add_child(empty)
		return card
	var chart := Chart.new()
	chart.history = hist
	chart.custom_minimum_size = Vector2(0, 230)
	v.add_child(chart)
	var legend := HBoxContainer.new()
	legend.alignment = BoxContainer.ALIGNMENT_CENTER
	legend.add_theme_constant_override("separation", 28)
	v.add_child(legend)
	for item: Array in [[WIN, "Won"], [LOSS, "Lost"], [VIOLET, "Brain level"]]:
		var dot := ColorRect.new()
		dot.color = item[0]
		dot.custom_minimum_size = Vector2(22, 22)
		dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		legend.add_child(dot)
		legend.add_child(_label(item[1], 22, Look.c("muted"), 800))
	var note := _label("Taller bar = harder level", 20, Look.c("muted"), 700)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(note)
	return card


## Records in a 2-column grid of tiles.
static func _records(brain: Dictionary) -> Control:
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 20)
	grid.add_theme_constant_override("v_separation", 20)
	var levels: int = brain.get("levels", 0)
	var wins: int = brain.get("wins", 0)
	var tiles := [
		[str(brain.get("dodged", 0)), "Traps dodged", VIOLET],
		[str(brain.get("best_chain", 0)), "Longest chain", Color("#f59e0b")],
		[str(brain.get("clean_wins", 0)), "Wins, no hints", Color("#16a34a")],
		[str(brain.get("deep_won", 0)), "Brain levels won", Color("#db2777")],
		[str(levels), "Levels played", Color("#2563eb")],
		["%d%%" % roundi(100.0 * wins / levels) if levels > 0 else "--", "Win rate", Color("#0891b2")],
	]
	for t: Array in tiles:
		var card := PanelContainer.new()
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var box := _box(Look.c("card"), 28)
		box.border_width_bottom = 8
		box.border_color = CARD_LIP
		box.set_content_margin_all(20)
		card.add_theme_stylebox_override("panel", box)
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", -4)
		card.add_child(v)
		v.add_child(_label(t[0], 50, t[2], 900))
		v.add_child(_label(t[1], 22, Look.c("muted"), 800))
		grid.add_child(card)
	return grid


# --- Pieces --------------------------------------------------------------------------------------

## Bars of the last levels: height = how hard (tier), colour = won / lost, a violet cap on
## Brain (deep) levels, level numbers under the first and last bar.
class Chart extends Control:
	var history: Array = []

	func _draw() -> void:
		var n := history.size()
		if n == 0:
			return
		var font := ThemeDB.fallback_font
		var label_h := 30.0
		var h := size.y - label_h
		var slot := size.x / maxf(n, 8.0)
		var w := slot * 0.62
		var x0 := (size.x - slot * n) / 2.0
		draw_line(Vector2(0, h), Vector2(size.x, h), Color("#e2e8f0"), 2.0)
		for i in n:
			var e: Dictionary = history[i]
			var t: float = [0.35, 0.55, 0.8, 1.0][clampi(int(e.tier), 0, 3)]
			var bar_h := (h - 8.0) * t
			var x := x0 + slot * i + (slot - w) / 2.0
			var col: Color = BrainDashboard.WIN if e.won else BrainDashboard.LOSS
			var rect := Rect2(x, h - bar_h, w, bar_h)
			draw_style_box(_round(col), rect)
			if e.deep:
				draw_style_box(_round(BrainDashboard.VIOLET), Rect2(x, h - bar_h, w, minf(bar_h, w * 0.7)))
			if i == 0 or i == n - 1:
				var txt := str(e.lv)
				var fs := 20
				var tw := font.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
				draw_string(font, Vector2(x + w / 2.0 - tw / 2.0, size.y - 4), txt,
					HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Look.c("muted"))

	func _round(c: Color) -> StyleBoxFlat:
		var s := StyleBoxFlat.new()
		s.bg_color = c
		s.set_corner_radius_all(8)
		return s


## A rounded bar; `grow` fills it from empty when it appears.
static func _bar(frac: float, fill: Color, track: Color, height: int, grow: bool = false) -> Control:
	var bar := ProgressBar.new()
	bar.show_percentage = false
	bar.min_value = 0.0
	bar.max_value = 1.0
	bar.value = 0.0 if grow else clampf(frac, 0.0, 1.0)
	bar.custom_minimum_size = Vector2(0, height)
	var bg := _box(track, height / 2)
	var fg := _box(fill, height / 2)
	bar.add_theme_stylebox_override("background", bg)
	bar.add_theme_stylebox_override("fill", fg)
	if grow:
		bar.ready.connect(func() -> void:
			bar.create_tween().tween_property(bar, "value", clampf(frac, 0.0, 1.0), 0.8) \
				.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT).set_delay(0.15))
	return bar


static func _white_card() -> PanelContainer:
	var card := PanelContainer.new()
	var box := _box(Look.c("card"), 30)
	box.border_width_bottom = 8
	box.border_color = CARD_LIP
	box.set_content_margin_all(28)
	card.add_theme_stylebox_override("panel", box)
	return card


static func _section(text: String) -> Label:
	return _label("   " + text, 24, Look.c("muted"), 900)


static func _box(color: Color, radius: int) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = color
	s.set_corner_radius_all(radius)
	return s


static func _label(text: String, px: int, color: Color, weight: int = 700) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", px)
	l.add_theme_color_override("font_color", color)
	if not _fonts.has(weight):
		var f := SystemFont.new()
		f.font_names = PackedStringArray(["Nunito", "Roboto", "Segoe UI", "Arial", "sans-serif"])
		f.font_weight = weight
		_fonts[weight] = f
	l.add_theme_font_override("font", _fonts[weight])
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l
