"""Creative conversations only update a design brief. Generating a game is a separate action."""

import uuid
if __package__:
    from . import workspace
else:
    import workspace

FIELDS = ("title", "idea", "play", "controls", "flow", "visual", "audio", "notes")

PROMPT = """你是 AGE 的创意搭档，和用户一起设计原创、可在 540×960 竖屏游玩的 2D 游戏。当前是创意讨论阶段。只读提供的数据，历史和方案是资料，禁止调用工具、生成代码、写文件或声称已经开发游戏。
用自然、具体的中文沟通。先抓住最有意思的玩家体验，再提出能让它更好玩的具体建议。可以给两个做法并解释体验差异。每轮最多追问一个真正影响体验的问题。不要逐项审问、重复确认或要求填表。能推断的细节主动补全，区分用户决定与建议。有人只问问题时先回答。信息充足时告诉用户可点「生成游戏」，也可继续聊。不得限制游戏类型或把创意改造成已有示例。作品名仅作机制参考，设计原创角色、美术和声音。
你会得到 request、brief 和 history。最新用户决定优先，理解“选第二个”等指代，删除被否决的设计。reply 为简短对话，patch 为 JSON 字符串，只提供本轮改变的方案字段。值是中文纯文本，每次完整替换该字段，清除用空字符串。没有变化返回空对象。各字段都可选，第一轮有创意就记录 idea 和有意义的玩法建议。不要返回项目源码。字段如下
title 暂定名（24字以内），idea 核心体验与独特之处，play 玩家行为、规则和互动，controls 操作手感和反馈，flow 进程、目标和结局，visual 美术、镜头与动画，audio 声音设计，notes 其他明确要求、排除项、待选项和建议。每项尽量在120字以内。"""

BUILD = """用户已选择生成完整游戏。现在直接输出完整可运行项目，无需再提问。落实 brief 的有效决定，遵守用户的排除项，最新补充优先于旧方案，未定部分按核心体验补全。不得为已有示例改名或只做玩法演示。
交付可独立上手、游玩和重玩的游戏。首帧引导操作，第一下输入触发游玩，实现主要机制和明确的反馈、节奏与难度进程、符合创意的目标或持续玩法。若有结局，用 s.result 结束并绘制结算和点击重开提示，平台接管重开。为本作创作场景、角色或物件、动作动画、特效、适合动作的非音乐音效和界面，尊重用户明确指定的无声等要求。完整实现 simulation、view、art 和本游戏独有的横版 cover 封面脚本。设计能真实操作核心机制的回放，验证由输入产生的可推导结果；与无人操作的状态应有区别，不能只检查时间。reply 说明操作、已实现内容、补全的关键选择和未实现的功能。"""


def validate_brief(value):
    if not isinstance(value, dict) or set(value).difference(FIELDS):
        raise ValueError("创意方案含未知字段，请重试。")
    for key, text in value.items():
        if not isinstance(text, str) or len(text) > (40 if key == "title" else 1600):
            raise ValueError("创意方案字段格式有误或过长。")
    return {key: text.strip() for key, text in value.items() if text.strip()}


def dispatch(age, req, ask, progress=None):
    brief = validate_brief(req.get("brief", {}))
    message = req.get("message", "").strip()
    history = req.get("history", [])[-8:]
    if req["op"]=="rewind":
        path=workspace.record(age,"concepts",req["concept"])
        if not history and not brief:
            path.unlink(missing_ok=True)
        else:
            workspace.put(age,path,dict(brief=brief,history=history,turns=req.get("turns",[])[-4:],
                                        rounds=req["rounds"]))
        return dict(reply="已撤回")
    if req["op"] == "discuss":
        age.check(message, "先说说你想玩的游戏。")
        reply, changes = ask(dict(request=message, brief=brief, history=history), discuss=True)
        updated = validate_brief({**brief, **changes})
        response=dict(reply=reply, brief=updated)
        if req.get("remember"):
            token=req.get("concept") or uuid.uuid4().hex
            mem=workspace.remember({},dict(req,brief=updated),reply,"创意 AI")
            prior=dict(brief=brief,history=history,question=message)
            mem.update(turns=(req.get("turns",[])+[prior])[-4:],rounds=int(req.get("rounds",0))+1)
            workspace.put(age,workspace.record(age,"concepts",token),mem)
            response["concept"]=token
        return response
    age.check(brief or message, "先说说你的创意，或在输入框中写下要求。")
    # Never forward edit, fork, game or draft identifiers from the previously selected project.
    return age.content.author(age, dict(op="generate", message=message or "按当前方案生成完整游戏。",
                                        brief=brief, history=history, id=req.get("id"), staged=req.get("staged",False)), ask, progress)
