extends Panel
## The coloured picture on top of the update card: turning light rays, the game's icon and a
## bouncing badge (arrow = new version, tick = downloaded). Rounded corners clip the rays.

const ICON := preload("res://icons/launcher/main_192.png")
const ICON_SIZE := 156.0
const GREEN := Color("#22c55e")

var ready_to_install := false
var _time := 0.0
var _rays: Control
var _front: Control


func _init(is_ready: bool) -> void:
	ready_to_install = is_ready
	custom_minimum_size = Vector2(0, 250)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip_children = CanvasItem.CLIP_CHILDREN_AND_DRAW
	var box := StyleBoxFlat.new()
	box.bg_color = Color("#16a34a") if is_ready else Color("#2563eb")
	box.set_corner_radius_all(30)
	add_theme_stylebox_override("panel", box)
	_rays = _layer(_draw_rays)
	_front = _layer(_draw_front)


func _layer(painter: Callable) -> Control:
	var c := Control.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.draw.connect(painter)
	add_child(c)
	return c


func _process(delta: float) -> void:
	_time += delta
	_rays.queue_redraw()
	_front.queue_redraw()


func _draw_rays() -> void:
	var c := size * 0.5
	var far := size.length()
	for i in 12:
		var a := TAU * i / 12.0 + _time * 0.15
		_rays.draw_colored_polygon(PackedVector2Array([
			c, c + Vector2.from_angle(a) * far, c + Vector2.from_angle(a + TAU / 24.0) * far]),
			Color(1, 1, 1, 0.13))


func _draw_front() -> void:
	var c := size * 0.5
	_front.draw_circle(c, ICON_SIZE * 0.68, Color(1, 1, 1, 0.22), true, -1.0, true)
	_front.draw_texture_rect(ICON, Rect2(c - Vector2.ONE * ICON_SIZE * 0.5, Vector2.ONE * ICON_SIZE), false)
	# Badge on the icon's lower right corner.
	var b := c + Vector2(ICON_SIZE * 0.47, ICON_SIZE * 0.36)
	_front.draw_circle(b + Vector2(0, 5), 41.0, Color(0, 0, 0, 0.25), true, -1.0, true)
	_front.draw_circle(b, 41.0, Color.WHITE, true, -1.0, true)
	_front.draw_circle(b, 34.0, GREEN, true, -1.0, true)
	if ready_to_install:
		_front.draw_polyline(PackedVector2Array([
			b + Vector2(-15, 1), b + Vector2(-4, 12), b + Vector2(16, -11)]), Color.WHITE, 8.0, true)
		return
	var y := sin(_time * 5.0) * 3.0
	_front.draw_rect(Rect2(b + Vector2(-5, -20 + y), Vector2(10, 19)), Color.WHITE)
	_front.draw_colored_polygon(PackedVector2Array([
		b + Vector2(-15, -3 + y), b + Vector2(15, -3 + y), b + Vector2(0, 13 + y)]), Color.WHITE)
	_front.draw_rect(Rect2(b + Vector2(-15, 17), Vector2(30, 5)), Color.WHITE)


## Small green tick in front of a line of text.
class Tick extends Control:
	func _init() -> void:
		custom_minimum_size = Vector2(38, 38)
		size_flags_vertical = Control.SIZE_SHRINK_CENTER
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		var c := size * 0.5
		draw_circle(c, 18.0, GREEN, true, -1.0, true)
		draw_polyline(PackedVector2Array([
			c + Vector2(-8, 0), c + Vector2(-2, 6), c + Vector2(8, -6)]), Color.WHITE, 4.5, true)
