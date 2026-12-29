class_name HomeTarget
extends Control
## The big archery target on the Main tab: a gold-rimmed board on its stand (Home puts the
## level number on the bullseye). Arrows fly in and stick, light bulbs chase round the rim,
## soft rays turn behind it. Tapping it shakes the board and emits `pressed`.
## Art: tools/icon_src/home/render_target.py (Blender).

signal pressed

const BULLSEYE := 0.36
const ART := preload("res://icons/fx/home_target.png")
const ART_R := 2.36 / 6.2        # board radius and its centre, as shares of the picture
const ART_C := Vector2(0.5, 2.9 / 6.2)
const ARROW_ART: Array[Texture2D] = [preload("res://icons/fx/home_arrow_0.png"), preload("res://icons/fx/home_arrow_1.png"),
	preload("res://icons/fx/home_arrow_2.png")]
const ARROW_SIZE := Vector2(2.3, 1.0) / 2.36   # in board radii
const ARROW_TIP := Vector2(0.1, 0.5) / 2.36    # where the tip is in the picture
## Per arrow: where the tip sticks (board radii from the centre), where the shaft points (degrees).
const ARROWS: Array[Array] = [[Vector2(0.4, -0.36), -52.0], [Vector2(-0.47, 0.13), -132.0], [Vector2(0.3, 0.49), 22.0]]
const FLY := 0.2                 # seconds an arrow is in the air
const BULBS := 20
const RAYS := 12

var _t := 0.0
var _hit := 0.0


func _process(delta: float) -> void:
	_t += delta
	_hit = maxf(0.0, _hit - delta * 3.0)
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	var mb := event as InputEventMouseButton
	if mb == null or mb.button_index != MOUSE_BUTTON_LEFT:
		return
	if mb.pressed:
		_hit = 1.0
	elif Rect2(Vector2.ZERO, size).has_point(mb.position):
		pressed.emit()
	accept_event()


## Radius of the gold bullseye, for sizing the level number on top of it.
func bullseye_radius() -> float:
	return _radius() * BULLSEYE


func _radius() -> float:
	return minf(size.x, size.y) / 2.0 - 46.0


## Seconds since arrow `i` struck (negative = not there yet).
func _since(i: int) -> float:
	return _t - 0.35 - 0.24 * i - FLY


func _draw() -> void:
	var r := _radius()
	var c := size / 2.0 + Vector2(sin(_t * 40.0) * _hit * 7.0, 0)
	for i in ARROWS.size():   # every strike knocks the board a little
		var s := _since(i)
		if s > 0.0 and s < 0.4:
			c += Vector2.from_angle(deg_to_rad(ARROWS[i][1]) + PI) * 7.0 * exp(-s * 12.0) * cos(s * 40.0)

	# Light behind the board: a soft glow and slowly turning rays that fade outwards.
	for k in 3:
		draw_circle(c, r * (1.2 + 0.12 * k), Color(1.0, 0.8, 0.45, 0.05), true, -1.0, true)
	for i in RAYS:
		var a := _t * 0.16 + i * TAU / RAYS
		var half := TAU / RAYS * 0.24
		var warm := Color(1.0, 0.86, 0.5, 0.2)
		var none := Color(warm, 0.0)
		draw_polygon(PackedVector2Array([c + Vector2.from_angle(a - half) * r * 0.95, c + Vector2.from_angle(a + half) * r * 0.95,
			c + Vector2.from_angle(a + half) * r * 1.42, c + Vector2.from_angle(a - half) * r * 1.42]),
			PackedColorArray([warm, warm, none, none]))

	var side := r / ART_R
	draw_texture_rect(ART, Rect2(c - ART_C * side, Vector2(side, side)), false)

	# Bulbs on the gold rim: two bright spots run round it.
	for i in BULBS:
		var on := pow(0.5 + 0.5 * cos(TAU * (2.0 * i / BULBS - _t * 0.45)), 3.0)
		var p := c + Vector2.from_angle(i * TAU / BULBS) * r * 0.944
		if on > 0.05:
			draw_circle(p, r * 0.062, Color(1.0, 0.9, 0.5, 0.3 * on), true, -1.0, true)
		draw_circle(p, r * 0.03, Color("#a8560f").lerp(Color("#fffbe0"), on), true, -1.0, true)

	for i in ARROWS.size():
		_arrow(i, c, r)
	# A glint now and then, on the rim's lit side.
	var g := fmod(_t, 3.4) / 0.7
	if g < 1.0:
		_star(c + Vector2(-0.66, -0.68) * r, r * 0.15 * sin(g * PI))


func _arrow(i: int, c: Vector2, r: float) -> void:
	var s := _since(i)
	if s < -FLY:
		return
	var angle := deg_to_rad(ARROWS[i][1])
	var tip: Vector2 = c + ARROWS[i][0] * r
	var scale_up := 1.0
	var turn := 0.0
	if s < 0.0:   # in the air: from the player's side, straight in
		var far := -s / FLY
		tip += Vector2.from_angle(angle) * r * 2.4 * far
		scale_up = 1.0 + 0.5 * far
	else:
		turn = 0.16 * exp(-s * 4.0) * sin(s * 46.0)
		# Later one of them trembles again, and all of them do when the board is tapped.
		var again := fmod(s, 7.0) - 2.2 * i
		if s > 3.0 and again > 0.0:
			turn += 0.05 * exp(-again * 4.0) * sin(again * 46.0)
		turn += 0.05 * _hit * sin(_t * 52.0 + i)
		if s < 0.3:   # the strike
			draw_arc(tip, r * (0.05 + 0.5 * s), 0.0, TAU, 32, Color(1, 1, 1, 0.8 * (1.0 - s / 0.3)), 4.0, true)
	var box := Rect2(-ARROW_TIP * r, ARROW_SIZE * r)
	if s >= 0.0:
		draw_set_transform(tip, angle + turn + 0.09 * signf(cos(angle)), Vector2.ONE)
		draw_texture_rect(ARROW_ART[i], box, false, Color(0.12, 0.0, 0.2, 0.3))
	draw_set_transform(tip, angle + turn, Vector2.ONE * scale_up)
	draw_texture_rect(ARROW_ART[i], box, false)
	draw_set_transform(Vector2.ZERO)


func _star(p: Vector2, s: float) -> void:
	if s < 1.0:
		return
	var pts := PackedVector2Array()
	for j in 8:
		var a := j * TAU / 8.0 - PI / 2.0
		pts.append(p + Vector2.from_angle(a) * (s if j % 2 == 0 else s * 0.22))
	draw_colored_polygon(pts, Color(1, 1, 0.92, 0.95))
