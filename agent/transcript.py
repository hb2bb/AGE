"""Private transcript and source history for web authoring. Never included in game packages."""
import difflib
import hashlib
import json
import re
import time
import zlib

if __package__:
    from . import age, hall
else:
    import age, hall


ACTION = ("discuss","generate","author","commit","playtest")
SECRET = re.compile(r"(?i)(?:sk-[a-z0-9_-]{12,}|gh[pousr]_[\w-]{20,}|github_pat_[\w-]{20,}|"
                    r"bearer\s+[a-z0-9._~+/-]{10,}=?|"
                    r"(?:api[_ -]?key|access[_ -]?token|password|密码|密钥)[\"']?\s*[:=：]\s*[\"']?[^\"'\s,;]{5,})")


def clean(text):
    return SECRET.sub("[已隐藏凭据]",text)


PRIVATE_FIELD = re.compile(r"(?i)^(api[_ -]?key|(?:access|refresh)[_ -]?token|authorization|password|密码|密钥)$")


def sanitize(value):
    if isinstance(value,str):
        return clean(value)
    if isinstance(value,list):
        return [sanitize(v) for v in value]
    if isinstance(value,dict):
        return {clean(k):"[已隐藏凭据]" if PRIVATE_FIELD.fullmatch(k) else sanitize(v)
                for k,v in value.items()}
    return value


def compressed(value):
    return zlib.compress(json.dumps(sanitize(value),ensure_ascii=False,allow_nan=False).encode())


def source(db,pkg):
    if not pkg:
        return None
    game, files = age.content.split(pkg["game"])
    files = sanitize(files)
    files["game.json"] = json.dumps(sanitize(game),ensure_ascii=False,indent=2)
    files["tests/replay.json"] = json.dumps(sanitize(pkg["replay"]),ensure_ascii=False,indent=2)
    blob = zlib.compress(json.dumps(files,ensure_ascii=False,allow_nan=False).encode())
    key = hashlib.sha256(blob).hexdigest()
    db.execute("INSERT OR IGNORE INTO transcript_sources VALUES(?,?)",(key,blob))
    return key


def links(data):
    for kind in ("concept","draft","game","session"):
        value=data.get(kind)
        if isinstance(value,str) and value:
            yield hashlib.sha256((kind+"="+value).encode()).hexdigest()


class Turn:
    def __init__(self,store,uid,req,service):
        self.store,self.uid=store,uid
        self.before=self.after=None
        msg=req.get("message","") if req["op"] in ("discuss","generate","author") else ""
        age.check(isinstance(msg,str) and len(msg)<=1200,"请将本轮消息控制在 1200 字以内")
        with store.db() as db:
            refs=list(links(req))
            thread=None
            for ref in refs:
                row=db.execute("SELECT thread FROM transcript_links WHERE uid=? AND ref=?",(uid,ref)).fetchone()
                if row:
                    thread=row[0]
                    break
            if not thread:
                thread=db.execute("INSERT INTO transcripts(uid,title) VALUES(?,?)",
                                  (uid,clean(msg)[:48] or "游戏创作")).lastrowid
            self.thread=thread
            self.bind(db,refs)
            self.id=db.execute("""INSERT INTO transcript_turns(thread,stamp,op,service,message,status)
                              VALUES(?,?,?,?,?,'pending')""",
                              (thread,time.time(),req["op"],service if msg or req["op"]=="generate" else "",
                               clean(msg))).lastrowid

    def bind(self,db,refs):
        db.executemany("INSERT OR IGNORE INTO transcript_links(uid,ref,thread) VALUES(?,?,?)",
                       [(self.uid,ref,self.thread) for ref in refs])

    def step(self,payload,reply,patch):
        # Persist structured output before validation, including patches later repaired.
        # Do not retain model input, system prompts, credentials or provider traces.
        stage="repair" if payload.get("repair") else payload.get("phase","author")
        with self.store.db() as db:
            db.execute("""INSERT INTO transcript_steps(turn,stage,stamp,body) VALUES(?,?,?,?)""",
                       (self.id,stage,time.time(),compressed(dict(reply=reply,patch=patch))))

    def finish(self,db,data):
        game=data.get("pkg",{}).get("game",{})
        self.bind(db,links(dict(concept=data.get("concept"),draft=data.get("draft"),game=game.get("id"))))
        title=game.get("title") or data.get("brief",{}).get("title")
        if title:
            db.execute("UPDATE transcripts SET title=? WHERE id=?",(clean(title),self.thread))
        db.execute("""UPDATE transcript_turns SET status='ready',reply=?,brief=?,original=?,result=?
                      WHERE id=?""",(clean(data.get("reply","")),compressed(data["brief"]) if "brief" in data else None,
                                    source(db,self.before),source(db,self.after),self.id))

    def fail(self,error,blocked):
        with self.store.db() as db:
            db.execute("""UPDATE transcript_turns SET status=?,reply=? WHERE id=? AND status='pending'""",
                       ("blocked" if blocked else "failed",clean(error),self.id))


class Archive:
    def __init__(self,store):
        self.store=store
        with store.db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS transcripts(
                    id INTEGER PRIMARY KEY, uid INTEGER NOT NULL, title TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS transcript_links(
                    uid INTEGER, ref TEXT, thread INTEGER NOT NULL, PRIMARY KEY(uid,ref));
                CREATE TABLE IF NOT EXISTS transcript_turns(
                    id INTEGER PRIMARY KEY, thread INTEGER NOT NULL, stamp REAL NOT NULL,
                    op TEXT, service TEXT, message TEXT, reply TEXT, status TEXT,
                    brief BLOB, original TEXT, result TEXT);
                CREATE INDEX IF NOT EXISTS turns_by_thread ON transcript_turns(thread,id);
                CREATE TABLE IF NOT EXISTS transcript_sources(key TEXT PRIMARY KEY, body BLOB NOT NULL);
                CREATE TABLE IF NOT EXISTS transcript_steps(
                    id INTEGER PRIMARY KEY, turn INTEGER NOT NULL, stage TEXT, stamp REAL, body BLOB);
                CREATE INDEX IF NOT EXISTS steps_by_turn ON transcript_steps(turn,id);
            """)

    def begin(self,uid,req,service):
        if req["op"] in ACTION:
            return Turn(self.store,uid,req,service)

    def read(self,uid,req):
        if uid!=hall.OWNER:
            raise PermissionError("仅本机作者可读取创作记录。")
        op=req["op"]
        with self.store.db() as db:
            if op=="conversations":
                rows=db.execute("""SELECT c.id,c.uid,c.title,max(t.stamp) stamp,count(*) turns,
                                count(t.result) versions FROM transcripts c JOIN transcript_turns t
                                ON t.thread=c.id GROUP BY c.id ORDER BY stamp DESC,c.id DESC""")
                return dict(items=[dict(row,actor=self.store.display(row["uid"])) for row in rows])
            key=req.get("id")
            age.check(type(key) is int and 0<key<2**63,"无效记录")
            if op=="conversation":
                rows=db.execute("""SELECT id,stamp,op,service,message,reply,status,
                                   result IS NOT NULL hasSource,brief IS NOT NULL hasBrief,
                                   EXISTS(SELECT 1 FROM transcript_steps s WHERE s.turn=t.id) hasSteps
                                   FROM transcript_turns t WHERE thread=? ORDER BY id""",(key,))
                return dict(items=[dict(row) for row in rows])
            age.check(op=="turnSource","未知记录")
            row=db.execute("SELECT original,result,brief FROM transcript_turns WHERE id=?",(key,)).fetchone()
            age.check(row,"未找到这轮对话")
            def files(key):
                if not key:
                    return {}
                b=db.execute("SELECT body FROM transcript_sources WHERE key=?",(key,)).fetchone()
                return json.loads(zlib.decompress(b[0]))
            before,after=files(row["original"]),files(row["result"])
            stages=[dict(stage=s["stage"],stamp=s["stamp"],**json.loads(zlib.decompress(s["body"])))
                    for s in db.execute("SELECT * FROM transcript_steps WHERE turn=? ORDER BY id",(key,))]
            brief=json.loads(zlib.decompress(row["brief"])) if row["brief"] else None
        changes={}
        if before and after:
            for path in sorted(before.keys()|after.keys()):
                if before.get(path)!=after.get(path):
                    diff=difflib.unified_diff(before.get(path,"").splitlines(keepends=True),
                                              after.get(path,"").splitlines(keepends=True),
                                              "a/"+path,"b/"+path)
                    changes[path]="".join(line if line.endswith("\n") else line+"\n" for line in diff)
        return dict(files=after,changes=changes,steps=stages,brief=brief)
