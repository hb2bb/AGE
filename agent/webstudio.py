"""Loopback-only browser workbench. The browser runs games in QuickJS WASM."""
import argparse
import base64
from collections import deque
import hashlib
from http.cookies import CookieError, SimpleCookie
import os
import sqlite3
import http.client
import json
import secrets
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

if __package__:
    from . import age, creative, dialog, js_worker, sdk, workspace, provider, hall, topic, monitor, transcript
else:
    import age, creative, dialog, js_worker, sdk, workspace, provider, hall, topic, monitor, transcript

ROOT = age.ROOT / "web/static"
FILES = {"index.html":"text/html","studio.css":"text/css","app.js":"text/javascript",
         "ui.js":"text/javascript",
         "covers.js":"text/javascript","hall.js":"text/javascript","export.js":"text/javascript","player.js":"text/javascript","vm.js":"text/javascript","license.txt":"text/plain",
         "logo.svg":"image/svg+xml"}
ADMIN_FILES={"admin.html":"text/html","monitor.js":"text/javascript","monitor.css":"text/css",
             "transcript.js":"text/javascript","transcript.css":"text/css"}
ADMIN_OPS=("monitor","conversations","conversation","turnSource")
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


def job(req,notify,turn=None):
    if req["op"] in ("discuss","generate","author"):
        return provider.run_task(_job,req,notify,turn)
    return _job(req,notify,turn)


def _job(req,notify,turn=None):
    def author_ask(payload,**kwargs):
        reply,patch=dialog.ask(payload,**kwargs)
        if turn:
            turn.step(payload,reply,patch)
        return reply,patch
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
            data=dialog.dispatch(dict(call,brief=brief,staged=True),notify,author_ask=author_ask)
        else:
            age.check(current and (draft if op=="commit" else message),"缺少草稿或需求")
            if op=="author":
                if brief:
                    call["brief"]=brief
                if req.get("qa"):
                    call["qa"]=req["qa"]
                call["frame"]=dict(state=req.get("state",{}))
            data=dialog.dispatch(dict(call,game=game,edit=not draft,draft=draft),notify,author_ask=author_ask)
        if turn and "pkg" in data:
            turn.after=data["pkg"]
            if op=="author":
                turn.before=current
    else:
        raise ValueError("未知任务")
    if "pkg" in data:
        data["pkg"]=playable(data["pkg"])
    return data


class Studio(ThreadingHTTPServer):
    def __init__(self,port,gateway=None,examples=None,host="127.0.0.1",allowed_hosts=None):
        self.examples=examples or {}
        self.gateway=gateway
        self.allowed_hosts=allowed_hosts
        self.hall=hall.Hall(gateway)
        admin_user=os.environ.get("AGE_ADMIN_USER","").strip()
        admin_pass=os.environ.get("AGE_ADMIN_PASS","").strip()
        self.admin_auth=(admin_user,admin_pass) if (admin_user and admin_pass and not gateway) else None
        self.admin_cookie_name="age_admin_auth"
        self.admin_token=(hashlib.sha256(f"age-admin-v1:{admin_user}:{admin_pass}:{self.hall.path}".encode()).hexdigest()
                          if self.admin_auth else "")
        self.waiting=deque()
        self.lock=threading.Lock()
        self.task=None
        self.results={}
        self.monitor=monitor.Monitor(self.hall)
        self.archive=transcript.Archive(self.hall)
        self.live=None
        self.reports={}
        self.codex=bool(sdk.codex_path()) if provider.public()["provider"] in ("codex","codex_api") else False

        super().__init__((host,port),Handler)
        self.host=gateway.host if gateway else host+":"+str(self.server_port)
        self.origin="https://"+self.host if gateway else "http://"+self.host

    def recover_pending(self):
        with self.hall.db() as db:
            for table in ("journal","job_stats","transcript_turns"):
                db.execute(f"UPDATE {table} SET status='interrupted' WHERE status='pending'")

    def catalog(self,uid,*,management=False):
        entries=self.hall.entries(uid,False,[] if self.gateway else saved_games(),management=management)
        published={item["game"] for item in entries}
        for slug,pkg in self.examples.items():
            if slug not in published:
                game=pkg["game"]
                entries.append(dict(id=0,op="example",stamp=0,status="ready",game=slug,
                                    title=game["title"],detail=game["controls"],creator="AGE 精选"))
        return entries

    def api(self,req,uid=hall.OWNER):
        op=req["op"]
        if self.gateway and op in ("aiStatus","aiSave","aiTest","aiForget","aiQuota","recover"):
            raise PermissionError()
        if op in ("conversations","conversation","turnSource"):
            return self.archive.read(uid,req)
        if op=="monitor":
            exclude=req.get("excludeOwner",False)
            report=self.monitor.report(uid,req.get("days",7),exclude)
            if self.gateway:
                report["shared"]=True
            catalog=self.catalog(uid,management=True)
            indexed={item["game"]:item for item in report["games"]}
            if not exclude:
                report["catalogSize"]=len(catalog)
            for item in catalog:
                game=indexed.get(item["game"])
                if game is None:
                    if exclude:
                        continue
                    game=dict(game=item["game"],title=item["title"],stamp=None,
                              saves=0,updates=0,opens=0,players=0)
                    report["games"].append(game)
                game["creator"]=item["creator"]
                if item.get("thread"):
                    game.update(thread=item["thread"],turn=item["turn"])
            with self.lock:
                if self.waiting:
                    report["queued"]=sum(1 for _,actor,*_ in self.waiting if not exclude or actor!=hall.OWNER)
                active=self.live
                if active and not (exclude and active["uid"]==hall.OWNER):
                    report["live"]=dict(actor=self.hall.display(active["uid"]),op=active["op"],
                                        stage=self.task["stage"],started=active["started"])
            return report
        if op=="init":
            data=dict(abi=ABI,items=self.hall.private(uid,library()),codex=self.codex,ai=provider.public(),
                      shared=bool(self.gateway),creator=self.hall.display(uid),admin=uid==hall.OWNER,creatorId=uid,archive=True)
            self.monitor.visit(uid,"visit")
            return data
        if op in ("hall","hallSync","records"):
            if op=="hallSync" and self.gateway:
                with self.hall.db() as db:
                    latest=db.execute("SELECT MAX(id) FROM journal WHERE status='ready'").fetchone()[0]
                if "latest" in req and req["latest"]==latest:
                    return dict(unchanged=True)
            personal=op=="records"
            entries=self.hall.entries(uid,True,[]) if personal else self.catalog(uid)
            if op=="hall":
                self.monitor.visit(uid,"hall")
            return dict(items=entries)
        if op in ("arcade","poster"):
            if req.get("entry"):
                if op=="poster":
                    return self.hall.play(uid,req["entry"],poster=True)
                pkg=self.hall.play(uid,req["entry"])
            else:
                age.check(not self.gateway or req["game"] in self.examples,"请从大厅选择已发布的游戏。")
                with self.hall.db() as db:
                    newer=db.execute("SELECT 1 FROM journal WHERE game=? AND status='ready' LIMIT 1",(req["game"],))
                    age.check(not newer.fetchone(),"大厅版本已更新，请重新打开大厅。")
                if req["game"] in self.examples:
                    pkg=self.examples[req["game"]].copy()
                    frame=pkg.pop("poster",None)
                    if op=="poster":
                        return frame or self.hall.poster(pkg)
                else:
                    source=read_project(req["game"])
                    pkg=playable(source)
                    if op=="poster":
                        return self.hall.poster(pkg,source["game"].get("cover",""))
            self.monitor.visit(uid,"arcade",pkg)
            return dict(pkg=pkg)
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
            age.check(self.results.get(uid,{}).get("done",True),"你的上一项任务尚未完成。")
            age.check(len(self.waiting)<23,"当前队列已满，请稍后再试。")
            ticket=secrets.token_hex(16)
            service="" if op=="commit" else provider.selected()["provider"]
            turn=self.archive.begin(uid,req,service)
            entry=self.hall.begin(uid,req,service)
            metric=self.monitor.begin(uid,op,service,entry)
            self.results.pop(uid,None)
            self.results[uid]=dict(id=ticket,stage="queued",done=False)
            self.waiting.append((req,uid,entry,metric,turn))
            if len(self.results)>48:
                oldest=next(k for k,v in self.results.items() if v["done"])
                del self.results[oldest]
                self.reports.pop(oldest,None)
            if not self.live:
                self.start_next()
        return dict(id=ticket)

    def start_next(self):
        # Called under lock. Godot and project persistence share a single writer.
        if self.waiting:
            args=self.waiting.popleft()
            req,uid=args[:2]
            self.live=dict(uid=uid,op=req["op"],started=time.time())
            self.task=self.results[uid]
            self.task["stage"]="start"
            threading.Thread(target=self.execute,args=args,daemon=True).start()

    def execute(self,req,uid,entry,metric,turn):
        started=time.monotonic()
        def progress(stage):
            with self.lock:
                self.task["stage"]=stage
        blocked=False
        diagnostic=None
        try:
            if req["op"]=="author":
                # Reports are server output. Live HUD data contributes numeric state only.
                report=self.reports.get(uid)
                req["qa"]=report[1] if report and report[0]==req.get("revision") else None
                state=req.get("state") or {}
                req["state"]={k:v for k,v in list(state.items())[:50] if k.isidentifier()
                              and len(k)<=50 and type(v) in (int,float,bool)}
            data=job(req,progress,turn)
            if req["op"]=="playtest":
                self.reports[uid]=(req.get("revision"),data["report"])
            self.hall.finish(uid,entry,data,turn)
            out=dict(data=data)
        except (ValueError,dialog.RequestError) as exc:
            blocked=isinstance(exc,topic.Rejected)
            diagnostic=str(exc)[:500]
            out=dict(error=dialog.creator_error(exc))
            if isinstance(exc,age.content.CreationFailure) or dialog.technical(diagnostic):
                out["kind"]="creation"
        except Exception:
            out=dict(error="处理失败，请检查输入和服务运行环境，或从「我的游戏」恢复草稿。")
        if "error" in out:
            try:
                if turn:
                    turn.fail(diagnostic or out["error"],blocked)
                self.hall.failed(entry,blocked)
            except sqlite3.Error:
                out=dict(error="生成记录写入失败，请检查服务存储空间。")
        self.monitor.end(metric,out,time.monotonic()-started,blocked)
        # Billing belongs to the admin report, including when a client resumes a job.
        if "data" in out:
            for field in ("usage","estimatedUsd","estimatedCny"):
                out["data"].pop(field,None)
        with self.lock:
            self.live=None
            self.task.update(out,done=True)
            self.start_next()


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def allowed(self):
        hosts=self.headers.get_all("Host",[])
        if len(hosts)!=1:
            return False
        host_ok=(hosts[0]==self.server.host if self.server.allowed_hosts is None
                 else ("*" in self.server.allowed_hosts or hosts[0] in self.server.allowed_hosts))
        return host_ok and (not self.server.gateway or self.server.gateway.trusted(self.headers))

    def check_admin_auth(self):
        if not self.server.admin_auth:
            return False,False
        try:
            cookie=SimpleCookie(self.headers.get("Cookie","")).get(self.server.admin_cookie_name)
            if cookie and secrets.compare_digest(cookie.value,self.server.admin_token):
                return True,False
        except CookieError:
            pass
        auth=self.headers.get("Authorization","")
        if auth.startswith("Basic "):
            try:
                raw=base64.b64decode(auth[6:].strip(),validate=True).decode("utf-8")
                user,sep,pwd=raw.partition(":")
                expected_user,expected_pwd=self.server.admin_auth
                if sep and secrets.compare_digest(user,expected_user) and secrets.compare_digest(pwd,expected_pwd):
                    return True,True
            except (ValueError,UnicodeDecodeError):
                pass
        return False,False

    def require_admin_basic(self):
        body="需要管理员账号密码登录。".encode("utf-8")
        self.send_response(401)
        self.send_header("WWW-Authenticate",'Basic realm="AGE Admin", charset="UTF-8"')
        self.send_header("Content-Type","text/plain; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (ConnectionError,OSError):
            pass

    def respond(self,body,mime="application/json",code=200):
        if isinstance(body,dict):
            body=json.dumps(body,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode()
        self.send_response(code)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        if getattr(self,"new_token",None):
            self.send_header("Set-Cookie",f"{self.server.hall.cookie}=; Path=/admin; Max-Age=0; HttpOnly; SameSite=Strict")
            self.send_header("Set-Cookie",f"{self.server.hall.cookie}={self.new_token}; Path=/api; HttpOnly; SameSite=Strict; Max-Age=31536000")
        if getattr(self,"set_admin_cookie",False):
            self.send_header("Set-Cookie",f"{self.server.admin_cookie_name}={self.server.admin_token}; Path=/; HttpOnly; SameSite=Strict; Max-Age=2592000")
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
        self.send_header("X-AGE-Monitor","1")
        self.send_header("X-AGE-Archive","1")
        self.send_header("X-AGE-Admin-Page","1")
        self.end_headers()

    def redirect(self,target,token=None):
        self.send_response(303)
        self.send_header("Location",target)
        self.send_header("Cache-Control","no-store")
        if token:
            self.send_header("Set-Cookie",f"{self.server.hall.cookie}={token}; Path=/admin; HttpOnly; SameSite=Strict")
        if getattr(self,"set_admin_cookie",False):
            self.send_header("Set-Cookie",f"{self.server.admin_cookie_name}={self.server.admin_token}; Path=/; HttpOnly; SameSite=Strict; Max-Age=2592000")
        self.end_headers()

    def admin_page(self):
        # The original local identity cookie is confined to /api. Verify it there
        # before granting a session cookie scoped to the standalone admin UI.
        bootstrap=self.path=="/api/admin-session"
        gateway=self.server.gateway
        if self.server.admin_auth:
            ok,should_set=self.check_admin_auth()
            if not ok:
                return self.require_admin_basic()
            self.set_admin_cookie=should_set
            if bootstrap:
                return self.redirect("/admin")
        else:
            try:
                if gateway:
                    if bootstrap or self.headers["X-AGE-User"]!=gateway.admin:
                        raise PermissionError()
                else:
                    cookie=SimpleCookie(self.headers.get("Cookie","")).get(self.server.hall.cookie)
                    if not cookie and self.path in ("/admin","/admin/"):
                        return self.redirect("/api/admin-session")
                    if not cookie or self.server.hall.identify(cookie.value)[0]!=hall.OWNER:
                        raise PermissionError()
                    if bootstrap:
                        return self.redirect("/admin",cookie.value)
            except (PermissionError,ValueError,CookieError):
                return self.respond("仅限管理员访问。请使用管理员账号或本机作者的浏览器。".encode(),"text/plain",403)
            except sqlite3.Error:
                return self.respond({},code=503)
        name="admin.html" if self.path in ("/admin","/admin/") else self.path[7:]
        if name not in ADMIN_FILES:
            return self.respond({},code=404)
        self.respond((ROOT/name).read_bytes(),ADMIN_FILES[name])

    def do_GET(self):
        if not self.allowed():
            return self.respond({},code=404)
        if self.path in ("/admin","/api/admin-session") or self.path.startswith("/admin/"):
            return self.admin_page()
        name="index.html" if self.path=="/" else self.path[1:]
        if name not in FILES:
            return self.respond({},code=404)
        self.respond((ROOT/name).read_bytes(),FILES[name])

    def do_POST(self):
        try:
            length=int(self.headers.get("Content-Length",0))
            age.check(0<=length<=140000,"请求过大")
            self.connection.settimeout(10)
            body=self.rfile.read(length)
            host=self.headers.get("Host","")
            origins=self.headers.get_all("Origin",[])
            valid_origin=(origins==[self.server.origin] if self.server.allowed_hosts is None
                          else (len(origins)==1 and origins[0] in (f"http://{host}",f"https://{host}")))
            if (not self.allowed() or not valid_origin or self.path not in ("/api","/api/admin")
                    or self.headers.get("Content-Type")!="application/json" or self.headers.get("X-Age")!="studio"):
                return self.respond({},code=403)
            req=json.loads(body,parse_constant=lambda s:int(s))
            age.check(isinstance(req,dict),"请求格式错误")
            management=self.path=="/api/admin"
            if management!=(req["op"] in ADMIN_OPS):
                raise PermissionError()
            if management and self.server.admin_auth:
                ok,should_set=self.check_admin_auth()
                if not ok:
                    return self.require_admin_basic()
                self.set_admin_cookie=should_set
                uid=hall.OWNER
            elif self.server.gateway:
                uid=self.server.gateway.login(self.server.hall,self.headers["X-AGE-User"])
            else:
                cookies=SimpleCookie(self.headers.get("Cookie",""))
                cookie=cookies.get(self.server.hall.cookie)
                try:
                    uid,self.new_token=self.server.hall.identify(cookie.value if cookie else "",req["op"]=="init")
                except ValueError:
                    if management:
                        raise PermissionError() from None
                    raise
            if management and uid!=hall.OWNER:
                raise PermissionError()
            if req["op"] in monitor.AI:
                age.check(req.get("archiveNotice")==1,"创作记录规则已更新，请刷新页面查看后再发送。")
            if req["op"]=="recover" and not self.server.gateway:
                with self.server.lock:
                    age.check(not self.server.task or self.server.task["done"], "请等待当前创作完成。")
                    self.new_token=self.server.hall.recover(req.get("code"))
                return self.respond({"ok":True})
            self.respond(self.server.api(req,uid))
        except PermissionError:
            self.respond(dict(error="无权查看此页面。"),code=403)
        except sqlite3.Error:
            self.respond(dict(error="暂时无法读写游戏大厅，请检查服务存储。"),code=503)
        except (ValueError,KeyError,TypeError,OSError,RecursionError,CookieError) as exc:
            self.respond(dict(error=dialog.creator_error(exc)[:280]),code=400)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--host",default=os.environ.get("AGE_HOST","127.0.0.1"))
    p.add_argument("--port",type=int,default=8731)
    p.add_argument("--no-open",action="store_true")
    view=p.add_mutually_exclusive_group()
    view.add_argument("--settings",action="store_true")
    view.add_argument("--admin",action="store_true",help="Open the administrator dashboard")
    p.add_argument("--recover",type=int,metavar="CREATOR_ID",help="Issue a local one-use identity recovery code")
    args=p.parse_args()
    raw_hosts=os.environ.get("AGE_ALLOWED_HOSTS","").strip()
    allowed_hosts={h.strip() for h in raw_hosts.split(",") if h.strip()} if raw_hosts else None
    if args.recover is not None:
        try:
            print("一次性恢复码，10 分钟内有效，请勿分享",hall.Hall().issue_code(args.recover))
        except ValueError as exc:
            p.error(str(exc))
        return
    target="/admin" if args.admin else "/#ai" if args.settings else "/"
    if not args.no_open and args.port:
        for port in ([8731,8732,8733] if args.port==8731 else [args.port]):
            args.port=port
            conn=http.client.HTTPConnection("127.0.0.1",port,timeout=1)
            try:
                conn.request("HEAD","/")
                res=conn.getresponse()
                if res.getheader("X-AGE-Web")!="1":
                    break
                if res.getheader("X-AGE-Admin-Page")=="1":
                    webbrowser.open("http://127.0.0.1:"+str(port)+target)
                    return
            except (OSError,http.client.HTTPException):
                break
            finally:
                conn.close()
    with Studio(args.port,host=args.host,allowed_hosts=allowed_hosts) as server:
        server.recover_pending()
        print("AGE Web Studio  "+server.origin+"/",flush=True)
        if not args.no_open:
            webbrowser.open(server.origin+target)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=="__main__":
    main()
