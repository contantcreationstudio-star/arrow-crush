class_name Look
extends RefCounted
## How the game looks for this player: the screen mode (Light, Dark, ...) and how thick the
## arrows are. Both are picked in Settings and saved by GameData. Only static values, no
## autoload, so ArrowPath and MazeBoard still work in the PC tools.

const ORDER: Array[String] = ["light", "cream", "mint", "midnight", "dark"]
## board = behind the arrows, dot = the quiet board dots, tip = hint line under the board,
## dock / dock_lip = behind the power keys; the rest colours the Options pages.
const THEMES := {
	"light": {"name": "Light", "dark": false, "board": Color("#ffffff"), "dot": Color("#e6ebf1"),
		"tip": Color("#7c3aed"), "dock": Color("#e9e3ff"), "dock_lip": Color("#c4b5fd"),
		"screen": Color("#e9edf2"), "card": Color("#ffffff"), "text": Color("#0f172a"), "body": Color("#334155"),
		"muted": Color("#64748b"), "line": Color("#e2e8f0"), "link": Color("#2563eb")},
	"cream": {"name": "Cream", "dark": false, "board": Color("#fbf1dc"), "dot": Color("#eadcc0"),
		"tip": Color("#92400e"), "dock": Color("#f3e2c0"), "dock_lip": Color("#d9bf8c"),
		"screen": Color("#f3e6cb"), "card": Color("#fffaf0"), "text": Color("#3b2410"), "body": Color("#5b4028"),
		"muted": Color("#806445"), "line": Color("#eadcc0"), "link": Color("#b45309")},
	"mint": {"name": "Mint", "dark": false, "board": Color("#e2f4e9"), "dot": Color("#c8e4d3"),
		"tip": Color("#166534"), "dock": Color("#cdead9"), "dock_lip": Color("#9accb0"),
		"screen": Color("#d5ecde"), "card": Color("#f7fdf9"), "text": Color("#0c2e1c"), "body": Color("#264a37"),
		"muted": Color("#4a6f5b"), "line": Color("#cfe6d8"), "link": Color("#15803d")},
	"midnight": {"name": "Midnight", "dark": true, "board": Color("#1a1642"), "dot": Color("#312b69"),
		"tip": Color("#c4b5fd"), "dock": Color("#2f2869"), "dock_lip": Color("#0f0c2b"),
		"screen": Color("#120f30"), "card": Color("#251f58"), "text": Color("#f3f0ff"), "body": Color("#d6d0f5"),
		"muted": Color("#a49cd6"), "line": Color("#383078"), "link": Color("#a5b4fc")},
	"dark": {"name": "Dark", "dark": true, "board": Color("#16171c"), "dot": Color("#2b2d36"),
		"tip": Color("#cbd5e1"), "dock": Color("#2a2c36"), "dock_lip": Color("#0c0d11"),
		"screen": Color("#0e0f13"), "card": Color("#1f2129"), "text": Color("#f1f5f9"), "body": Color("#cbd5e1"),
		"muted": Color("#94a3b8"), "line": Color("#31343f"), "link": Color("#8ab4ff")},
}

## Arrow body width, in cells. The limits keep the board clean: thinner arrows get hard to
## tell apart, thicker ones melt into their neighbours.
const BODY_MIN := 0.30
const BODY_MAX := 0.54
const BODY_DEFAULT := 0.42

static var theme := "light"
static var body := BODY_DEFAULT


static func c(key: String) -> Color:
	return THEMES[theme][key]


static func is_dark() -> bool:
	return THEMES[theme].dark


## Switches the mode (an unknown name = Light) and paints the empty screen behind the board.
static func use(id: String) -> void:
	theme = id if THEMES.has(id) else "light"
	RenderingServer.set_default_clear_color(c("board"))


static func set_body(width: float) -> void:
	body = clampf(width, BODY_MIN, BODY_MAX) if is_finite(width) else BODY_DEFAULT


## The arrowhead grows and shrinks with the body, but less, so it always reads as a head
## and never leaves its cell.
static func head_scale() -> float:
	if body < BODY_DEFAULT:
		return remap(body, BODY_MIN, BODY_DEFAULT, 0.86, 1.0)
	return remap(body, BODY_DEFAULT, BODY_MAX, 1.0, 1.06)


## Outline of an arrow of this colour. On a dark board the usual dark outline can't be seen,
## so dark arrows get a light one instead.
static func rim(color: Color) -> Color:
	var usual := color.darkened(0.45)
	if not is_dark():
		return usual
	return usual.lerp(color.lightened(0.62), 1.0 - smoothstep(0.3, 0.62, color.get_luminance()))
