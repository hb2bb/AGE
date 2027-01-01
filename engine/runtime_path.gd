extends RefCounted

static func python():
	var configured=OS.get_environment("AGE_PYTHON")
	if configured and FileAccess.file_exists(configured):
		return configured
	if OS.get_name()=="Windows":
		var embedded=ProjectSettings.globalize_path("res://.tools/runtime/python.exe")
		return embedded if FileAccess.file_exists(embedded) else "python.exe"
	for path in ["res://.tools/venv/bin/python3","res://.tools/runtime/bin/python3"]:
		var local=ProjectSettings.globalize_path(path)
		if FileAccess.file_exists(local):
			return local
	return "python3"

static func fonts():
	if OS.get_name()=="macOS":
		return PackedStringArray(["PingFang SC","Hiragino Sans GB","Helvetica Neue"])
	return PackedStringArray(["Microsoft YaHei UI","Microsoft YaHei","Segoe UI","SimHei"])
