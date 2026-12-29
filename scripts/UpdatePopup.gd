extends StreakPopup
## "New update available" / "Update ready" card (see AppUpdater). Only Home opens it.
## "Later" and the phone's Back key do the same: quiet for a while, then ask again.

const UpdateBanner := preload("res://scripts/UpdateBanner.gd")
const GROUP := "update_popup"  # GameData sends the Back key here

var _accepted := false


static func offer(parent: Node) -> void:
	var p := new()
	p.add_to_group(GROUP)
	parent.add_child(p)
	p._build_offer(AppUpdater.state == AppUpdater.State.READY)


func _build_offer(ready_to_install: bool) -> void:
	# Gold frame, so it is not taken for an ordinary card.
	var frame := _panel.get_theme_stylebox("panel").duplicate() as StyleBoxFlat
	frame.set_border_width_all(8)
	frame.border_width_bottom = 16
	frame.border_color = GameSkin.GOLD
	_panel.add_theme_stylebox_override("panel", frame)

	_col.add_child(UpdateBanner.new(ready_to_install))
	_label("Update Ready!" if ready_to_install else "New Update Available!", 46, GameSkin.VIOLET_DARK)
	_label("Restart the game to finish the update." if ready_to_install
		else "A newer version of Arrow Crush is here.", 28, Color("#64748b"))
	_points(["Takes only a few seconds" if ready_to_install else "Keep playing while it downloads",
		"Your levels and coins stay safe"])

	var go := _button("RESTART NOW" if ready_to_install else "UPDATE NOW", true)
	go.custom_minimum_size.y = 108
	go.add_theme_font_size_override("font_size", 42)
	go.pressed.connect(func() -> void:
		GameData.play_sfx("tap")
		_accepted = true
		_close()
		if ready_to_install:
			AppUpdater.install()
		else:
			AppUpdater.start_update())
	go.resized.connect(func() -> void: go.pivot_offset = go.size * 0.5)
	var pulse := go.create_tween().set_loops()  # owned by the button: ends when it is freed
	pulse.tween_interval(0.7)
	pulse.tween_property(go, "scale", Vector2.ONE * 1.03, 0.45).set_trans(Tween.TRANS_SINE)
	pulse.tween_property(go, "scale", Vector2.ONE, 0.45).set_trans(Tween.TRANS_SINE)
	_button("Later", false).pressed.connect(later)
	_pop_in()


func later() -> void:
	if _accepted or is_queued_for_deletion():
		return
	GameData.play_sfx("tap")
	AppUpdater.snooze()
	_close()


## Soft lilac box with one green tick per line.
func _points(lines: Array[String]) -> void:
	var soft := StyleBoxFlat.new()
	soft.bg_color = Color("#f3f0ff")
	soft.set_corner_radius_all(24)
	soft.set_content_margin_all(20)
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", soft)
	_col.add_child(panel)
	var rows := VBoxContainer.new()
	rows.add_theme_constant_override("separation", 12)
	panel.add_child(rows)
	for line in lines:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 14)
		row.add_child(UpdateBanner.Tick.new())
		var l := Label.new()
		l.text = line
		l.add_theme_font_size_override("font_size", 26)
		l.add_theme_color_override("font_color", Color("#1e1b4b"))
		row.add_child(l)
		rows.add_child(row)
