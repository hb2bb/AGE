"""Local creator identities, private generation journal and read-only arcade releases."""
from contextlib import contextmanager
import hashlib
import json
import secrets
import sqlite3
import threading
import time
import zlib

if __package__:
    from . import age, workspace
else:
    import age, workspace


OWNER = 1
CREATION = ("generate", "author", "commit")


def name(uid):
    return "本机作者" if uid == OWNER else f"创作者 {uid:03d}"


class Hall:
    def __init__(self, gateway=None):
        self.gateway = gateway
        self.accounts = {}
        self.poster_lock = threading.Lock()
        root = workspace.home(age)
        root.mkdir(parents=True, exist_ok=True)
        (root / ".gdignore").touch()
        self.path = root / "hall.sqlite3"
        self.cookie = "age_" + hashlib.sha256(str(self.path).encode()).hexdigest()[:16]
        with self.db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS creators(
                    id INTEGER PRIMARY KEY, credential TEXT UNIQUE NOT NULL);
                CREATE TABLE IF NOT EXISTS recovery(
                    uid INTEGER PRIMARY KEY, digest TEXT UNIQUE NOT NULL, expires REAL NOT NULL);
                CREATE TABLE IF NOT EXISTS access(
                    kind TEXT, key TEXT, uid INTEGER NOT NULL, PRIMARY KEY(kind,key));
                CREATE TABLE IF NOT EXISTS journal(
                    id INTEGER PRIMARY KEY, uid INTEGER NOT NULL, op TEXT NOT NULL,
                    stamp REAL NOT NULL, status TEXT NOT NULL, service TEXT NOT NULL,
                    game TEXT, title TEXT, detail TEXT, revision TEXT);
                CREATE INDEX IF NOT EXISTS by_creator ON journal(uid,id);
                CREATE INDEX IF NOT EXISTS by_game ON journal(game,id);
                CREATE TABLE IF NOT EXISTS published_turns(
                    entry INTEGER PRIMARY KEY, thread INTEGER NOT NULL, turn INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS posters(revision TEXT PRIMARY KEY, frame BLOB NOT NULL);
                CREATE TABLE IF NOT EXISTS packages(revision TEXT PRIMARY KEY, payload BLOB NOT NULL);
            """)

            if gateway:
                gateway.bind(db,self.accounts)
            else:
                age.check(not db.execute("SELECT 1 FROM sqlite_master WHERE name='server_accounts'").fetchone(),
                          "共享数据目录不能用于本机身份登录。")

    def display(self, uid):
        return self.accounts.get(uid,name(uid))

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def identify(self, token, init=False):
        with self.db() as db:
            if token:
                digest = hashlib.sha256(token.encode()).hexdigest()
                row = db.execute("SELECT id FROM creators WHERE credential=?", (digest,)).fetchone()
                if row:
                    return row[0], None
            age.check(init, "请刷新页面以恢复本机创作者身份。")
            token = secrets.token_hex(32)
            digest = hashlib.sha256(token.encode()).hexdigest()
            uid = db.execute("INSERT INTO creators(credential) VALUES(?)", (digest,)).lastrowid
            return uid, token

    def issue_code(self, uid):
        # Only the local launcher can issue a code, never a web request.
        code = secrets.token_hex(10)
        with self.db() as db:
            age.check(db.execute("SELECT 1 FROM creators WHERE id=?", (uid,)).fetchone(), "创作者编号不存在")
            db.execute("INSERT OR REPLACE INTO recovery VALUES(?,?,?)",
                       (uid,hashlib.sha256(code.encode()).hexdigest(),time.time()+600))
        return code

    def recover(self, code):
        age.check(isinstance(code,str) and len(code)==20, "恢复码已失效或不正确。")
        digest = hashlib.sha256(code.encode()).hexdigest()
        token = secrets.token_hex(32)
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT uid FROM recovery WHERE digest=? AND expires>?",(digest,time.time())).fetchone()
            age.check(row, "恢复码已失效或不正确。")
            db.execute("DELETE FROM recovery WHERE uid=?", (row[0],))
            db.execute("UPDATE creators SET credential=? WHERE id=?",
                       (hashlib.sha256(token.encode()).hexdigest(),row[0]))
        return token

    def private(self, uid, items):
        with self.db() as db:
            keys = {(r["kind"], r["key"]):r["uid"] for r in db.execute("SELECT * FROM access")}
        def owned(item):
            if item["kind"] in ("saved","version"):
                return keys.get(("game",item["game"]), OWNER) == uid
            return keys.get((item["kind"],item["token"]), OWNER) == uid
        return [item for item in items if owned(item)]

    def authorize(self, uid, req):
        targets = [(k, req.get(k)) for k in ("game","concept","draft")]
        if req["op"] == "resume":
            kind = req["kind"]
            age.check(kind in ("draft","concept","version"), "无效记录")
            if kind != "version":
                targets.append((kind,req["token"]))
        with self.db() as db:
            for kind, key in targets:
                if not key:
                    continue
                age.check(isinstance(key,str), "无效记录")
                found = db.execute("SELECT uid FROM access WHERE kind=? AND key=?", (kind,key)).fetchone()
                age.check((found[0] if found else OWNER) == uid, "只能编辑自己的项目。其他作品请在游戏大厅试玩。")

    def begin(self, uid, req, service):
        if req["op"] not in CREATION:
            return None
        with self.db() as db:
            return db.execute("""INSERT INTO journal(uid,op,stamp,status,service,game)
                              VALUES(?,?,?,'pending',?,?)""",
                              (uid,req["op"],time.time(),service,req.get("game",""))).lastrowid

    def failed(self, entry, blocked):
        if entry:
            with self.db() as db:
                db.execute("UPDATE journal SET status=? WHERE id=? AND status='pending'",
                           ("blocked" if blocked else "failed",entry))

    def finish(self, uid, entry, data, turn=None):
        pkg = data.get("pkg")
        if entry and pkg and turn and turn.after:
            self.poster(pkg,turn.after["game"].get("cover",""))
        with self.db() as db:
            if turn:
                turn.finish(db,data)
            for kind in ("concept","draft"):
                if data.get(kind):
                    db.execute("INSERT OR IGNORE INTO access VALUES(?,?,?)", (kind,data[kind],uid))
            if not entry:
                if pkg and data.get("draft"):
                    db.execute("INSERT OR IGNORE INTO access VALUES('game',?,?)", (pkg["game"]["id"],uid))
                return
            if not pkg:
                db.execute("UPDATE journal SET status='unchanged' WHERE id=?", (entry,))
                return
            game, rev = pkg["game"], pkg["revision"]
            db.execute("INSERT OR IGNORE INTO access VALUES('game',?,?)", (game["id"],uid))
            payload = zlib.compress(json.dumps(pkg, ensure_ascii=False, allow_nan=False).encode())
            db.execute("INSERT OR IGNORE INTO packages VALUES(?,?)", (rev,payload))
            if turn:
                db.execute("INSERT INTO published_turns VALUES(?,?,?)",(entry,turn.thread,turn.id))
            db.execute("""UPDATE journal SET status='ready',game=?,title=?,detail=?,revision=?
                          WHERE id=? AND uid=?""",
                       (game["id"],game["title"],game["controls"],rev,entry,uid))

    def entries(self, uid, personal, saved, *, management=False):
        # Only metadata leaves the journal. No draft tokens, chat or settings in the catalog.
        with self.db() as db:
            fields = "id,uid,op,stamp,status,service,game,title,detail"
            table = "journal"
            if management and uid == OWNER:
                fields += ",thread,turn"
                table += " LEFT JOIN published_turns ON entry=journal.id"
            if personal:
                rows = db.execute(f"SELECT {fields} FROM {table} WHERE uid=? ORDER BY id DESC",(uid,))
            else:
                rows = db.execute(f"""SELECT {fields} FROM {table} WHERE id IN (
                    SELECT MAX(id) FROM journal WHERE status='ready' GROUP BY game) ORDER BY id DESC""")
            items = []
            for row in rows:
                item = dict(row)
                author = item.pop("uid")
                item["creator"] = (f"创作者 {author:03d}" if self.gateway and not (management and uid == OWNER)
                                   else self.display(author))
                if not personal:
                    item.pop("service")
                items.append(item)
        if not personal:
            seen = {i["game"] for i in items}
            for item in saved:
                if item["game"] not in seen:
                    items.append(dict(id=0, creator=name(OWNER), op="local", stamp=item["order"],
                                      status="ready", game=item["game"], title=item["title"], detail=item["detail"]))
        return sorted(items, key=lambda i:i["stamp"], reverse=True)

    def poster(self, pkg, cover=""):
        revision=pkg["revision"]
        # Never hold a database transaction while the isolated renderer runs.
        with self.poster_lock:
            with self.db() as db:
                cached=db.execute("SELECT frame FROM posters WHERE revision=?",(revision,)).fetchone()
            if cached:
                return json.loads(zlib.decompress(cached[0]))
            result=age.content.make_poster(pkg,cover)
            if result["kind"]!="placeholder":
                frame=zlib.compress(json.dumps(result,ensure_ascii=False,allow_nan=False).encode())
                with self.db() as db:
                    db.execute("INSERT OR IGNORE INTO posters VALUES(?,?)",(revision,frame))
            return result

    def play(self, uid, entry, *, poster=False):
        age.check(type(entry) is int and 0 < entry < 2**63, "无效作品")
        with self.db() as db:
            row = db.execute("""SELECT CASE WHEN ? AND frame IS NOT NULL THEN frame ELSE payload END,
                                     frame IS NOT NULL FROM packages JOIN journal USING(revision)
                              LEFT JOIN posters USING(revision)
                              WHERE id=? AND status='ready' AND
                              (uid=? OR NOT EXISTS (SELECT 1 FROM journal newer WHERE
                               newer.game=journal.game AND newer.status='ready' AND newer.id>journal.id))""",
                             (poster,entry,uid)).fetchone()
            age.check(row, "没有可试玩的版本")
        result=json.loads(zlib.decompress(row[0]))
        return self.poster(result) if poster and not row[1] else result
