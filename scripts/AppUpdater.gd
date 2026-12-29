extends Node
## Autoload "AppUpdater": tells the player, inside the game, that a newer version is out.
##
## Uses Google Play's own In-App Updates library (addons/play_update adds it to the build).
## That is the only way Play's rules allow: a game may never download and install itself.
##   1. Home opens -> check() asks Play whether a newer version is out.
##   2. If so a card offers "Update now" / "Later" (Later = quiet for ASK_AGAIN_SEC).
##   3. "Update now" -> Play's own dialog; it downloads while the player keeps playing.
##   4. Downloaded -> a card offers "Restart now".
## Cards only ever open on Home, never over a puzzle. Nothing happens on a PC, offline, or
## in a build that was not installed from Google Play (Play answers with an error there).

signal state_changed

enum State { NONE, AVAILABLE, DOWNLOADING, READY }

const SAVE_PATH := "user://app_update.cfg"
const ASK_AGAIN_SEC := 2 * 24 * 3600  # after "Later", for the same version
const CHECK_GAP_SEC := 30 * 60        # ask Play at most this often while nothing is new
const POLL_SEC := 3.0                 # how often a running download is looked at
const TASK_TIMEOUT_SEC := 20.0

# Values from com.google.android.play.core.install.model
const UPDATE_AVAILABLE := 2
const UPDATE_IN_PROGRESS := 3
const FLEXIBLE := 0
const STATUS_PENDING := 1
const STATUS_DOWNLOADING := 2
const STATUS_INSTALLING := 3
const STATUS_DOWNLOADED := 11
const RESULT_OK := -1
const RESULT_CANCELED := 0

var state := State.NONE
var _version := 0            # version code Play offers
var _manager: Object
var _info: Object            # AppUpdateInfo: good for one update flow only
var _checking := false
var _starting := false
var _last_check := -1.0e9
var _ready_dismissed := false  # "Later" on the restart card: quiet until the next start


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_RESUMED and _manager != null:
		check(state != State.NONE)


## Asks Play for news. Home calls this, so it never runs before the terms are accepted.
func check(force: bool = false) -> void:
	if _checking or _starting or not _connect_play():
		return
	var now := Time.get_ticks_msec() / 1000.0
	if not force and now - _last_check < CHECK_GAP_SEC:
		return
	_last_check = now
	_checking = true
	var task: Object = _manager.getAppUpdateInfo()
	var ok := await _finished(task, TASK_TIMEOUT_SEC)
	_checking = false
	if not ok:
		return
	_info = task.getResult()
	if _info == null:
		return
	_version = int(_info.availableVersionCode())
	_read(int(_info.updateAvailability()), int(_info.installStatus()))


## Turns Play's two numbers into our state.
func _read(availability: int, status: int) -> void:
	if status == STATUS_DOWNLOADED:
		_set_state(State.READY)
	elif status in [STATUS_PENDING, STATUS_DOWNLOADING, STATUS_INSTALLING]:
		_set_state(State.DOWNLOADING)
	elif availability in [UPDATE_AVAILABLE, UPDATE_IN_PROGRESS]:
		_set_state(State.AVAILABLE)
	else:
		_set_state(State.NONE)


func _set_state(s: State) -> void:
	if s == state:
		return
	state = s
	if s == State.DOWNLOADING:
		_poll_download()
	state_changed.emit()


## True when Home should open a card now.
func wants_card() -> bool:
	if state == State.READY:
		return not _ready_dismissed
	return state == State.AVAILABLE and not _starting and not _snoozed()


## "Update now": Play shows its own dialog, then downloads in the background.
func start_update() -> void:
	if state != State.AVAILABLE or _starting:
		return
	if _info == null or not _info.isUpdateTypeAllowed(FLEXIBLE):
		open_store()
		return
	_starting = true
	var info := _info
	_info = null
	var box := {}
	var rt := AppLinks._runtime()
	var activity: Object = rt.getActivity()
	rt.runOnUiThread(func() -> void:
		var options: Object = JavaClassWrapper.wrap(
			"com.google.android.play.core.appupdate.AppUpdateOptions").defaultOptions(FLEXIBLE)
		box["task"] = _manager.startUpdateFlow(info, activity, options))
	var waited := 0.0
	while not box.has("task") and waited < 5.0:
		await get_tree().create_timer(0.1, true, false, true).timeout
		waited += 0.1
	var task: Object = box.get("task")
	# No time limit here: the player may look at Play's dialog as long as they like.
	var ok := task != null and await _finished(task, INF)
	var result: int = int(task.getResult()) if ok else 1
	_starting = false
	if result == RESULT_OK:
		snooze()  # if the download fails, don't ask again straight away
		_set_state(State.DOWNLOADING)
	elif result == RESULT_CANCELED:
		snooze()
	else:
		open_store()


## "Restart now": Play installs the downloaded version and opens the game again.
func install() -> void:
	if _manager != null:
		_manager.completeUpdate()


func open_store() -> void:
	snooze()
	if OS.shell_open("market://details?id=" + AppLinks.PACKAGE) != OK:
		OS.shell_open(AppLinks.STORE_WEB)


## "Later" on either card.
func snooze() -> void:
	if state == State.READY:
		_ready_dismissed = true
		return
	var cfg := ConfigFile.new()
	cfg.set_value("later", "version", _version)
	cfg.set_value("later", "at", int(Time.get_unix_time_from_system()))
	cfg.save(SAVE_PATH)


func _snoozed() -> bool:
	var cfg := ConfigFile.new()
	if cfg.load(SAVE_PATH) != OK or int(cfg.get_value("later", "version", 0)) != _version:
		return false  # never asked, or an even newer version came out
	var ago := int(Time.get_unix_time_from_system()) - int(cfg.get_value("later", "at", 0))
	return ago >= 0 and ago < ASK_AGAIN_SEC  # a clock set back must not silence it for ever


func _connect_play() -> bool:
	if _manager != null:
		return true
	var rt := AppLinks._runtime()
	if rt == null:
		return false
	var factory: Object = JavaClassWrapper.wrap(
		"com.google.android.play.core.appupdate.AppUpdateManagerFactory")
	if factory == null:
		return false
	_manager = factory.create(rt.getApplicationContext())
	return _manager != null


## Waits for a Google Task by looking at it now and then; true if it worked.
func _finished(task: Object, limit: float) -> bool:
	var waited := 0.0
	while task != null and waited < limit:
		if task.isComplete():
			return task.isSuccessful()
		await get_tree().create_timer(0.25, true, false, true).timeout
		waited += 0.25
	return false


func _poll_download() -> void:
	while state == State.DOWNLOADING and _manager != null:
		await get_tree().create_timer(POLL_SEC, true, false, true).timeout
		if state == State.DOWNLOADING:
			await check(true)
