"""Loopback-only browser workbench. The browser runs games in QuickJS WASM."""
import argparse
from http.cookies import SimpleCookie
import sqlite3
import http.client
import json
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

if __package__:
    from . import age, creative, dialog, js_worker, sdk, workspace, provider, hall, topic
else:
    import age, creative, dialog, js_worker, sdk, workspace, provider, hall, topic

ROOT = age.ROOT / "web/static"
FILES = {"index.html":"text/html","studio.css":"text/css","app.js":"text/javascript",
         "hall.js":"text/javascript","export.js":"text/javascript","player.js":"text/javascript","vm.js":"text/javascript","license.txt":"text/plain",
         "logo.svg":"image/svg+xml"}
ABI = {"base": js_worker.BASE, "sim": js_worker.SIM, "view": js_worker.VIEW}


def read_project(game, draft=""):
    age.directory(game)
    if draft:
        saved=age.read(workspace.record(age,"drafts",draft))
        pkg=age.validate(saved["pkg"])
        age.check(pkg["game"]["id"]==game,"草稿与项目不匹配")
    else:
        pkg=age.load(game)
    age.check(pkg["game"]["template"]=="agent","仅支持 Agent 项目")
    return pkg


def playable(pkg):
    game=age.gameplay.runtime(pkg["game"])
    return dict(game={k:game[k] for k in ("id","title","controls","config","view","simulation","media")},
                replay=pkg["replay"],revision=age.content.digest(pkg))


def saved_games():
    items=[]
    for d in age.GAMES.iterdir():
        if not d.is_dir():
            continue
        try:
            manifest=age.read(age.directory(d.name)/"game.json")
            if manifest.get("template")=="agent":
                items.append(dict(kind="saved",game=d.name,title=manifest["title"],
                                  detail=manifest["controls"],order=(d/"game.json").stat().st_mtime))
        except (ValueError,TypeError,OSError,KeyError,AttributeError):
            continue
    return sorted(items,key=lambda r:-r["order"])


def library():
    return saved_games()+workspace.shelf(age)["items"]


def job(req,notify):
    if req["op"] in ("discuss","generate","author"):
        return provider.run_task(_job,req,notify)
    return _job(req,notify)


def _job(req,notify):
    if "expectedProvider" in req and req["op"] in ("discuss","generate","author"):
        age.check(req["expectedProvider"]==provider.selected()["provider"],"AI 服务已更改，请重新打开 AI 设置确认。")
    op=req["op"]
    game=req.get("game","")
    draft=req.get("draft","")
    if op=="resume":
        age.check(req["kind"] in ("draft","version","concept"),"无效记录")
        notify("validate")
        data=workspace.dispatch(age,dict(op=op,kind=req["kind"],game=game,token=req["token"]))
        if req["kind"]=="concept" and data.get("project"):
            name=data["project"]
            token=data.get("sourceDraft","")
            try:
                data["pkg"]=read_project(name,token)
                data["draft"]=token
            except (ValueError,OSError):
                data["reply"]="原项目暂不可用，已单独恢复创意方案。"
    elif op=="playtest":
        notify("test")
        age.directory(game)
        return dialog.dispatch(req)
    elif op in ("discuss","generate","author","commit"):
        message=req.get("message","").strip()
        age.check(len(message)<=1200,"请将本轮消息控制在 1200 字以内")
        call=dict(op=op,message=message)
        current=None
        if op=="generate":
            age.check(not game and not draft,"请新建创意后生成")
        if game:
            current=read_project(game,draft)
            age.check(req.get("revision")==age.content.digest(current),"项目已更改，请从「我的游戏」重新打开。")
        if op!="commit":
            brief=creative.validate_brief(req.get("brief",{}))
            token=req.get("concept","")
            # Trust only previously persisted conversation, never a browser-supplied transcript.
            previous={}
            if token:
                previous=age.read(workspace.record(age,"concepts",token))
            elif draft:
                previous=age.read(workspace.record(age,"drafts",draft)).get("memory",{})
            elif game:
                previous=workspace.memory(age,game)
            call["history"]=previous.get("history",[])[-8:]
            age.check(message or (op=="generate" and brief),"请描述你的游戏创意。")
            age.check(current or op!="author","缺少游戏项目")
            notify("review")
            topic.review(op,message,brief,call["history"],current["game"]["title"] if current else "")
        if op=="discuss":
            notify("discuss")
            def discuss(payload,**kwargs):
                if current:
                    g=current["game"]
                    payload["current_game"]={k:g[k] for k in ("title","controls","config")}
                return dialog.ask(payload,**kwargs)
            result=creative.dispatch(age,dict(call,brief=brief,concept=token,remember=True,
                                                rounds=int(req.get("rounds",0))),discuss)
            path=workspace.record(age,"concepts",result["concept"])
            mem=age.read(path)
            if current:
                workspace.put(age,path,dict(mem,project=game,sourceDraft=draft))
            return dict(result,rounds=mem["rounds"],history=mem["history"])
        if op=="generate":
            data=dialog.dispatch(dict(call,brief=brief,staged=True),notify)
        else:
            age.check(current and (draft if op=="commit" else message),"缺少草稿或需求")
            if op=="author":
                if brief:
                    call["brief"]=brief
                if req.get("qa"):
                    call["qa"]=req["qa"]
                call["frame"]=dict(state=req.get("state",{}))
            data=dialog.dispatch(dict(call,game=game,edit=not draft,draft=draft),notify)
    else:
        raise ValueError("未知任务")
    if "pkg" in data:
        data["pkg"]=playable(data["pkg"])
    return data


class Studio(ThreadingHTTPServer):
    def __init__(self,port):
        super().__init__(("127.0.0.1",port),Handler)
        self.origin="http://127.0.0.1:"+str(self.server_port)
        self.lock=threading.Lock()
        self.task=None
        self.results={}
        self.hall=hall.Hall()
        self.reports={}
        self.codex=bool(sdk.codex_path()) if provider.public()["provider"] in ("codex","codex_api") else False

    def api(self,req,uid=hall.OWNER):
        op=req["op"]
        if op=="init":
            return dict(abi=ABI,items=self.hall.private(uid,library()),codex=self.codex,ai=provider.public(),
                        creator=hall.name(uid),admin=uid==hall.OWNER,creatorId=uid)
        if op in ("hall","records"):
            personal=op=="records"
            entries=self.hall.entries(uid,personal,[] if personal else saved_games())
            return dict(items=entries)
        if op=="arcade":
            if req.get("entry"):
                return dict(pkg=self.hall.play(uid,req["entry"]))
            with self.hall.db() as db:
                newer=db.execute("SELECT 1 FROM journal WHERE game=? AND status='ready' LIMIT 1",(req["game"],))
                age.check(not newer.fetchone(),"大厅版本已更新，请重新打开大厅。")
            return dict(pkg=playable(read_project(req["game"])))
        if op=="aiStatus":
            return dict(ai=provider.public(),codex=self.codex)
        if op in ("aiSave","aiTest","aiForget","aiQuota"):
            age.check(uid==hall.OWNER,"只有本机作者可管理 AI 设置。")
            config=req.get("config")
            secret=req.get("key","")
            try:
                if op=="aiQuota":
                    return dict(windows=provider.codex_limits(sdk.codex_path()))
                if op=="aiTest":
                    if provider.validate(config)["provider"]=="codex_api":
                        return dialog.codex_connection(config,secret)
                    return provider.connection(config,secret)
                with self.lock:
                    age.check(not self.task or self.task.get("done"),"请等待当前任务完成。")
                    settings=provider.save(config,secret,forget=op=="aiForget")
                    self.codex=bool(sdk.codex_path()) if settings["provider"] in ("codex","codex_api") else False
                    return dict(ai=settings,codex=self.codex)
            except provider.RequestError as exc:
                raise ValueError(str(exc)) from None
            except OSError:
                raise ValueError("无法写入本机 AI 设置。") from None
        if op=="library":
            return dict(items=self.hall.private(uid,library()))
        self.hall.authorize(uid,req)
        if op=="load":
            return dict(pkg=playable(read_project(req["game"])))
        if op=="poll":
            with self.lock:
                result=self.results.get(uid)
                age.check(result and result["id"]==req["id"],"任务已结束，可在我的游戏中查看")
                return result.copy()
        age.check(op in ("resume","discuss","generate","author","commit","playtest"),"未知操作")
        with self.lock:
            age.check(not self.task or self.task.get("done"),"工作台正在处理另一项任务")
            ticket=secrets.token_hex(16)
            service="" if op=="commit" else provider.selected()["provider"]
            entry=self.hall.begin(uid,req,service)
            self.task=dict(id=ticket,stage="start",done=False)
            self.results[uid]=self.task
            if len(self.results)>24:
                oldest=next(k for k in self.results if k!=uid)
                del self.results[oldest]
                self.reports.pop(oldest,None)
        threading.Thread(target=self.execute,args=(req,uid,entry),daemon=True).start()
        return dict(id=ticket)

    def execute(self,req,uid,entry):
        def progress(stage):
            with self.lock:
                self.task["stage"]=stage
        blocked=False
        try:
            if req["op"]=="author":
                # Reports are server output. Live HUD data contributes numeric state only.
                report=self.reports.get(uid)
                req["qa"]=report[1] if report and report[0]==req.get("revision") else None
                state=req.get("state") or {}
                req["state"]={k:v for k,v in list(state.items())[:50] if k.isidentifier()
                              and len(k)<=50 and type(v) in (int,float,bool)}
            data=job(req,progress)
            if req["op"]=="playtest":
                self.reports[uid]=(req.get("revision"),data["report"])
            self.hall.finish(uid,entry,data)
            out=dict(data=data)
        except (ValueError,dialog.RequestError) as exc:
            blocked=isinstance(exc,topic.Rejected)
            out=dict(error=str(exc)[:500])
        except Exception:
            out=dict(error="处理失败，请检查输入和本机运行环境，或从「我的游戏」恢复草稿。")
        if "error" in out:
            try:
                self.hall.failed(entry,blocked)
            except sqlite3.Error:
                out=dict(error="生成记录写入失败，请检查本机存储空间。")
        with self.lock:
            self.task.update(out,done=True)


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def allowed(self):
        return self.headers.get("Host")=="127.0.0.1:"+str(self.server.server_port)

    def respond(self,body,mime="application/json",code=200):
        if isinstance(body,dict):
            body=json.dumps(body,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
        self.send_response(code)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        if getattr(self,"new_token",None):
            self.send_header("Set-Cookie",f"{self.server.hall.cookie}={self.new_token}; Path=/api; HttpOnly; SameSite=Strict; Max-Age=31536000")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; "
                         "worker-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; "
                         "base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (ConnectionError,OSError):
            pass

    def do_HEAD(self):
        if not self.allowed() or self.path!="/":
            return self.send_error(404)
        self.send_response(200)
        self.send_header("X-AGE-Web","1")
        self.send_header("X-AGE-Hall","1")
        self.end_headers()

    def do_GET(self):
        name="index.html" if self.path=="/" else self.path[1:]
        if not self.allowed() or name not in FILES:
            return self.respond({},code=404)
        self.respond((ROOT/name).read_bytes(),FILES[name])

    def do_POST(self):
        try:
            length=int(self.headers.get("Content-Length",0))
            age.check(0<=length<=140000,"请求过大")
            self.connection.settimeout(10)
            body=self.rfile.read(length)
            if (not self.allowed() or self.headers.get("Origin")!=self.server.origin or self.path!="/api"
                    or self.headers.get("Content-Type")!="application/json" or self.headers.get("X-Age")!="studio"):
                return self.respond({},code=403)
            req=json.loads(body,parse_constant=lambda s:int(s))
            age.check(isinstance(req,dict),"请求格式错误")
            cookies=SimpleCookie(self.headers.get("Cookie",""))
            cookie=cookies.get(self.server.hall.cookie)
            uid,self.new_token=self.server.hall.identify(cookie.value if cookie else "",req["op"]=="init")
            if req["op"]=="recover":
                with self.server.lock:
                    age.check(not self.server.task or self.server.task["done"], "请等待当前创作完成。")
                    self.new_token=self.server.hall.recover(req.get("code"))
                return self.respond({"ok":True})
            self.respond(self.server.api(req,uid))
        except sqlite3.Error:
            self.respond(dict(error="暂时无法读写游戏大厅，请检查本机存储。"),code=503)
        except (ValueError,KeyError,TypeError,OSError,RecursionError) as exc:
            self.respond(dict(error=str(exc)[:280]),code=400)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--port",type=int,default=8731)
    p.add_argument("--no-open",action="store_true")
    p.add_argument("--settings",action="store_true")
    p.add_argument("--recover",type=int,metavar="CREATOR_ID",help="Issue a local one-use identity recovery code")
    args=p.parse_args()
    if args.recover is not None:
        try:
            print("一次性恢复码，10 分钟内有效，请勿分享",hall.Hall().issue_code(args.recover))
        except ValueError as exc:
            p.error(str(exc))
        return
    target="/#ai" if args.settings else "/"
    if not args.no_open and args.port:
        for port in ([8731,8732] if args.port==8731 else [args.port]):
            args.port=port
            conn=http.client.HTTPConnection("127.0.0.1",port,timeout=1)
            try:
                conn.request("HEAD","/")
                res=conn.getresponse()
                if res.getheader("X-AGE-Web")!="1":
                    break
                if res.getheader("X-AGE-Hall")=="1":
                    webbrowser.open("http://127.0.0.1:"+str(port)+target)
                    return
            except (OSError,http.client.HTTPException):
                break
            finally:
                conn.close()
    with Studio(args.port) as server:
        with server.hall.db() as db:
            db.execute("UPDATE journal SET status='interrupted' WHERE status='pending'")
        print("AGE Web Studio  "+server.origin+"/",flush=True)
        if not args.no_open:
            webbrowser.open(server.origin+target)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=="__main__":
    main()
