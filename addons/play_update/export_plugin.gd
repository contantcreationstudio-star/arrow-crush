@tool
extends EditorExportPlugin
## Puts Google's in-app update and in-app review libraries in the Android build. No code of our
## own on the Java side: scripts/AppUpdater.gd and scripts/AppReview.gd call them directly.


func _get_name() -> String:
	return "PlayInAppUpdate"


func _supports_platform(platform: EditorExportPlatform) -> bool:
	return platform is EditorExportPlatformAndroid


func _get_android_dependencies(_platform: EditorExportPlatform, _debug: bool) -> PackedStringArray:
	return PackedStringArray(["com.google.android.play:app-update:2.1.0",
		"com.google.android.play:review:2.0.2"])
