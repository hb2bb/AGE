extends RefCounted

# Inline resources are inert data. Build only local, bounded images and one-shot SFX.
static func sheet(data):
	var h=data.frames[0].size()
	var w=data.frames[0][0].length()
	var image=Image.create(w*data.frames.size(),h,false,Image.FORMAT_RGBA8)
	image.fill(Color.TRANSPARENT)
	var colors=data.colors.map(func(code):return Color(code))
	for frame in data.frames.size():
		for y in h:
			var row=data.frames[frame][y]
			for x in w:
				var n="0123456789abcdef".find(row[x])
				if n>=0:
					image.set_pixel(frame*w+x,y,colors[n])
	return image

static func sound(data):
	var rate=24000
	if data.has("pcm"):
		var raw=AudioStreamWAV.new()
		raw.format=AudioStreamWAV.FORMAT_16_BITS
		raw.mix_rate=rate
		raw.data=Marshalls.base64_to_raw(data.pcm)
		return raw
	var size=int(rate*data.ms/1000)
	var bytes=PackedByteArray()
	bytes.resize(size*2)
	var phase=0.0
	var rng=73971
	var noise=0.0
	for i in size:
		var t=float(i)/size
		phase+=TAU*lerpf(data.start,data.end,t)/rate
		rng=(rng*48271)%2147483647
		noise=0.48*noise+0.52*(rng/1073741823.5-1)
		var v=sin(phase)
		match data.wave:
			"triangle":v=asin(v)*2/PI
			"noise":v=noise
			"thump":v=v*0.76+noise*maxf(0,1-t*15)
			"chime":v=0.72*v+0.28*sin(phase*2.63)
		var gain=minf(1,i/44.0)*pow(1.0-t,1.9)*data.gain/100.0
		bytes.encode_s16(i*2,int(clampf(v*gain,-1,1)*32760))
	var stream=AudioStreamWAV.new()
	stream.format=AudioStreamWAV.FORMAT_16_BITS
	stream.mix_rate=rate
	stream.data=bytes
	return stream

static func export_pack(media,folder):
	var output=[]
	for key in media.sprites:
		var sprite=media.sprites[key]
		var path=folder.path_join(key+".png")
		if sheet(sprite).save_png(path)!=OK:
			return {}
		output.append(path)
	for key in media.sounds:
		var path=folder.path_join(key+".wav")
		if sound(media.sounds[key]).save_to_wav(path)!=OK:
			return {}
		output.append(path)
	return {"files":output}
