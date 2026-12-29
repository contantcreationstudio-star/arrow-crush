extends SceneTree
## Example only (not part of the game): the real Home screen with a 3D island in place of the
## target. Run with an isolated APPDATA. ISLAND=meadow|bay|jungle, OUT=folder, and for the film
## FILM=1 FRAMES=folder with --fixed-fps 30 (jpg frames for ffmpeg). Without a film it saves three stills: 5, 12 and 20 levels done.
const WORLD := {"meadow": 0, "bay": 1, "jungle": 5}
const SKY := {"meadow": ["#3b82f6", "#a5e3ff"], "bay": ["#0c4a9e", "#5fd4e8"], "jungle": ["#0b3b3a", "#4fa67a"]}
var parts := []       # [node, stage, awake]
var pivot: Node3D
var spin := []
var bob := []
var ghost := StandardMaterial3D.new()
var movie := false
var t := 0.0
var turn := 0.0
var name_ := ""
var done_ := 0

func _initialize() -> void:
	run.call_deferred()

func run() -> void:
	await process_frame
	name_ = OS.get_environment("ISLAND")
	movie = OS.get_environment("FILM") == "1"
	var gd := root.get_node("GameData")
	gd.sound_on = false; gd.music_on = false; gd.terms_accepted = true; gd.tutorial_done = true
	gd.boosters_seen = ["bomb", "laser", "rainbow"]
	gd.streak_last_day = gd.local_day(); gd.streak = 3; gd.coins = 240
	gd.unlocked_level = WORLD[name_] * 20 + 6; gd.current_level = gd.unlocked_level
	change_scene_to_file("res://scenes/Home.tscn")
	await create_timer(1.0).timeout
	root.gui_disable_input = true   # a stray click must not open the map
	_put_island()
	show_done(5, false)
	if movie: RenderingServer.frame_post_draw.connect(_grab)
	if movie:
		await create_timer(1.6).timeout
		for n in range(6, 21):
			show_done(n, true)
			await create_timer(0.55).timeout
		await create_timer(4.0).timeout
		quit()
		return
	turn = 0.0
	for n in [5, 12, 20]:
		show_done(n, false)
		await create_timer(0.7).timeout
		root.get_texture().get_image().save_png("%s/home_%s_%02d.png" % [OS.get_environment("OUT"), name_, n])
	print("DRAW ", name_, " calls ", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), " tris ", Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME), " fps ", Engine.get_frames_per_second())
	quit()

var _frame := 0
func _grab() -> void:
	root.get_texture().get_image().save_jpg("%s/%04d.jpg" % [OS.get_environment("FRAMES"), _frame], 0.93)
	_frame += 1

func _find(kind: Callable) -> Node:
	for n in current_scene.find_children("*", "", true, false):
		if kind.call(n): return n
	return null

func _put_island() -> void:
	var home := current_scene
	var target := _find(func(n: Node) -> bool: return n is HomeTarget) as Control
	target.self_modulate.a = 0.0
	for c in target.get_children(): if c is CanvasItem: c.hide()
	var g := Gradient.new()
	g.set_color(0, Color(SKY[name_][0])); g.set_color(1, Color(SKY[name_][1]))
	var gt := GradientTexture2D.new()
	gt.gradient = g; gt.fill_to = Vector2(0, 1)
	var sky := TextureRect.new()
	sky.texture = gt; sky.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; sky.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sky.set_anchors_preset(Control.PRESET_FULL_RECT)
	var page: Node = home._page
	while page.get_parent() != home: page = page.get_parent()
	home.add_child(sky); home.move_child(sky, page.get_index())
	var box := SubViewportContainer.new()
	box.stretch = true; box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pm := CanvasItemMaterial.new()
	pm.blend_mode = CanvasItemMaterial.BLEND_MODE_PREMULT_ALPHA
	box.material = pm   # see-through things keep their colour over the sky
	target.add_child(box)
	box.size = Vector2(720, 720); box.position = Vector2(target.size.x * 0.5 - 360, target.size.y * 0.5 - 385)
	var vp := SubViewport.new()
	vp.transparent_bg = true; vp.own_world_3d = true; vp.msaa_3d = Viewport.MSAA_4X
	box.add_child(vp)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR; env.background_color = Color(0, 0, 0, 0)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#c3ccf5"); env.ambient_light_energy = 0.5
	var we := WorldEnvironment.new(); we.environment = env; vp.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, -34, 0); sun.light_color = Color("#fff0d8"); sun.light_energy = 0.72
	sun.shadow_enabled = true; sun.directional_shadow_max_distance = 30.0
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	vp.add_child(sun)
	var cam := Camera3D.new()
	cam.fov = 29.0; vp.add_child(cam)
	cam.look_at_from_position(Vector3(0, 7.4, 14.6), Vector3(0, 0.0, 0)); cam.current = true
	var doc := GLTFDocument.new(); var st := GLTFState.new()
	var err := doc.append_from_file("%s/%s.glb" % [OS.get_environment("OUT"), name_], st)
	if err != OK: push_error("glb %d" % err)
	pivot = doc.generate_scene(st); vp.add_child(pivot)
	ghost.albedo_color = Color(0.86, 0.89, 1.0, 0.42); ghost.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ghost.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var rx := RegEx.create_from_string("s(\\d\\d)_")
	for m in pivot.find_children("*", "MeshInstance3D", true, false):
		var nm := String(m.name)
		var hit := rx.search(nm)
		if hit: parts.append([m, int(hit.get_string(1)), true])
		if nm.begins_with("spin_"): spin.append(m)
		if nm.begins_with("bob_"): bob.append([m, m.position.y, bob.size() * 1.3])
	for n in ["bob_cloud3", "bob_rock3", "bob_rock4"]:   # these sat in front of the progress card
		var x := pivot.find_child(n, true, false)
		if x: x.free()
	bob = bob.filter(func(b: Array) -> bool: return is_instance_valid(b[0]))
	for l in home.find_children("*", "Label", true, false):
		if l.text.begins_with("Tap to open"): l.add_theme_color_override("font_color", Color.WHITE)
		if l.text.ends_with("/20"):
			var n: Node = l
			while n and not n is PanelContainer: n = n.get_parent()
			var sb := StyleBoxFlat.new()
			sb.bg_color = Color(0.05, 0.08, 0.25, 0.5); sb.set_corner_radius_all(30)
			sb.content_margin_left = 26; sb.content_margin_right = 26; sb.content_margin_top = 14; sb.content_margin_bottom = 18
			n.add_theme_stylebox_override("panel", sb)
	process_frame.connect(_step)

func _step() -> void:
	var d := root.get_process_delta_time()
	t += d
	pivot.rotation.y = 0.42 * sin(t * 0.55) if movie else 0.0
	pivot.position.y = 0.08 * sin(t * 1.3)
	for s in spin:
		if s.material_override == null:
			if "blades" in s.name: s.rotation.z -= d * 1.3
			else: s.rotation.y += d * 0.9
	for b in bob: b[0].position.y = b[1] + 0.09 * sin(t * 1.5 + b[2])

func show_done(n: int, lively: bool) -> void:
	done_ = n
	for p in parts:
		var m: MeshInstance3D = p[0]
		var on: bool = p[1] <= n
		m.material_override = null if on else ghost
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if on else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if ("beam" in m.name or "bubble" in m.name or "glow" in m.name) and not on: m.hide()
		else: m.show()
		if on and lively and not p[2]:
			var full := m.scale
			m.scale = full * 0.25
			m.create_tween().tween_property(m, "scale", full, 0.6).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		p[2] = on
	var home := current_scene
	var lvl: int = WORLD[name_] * 20 + mini(n + 1, 20)
	for l in home.find_children("*", "Label", true, false):
		if l.text.ends_with("/20"):
			l.text = "%d/20" % n
			var vb: Node = l.get_parent().get_parent()
			var old: Node = vb.get_child(1)
			vb.remove_child(old); old.queue_free()
			var bar: Control = home._bar(n / 20.0, Color("#fbbf24"), Color(1, 1, 1, 0.25), 14)
			vb.add_child(bar); vb.move_child(bar, 1)
		elif l.text.begins_with("Level "): l.text = "Level %d" % lvl
	for b in home.find_children("*", "Button", true, false):
		if b.text.begins_with("PLAY"): b.text = "PLAY %d" % lvl
