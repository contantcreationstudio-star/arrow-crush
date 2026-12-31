class_name TapCoach
extends CanvasLayer
## Shows what a tap DOES, without words: the glove taps an arrow, a see-through copy of that
## arrow flies off (or into its same-colour partner, with a burst), and again, until the player
## does it. Used by the level 1 tutorial and for beginners who stop tapping (GameScene).

const BURST := preload("res://icons/fx/goal_crush.png")
const LABEL_FONT := preload("res://theme/fonts/LuckiestGuy-Regular.ttf")
const GHOST_ALPHA := 0.55
const FLY := 0.75          # seconds the copy takes to its target

var hand := Tutorial.Hand.new()
var arrow: ArrowPath = null

var _maze: MazeBoard
var _ghost: ArrowPath = null
var _tap_word := Label.new()
var _burst := Sprite2D.new()
var _crush_cell := Vector2i(-1, -1)   # where the copy meets its partner (x < 0 = it flies out)
var _tween: Tween


func _init(maze: MazeBoard) -> void:
	_maze = maze
	layer = 31
	_burst.texture = BURST
	_burst.visible = false
	add_child(_burst)
	add_child(hand)
	_tap_word.text = "TAP!"
	_tap_word.add_theme_font_override("font", LABEL_FONT)
	_tap_word.add_theme_font_size_override("font_size", 42)
	_tap_word.add_theme_color_override("font_color", Color("#fde047"))
	_tap_word.add_theme_color_override("font_outline_color", Color("#4c1d95"))
	_tap_word.add_theme_constant_override("outline_size", 16)
	_tap_word.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_tap_word.visible = false
	add_child(_tap_word)
	hand.pressed.connect(_play_ghost)


## Points at `target` until stop().
func point(target: ArrowPath) -> void:
	stop()
	if target == null or not is_instance_valid(target):
		return
	arrow = target
	_crush_cell = Vector2i(-1, -1)
	for c in arrow.lane_cells():
		var other: ArrowPath = _maze.occupancy.get(c)
		if other != null and other != arrow:
			_crush_cell = c
			break
	hand.tap_at(tap_point(), hand.get_viewport_rect().size)
	_tap_word.visible = true
	_place()


func stop() -> void:
	arrow = null
	hand.stop()
	_tap_word.visible = false
	_clear_ghost()


## The player tapped somewhere else: "no, THIS one".
func insist() -> void:
	if arrow == null or not is_instance_valid(arrow):
		return
	arrow.nudge()
	_clear_ghost()
	hand.tap_at(tap_point(), hand.get_viewport_rect().size)


## Screen point of the arrow's middle cell: always on the arrow, even for bent ones.
func tap_point() -> Vector2:
	return _to_screen(arrow.cells[arrow.cells.size() / 2])


func _to_screen(c: Vector2i) -> Vector2:
	return _maze.get_global_transform_with_canvas() * ((Vector2(c) + Vector2(0.5, 0.5)) * MazeBoard.CELL)


func _process(_delta: float) -> void:
	if arrow == null:
		return
	if not is_instance_valid(arrow) or arrow.busy:
		stop()
		return
	_place()


## The board can still move a little after the level opened, so everything follows it.
func _place() -> void:
	var at := tap_point()
	hand.position = at
	var view := hand.get_viewport_rect().size
	var beat := 1.0 + 0.08 * sin(Time.get_ticks_msec() * 0.008)
	_tap_word.reset_size()
	_tap_word.pivot_offset = _tap_word.size / 2.0
	_tap_word.scale = Vector2.ONE * beat
	# Beside the glove's cuff, so it hides neither the arrow nor its way.
	var side := 1.0 if at.x < view.x * 0.6 else -1.0
	var dy := -82.0 if hand.reaches_down() else 66.0
	var mid := at + Vector2((112.0 if side > 0.0 else -76.0), dy)
	_tap_word.position = Vector2(clampf(mid.x - _tap_word.size.x / 2.0, 8.0, view.x - _tap_word.size.x - 8.0),
		mid.y - _tap_word.size.y / 2.0)


func _clear_ghost() -> void:
	if _tween and _tween.is_valid():
		_tween.kill()
	_tween = null
	if _ghost and is_instance_valid(_ghost):
		_ghost.queue_free()
	_ghost = null
	_burst.visible = false


## A see-through copy of the arrow does what the real one will do.
func _play_ghost() -> void:
	_clear_ghost()
	if arrow == null or not is_instance_valid(arrow) or arrow.busy:
		return
	_ghost = ArrowPath.new()
	_maze.add_child(_ghost)
	_ghost.setup(arrow.cells, MazeBoard.CELL, _maze.cols, _maze.rows, arrow.color_index, ArrowPath.Special.NONE, _maze.mirrors)
	_ghost.busy = true
	_ghost.modulate.a = GHOST_ALPHA
	_ghost.z_index = 5
	var lane := arrow.lane_cells()
	var crush := _crush_cell.x >= 0
	var steps := float(lane.find(_crush_cell)) + 0.4 if crush else lane.size() + 1.0
	_tween = _ghost.create_tween()
	_tween.tween_method(_ghost._set_offset, 0.0, steps * MazeBoard.CELL, FLY) \
		.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	if crush:
		_tween.tween_callback(_show_burst)
	_tween.tween_property(_ghost, "modulate:a", 0.0, 0.18)


func _show_burst() -> void:
	_burst.position = _to_screen(_crush_cell)
	_burst.visible = true
	_burst.modulate.a = 1.0
	var full := Vector2.ONE * (76.0 / _burst.texture.get_width())
	_burst.scale = full * 0.4
	var t := _burst.create_tween()
	t.tween_property(_burst, "scale", full, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.tween_interval(0.3)
	t.tween_property(_burst, "modulate:a", 0.0, 0.2)
