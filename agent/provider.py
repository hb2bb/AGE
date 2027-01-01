"""AGE model selection, local credentials and the direct DeepSeek JSON transport."""
import base64
from contextvars import ContextVar
import ctypes
import http.client
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time


class RequestError(subprocess.SubprocessError):
    """No usable response. Do not confuse transport failures with broken game code."""


FLASH="deepseek-flash"
PRO="deepseek-v4-pro"
MODELS=(FLASH,PRO)
DEFAULTS=dict(provider="codex",chat=FLASH,code=PRO)
_current=ContextVar("age_ai_request",default=None)


def settings_path():
    if sys.platform=="win32":
        return Path(os.environ["LOCALAPPDATA"])/"AGE"/"ai.json"
    return Path.home()/".config"/"age-studio"/"ai.json"


class Blob(ctypes.Structure):
    _fields_=[("length",ctypes.c_uint32),("ptr",ctypes.c_void_p)]


def protect(data,*,decrypt=False):
    if sys.platform!="win32":
        raise RequestError("当前系统请在启动 AGE 前设置 DEEPSEEK_API_KEY 环境变量。")
    buf=ctypes.create_string_buffer(data)
    src=Blob(len(data),ctypes.addressof(buf))
    out=Blob()
    api=ctypes.windll.crypt32
    fn=api.CryptUnprotectData if decrypt else api.CryptProtectData
    if not fn(ctypes.byref(src),None,None,None,None,1,ctypes.byref(out)):
        raise RequestError("Windows 无法读取或保护密钥，请在 AI 设置中重新填写。")
    try:
        return ctypes.string_at(out.ptr,out.length)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(out.ptr))


def validate(config):
    if not isinstance(config,dict) or config.get("provider") not in ("codex","deepseek") or any(
            config.get(k) not in MODELS for k in ("chat","code")):
        raise RequestError("请选择支持的 AI 服务和模型。")
    return {k:config[k] for k in DEFAULTS}


def load():
    try:
        raw=json.loads(settings_path().read_text("utf-8"))
    except FileNotFoundError:
        return DEFAULTS.copy()
    except (ValueError,OSError):
        raise RequestError("读取 AGE 的 AI 设置失败。") from None
    result=validate(raw)
    if raw.get("protected"):
        result["protected"]=raw["protected"]
    return result


def public(config=None):
    cfg=config or load()
    return dict(validate(cfg),saved=bool(cfg.get("protected")),env=bool(os.getenv("DEEPSEEK_API_KEY")),
                canStore=sys.platform=="win32")


def credential(cfg,key=""):
    if not isinstance(key,str):
        raise RequestError("密钥格式不正确。")
    key=key.strip()
    if not key and cfg.get("protected"):
        try:
            key=protect(base64.b64decode(cfg["protected"],validate=True),decrypt=True).decode("ascii")
        except (ValueError,TypeError):
            raise RequestError("密钥无法读取，请重新填写。") from None
    key=key or os.getenv("DEEPSEEK_API_KEY","").strip()
    if not re.fullmatch(r"sk-[a-zA-Z0-9_-]{12,250}",key):
        raise RequestError("请在 AI 设置中填写有效的 DeepSeek API Key。")
    return key


def save(config,key="",*,forget=False):
    updated=validate(config)
    old=load()
    if forget:
        updated["provider"]="codex"
    elif key:
        if updated["provider"]!="deepseek":
            raise RequestError("请先选择 DeepSeek。")
        secret=credential({},key)
        updated["protected"]=base64.b64encode(protect(secret.encode("ascii"))).decode("ascii")
    elif old.get("protected"):
        updated["protected"]=old["protected"]
    if updated["provider"]=="deepseek":
        credential(updated)
    path=settings_path()
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False,mode="w",encoding="utf-8") as out:
        json.dump(updated,out)
    tmp=Path(out.name)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
    return public(updated)


def request(key,body,timeout):
    conn=http.client.HTTPSConnection("api.deepseek.com",timeout=timeout)
    try:
        conn.request("POST","/chat/completions",json.dumps(body,ensure_ascii=False).encode(),
                     {"Content-Type":"application/json","Authorization":"Bearer "+key})
        res=conn.getresponse()
        if res.status!=200:
            hint={400:"请求格式或上下文长度不符合模型要求",401:"密钥无效，请重新填写",402:"余额不足，请检查充值状态",
                  403:"访问被拒绝",422:"请检查模型或生成参数",429:"请求过于频繁，请稍后重试",
                  500:"服务暂时异常",503:"服务繁忙，请稍后重试"}
            raise RequestError(f"DeepSeek HTTP {res.status} · "+hint.get(res.status,"请求未成功"))
        data=res.read(4_000_001)
        if len(data)>4_000_000:
            raise RequestError("DeepSeek 返回内容过长，请拆分生成任务。")
        return json.loads(data)
    except TimeoutError:
        raise RequestError("DeepSeek 请求超时，项目没有改动。") from None
    except (OSError,http.client.HTTPException):
        raise RequestError("无法连接 DeepSeek，请检查网络和系统证书。") from None
    except ValueError:
        raise RequestError("DeepSeek 返回内容无法解析。") from None
    finally:
        conn.close()


def connection(config,key=""):
    cfg=validate(config)
    if cfg["provider"]!="deepseek":
        raise RequestError("请选择 DeepSeek。")
    secret=credential(load(),key)
    body=dict(model=cfg["chat"],messages=[dict(role="user",content='Return exactly this JSON object: {"ok":true}')],
              response_format={"type":"json_object"},thinking={"type":"disabled"},max_tokens=32,stream=False)
    data=request(secret,body,30)
    try:
        if json.loads(data["choices"][0]["message"]["content"])!={"ok":True}:
            raise ValueError()
    except (ValueError,IndexError,KeyError,TypeError):
        raise RequestError("DeepSeek 未返回预期的测试结果。") from None
    return dict(connected=True,model=cfg["chat"])


def selected():
    context=_current.get()
    return context[0] if context else load()


def estimate(records):
    # CNY per million tokens at off-peak rates. Peak rates are twice these.
    rates={FLASH:(0.02,1,4),PRO:(0.15,4.5,13.5)}
    total=0
    for record in records:
        cached,miss,out=rates[record["model"]]
        hit=min(record["cached"],record["input"])
        total+=hit*cached+(record["input"]-hit)*miss+record["output"]*out
    return [round(total/1e6,4),round(total*2/1e6,4)]


def run_task(callback,*args,**kwargs):
    """Pin one provider across the discussion, staged generation and any repair."""
    if _current.get() is not None:
        return callback(*args,**kwargs)
    records=[]
    token=_current.set((load(),records))
    try:
        result=callback(*args,**kwargs)
        if records:
            result["usage"]=records
            result["estimatedCny"]=estimate(records)
        return result
    finally:
        _current.reset(token)


FORMAT="""
只输出一个 JSON 对象，必须有 reply 和 patch 两个字段，例如
{"reply":"已整理玩法。","patch":{"title":"星港"}}
reply 为中文字符串。此接口直接使用 JSON 对象作为 patch，覆盖前文中对 patch 字符串的要求。无需修改时 patch 为 {}。
请正确转义 JavaScript 字符串中的换行和引号。禁止 Markdown 标记或多余说明。
"""


def contract(payload):
    phase=payload.get("phase")
    if phase=="simulation":
        return """
本轮仅实现玩法。请先在内部检查合法性，直接生成代码，不输出推理。将所有游戏逻辑、常量和辅助函数放入一个 simulation 字符串，不分文件。只有测试玩家独立放在 modules.test.pilot。patch 首次严格按此形状输出，修复时允许只返回替换字段。
{"title":"…","controls":"…","palette":["#112233","#223344","#334455"],"config":{"seed":7},"simulation":"function init(c){return {cfg:c,started:false,result:''}} function input(s,e){...} function update(s,dt){...}","modules":{"test":{"pilot":"function play(s,ms,config){...}"}},"replay":{"until":4000,"inputs":[[0,"press:220:500"],[80,"release:220:500"]],"expect":{"started":true}}}
重要：init(c) 收到配置。input(s,e) 和 update(s,dt) 没有 config 参数或全局变量！保存到 s.cfg 并只用 s.cfg。init 返回纯数据，所有辅助函数显式传 s。状态不能依赖对象引用共享。测试 play 无法访问模拟脚本的任何全局变量、函数或常量，必须自足，主动发送开始动作，press/release 跨多次调用时根据状态决策。禁止空模块、空字符串代码或多余字段。
expect 只能是直到 until 毫秒时 s 顶层实际存在的字段的精确相等值，数字、非空字符串或布尔，不能填空字符串、表达式、派生条件名，不能临时增加专为回放测试的状态。选择确定且可推算的有效玩家操作导致的游戏变化。时间推进到输入时刻后才执行输入。方向键的 e.key 是 left/right/up/down，空格是 space。所有坐标必须为整数字符串，0≤x≤539，0≤y≤959。回放及自动玩家必须使用画布内的合法坐标。
"""
    if phase=="presentation":
        return """
本轮只返回 patch 的 view 和 art 两个字符串。view 包含所有绘图函数、常量，不能访问 simulation 定义的任何函数和全局变量，只读快照 s。draw(s,ms,config) 需要同时支持初始帧、游戏中、结局。rect 左上坐标；poly 为扁平数字数组，颜色只能6或8位十六进制，禁用 ctx、canvas 和 CSS 色值，不能用CSS，line 宽度必须正，半径非负。字号、文字宽度和间距要适合540宽画布。确保坐标均有限。多做原创角色细节、层次光影和真实动作。
art 是另一个独立环境，function assets(config){return {sprites:{}, sounds:{...}}}。可全部用矢量绘制。音效建议使用 wave 对象或 AGE.fx，事件名与 simulation 内 emit 完全一致。禁止无效音效和不等长的像素行。绘图和素材中不要引用其他脚本中的变量。
"""
    return ""


def expand_view_colors(code):
    # AGE accepts full RGB(A) hex. Expand only whole quoted shorthand colors.
    def expand(match):
        quote,digits=match.groups()
        return quote+"#"+"".join(c*2 for c in digits)+quote
    return re.sub(r"""(["'])#([0-9a-fA-F]{3,4})\1""",expand,code)


def answer(policy,payload,*,author,design,timeout):
    cfg=selected()
    key=credential(cfg)
    model=cfg["code" if author or design else "chat"]
    body=dict(model=model,thinking={"type":"disabled"},stream=False,
              response_format={"type":"json_object"},max_tokens=24000 if author else 4096,
              messages=[dict(role="system",content=policy+FORMAT+(contract(payload) if author else "")),
                        dict(role="user",content=json.dumps(payload,ensure_ascii=False,allow_nan=False))])
    started=time.monotonic()
    data=request(key,body,timeout)
    try:
        choice=data["choices"][0]
        usage=data.get("usage") or {}
        context=_current.get()
        if context is not None:
            context[1].append(dict(model=model,stage=payload.get("phase","repair" if payload.get("repair") else
                                   "author" if author else "chat"),seconds=round(time.monotonic()-started,2),
                                   input=int(usage.get("prompt_tokens",0)),output=int(usage.get("completion_tokens",0)),
                                   cached=int(usage.get("prompt_cache_hit_tokens",0))))
        if choice.get("finish_reason")=="length":
            raise RequestError("DeepSeek 输出达到长度上限，请减少单次需求或采用局部修改。")
        if choice.get("finish_reason")!="stop":
            raise RequestError("DeepSeek 未完成输出，项目未改动。")
        content=choice["message"]["content"]
        if not isinstance(content,str) or not content.strip() or key in content:
            raise ValueError()
        obj=json.loads(content)
        if not isinstance(obj,dict) or set(obj)!={"reply","patch"} or not isinstance(obj["reply"],str):
            raise ValueError()
        patch=obj["patch"]
        if isinstance(patch,str):
            patch=json.loads(patch) if patch.strip() else {}
        if not isinstance(patch,dict):
            raise ValueError()
        if author and isinstance(patch.get("view"),str):
            patch["view"]=expand_view_colors(patch["view"])
        return obj["reply"],patch
    except (TypeError,AttributeError,KeyError,IndexError,ValueError,RecursionError):
        raise RequestError("DeepSeek 未返回完整的 reply 和 patch JSON，请重试或拆分需求。") from None
