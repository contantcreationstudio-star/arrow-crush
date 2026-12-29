extends Node
## Autoload "AppReview": asks for a rating inside the game with Google Play's own star card
## (In-App Review library, added to the build by addons/play_update).
## Play's rules: no question and no "rate" button of ours may lead to that card, and Play
## alone decides whether it really appears (it has a quota) - it never tells us. So:
##   win card opens   -> prepare() fetches the card if an ask is due
##   "Next" or map    -> ask() shows it at that natural pause, then the game goes on
## Where Play can't do it (PC, not installed from Play) RatePopup links to the store page.
## The "Rate" rows in Options / Me always open the store page.

const PREPARE_SEC := 20.0
const CARD_SEC := 180.0      # never hold the game longer than this

enum { IDLE, FETCHING, READY, FAILED }

var _state := IDLE
var _manager: Object
var _info: Object            # ReviewInfo: good for one card


func prepare() -> void:
	if not RatePopup.is_due() or _state == FETCHING or _state == READY:
		return
	_state = FETCHING
	var rt := AppLinks._runtime()
	var factory: Object = null
	if rt:
		factory = JavaClassWrapper.wrap("com.google.android.play.core.review.ReviewManagerFactory")
	if factory == null:
		_state = FAILED
		return
	_manager = factory.create(rt.getApplicationContext())
	var task: Object = _manager.requestReviewFlow() if _manager else null
	if await AppUpdater._finished(task, PREPARE_SEC):
		_info = task.getResult()
	_state = READY if _info else FAILED


## Shows the stars if an ask is due and waits until they are gone. True if something was shown
## (as far as we know). Still fetching: nothing now, the next win tries again.
func ask(parent: Node) -> bool:
	if not RatePopup.is_due() or _state == IDLE or _state == FETCHING:
		return false
	var ready_info := _info
	_info = null
	var failed := _state == FAILED
	_state = IDLE
	if failed:
		await RatePopup.ask(parent).closed
		return true
	GameData.rate_state += 1  # 1 = one more ask later, 2 = done
	GameData.save_game()
	var box := {}
	var rt := AppLinks._runtime()
	var activity: Object = rt.getActivity()
	rt.runOnUiThread(func() -> void: box["task"] = _manager.launchReviewFlow(activity, ready_info))
	var waited := 0.0
	while not box.has("task") and waited < 5.0:
		await get_tree().create_timer(0.1, true, false, true).timeout
		waited += 0.1
	await AppUpdater._finished(box.get("task"), CARD_SEC)
	return true
