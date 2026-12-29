class_name PictureMosaic
extends Control
## The finished picture on the win screen: glossy little tiles with a white sticker edge, in
## a gold frame, on a turning sunburst in a colour that makes the picture stand out. build() drops the tiles
## in from the bottom up, then a shine sweeps across now and then.

const BUILD_TIME := 1.0      # seconds until the last tile sits
const POP := 0.28            # one tile's pop
const SHINE_EVERY := 3.2
const SHINE_TIME := 0.8
const TILE_PX := 48

const STAGE := """
shader_type canvas_item;
uniform vec4 inner : source_color;
uniform vec4 outer : source_color;
uniform vec2 px = vec2(500.0, 400.0);
uniform float radius = 44.0;
uniform float rim = 17.0;
void fragment() {
	vec2 p = (UV - 0.5) * px;
	float d = length(p) / (0.6 * length(px));
	vec3 c = mix(inner.rgb, outer.rgb, smoothstep(0.0, 1.0, d));
	float a = atan(p.y, p.x) / 6.2831853 * 14.0 + TIME * 0.12;
	float ray = abs(fract(a) - 0.5) * 2.0;
	float soft = 0.06 + 6.0 / max(length(p), 8.0);
	c = mix(c, vec3(1.0), smoothstep(0.5 - soft, 0.5 + soft, ray) * 0.16 * smoothstep(0.0, 0.25, d));
	vec2 q = abs(p) - (px * 0.5 - radius);
	float edge = length(max(q, 0.0)) - radius;
	c *= 1.0 - 0.3 * smoothstep(-26.0, 0.0, edge + rim);
	// The gold frame: lit from the top, rounded like a tube, with a thin dark line inside.
	float across = clamp(-edge / rim, 0.0, 1.0);
	vec3 gold = mix(vec3(1.0, 0.80, 0.30), vec3(0.85, 0.45, 0.05), smoothstep(0.0, 1.0, UV.y));
	gold = mix(gold * 0.72, gold, smoothstep(0.0, 0.35, across) * (1.0 - 0.6 * smoothstep(0.65, 1.0, across)));
	gold += vec3(1.0, 0.95, 0.7) * 0.38 * smoothstep(0.22, 0.0, abs(across - 0.4)) * (1.1 - UV.y);
	c = mix(gold, c, smoothstep(-0.8, 0.8, -edge - rim));
	COLOR = vec4(c, COLOR.a * (1.0 - smoothstep(-1.0, 0.5, edge)));
}
"""

static var _shader: Shader
static var _tile: ImageTexture
static var _gloss: ImageTexture
static var _flat: ImageTexture

var _cells: Array[Vector2] = []
var _colors: Array[Color] = []
var _delays: Array[float] = []
var _eyes: Array[Vector3] = []
var _k := 10.0               # one cell in px
var _off := Vector2.ZERO
var _span := Vector2.ONE     # picture size in cells
var _t := -1.0               # seconds since build(); below 0 = not started
var _still := false          # nothing moving right now: no redraw needed
var _art: Control


## `picture` = {cells: {Vector2i: Color}, eyes: [Vector3]}; `area` = where it may go, in this control.
func show_picture(picture: Dictionary, area: Rect2) -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var cells: Dictionary = picture.get("cells", {})
	var stage := ColorRect.new()
	stage.set_anchors_preset(Control.PRESET_FULL_RECT)
	stage.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if _shader == null:
		_shader = Shader.new()
		_shader.code = STAGE
	var mat := ShaderMaterial.new()
	mat.shader = _shader
	var hue := _stage_hue(cells)
	var night := Look.is_dark()
	mat.set_shader_parameter("inner", Color.from_hsv(hue, 0.5, 0.62) if night else Color.from_hsv(hue, 0.28, 1.0))
	mat.set_shader_parameter("outer", Color.from_hsv(hue, 0.7, 0.3) if night else Color.from_hsv(hue, 0.58, 0.86))
	mat.set_shader_parameter("px", size)
	stage.material = mat
	add_child(stage)
	_art = Control.new()
	_art.set_anchors_preset(Control.PRESET_FULL_RECT)
	_art.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_art.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_art.draw.connect(_draw_art)
	add_child(_art)
	set_process(false)
	if cells.is_empty():
		return
	_make_tiles()
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for c: Vector2i in cells:
		lo = lo.min(Vector2(c))
		hi = hi.max(Vector2(c) + Vector2.ONE)
	_span = hi - lo
	_k = minf(area.size.x / (_span.x + 1.0), area.size.y / (_span.y + 1.0))
	_off = area.get_center() - _span * _k / 2.0
	for c: Vector2i in cells:
		var at := Vector2(c) - lo
		var col: Color = cells[c]
		_cells.append(at)
		_colors.append(Color(col.r, col.g, col.b))
		# Bottom row first, with a little scatter so it falls like a handful of tiles.
		var up := 1.0 - (at.y + 0.5) / _span.y
		_delays.append((up * 0.8 + 0.2 * fposmod(sin(at.x * 12.99 + at.y * 78.23) * 437.5, 1.0)) * (BUILD_TIME - POP))
	for e: Vector3 in picture.get("eyes", []):
		_eyes.append(Vector3(e.x - lo.x, e.y - lo.y, e.z))


func build() -> void:
	if _cells.is_empty():
		return
	_t = 0.0
	set_process(true)
	for i in 4:
		var t := create_tween()
		t.tween_interval(0.05 + i * 0.22)
		t.tween_callback(GameData.play_sfx.bind("pop", 0.85 + i * 0.12))


func _process(delta: float) -> void:
	_t += delta
	# Hundreds of tiles: only redraw while they fall or shine.
	var moving := _t < BUILD_TIME + 0.05 or _shine() >= 0.0
	if moving or not _still:
		_art.queue_redraw()
	_still = not moving


## 0..1 through the current shine, -1 between shines.
func _shine() -> float:
	var s := fposmod(_t - BUILD_TIME - 0.15, SHINE_EVERY) / SHINE_TIME
	return s if s <= 1.0 and _t > BUILD_TIME + 0.15 else -1.0


func _draw_art() -> void:
	if _t < 0.0:
		return
	var done := _t >= BUILD_TIME
	var sizes := PackedFloat32Array()
	var drops := PackedFloat32Array()
	for i in _cells.size():
		var p := 1.0 if done else clampf((_t - _delays[i]) / POP, 0.0, 1.0)
		var q := p - 1.0
		sizes.append(0.0 if p <= 0.0 else 1.0 + 2.7 * q * q * q + 1.7 * q * q)   # ease out, a little over
		drops.append((1.0 - p) * (1.0 - p) * -60.0)
	# Soft shadow, then the white sticker edge, then the tiles.
	for i in _cells.size():
		if sizes[i] > 0.0:
			_quad(_tile, i, sizes[i] * 1.9, Vector2(0, drops[i] + _k * 0.42), Color(0.1, 0.03, 0.25, 0.16))
	for i in _cells.size():
		if sizes[i] > 0.0:
			_quad(_tile, i, sizes[i] * 1.8, Vector2(0, drops[i]), Color.WHITE, true)
	if done:
		for i in _cells.size():   # the joints between tiles, in the picture's own colour
			_art.draw_rect(Rect2(_off + _cells[i] * _k, Vector2.ONE * (_k + 0.5)), _colors[i].darkened(0.14))
	for i in _cells.size():
		if sizes[i] > 0.0:
			_quad(_tile, i, sizes[i] * 0.98, Vector2(0, drops[i]), _colors[i])
			_quad(_gloss, i, sizes[i] * 0.98, Vector2(0, drops[i]), Color.WHITE)
	var eyes_in := clampf((_t - BUILD_TIME + 0.2) / 0.2, 0.0, 1.0)
	if eyes_in > 0.0:
		for e in _eyes:
			LevelArt.draw_eyes(_art, [Vector3(e.x, e.y, e.z * eyes_in)] as Array[Vector3], _k, _off)
	var s := _shine()
	if s >= 0.0:
		var band := lerpf(-0.2, 1.2, s)
		for i in _cells.size():
			var g := (_cells[i].x / _span.x + _cells[i].y / _span.y) / 2.0
			var near := 1.0 - absf(g - band) / 0.1
			if near > 0.0:
				_quad(_tile, i, 0.98, Vector2.ZERO, Color(1, 1, 1, 0.55 * near), true)


func _quad(tex: Texture2D, i: int, scale_k: float, shift: Vector2, tint: Color, flat := false) -> void:
	var side := Vector2.ONE * _k * scale_k
	var r := Rect2(_off + (_cells[i] + Vector2(0.5, 0.5)) * _k + shift - side / 2.0, side)
	_art.draw_texture_rect(_flat if flat else tex, r, false, tint)


## Rounded tile art: a soft top-to-bottom shade (tinted per tile), a white gloss, and a plain one.
static func _make_tiles() -> void:
	if _tile:
		return
	var imgs: Array[Image] = []
	for k in 3:
		imgs.append(Image.create_empty(TILE_PX, TILE_PX, false, Image.FORMAT_RGBA8))
	var half := TILE_PX / 2.0
	var radius := TILE_PX * 0.24
	for y in TILE_PX:
		for x in TILE_PX:
			var q := (Vector2(x + 0.5 - half, y + 0.5 - half).abs() - Vector2.ONE * (half - 1.0 - radius))
			var d := q.max(Vector2.ZERO).length() + minf(maxf(q.x, q.y), 0.0) - radius   # below 0 = inside
			var a := clampf(0.5 - d, 0.0, 1.0)
			var v := (y + 0.5) / TILE_PX
			var shade := lerpf(1.0, 0.86, smoothstep(0.35, 1.0, v))
			imgs[0].set_pixel(x, y, Color(shade, shade, shade, a))
			var inside := smoothstep(0.0, TILE_PX * 0.2, -d)
			imgs[1].set_pixel(x, y, Color(1, 1, 1, a * inside * 0.42 * (1.0 - smoothstep(0.1, 0.6, v))))
			imgs[2].set_pixel(x, y, Color(1, 1, 1, a))
	for img in imgs:
		img.generate_mipmaps()
	_tile = ImageTexture.create_from_image(imgs[0])
	_gloss = ImageTexture.create_from_image(imgs[1])
	_flat = ImageTexture.create_from_image(imgs[2])


## The colour opposite the picture's own (violet for grey pictures), so it always stands out.
static func _stage_hue(cells: Dictionary) -> float:
	var sum := Vector2.ZERO
	for c: Vector2i in cells:
		var col: Color = cells[c]
		sum += Vector2.from_angle(col.h * TAU) * col.s * col.v
	if cells.is_empty() or sum.length() / cells.size() < 0.12:
		return 0.72
	return fposmod(sum.angle() / TAU + 0.5, 1.0)
