extends Control

const BG=Color("0c1119")
const CARD=Color("141e2b")
const LINE=Color("29374a")
const LIGHT=Color("edf2fc")
const MUTED=Color("a3b7cc")
const MINT=Color("70e6ca")
const GOLD=Color("ffc984")
const TOPICS={"idea":"核心体验","play":"玩法与规则","controls":"操作与反馈","flow":"目标与进程","visual":"美术与动画","audio":"声音设计","notes":"其他要求与待选项"}
const ACTION=Rect2(603,808,190,54)
var content=RichTextLabel.new()
var font_ui
var brief={}
var rounds=0
var busy=false
var building=false

func _ready():
	size=Vector2(840,900)
	mouse_filter=Control.MOUSE_FILTER_IGNORE
	content.position=Vector2(60,225)
	content.size=Vector2(727,534)
	content.selection_enabled=true
	content.add_theme_font_override("normal_font",font_ui)
	content.add_theme_font_size_override("normal_font_size",19)
	content.add_theme_constant_override("line_separation",6)
	content.add_theme_stylebox_override("normal",StyleBoxEmpty.new())
	add_child(content)

func section(heading,detail,col=MINT):
	content.push_color(col)
	content.push_font_size(17)
	content.add_text(heading+"\n")
	content.pop()
	content.pop()
	content.push_color(LIGHT)
	content.add_text(detail+"\n\n")
	content.pop()

func refresh(plan,count):
	brief=plan
	rounds=count
	content.clear()
	if brief.is_empty():
		section("从一个瞬间开始","你希望玩家在游戏里做什么？哪一刻最让人兴奋？")
		section("一起推敲玩法","在右侧说说你的想法，AI 会结合你的回答提出建议。这里会同步整理玩法、操作、画面和声音。")
		section("准备好就生成","可以继续聊，也可以直接把完整需求写进输入框，点击「生成游戏」。未确定的细节将由 AI 补全。",GOLD)
	else:
		for key in TOPICS:
			if brief.has(key):
				section(TOPICS[key],brief[key],GOLD if key=="notes" else MINT)
	content.scroll_to_line(0)
	queue_redraw()

func set_waiting(waiting,generate):
	busy=waiting
	building=generate
	queue_redraw()

func label_at(x,y,value,px,col,max_width=730):
	draw_string(font_ui,Vector2(x,y),value,HORIZONTAL_ALIGNMENT_LEFT,max_width,px,col)

func _draw():
	draw_rect(Rect2(0,0,840,900),BG)
	draw_rect(Rect2(0,0,840,72),CARD)
	for i in 3:
		draw_rect(Rect2(25+i*10,27-i*4,7,21+i*4),MINT)
	label_at(68,45,"AGE Studio",23,LIGHT)
	label_at(307,44,"01   构思",17,MINT)
	label_at(441,44,"02   生成",17,MINT if building else MUTED)
	label_at(574,44,"03   试玩与调整",17,MUTED)
	label_at(45,129,"游戏创意方案",18,MINT)
	label_at(648,129,"对话   /   %02d 轮"%rounds,16,MUTED)
	var title=brief.get("title","从一句话，到一款游戏" if brief.is_empty() else "未定名的游戏")
	label_at(43,182,title.left(21)+("…" if title.length()>21 else ""),32,LIGHT)
	draw_rect(Rect2(40,203,757,575),CARD)
	draw_rect(Rect2(40,203,4,575),LINE)
	draw_rect(Rect2(40,203,4,68),MINT)
	label_at(45,833,"正在制作并验证游戏" if building else "生成后在这里试玩，确认后再保存",18,LIGHT)
	label_at(45,860,("制作中请保持工作台打开" if building else "正在推敲你的新想法") if busy else "点击生成时，输入框里尚未发送的补充也会一起提交",15,MUTED)
	draw_rect(ACTION,LINE if busy or rounds else MINT)
	var label="生成中…" if building else "讨论中…" if busy else "撤回上一轮" if rounds else "生成游戏   →"
	draw_string(font_ui,Vector2(ACTION.position.x,842),label,HORIZONTAL_ALIGNMENT_CENTER,ACTION.size.x,19,MUTED if busy else LIGHT if rounds else BG)
