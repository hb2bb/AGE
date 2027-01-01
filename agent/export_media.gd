extends SceneTree

func _initialize():
	var path=OS.get_cmdline_user_args()[0]
	var media=JSON.parse_string(FileAccess.get_file_as_string(path.path_join("media.json")))
	var output=preload("res://engine/pack_media.gd").export_pack(media,path)
	print("MEDIA ",JSON.stringify(output))
	quit(int(output.is_empty()))
