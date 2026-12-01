extends SceneTree
## PC tool: records a level being played for the store ad. The game plays itself with the
## hint move (crushes first); a small see-through touch dot (like a screen recording's touch
## indicator) marks every tap without hiding the arrows. Run with:
##   Godot --path . --resolution 1080x1920 --write-movie out.avi --fixed-fps 30 \
##         --script res://tools/capture_ad.gd -- <level> <max_seconds> [tap_gap_seconds]
## It changes the save (progress), so back up user://arrow_crush.cfg before and restore after.
## Autoloads are reached by node path: global names are not known yet when this file compiles.

var level := 12
var max_seconds := 20.0
var tap_gap := 0.35         # pause after the board settles before the next tap
var t := 0.0
var frame := 0
var started := false
var won_at := -1.0
var cooldown := 1.6         # let the level intro play first
var tapping := false
var touch_layer: CanvasLayer


## The touch indicator: a soft white disc with a bright rim, small enough to leave the arrow visible.
class TouchDot extends Node2D:
	var radius := 22.0
	func _draw() -> void:
		draw_circle(Vector2.ZERO, radius, Color(1, 1, 1, 0.38))
		draw_arc(Vector2.ZERO, radius, 0.0, TAU, 40, Color(1, 1, 1, 0.95), 4.0, true)


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		level = int(args[0])
	if args.size() > 1:
		max_seconds = float(args[1])
	if args.size() > 2:
		tap_gap = float(args[2])
	# The project forces a 450x800 window; a borderless 1080x1920 one gives full-HD footage.
	DisplayServer.window_set_flag(DisplayServer.WINDOW_FLAG_BORDERLESS, true)
	DisplayServer.window_set_size(Vector2i(1080, 1920))
	DisplayServer.window_set_position(Vector2i.ZERO)


func _process(delta: float) -> bool:
	t += delta
	frame += 1
	if frame == 2:
		_start()
	elif started:
		_step(delta)
	var ads := root.get_node_or_null("AdManager")
	if ads:
		ads.call("hide_win_banner")  # no demo banner in the ad footage
	if won_at >= 0.0 and t - won_at > 2.6:  # the win card, before the streak popup
		return true
	return t > max_seconds


func _start() -> void:
	var gd := root.get_node("GameData")
	gd.set("tutorial_done", true)
	gd.set("zoom_tip_seen", true)
	if gd.get("music_on"):
		gd.call("toggle_music")  # sound effects only: the ad lays one unbroken music track under the cuts
	var seen: Dictionary = gd.get("seen_features")
	for k in ["balloons", "color", "crates", "targets", "ice", "mirrors", "golden", "bonus", "links",
			"flips", "chain", "prism", "wavy", "creep", "giant", "dense"]:
		seen[k] = true
	gd.set("unlocked_level", maxi(int(gd.get("unlocked_level")), level))
	gd.set("current_level", level)
	change_scene_to_file("res://scenes/GameScene.tscn")
	started = true
	touch_layer = CanvasLayer.new()
	touch_layer.layer = 120
	root.add_child.call_deferred(touch_layer)


func _step(delta: float) -> void:
	var scene := current_scene
	if scene == null or not scene.has_method("start_level"):
		return
	if won_at < 0.0 and scene.get("_victory") != null:
		won_at = t
	if won_at >= 0.0 or tapping:
		return
	var play_btn := _find_play(scene)
	if play_btn:  # the goal card: tap PLAY once it has popped in
		cooldown -= delta
		if cooldown <= 0.0:
			var c := play_btn.get_global_transform_with_canvas() * (play_btn.size / 2.0)
			_touch(c, func() -> void:
				if is_instance_valid(play_btn):
					play_btn.pressed.emit(), 0.9)
		return
	var maze = scene.get("maze")
	if maze == null or not maze.is_settled() or not maze.input_enabled or not scene.get("playing"):
		cooldown = maxf(cooldown, tap_gap)
		return
	cooldown -= delta
	if cooldown > 0.0:
		return
	var a = maze.hint_arrow()
	if a == null:
		return
	var head: Vector2 = a.get("_follow").global_position
	var board_parent: CanvasItem = maze.get_parent()
	var p: Vector2 = board_parent.get_global_transform().affine_inverse() * head  # what MazeBoard._tap expects
	var screen: Vector2 = board_parent.get_global_transform_with_canvas() * p
	maze.call("_press_at", p)
	_touch(screen, func() -> void:
		maze.call("_press_at", Vector2.INF)
		maze.call("_tap", p), tap_gap)


## Shows the touch dot at `at` (screen pixels), runs `action` as the finger lifts, then waits.
func _touch(at: Vector2, action: Callable, after: float) -> void:
	tapping = true
	var dot := TouchDot.new()
	dot.position = at
	dot.scale = Vector2.ONE * 1.25
	dot.modulate.a = 0.0
	touch_layer.add_child(dot)
	var tw := dot.create_tween()
	tw.tween_property(dot, "modulate:a", 1.0, 0.06)
	tw.parallel().tween_property(dot, "scale", Vector2.ONE * 0.9, 0.12)
	tw.tween_interval(0.05)
	tw.tween_callback(func() -> void:
		action.call()
		_ripple(at))
	tw.tween_property(dot, "modulate:a", 0.0, 0.18)
	tw.tween_callback(dot.queue_free)
	var wait := touch_layer.create_tween()
	wait.tween_interval(0.25)
	wait.tween_callback(func() -> void:
		tapping = false
		cooldown = after)


func _find_play(node: Node) -> Button:
	for c in node.get_children():
		if c is Button and (c as Button).text == "PLAY" and (c as Button).is_visible_in_tree() \
				and not (c as Button).disabled and (c as Button).modulate.a > 0.9:
			return c
		var found := _find_play(c)
		if found:
			return found
	return null


func _ripple(at: Vector2) -> void:
	var ring := TouchDot.new()
	ring.position = at
	touch_layer.add_child(ring)
	var tw := ring.create_tween()
	tw.tween_property(ring, "scale", Vector2.ONE * 2.4, 0.4).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(ring, "modulate:a", 0.0, 0.4)
	tw.tween_callback(ring.queue_free)
