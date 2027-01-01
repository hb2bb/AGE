extends SceneTree

func _initialize():
	var args = OS.get_cmdline_user_args()
	var frames = int(args[1])
	var sheet
	for idx in range(2,args.size()):
		var bitmap = Image.new()
		if bitmap.load_png_from_buffer(FileAccess.get_file_as_bytes(args[idx]))!=OK:
			quit(1)
			return
		bitmap.convert(Image.FORMAT_RGBA8)
		if args.size()==3:
			sheet = bitmap
		else:
			if idx==2:
				sheet = Image.create_empty(bitmap.get_width()*frames,bitmap.get_height(),false,Image.FORMAT_RGBA8)
			sheet.blit_rect(bitmap,Rect2i(Vector2i.ZERO,bitmap.get_size()),Vector2i((idx-2)*bitmap.get_width(),0))
	var file = FileAccess.open(args[0],FileAccess.WRITE)
	if not file:
		quit(1)
		return
	file.store_buffer(sheet.save_png_to_buffer())
	file.close()
	quit(0)

