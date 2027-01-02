"""AGE model selection, per-service credentials and direct model transports."""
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
import threading
import time
import urllib.error
import urllib.parse
import urllib.request


class RequestError(subprocess.SubprocessError):
    """No usable response. Do not confuse transport failures with broken game code."""


FLASH="deepseek-flash"
PRO="deepseek-v4-pro"
MODELS=(FLASH,PRO)
OPENAI_MODEL=os.environ.get("AGE_OPENAI_MODEL","").strip() or "gpt-6.3-astra"
OPENAI_EFFORT="medium"
DEFAULTS=dict(provider="codex",chat=FLASH,code=PRO,codexModel="",reserve=0)
# Keep the original "protected" field compatible with existing DeepSeek profiles.
SERVICES={"deepseek":("protected","DeepSeek",("DEEPSEEK_API_KEY",)),
          "openai":("openaiProtected","OpenAI",("OPENAI_API_KEY",)),
          "codex_api":("codexProtected","OpenAI",("CODEX_API_KEY","OPENAI_API_KEY"))}
_current=ContextVar("age_ai_request",default=None)


def settings_path():
    if sys.platform=="win32":
        return Path(os.environ["LOCALAPPDATA"])/"AGE"/"ai.json"
    return Path.home()/".config"/"age-studio"/"ai.json"


class Blob(ctypes.Structure):
    _fields_=[("length",ctypes.c_uint32),("ptr",ctypes.c_void_p)]


def protect(data,*,decrypt=False):
    if sys.platform!="win32":
        raise RequestError("当前系统请在启动 AGE 前设置对应服务的密钥环境变量。")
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
    if not isinstance(config,dict) or config.get("provider") not in ("codex",*SERVICES) or any(
            config.get(k) not in MODELS for k in ("chat","code")):
        raise RequestError("请选择支持的 AI 服务和模型。")
    model=config.get("codexModel","")
    if not isinstance(model,str) or model.lower().startswith("sk-") or (model and not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,95}",model)):
        raise RequestError("请填写有效的 Codex 模型 ID，或留空使用默认模型。")
    reserve=config.get("reserve",0)
    if type(reserve) is not int or not 0<=reserve<=100:
        raise RequestError("保留额度应为 0 到 100 的整数。")
    return dict(provider=config["provider"],chat=config["chat"],code=config["code"],codexModel=model,reserve=reserve)


SERVER_SERVICE=None


def load():
    if SERVER_SERVICE:
        return dict(DEFAULTS,provider=SERVER_SERVICE)
    try:
        raw=json.loads(settings_path().read_text("utf-8"))
    except FileNotFoundError:
        return DEFAULTS.copy()
    except (ValueError,OSError):
        raise RequestError("读取 AGE 的 AI 设置失败。") from None
    result=validate(raw)
    for field,_,_ in SERVICES.values():
        if raw.get(field):
            result[field]=raw[field]
    return result


def public(config=None):
    cfg=config or load()
    return dict(validate(cfg),saved=bool(cfg.get("protected")),env=bool(os.getenv("DEEPSEEK_API_KEY")),
                openaiSaved=bool(cfg.get("openaiProtected")),openaiEnv=bool(os.getenv("OPENAI_API_KEY")),
                codexSaved=bool(cfg.get("codexProtected")),codexEnv=bool(os.getenv("CODEX_API_KEY") or os.getenv("OPENAI_API_KEY")),
                canStore=sys.platform=="win32")


def credential(cfg,key="",*,service="deepseek"):
    field,name,variables=SERVICES[service]
    if not isinstance(key,str):
        raise RequestError("密钥格式不正确。")
    key=key.strip()
    if not key and cfg.get(field):
        try:
            key=protect(base64.b64decode(cfg[field],validate=True),decrypt=True).decode("ascii")
        except (ValueError,TypeError):
            raise RequestError("密钥无法读取，请重新填写。") from None
    key=key or next((os.getenv(v,"").strip() for v in variables if os.getenv(v,"").strip()),"")
    if not re.fullmatch(r"sk-[a-zA-Z0-9_-]{12,250}",key):
        raise RequestError(f"请在 AI 设置中填写有效的 {name} API Key。")
    return key


def save(config,key="",*,forget=False):
    updated=validate(config)
    old=load()
    service=updated["provider"]
    for preference in ("codexModel","reserve"):
        if preference not in config:
            updated[preference]=old[preference]
    for field,_,_ in SERVICES.values():
        if old.get(field):
            updated[field]=old[field]
    if service in SERVICES:
        field=SERVICES[service][0]
        if forget:
            updated=old.copy()
            updated.pop(field,None)
            if updated["provider"]==service:
                updated["provider"]="codex"
        else:
            secret=credential(updated,key,service=service)
            if key:
                updated[field]=base64.b64encode(protect(secret.encode("ascii"))).decode("ascii")
    elif key or forget:
        raise RequestError("请先选择使用密钥的 AI 服务。")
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


def cli_env():
    env=os.environ.copy()
    for name in ("CODEX_API_KEY","OPENAI_API_KEY","DEEPSEEK_API_KEY"):
        env.pop(name,None)
    return env


def quota_windows(result):
    buckets=result.get("rateLimitsByLimitId") or {}
    bucket=buckets.get("codex") or result.get("rateLimits") or {}
    if bucket.get("limitId") not in (None,"codex"):
        raise ValueError()
    windows=[]
    for group in ("primary","secondary"):
        window=bucket.get(group)
        if window is None:
            continue
        used=window.get("usedPercent")
        duration=window.get("windowDurationMins")
        if type(used) is not int or used<0 or (duration is not None and type(duration) is not int):
            raise ValueError()
        windows.append(dict(minutes=duration,remaining=max(0,100-used)))
    if not windows:
        raise ValueError()
    return windows


def codex_limits(exe):
    """Read the signed-in account's Codex windows, never account details or credits."""
    if not exe:
        raise RequestError("未找到 Codex CLI。")
    try:
        with tempfile.TemporaryDirectory() as folder, subprocess.Popen(
                [exe,"app-server","--listen","stdio://"],cwd=folder,env=cli_env(),
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as proc:
            def send(**msg):
                proc.stdin.write(json.dumps(msg).encode()+b"\n")
                proc.stdin.flush()
            timer=threading.Timer(35,proc.kill)
            timer.start()
            try:
                info=dict(name="age_studio",title="AGE",version="1.1")
                send(id=1,method="initialize",params=dict(clientInfo=info))
                for line in proc.stdout:
                    msg=json.loads(line)
                    if "method" in msg:
                        continue
                    if msg.get("error"):
                        break
                    if msg.get("id")==1:
                        send(method="initialized")
                        send(id=2,method="account/rateLimits/read")
                    elif msg.get("id")==2:
                        return quota_windows(msg.get("result"))
            finally:
                timer.cancel()
                proc.kill()
    except (OSError,ValueError,TypeError,AttributeError,RecursionError):
        pass
    raise RequestError("无法读取 Codex 订阅额度。请检查 ChatGPT 登录、网络和 CLI 版本。")


def check_reserve(exe,reserve):
    if not reserve:
        return
    remaining=min(w["remaining"] for w in codex_limits(exe))
    if remaining<=reserve:
        raise RequestError(f"Codex 周期剩余 {remaining}%，已达到保留线 {reserve}%，本次请求已停止。")


def request(key,body,timeout,*,openai=False):
    name="OpenAI" if openai else "DeepSeek"
    base=os.environ.get("OPENAI_BASE_URL" if openai else "DEEPSEEK_BASE_URL","").strip()
    if openai:
        url=(base.rstrip("/")+("/responses" if base.rstrip("/").endswith("/v1") else "/v1/responses")) if base else "https://api.openai.com/v1/responses"
    else:
        url=(base.rstrip("/")+"/chat/completions") if base else "https://api.deepseek.com/chat/completions"
    hint={400:"请求格式或上下文长度不符合模型要求",401:"密钥无效，请重新填写",402:"余额不足，请检查充值状态",
          403:"访问被拒绝",422:"请检查模型或生成参数",429:"请求过于频繁，请稍后重试",
          500:"服务暂时异常",503:"服务繁忙，请稍后重试"}
    if openai:
        hint[403]="请检查模型访问权限和 Responses 写入权限"
        hint[404]="模型不可用，请检查项目权限"
    payload_bytes=json.dumps(body,ensure_ascii=False).encode()
    headers={"Content-Type":"application/json","Authorization":"Bearer "+key}
    if os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or os.environ.get("HTTP_PROXY") or os.environ.get("http_proxy"):
        req=urllib.request.Request(url,data=payload_bytes,headers=headers,method="POST")
        try:
            with urllib.request.urlopen(req,timeout=timeout) as res:
                data=res.read(4_000_001)
            if len(data)>4_000_000:
                raise RequestError(name+" 返回内容过长，请拆分生成任务。")
            return json.loads(data)
        except urllib.error.HTTPError as exc:
            if openai and exc.code==429:
                message=exc.read(16384)
                if any(code in message for code in (b"insufficient_quota",b"credit_balance_exhausted",b"billing_hard_limit")):
                    hint[429]="可用额度不足或达到密钥限额，请检查 API 账单"
            raise RequestError(f"{name} HTTP {exc.code} · "+hint.get(exc.code,"请求未成功")) from None
        except TimeoutError:
            raise RequestError(name+" 请求超时，项目没有改动。") from None
        except (OSError,http.client.HTTPException,urllib.error.URLError) as exc:
            if isinstance(getattr(exc,"reason",None),TimeoutError):
                raise RequestError(name+" 请求超时，项目没有改动。") from None
            raise RequestError("无法连接 "+name+"，请检查网络和系统证书。") from None
        except ValueError:
            raise RequestError(name+" 返回内容无法解析。") from None
    parsed=urllib.parse.urlsplit(url)
    conn_cls=http.client.HTTPConnection if parsed.scheme=="http" else http.client.HTTPSConnection
    conn=conn_cls(parsed.netloc,timeout=timeout)
    try:
        conn.request("POST",parsed.path+(("?"+parsed.query) if parsed.query else ""),payload_bytes,headers)
        res=conn.getresponse()
        if res.status!=200:
            if openai and res.status==429:
                message=res.read(16384)
                if any(code in message for code in (b"insufficient_quota",b"credit_balance_exhausted",b"billing_hard_limit")):
                    hint[429]="可用额度不足或达到密钥限额，请检查 API 账单"
            raise RequestError(f"{name} HTTP {res.status} · "+hint.get(res.status,"请求未成功"))
        data=res.read(4_000_001)
        if len(data)>4_000_000:
            raise RequestError(name+" 返回内容过长，请拆分生成任务。")
        return json.loads(data)
    except TimeoutError:
        raise RequestError(name+" 请求超时，项目没有改动。") from None
    except (OSError,http.client.HTTPException):
        raise RequestError("无法连接 "+name+"，请检查网络和系统证书。") from None
    except ValueError:
        raise RequestError(name+" 返回内容无法解析。") from None
    finally:
        conn.close()


def connection(config,key=""):
    cfg=validate(config)
    if cfg["provider"]=="openai":
        secret=credential(load(),key,service="openai")
        result,_=responses(secret,"Return exactly this JSON object: {\"reply\":\"OK\",\"patch\":\"{}\"}",{},512,60)
        if result!={"reply":"OK","patch":"{}"}:
            raise RequestError("OpenAI 未返回预期的连接测试结果。")
        return dict(connected=True,model=OPENAI_MODEL)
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


def estimate_usd(records):
    """Standard short-context GPT-6.3 Astra text rates, USD per million tokens."""
    total=0
    for r in records:
        if r["model"]!="gpt-6.3-astra" or r["input"]>272000 or r.get("tier","default") not in ("default","standard",None):
            return None
        cached=r["cached"]
        writes=r.get("cacheWrite",0)
        long_writes=r.get("cacheWrite12h",0)
        regular=r["input"]-cached-writes
        if min(regular,cached,writes-long_writes,long_writes,r["output"])<0:
            return None
        total+=regular*8+cached*0.4+(writes-long_writes)*10+long_writes*20+r["output"]*40
    return round(total/1e6,6)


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
            if selected()["provider"]=="deepseek":
                result["estimatedCny"]=estimate(records)
            elif selected()["provider"]=="openai":
                usd=estimate_usd(records)
                if usd is not None:
                    result["estimatedUsd"]=usd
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
本轮只返回 patch 的 view、art 和 cover 三个字符串。cover 独立实现 function cover(config)，横版 512×288，使用同一套绘图指令绘制本游戏的原创封面。view 包含所有绘图函数、常量，不能访问 simulation 定义的任何函数和全局变量，只读快照 s。draw(s,ms,config) 需要同时支持初始帧、游戏中、结局。rect 左上坐标；poly 为扁平数字数组，颜色只能6或8位十六进制，禁用 ctx、canvas 和 CSS 色值，不能用CSS，line 宽度必须正，半径非负。字号、文字宽度和间距要适合540宽画布。确保坐标均有限。多做原创角色细节、层次光影和真实动作。
art 是另一个独立环境，function assets(config){return {sprites:{}, sounds:{...}}}。可全部用矢量绘制。音效建议使用 wave 对象或 AGE.fx，事件名与 simulation 内 emit 完全一致。禁止无效音效和不等长的像素行。绘图和素材中不要引用其他脚本中的变量。
"""
    return ""


def expand_view_colors(code):
    # AGE accepts full RGB(A) hex. Expand only whole quoted shorthand colors.
    def expand(match):
        quote,digits=match.groups()
        return quote+"#"+"".join(c*2 for c in digits)+quote
    return re.sub(r"""(["'])#([0-9a-fA-F]{3,4})\1""",expand,code)


def structured_response(key,policy,text,limit,timeout,*,model,effort,name,schema):
    body=dict(model=model,store=False,instructions=policy,input=text,
              text=dict(format=dict(type="json_schema",name=name,strict=True,schema=schema)),
              reasoning=dict(effort=effort),max_output_tokens=limit)
    data=request(key,body,timeout,openai=True)
    try:
        if data["status"]!="completed":
            raise RequestError("OpenAI 输出未完成，请拆分需求后重试。")
        parts=[part for item in data["output"] if item["type"]=="message" for part in item["content"]]
        if len(parts)!=1 or parts[0]["type"]!="output_text":
            raise ValueError()
        return json.loads(parts[0]["text"]),data
    except (TypeError,ValueError,KeyError,RecursionError):
        raise RequestError("OpenAI 未返回有效的结构化结果。") from None


def responses(key,policy,payload,limit,timeout):
    schema=json.loads(Path(__file__).with_name("chat_schema.json").read_text("utf-8"))
    obj,data=structured_response(key,policy,json.dumps(payload,ensure_ascii=False,allow_nan=False),
                                 limit,timeout,model=OPENAI_MODEL,effort=OPENAI_EFFORT,name="age_reply",schema=schema)
    try:
        if (not isinstance(obj,dict) or set(obj)!={"reply","patch"} or
                not all(isinstance(v,str) and key not in v for v in obj.values())):
            raise ValueError()
        usage=data.get("usage") or {}
        details=usage.get("input_tokens_details") or {}
        return obj,dict(input=int(usage.get("input_tokens",0)),output=int(usage.get("output_tokens",0)),
                        cached=int(details.get("cached_tokens",0)),cacheWrite=int(details.get("cache_write_tokens",0)),
                        cacheWrite12h=int((details.get("cache_write_tokens_details") or {}).get("ttl_12h_tokens",0)),
                        effort=OPENAI_EFFORT,tier=data.get("service_tier"))
    except (TypeError,ValueError,KeyError,AttributeError,RecursionError):
        raise RequestError("OpenAI 未返回有效的结构化结果。") from None


def openai_answer(cfg,policy,payload,author,timeout):
    key=credential(cfg,service="openai")
    if author:
        policy+="\n"+contract(payload)
    policy+="\n最终必须将 patch 对象序列化为 JSON 字符串，未修改时为 \"{}\"。"
    start=time.monotonic()
    obj,usage=responses(key,policy,payload,12000 if author else 4096,timeout)
    context=_current.get()
    if context:
        context[1].append(dict(model=OPENAI_MODEL,stage=payload.get("phase","author" if author else "chat"),
                               seconds=round(time.monotonic()-start,2),**usage))
    try:
        patch=json.loads(obj["patch"]) if obj["patch"].strip() else {}
        if not isinstance(patch,dict) or key in json.dumps(patch):
            raise ValueError()
    except (ValueError,RecursionError):
        raise RequestError("OpenAI 返回的项目修改格式无效。") from None
    if author:
        for field in ("view","cover"):
            if isinstance(patch.get(field),str):
                patch[field]=expand_view_colors(patch[field])
    return obj["reply"],patch


def answer(policy,payload,*,author,design,timeout):
    cfg=selected()
    if cfg["provider"]=="openai":
        return openai_answer(cfg,policy,payload,author,timeout)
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
        if author:
            for field in ("view","cover"):
                if isinstance(patch.get(field),str):
                    patch[field]=expand_view_colors(patch[field])
        return obj["reply"],patch
    except (TypeError,AttributeError,KeyError,IndexError,ValueError,RecursionError):
        raise RequestError("DeepSeek 未返回完整的 reply 和 patch JSON，请重试或拆分需求。") from None
