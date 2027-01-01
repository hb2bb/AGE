extends SceneTree

func _initialize():
	var args = OS.get_cmdline_user_args()
	var a = Image.load_from_file(args[0])
	var b = Image.load_from_file(args[1])
	if not a or not b or a.get_size()!=b.get_size():
		quit(1)
		return
	a.convert(Image.FORMAT_RGBA8)
	b.convert(Image.FORMAT_RGBA8)
	var first = a.get_data()
	var second = b.get_data()
	var count = 0
	for i in range(0,first.size(),4):
		if first.decode_u32(i)!=second.decode_u32(i):
			count += 1
	print("AGE_DIFF ",count," ",a.get_width()*a.get_height())
	quit()

