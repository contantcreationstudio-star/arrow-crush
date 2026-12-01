class_name CrushBrain
extends RefCounted
## Crush Brain: each player's own play profile. It lives only on this phone (saved with the
## rest of the progress in GameData.brain) - nothing is ever sent anywhere.
##
## After every level it records how the player played (GameScene -> GameData.record_result):
## time, taps, mistakes, hints, undos, the longest chain, and on deep levels whether they fell
## for a trap (crushed at once) or dodged it (cleared the blocker first for the bigger chain).
## From the last RECENT levels it works out four meters (0..100):
##   Planning - dodges traps, wins deep "think ahead" levels, wins Hard levels cleanly
##   Speed    - seconds per tap
##   Accuracy - taps that did not bump
##   Grit     - comes back after a loss and wins without leaning on hints
## Planning feeds level building: strong planners get deep levels and more traps, weak
## planners get fewer traps (GameData.style_for / _earns_deep, LevelGenerator._paint).
## The dashboard (OptionsScreen "brain" page) shows it all. No IQ, no health claims: it is a
## game profile, nothing more.

const RECENT := 20

## Ranks by Brain XP.
const RANKS := [
	["Beginner", 0], ["Thinker", 150], ["Planner", 500], ["Strategist", 1200],
	["Mastermind", 2500], ["Genius", 5000], ["Crush Legend", 9000],
]


static func fresh() -> Dictionary:
	return {"history": [], "xp": 0, "levels": 0, "wins": 0, "dodged": 0, "fell": 0, "best_chain": 0,
		"clean_wins": 0, "deep_won": 0, "deep_played": 0}


## Adds one finished level. `s`: won, tier, deep, seconds, taps, mistakes, hints, undos,
## fell, dodged, chain, retry (lost this level before).
static func record(brain: Dictionary, level: int, s: Dictionary) -> void:
	var base := fresh()
	for k: String in base:
		if not brain.has(k):
			brain[k] = base[k]
	var won: bool = s.get("won", false)
	var deep: bool = s.get("deep", false)
	var tier: int = s.get("tier", 0)
	var hints: int = s.get("hints", 0)
	var undos: int = s.get("undos", 0)
	var entry := {"lv": level, "won": won, "tier": tier, "deep": deep,
		"sec": float(s.get("seconds", 0.0)), "taps": int(s.get("taps", 0)), "miss": int(s.get("mistakes", 0)),
		"hints": hints, "undos": undos, "fell": int(s.get("fell", 0)), "dodged": int(s.get("dodged", 0)),
		"chain": int(s.get("chain", 0)), "retry": bool(s.get("retry", false))}
	var hist: Array = brain.history
	hist.append(entry)
	while hist.size() > RECENT:
		hist.pop_front()
	brain.levels += 1
	brain.dodged += entry.dodged
	brain.fell += entry.fell
	brain.best_chain = maxi(int(brain.best_chain), entry.chain)
	if deep:
		brain.deep_played += 1
	if won:
		brain.wins += 1
		if hints == 0 and undos == 0:
			brain.clean_wins += 1
		if deep:
			brain.deep_won += 1
		# XP: more for harder levels, deep levels, dodged traps and a clean win.
		brain.xp += 10 + 6 * tier + (12 if deep else 0) + 4 * entry.dodged + (5 if hints == 0 and undos == 0 else 0)
	else:
		brain.xp += 2 + entry.dodged * 2  # trying counts a little, too


## The four meters, 0..100. 50 until there is something to go on.
static func meters(brain: Dictionary) -> Dictionary:
	var hist: Array = brain.get("history", [])
	if hist.is_empty():
		return {"planning": 50, "speed": 50, "accuracy": 50, "grit": 50}
	var sec := 0.0
	var taps := 0
	var miss := 0
	var hints := 0
	var dodged := 0
	var fell := 0
	var deep_n := 0
	var deep_w := 0
	var hard_n := 0
	var hard_clean := 0
	var retries := 0
	var retry_wins := 0
	for e: Dictionary in hist:
		sec += float(e.sec)
		taps += int(e.taps)
		miss += int(e.miss)
		hints += int(e.hints)
		dodged += int(e.dodged)
		fell += int(e.fell)
		if e.deep:
			deep_n += 1
			deep_w += int(e.won)
		if int(e.tier) >= 2:
			hard_n += 1
			if e.won and int(e.hints) == 0:
				hard_clean += 1
		if e.retry:
			retries += 1
			if e.won and int(e.hints) == 0:
				retry_wins += 1
	# Planning: traps dodged (the clearest sign), deep wins, clean Hard wins - whichever we have.
	var sum := 0.0
	var wsum := 0.0
	if dodged + fell > 0:
		sum += 2.0 * float(dodged) / (dodged + fell)
		wsum += 2.0
	if deep_n > 0:
		sum += 1.5 * float(deep_w) / deep_n
		wsum += 1.5
	if hard_n > 0:
		sum += float(hard_clean) / hard_n
		wsum += 1.0
	var plan := sum / wsum if wsum > 0.0 else 0.5
	# Speed: 1 s a tap or faster = 100, 5 s or slower = 0.
	var per_tap := sec / maxf(1.0, taps)
	var speed := clampf((5.0 - per_tap) / 4.0, 0.0, 1.0)
	var accuracy := clampf(1.0 - float(miss) / maxf(1.0, taps), 0.0, 1.0)
	# Grit: wins after a loss (without hints) and few hints overall.
	var hint_rate := clampf(float(hints) / hist.size() / 2.0, 0.0, 1.0)
	var comeback := float(retry_wins) / retries if retries > 0 else 0.6
	var grit := clampf(0.6 * comeback + 0.4 * (1.0 - hint_rate), 0.0, 1.0)
	return {"planning": roundi(plan * 100), "speed": roundi(speed * 100),
		"accuracy": roundi(accuracy * 100), "grit": roundi(grit * 100)}


## Planning as 0..1 for level building; 0.5 until the player has played a few levels.
static func planning(brain: Dictionary) -> float:
	if brain.get("history", []).size() < 3:
		return 0.5
	return meters(brain).planning / 100.0


## {name, index, xp, from, to (0 at the top rank)}.
static func rank(brain: Dictionary) -> Dictionary:
	var xp: int = brain.get("xp", 0)
	var k := 0
	for i in RANKS.size():
		if xp >= int(RANKS[i][1]):
			k = i
	var to: int = RANKS[k + 1][1] if k + 1 < RANKS.size() else 0
	return {"name": RANKS[k][0], "index": k, "xp": xp, "from": RANKS[k][1], "to": to}


## Brain level shown on the dashboard: grows quickly at first, then slower.
static func brain_level(brain: Dictionary) -> int:
	return 1 + int(sqrt(float(brain.get("xp", 0)) / 12.0))


## One friendly line about how this player plays and what is coming.
static func advice(brain: Dictionary) -> String:
	var hist: Array = brain.get("history", [])
	if hist.size() < 3:
		return "I'm still getting to know you. Play a few levels and I'll learn how you think!"
	var m := meters(brain)
	if m.planning >= 70:
		return "You think ahead - so your Hard levels get more traps. Look before you crush!"
	if int(brain.get("fell", 0)) > int(brain.get("dodged", 0)) and m.planning < 45:
		return "On Brain levels the biggest crush isn't always first. Clear the blocker in front - the chain gets longer!"
	if m.speed >= 75 and m.accuracy < 70:
		return "Fast fingers! Slow down a touch on Hard levels - one careful look saves a heart."
	if m.grit >= 75:
		return "You never give up! Tough levels don't scare you - keep it going."
	if m.accuracy >= 85:
		return "Super accurate! You rarely bump. Ready for trickier boards?"
	return "Nice and steady. Watch for lines of the same colour - long chains are worth the most."


## Word under a meter's number.
static func meter_word(value: int) -> String:
	if value < 35:
		return "Growing"
	if value < 65:
		return "Good"
	if value < 85:
		return "Great"
	return "Amazing"
