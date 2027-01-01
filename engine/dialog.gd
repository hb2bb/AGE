extends Control

const DARK = Color("111821")
const LINE = Color("283446")
const MUTED = Color("99aabe")
const WHITE = Color("edf2fc")
const MINT = Color("6de6c9")
var studio
var history = []
var log_view = RichTextLabel.new()
var composer = TextEdit.new()
var pending = {}
var ticket = ""
var started = 0
var proc = -1
var status = ""
var op = ""
var font_ui
var chat = true
var hints = true
var last_poll = 0
var last_elapsed = -1
var creating = false
var draft = ""
var creation_mode = 1
var editing = false
var brief={}
var qa={}
var settings_open=false
var usage_note=""

func ai_name():
	var service = studio.catalog.get("ai",{}).get("provider","codex")
	return {"openai":"Astra 6.3 · 中","deepseek":"DeepSeek","codex_api":"Codex API"}.get(service,"Codex CLI")

func refresh_ai():
	if settings_open and not ticket:
		settings_open=false
		request_backend("aiStatus",{})
var queued=""
var concept=""
var rounds=0
var previous_turns=[]
var previous_history=[]
var submitted=""
var source_index = -1
var source_time = 0
const MODES = ["离线示例","创意 AI","复用当前"]
const IDEAS = ["建造海上灯塔，抵御五路潮兽","画一个纸雕风的双人格斗擂台"]
const PROMPTS = ["月下武士，抓住破绽拔刀反击","小狐狸蓄能冲刺，收集八颗星星"]

func planning():
	return creating and not editing and not draft and creation_mode==1

func refresh_board():
	studio.board.visible=planning()
	if planning():
		studio.board.refresh(brief,rounds)
		studio.board.set_waiting(not ticket.is_empty(),op=="generate" and not ticket.is_empty())
	studio.queue_redraw()
	queue_redraw()

func board_action():
	if ticket or not planning():
		return
	if previous_turns.is_empty():
		if rounds>0:
			status="只能撤回本次保留的轮次。"
			queue_redraw()
			return
		send("generate")
		return
	var prior=previous_turns.pop_back()
	brief=prior.brief
	history=prior.history
	rounds=maxi(0,rounds-1)
	log_view.clear()
	for line in history:
		entry(line.role,line.text,false)
	if composer.text.is_empty():
		composer.text=prior.question
	entry("本地提示","已撤回上一轮，左侧方案同步恢复。",false)
	status=""
	refresh_board()
	composer.grab_focus()
	if concept:
		request_backend("rewind",{"brief":brief,"history":history,"rounds":rounds,"turns":previous_turns.slice(-4),"concept":concept})

func generation_command(message):
	var pattern=RegEx.new()
	pattern.compile("^(?:好(?:的)?[，, ]*|可以[，, ]*)?(?:请|帮我|现在|直接|就|那就|按(?:这个|当前|以上|刚才的)方案|按计划|立即|可以)*(?:开始(?:制作|开发|生成|做)|生成(?:完整的?|这个|这款)?游戏|制作(?:完整的?|这个|这款)?游戏|生成|开做|动手吧)(?:完整的游戏|完整游戏|游戏|吧|了|啦)*[！!。 ]*$")
	return pattern.search(message)!=null

func begin_design(edit=false):
	if pending or ticket:
		return
	show_chat(true)
	if creating:
		return
	source_index = int(studio.catalog.selected)
	source_time = int(studio.snap.ms)
	studio.set_mode(0)
	creating=true
	creation_mode=1
	concept=""
	editing=edit
	previous_turns.clear()
	brief={}
	rounds=0
	if not edit:
		history.clear()
		log_view.clear()
	composer.text=""
	composer.placeholder_text="描述想玩的游戏，或点击上面的例子"
	status=""
	hints=not edit
	studio.chooser.disabled=true
	if not edit:
		entry("AGE 助手","你最想让玩家体验到什么？说一个点子就够了，我们可以边聊边改。\n\n我会把方案整理在左边。准备好后点「生成游戏」，或告诉我“开始制作”。",false)
	composer.grab_focus()
	refresh_board()

func finish_design(saved):
	if saved and editing and draft:
		studio.catalog.games[source_index]=studio.pkg
		studio.chooser.set_item_text(source_index,studio.pkg.game.title)
		studio.switch_game(source_index,0,true)
	if (not saved or editing) and draft:
		if not saved:
			studio.switch_game(source_index,source_time,true)
		studio.catalog.games.pop_back()
		studio.chooser.remove_item(studio.chooser.item_count-1)
	draft=""
	creating=false
	editing=false
	previous_turns.clear()
	brief={}
	rounds=0
	refresh_board()
	studio.chooser.disabled=false
	composer.placeholder_text="想怎么调整这款游戏？"
	if not saved:
		reset()
	else:
		history.clear()
		composer.text=""
		entry("AGE 助手","已切回项目编辑。可继续试玩，或用对话调整已保存的游戏。",false)
	studio.queue_redraw()
	queue_redraw()

func preview_design(data):
	qa={}
	if not draft:
		studio.catalog.games.append(data.pkg)
		studio.chooser.add_item(data.pkg.game.title)
	draft=data.draft
	if data.pkg.game.template=="agent":
		creation_mode=1
	refresh_board()
	var index=studio.catalog.games.size()-1
	studio.catalog.games[index]=data.pkg
	studio.chooser.set_item_text(index,data.pkg.game.title)
	studio.switch_game(index,0,true)
	studio.set_mode(1)
	composer.placeholder_text="继续调整玩法、难度、名称或配色"
	hints=false

func _ready():
	get_window().focus_entered.connect(refresh_ai)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	position = Vector2(840,0)
	size = Vector2(600,900)
	font_ui = studio.font
	log_view.position = Vector2(32,173)
	log_view.size = Vector2(536,365)
	log_view.scroll_following=true
	log_view.selection_enabled=true
	log_view.add_theme_font_override("normal_font",font_ui)
	log_view.add_theme_font_size_override("normal_font_size",18)
	log_view.add_theme_constant_override("line_separation",6)
	log_view.add_theme_stylebox_override("normal",StyleBoxEmpty.new())
	add_child(log_view)
	composer.position=Vector2(43,679)
	composer.size=Vector2(509,91)
	composer.placeholder_text="想怎么调整这款游戏？"
	composer.wrap_mode=TextEdit.LINE_WRAPPING_BOUNDARY
	composer.add_theme_font_override("font",font_ui)
	composer.add_theme_font_size_override("font_size",18)
	composer.add_theme_color_override("font_color",WHITE)
	composer.add_theme_color_override("font_placeholder_color",MUTED)
	for key in ["normal","focus","read_only"]:
		composer.add_theme_stylebox_override(key,StyleBoxEmpty.new())
	add_child(composer)

func reset():
	qa={}
	hints=true
	history.clear()
	pending.clear()
	composer.text=""
	status=""
	log_view.clear()
	greeting()

func greeting():
	var pkg = studio.pkg
	if pkg.game.template=="agent":
		entry("AGE 助手","已打开「"+pkg.game.title+"」。"+pkg.game.controls+"\n\n可以直接修改玩法、画面、动作和声音。我会先让你试玩，再保存修改。",false)
		return
	var intro = {"sling":"向下拖动发射，击碎底座。可以调整晶塔布局、弹数、伤害和计分规则。","arena":"想减少敌人数量，还是试试新武器？","grid":"可以调整地图、敌人和技能，也可以让我分析这段回放。","lane-flight":"可以调整换道节奏、赛道和护盾。","rhythm-boxing":"可以调整闪避窗口、连招、伤害和打击反馈。"}
	if pkg.game.template=="grid" and pkg.game.get("skill",{}).get("type","")=="system":
		intro.grid="按方向键移动，按 J 使用技能。ECS 检查器的系统页可查看自定义系统触发次数。"
	if pkg.game.scene=="moon-duel":
		intro["rhythm-boxing"]="可以调整刀势、反击时机和连斩节奏。"
	entry("AGE 助手","已打开「"+pkg.game.title+"」。"+intro[pkg.game.template]+"\n\n说说你的想法。我会先展示修改前后的画面，等你确认再保存。",false)

func entry(who,message,keep=true):
	if keep or who!="AGE 助手":
		hints=false
	log_view.push_color(MINT if who in ["AGE 助手","创意 AI"] else Color("ffca81"))
	log_view.add_text(who+"\n")
	log_view.pop()
	log_view.push_color(WHITE)
	log_view.add_text(message+"\n\n")
	log_view.pop()
	if keep:
		history.append({"role":who,"text":message.left(1400)})
		if history.size()>8:
			history.pop_front()

func show_chat(value):
	chat=value
	log_view.visible=value
	composer.visible=value
	if not value:
		composer.release_focus()
	queue_redraw()
	studio.queue_redraw()

func send(kind):
	if ticket:
		if op=="rewind":
			queued=kind
		return
	var question = composer.text.strip_edges()
	if kind=="ask" and pending:
		status="请先应用或放弃当前预览。"
		queue_redraw()
		return
	if kind=="ask" and not question:
		composer.grab_focus()
		return
	status=""
	if not creating and kind=="ask":
		var intent=RegEx.new()
		intent.compile("(想|帮我|请|我要|给我|^)(要|来|再|重新|帮我|创建|制作|开发|做|设计|生成|新建|写|个|一|款|\\s)*(做|创作|制作|开发|生成|设计|新建|创建|写)(一个|一款|个|款|类似|新的)")
		if intent.search(question) and (studio.pkg.game.template!="agent" or "游戏" in question or "新建" in question) and not ("这个游戏" in question or "当前" in question):
			begin_design()
		elif studio.pkg.game.template=="agent":
			begin_design(true)
	if planning() and kind=="ask" and generation_command(question):
		if brief.is_empty():
			status="请先描述想玩的游戏。"
			queue_redraw()
			return
		kind="generate"
	if kind=="generate":
		if not planning():
			return
		if brief.is_empty() and not question:
			status="写下第一条创意，就能直接生成。"
			composer.grab_focus()
			queue_redraw()
			return
	var request = {"op":kind,"game":studio.pkg.game.id,"ms":studio.snap.ms}
	if creating:
		request["draft"]=draft
		request["edit"]=editing
		request["ai"]=creation_mode==1
		if creation_mode==2 and studio.catalog.games[source_index].game.template=="agent":
			request["fork"]=studio.catalog.games[source_index].game.id
		elif creation_mode==2:
			request["base"]=studio.catalog.games[source_index].game.id
	if kind=="save":
		if not pending:
			return
		request.merge(pending,true)
	elif kind in ["ask","generate"]:
		if question.length()>(1200 if creating else 3000):
			status="创意最多 1200 字。" if creating else "消息最多 3000 字。"
			queue_redraw()
			return
		request["message"]=question
		previous_history=history.duplicate(true)
		request["history"]=previous_history
		if planning():
			request["brief"]=brief
		else:
			var state = studio.snap.duplicate(true)
			state["entities"]=state.entities.slice(0,20)
			state["selected"]=studio.chosen
			request["frame"]=state
			if qa and creation_mode==1:
				request["qa"]=qa
		submitted=question
		entry("我",question if question else "根据当前方案生成游戏")
		composer.text=""
	elif not creating:
		entry("本地工具","分析难度" if kind=="analyze" else "试一套新配色",false)
	if creating and kind=="ask":
		kind="discuss" if planning() else ("author" if creation_mode==1 or request.has("fork") else "design")
		request["op"]=kind
	if creating and kind=="publish" and creation_mode==1:
		kind="commit"
		request["op"]=kind
	if planning():
		request.merge({"remember":true,"concept":concept,"staged":kind=="generate","turns":previous_turns.slice(-4),"rounds":rounds})
	request_backend(kind,request)

func request_backend(kind,request):
	if ticket:
		return
	request["op"]=kind
	if kind in ["discuss","generate","author","ask","design"]:
		request["expectedProvider"]=studio.catalog.get("ai",{}).get("provider","codex")
	composer.release_focus()
	var folder = ProjectSettings.globalize_path("res://build/dialogs")
	DirAccess.make_dir_recursive_absolute(folder)
	ticket = str(OS.get_process_id())+str(Time.get_ticks_usec())
	var file = FileAccess.open(folder+"/"+ticket+".in",FileAccess.WRITE)
	if not file:
		status="无法写入 build 目录。"
		ticket=""
		queue_redraw()
		return
	file.store_string(JSON.stringify(request))
	file.close()
	var runtime=preload("res://engine/runtime_path.gd").python()
	op=kind
	status={"discuss":"正在整理你的想法…","generate":"正在制作游戏、绘制美术、生成音效并测试…","author":"Agent 正在编写玩法、美术、动画与声音并测试…","commit":"正在复测并保存项目…","design":"正在设计关卡并自动试玩…" if creation_mode!=1 else "等待 AI 设计并验证关卡…","publish":"正在复测并创建项目…","ask":"等待 AI 回复…","save":"正在复测并保存…","palette":"正在生成对比截图…","analyze":"正在进行四组回放…","playtest":"正在对照模拟并抽查画面…" if request.get("visual",false) else "正在无渲染试玩…","share":"正在验证并导出分享包…","export-media":"正在导出精灵和音效…"}.get(kind,"正在读取项目…")
	if planning():
		studio.board.set_waiting(true,kind=="generate")
	last_elapsed=-1
	started=Time.get_ticks_msec()
	proc=OS.create_process(runtime,[ProjectSettings.globalize_path("res://agent/dialog.py"),ticket],false)
	if proc==-1:
		status="无法启动 Python，请检查安装。"
		ticket=""
		restore_message()
	queue_redraw()

func restore_message():
	if op in ["generate","discuss","author","ask"]:
		history=previous_history
	if op in ["generate","discuss","author","ask"] and not composer.text:
		composer.text=submitted
	studio.board.set_waiting(false,false)

func _process(_delta):
	studio.chooser.disabled = creating or not ticket.is_empty() or not pending.is_empty()
	if not ticket or Time.get_ticks_msec()-last_poll<150:
		return
	last_poll=Time.get_ticks_msec()
	var path="res://build/dialogs/"+ticket+".out"
	if not FileAccess.file_exists(path):
		var elapsed=int((last_poll-started)/1000)
		if op in ["generate","author","commit"] and elapsed!=last_elapsed:
			last_elapsed=elapsed
			var stage_file="res://build/dialogs/"+ticket+".stage"
			var stage=FileAccess.get_file_as_string(stage_file) if FileAccess.file_exists(stage_file) else ""
			var label={"simulation":"正在编写玩法与测试","test":"正在无渲染试玩并核对回放","presentation":"正在制作美术、动画与音效","generate":"AI 正在生成修改","repair":"AI 正在修复验证问题","validate":"正在验证资源、绘图与回放"}.get(stage,"正在处理请求")
			status="%s    ·    %02d:%02d"%[label,int(elapsed/60),elapsed%60]
			queue_redraw()
		if elapsed>=2 and not OS.is_process_running(proc) and not FileAccess.file_exists(path):
			status="请求未完成，请重试。"
			ticket=""
			restore_message()
			queue_redraw()
		return
	var data=JSON.parse_string(FileAccess.get_file_as_string(path))
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	ticket=""
	status=""
	studio.board.set_waiting(false,false)
	if not data or data.has("error"):
		queued=""
		if studio.library.visible:
			studio.library.close()
		if editing and not draft:
			editing=false
			creating=false
			studio.chooser.disabled=false
			composer.placeholder_text="想怎么调整这款游戏？"
		restore_message()
		entry("本地提示",str(data.get("error","无效返回")) if data else "没有收到有效回复。",false)
		queue_redraw()
		return
	if op=="aiStatus":
		studio.catalog.ai=data.ai
		usage_note=""
		queue_redraw()
		return
	if data.has("usage"):
		var total=0
		for item in data.usage:
			total+=int(item.input)+int(item.output)
		usage_note="   ·   %d tokens"%total
		if data.has("estimatedUsd"):
			usage_note+="   ·   约 US$%.4f"%float(data.estimatedUsd)
		elif data.has("estimatedCny"):
			usage_note+="   ·   约 ¥%.3f–%.3f"%data.estimatedCny
	if op=="rewind":
		var next=queued
		queued=""
		if next:
			send(next)
		queue_redraw()
		return
	if op=="shelf":
		studio.library.receive(data)
		queue_redraw()
		return
	if op in ["resume","import"]:
		studio.library.close()
		var edit=data.get("edit",false)
		if edit:
			var found=false
			for i in studio.catalog.games.size():
				if studio.catalog.games[i].game.id==data.pkg.game.id:
					studio.switch_game(i)
					found=true
					break
			if not found:
				entry("本地提示","请重启工作台刷新项目列表。",false)
				return
		begin_design(edit)
		var mem=data.get("memory",data)
		log_view.clear()
		history.clear()
		hints=false
		for item in mem.get("history",[]):
			entry(item.role,item.text)
		brief=mem.get("brief",{})
		if data.has("concept"):
			concept=data.concept
			previous_turns=mem.get("turns",[])
			rounds=int(mem.get("rounds",maxi(1,int(history.size()/2))))
			refresh_board()
		else:
			composer.release_focus()
			preview_design(data)
			entry("本地工具",data.reply,false)
		queue_redraw()
		return
	if op in ["memory","playtest","share","export-media"]:
		entry("本地工具",data.reply,false)
		if data.has("report"):
			qa=data.report
		if data.has("directory"):
			OS.shell_open(data.directory)
		queue_redraw()
		return
	if creating:
		entry("创意 AI" if op=="discuss" else "AGE 助手",data.reply,true)
		if op=="discuss":
			previous_turns.append({"brief":brief,"history":previous_history,"question":submitted})
			concept=data.get("concept","")
			brief=data.brief
			rounds+=1
			composer.placeholder_text="继续聊玩法、操作、美术和声音…"
			refresh_board()
			composer.grab_focus()
			return
		if op in ["publish","commit"]:
			finish_design(true)
		elif data.has("draft"):
			preview_design(data)
		elif editing and not draft:
			creating=false
			editing=false
			studio.chooser.disabled=false
		queue_redraw()
		return
	entry("AGE 助手" if op=="ask" else "本地工具",data.reply,op=="ask")
	if data.has("diff"):
		pending.clear()
		if data.has("revision"):
			pending={"revision":data.revision,"patch":data.patch,"ms":data.diff.ms}
		if data.has("pkg"):
			studio.catalog.games[studio.catalog.selected] = data.pkg
			studio.switch_game(studio.catalog.selected,int(data.diff.ms),true)
		studio.pkg["diff"]=data.diff
		studio.compare.clear()
		if op!="save":
			entry("修改内容",JSON.stringify(data.patch),false)
			studio.set_mode(3)
	queue_redraw()

func line_text(x,y,t,sz=16,col=WHITE):
	draw_string(font_ui,Vector2(x,y),t,HORIZONTAL_ALIGNMENT_LEFT,540,sz,col)

func pill(x,y,w,h,t,on=false):
	var c = MINT if on else (LINE.lightened(0.09) if Rect2(x,y,w,h).has_point(get_local_mouse_position()) else LINE)
	draw_rect(Rect2(x,y,w,h),c)
	draw_string(font_ui,Vector2(x,y+h*0.5+6),t,HORIZONTAL_ALIGNMENT_CENTER,w,16,DARK if on else WHITE)

func _draw():
	draw_rect(Rect2(0,0,600,72),DARK)
	draw_rect(Rect2(0,0,1,900),LINE)
	for i in 4:
		var d=Vector2.from_angle(i*PI/2)
		draw_line(Vector2(46,35),Vector2(46,35)+d*12,MINT,3,true)
	line_text(75,44,"检查器" if not chat else "编辑游戏" if editing else "新建游戏" if creating else "AI 对话",22,MINT if chat else WHITE)
	if not planning():
		pill(405,17,165,38,"ECS 检查器" if chat else "返回 AI 对话")
	if not chat:
		return
	draw_rect(Rect2(1,72,599,828),DARK)
	draw_rect(Rect2(0,71,600,1),LINE)
	draw_rect(Rect2(30,101,540,46),Color("192c33"))
	draw_circle(Vector2(52,124),5,MINT)
	line_text(70,130,(brief.get("title","创意草稿").left(12) if not draft else studio.pkg.game.title.left(12)) if creating else studio.pkg.game.title.left(14),17)
	if creating:
		line_text(336,130,(("创意 AI   ·   制作中" if ticket and op=="generate" else "创意 AI   ·   讨论中") if planning() else "Agent 开发   ·   未保存" if draft and creation_mode==1 else MODES[creation_mode]),15,MINT)
		pill(230,17,148,38,"退出创作")
	else:
		line_text(336,130,studio.stamp(studio.snap.ms)+"   /   "+str(studio.snap.entities.size())+" 实体",15,MINT)
	if hints and creating:
		line_text(31,383,"试试这些创意",15,MUTED)
		for i in 2:
			pill(30,402+i*55,360,43,IDEAS[i] if creation_mode==1 else PROMPTS[i])
	elif hints:
		line_text(31,383,"可以这样问",15,MUTED)
		pill(30,402,337,43,"怎么调整难度，让新手更容易上手？")
		pill(30,457,356,43,"保留玩法，换成夜晚霓虹风格的配色")
	if creating:
		if draft:
			pill(30,557,165,41,"保存游戏",true)
			pill(206,557,165,41,"重新试玩")
			pill(382,557,188,41,"查看原回放" if creation_mode==2 else "查看测试回放")
		elif planning() and rounds>0:
			line_text(31,584,"方案已更新，可以继续补充或修改。",16,MINT)
			pill(382,557,188,41,"生成游戏" if not ticket else "处理中…",not ticket)
		else:
			for i in 3:
				pill(30+i*183,557,174,41,MODES[i],creation_mode==i)
	elif pending:
		pill(30,557,151,41,"应用修改",true)
		pill(192,557,130,41,"放弃预览")
		line_text(344,584,"等待确认",15,Color("ffca81"))
	else:
		if studio.pkg.game.template=="agent":
			pill(30,557,156,41,"查看操作")
			pill(197,557,167,41,"美术与音效")
		else:
			pill(30,557,156,41,"分析难度")
			pill(197,557,167,41,"试一套新配色")
		pill(375,557,195,41,"查看当前状态")
	var hint=["使用内置示例，仅支持部分规则。","由 AI 编写游戏代码和资源，可按需定义玩法。","按当前游戏的关卡和规则创建副本，可改名和换色。"][creation_mode]
	if planning():
		hint="发送只讨论创意，点击「生成游戏」开始制作。"
	line_text(31,636,status if status else hint if creating else "本地工具    ·    不调用 AI" if not pending else "应用前将复测回放，并检查源文件是否变化。",15,MUTED)
	draw_rect(Rect2(30,659,540,173),Color("19222f"))
	draw_rect(Rect2(30,659,540,173),MINT if composer.has_focus() else LINE,false,1)
	line_text(46,808,ai_name()+"   ·   AI 设置"+usage_note,15,MINT)
	pill(429,778,125,40,"发送  ↑" if not ticket else "处理中",not ticket)
	var footer="发送会提交当前配置、状态和最近对话"
	if creating:
		footer="发送需求、源码、记忆和近期对话给 "+ai_name() if creation_mode==1 else "只在本机处理，保存前不会创建游戏项目"
	if studio.pkg.game.template=="agent" and (not creating or creation_mode==2):
		footer="发送需求、源码、记忆和近期对话给 "+ai_name()
	if qa:
		footer="发送需求、源码、记忆、近期对话和试玩报告给 "+ai_name()
	if planning():
		footer="发送创意、方案和近期对话给 "+ai_name()
	line_text(30,868,footer+("  ·  ⌘ + Return" if OS.get_name()=="macOS" else "  ·  Ctrl + Enter"),14,MUTED)

func handle(e):
	if e is InputEventKey:
		if composer.has_focus():
			if e.pressed and not e.echo and e.keycode in [KEY_ENTER,KEY_KP_ENTER] and (e.ctrl_pressed or (OS.get_name()=="macOS" and e.meta_pressed)):
				send("ask")
				get_viewport().set_input_as_handled()
			if e.pressed and e.keycode==KEY_ESCAPE:
				composer.release_focus()
			return true
		return false
	if not e is InputEventMouse:
		return false
	var p=e.position-position
	if p.x<0:
		if e is InputEventMouseButton and e.pressed:
			composer.release_focus()
		return false
	if not (e is InputEventMouseButton and e.pressed and e.button_index==MOUSE_BUTTON_LEFT):
		return chat
	if not planning() and Rect2(405,17,165,38).has_point(p):
		show_chat(not chat)
		return true
	if chat and ticket and op=="rewind" and Rect2(429,778,125,40).has_point(p):
		send("ask")
		return true
	if chat and not ticket:
		if Rect2(36,782,320,42).has_point(p):
			var python=preload("res://engine/runtime_path.gd").python()
			var server=ProjectSettings.globalize_path("res://agent/webstudio.py")
			settings_open=OS.create_process(python,[server,"--settings"],false)!=-1
			status="请在浏览器中保存设置，回到这里后生效。" if settings_open else "无法启动本机 AI 设置。"
			queue_redraw()
			return true
		if creating and Rect2(230,17,148,38).has_point(p):
			finish_design(false)
		elif creating and p.y>=557 and p.y<=598 and p.x>=30 and p.x<=570:
			if planning() and rounds>0:
				if p.x>=382:
					send("generate")
			elif not draft:
				creation_mode=int((p.x-30)/183)
				refresh_board()
				hints=creation_mode!=2
				composer.placeholder_text="换成夕阳配色，改名为《新旅程》" if creation_mode==2 else "说说你的游戏创意"
				queue_redraw()
			elif p.x<200:
				send("publish")
			elif p.x<377:
				studio.set_mode(1)
			else:
				studio.set_mode(0)
				studio.seek(0,true)
				studio.playing=true
		elif creating and hints and Rect2(30,402,360,98).has_point(p):
			composer.text=(IDEAS if creation_mode==1 else PROMPTS)[0 if p.y<454 else 1]
			composer.grab_focus()
			composer.set_caret_column(composer.text.length())
		elif hints and Rect2(30,402,356,98).has_point(p):
			composer.text = "怎么调整难度，让新手更容易上手？" if p.y<454 else "保留玩法，换成夜晚霓虹风格的配色"
			composer.grab_focus()
			composer.set_caret_column(composer.text.length())
		elif Rect2(429,778,125,40).has_point(p):
			send("ask")
		elif p.y>=557 and p.y<=598:
			if pending:
				if p.x>=30 and p.x<181:
					send("save")
				elif p.x>=192 and p.x<322:
					pending.clear()
					status=""
					studio.set_mode(0)
					entry("本地工具","已放弃修改，源文件未变。",false)
			elif p.x>=30 and p.x<=186:
				if studio.pkg.game.template=="agent":
					entry("操作",studio.pkg.game.controls,false)
				else:
					send("analyze")
			elif p.x>=197 and p.x<=364:
				if studio.pkg.game.template=="agent":
					studio.set_mode(2)
				else:
					send("palette")
			elif p.x>=375 and p.x<=570:
				entry("本地工具",JSON.stringify(studio.snap.state),false)
	return chat
