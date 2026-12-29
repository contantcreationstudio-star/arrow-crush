extends Control
## Tiny silent film on the goal card of the first levels: a finger taps an arrow, it flies
## into one of the SAME colour and both burst. Says the whole rule without reading.

const BURST := preload("res://icons/fx/goal_crush.png")
const LOOP := 2.5        # seconds per showing (never empty for long)
const HIT := 1.15        # when the arrows meet
const LEN := 92.0        # arrow length
const TINT := Color("#e11d48")

var _t := 0.0


func _init() -> void:
	custom_minimum_size = Vector2(440, 104)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _process(delta: float) -> void:
	_t = fmod(_t + delta, LOOP)
	queue_redraw()


func _draw() -> void:
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color("#f5f3ff")
	bg.set_corner_radius_all(26)
	draw_style_box(bg, Rect2(Vector2.ZERO, size))
	var y := size.y * 0.5
	var from := size.x * 0.5 - 190.0
	var other := size.x * 0.5 + 70.0          # tail of the waiting arrow
	var show_in := clampf(_t / 0.2, 0.0, 1.0)
	if _t < HIT:
		var go := clampf((_t - 0.75) / (HIT - 0.75), 0.0, 1.0)
		var x := lerpf(from, other - LEN, go * go)
		_arrow(Vector2(other, y), show_in)
		_arrow(Vector2(x, y), show_in)
		# The tap: a ring on the first arrow.
		var tap := clampf((_t - 0.3) / 0.4, 0.0, 1.0)
		if tap > 0.0 and tap < 1.0:
			draw_arc(Vector2(from + LEN * 0.5, y), 12.0 + 30.0 * tap, 0.0, TAU, 40, Color(GameSkin.GOLD_LIP, 1.0 - tap), 6.0, true)
		return
	var k := _t - HIT
	var fade := 1.0 - clampf((k - 0.9) / 0.35, 0.0, 1.0)
	var grow := 1.0 + 0.35 * exp(-k * 9.0) * cos(k * 22.0)
	var px := 96.0 * clampf(k / 0.08, 0.3, 1.0) * grow
	draw_texture_rect(BURST, Rect2(Vector2(other, y) - Vector2.ONE * px * 0.5, Vector2.ONE * px), false, Color(1, 1, 1, fade))


func _arrow(tail: Vector2, alpha: float) -> void:
	var tip := tail + Vector2(LEN, 0)
	for pass_i in 2:   # dark edge first, then the colour
		var c := Color(TINT.darkened(0.45) if pass_i == 0 else TINT, alpha)
		var g := 4.0 if pass_i == 0 else 0.0
		draw_line(tail - Vector2(g, 0), tip - Vector2(30, 0), c, 18.0 + g * 2.0, true)
		draw_colored_polygon(PackedVector2Array([tip + Vector2(g * 1.6, 0),
			tip + Vector2(-36 - g, -25 - g * 1.4), tip + Vector2(-36 - g, 25 + g * 1.4)]), c)
