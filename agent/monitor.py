"""Local web analytics. Only accept structured, server-derived event metadata."""
from collections import Counter
from datetime import date, datetime, timedelta
import sqlite3
import time

if __package__:
    from . import hall
else:
    import hall


AI = ("discuss", "generate", "author")
JOBS = (*AI, "commit", "playtest")


class Monitor:
    def __init__(self, store):
        self.store = store
        with store.db() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS visits(
                    id INTEGER PRIMARY KEY, uid INTEGER NOT NULL, stamp REAL NOT NULL,
                    op TEXT NOT NULL, game TEXT, title TEXT);
                CREATE INDEX IF NOT EXISTS visits_time ON visits(stamp);
                CREATE INDEX IF NOT EXISTS journal_time ON journal(stamp);
                CREATE TABLE IF NOT EXISTS job_stats(
                    id INTEGER PRIMARY KEY, uid INTEGER NOT NULL, stamp REAL NOT NULL,
                    op TEXT NOT NULL, service TEXT, entry INTEGER UNIQUE, status TEXT NOT NULL,
                    seconds REAL, tokens INTEGER, usd REAL, cny_low REAL, cny_high REAL);
                CREATE INDEX IF NOT EXISTS jobs_time ON job_stats(stamp);
                CREATE TABLE IF NOT EXISTS monitoring_start(stamp REAL PRIMARY KEY);
            """)
            db.execute("INSERT INTO monitoring_start SELECT ? WHERE NOT EXISTS (SELECT 1 FROM monitoring_start)",
                       (time.time(),))
        self.write_errors = 0

    def write(self, sql, args):
        # A telemetry error must not cause a paid operation to run again.
        try:
            with self.store.db() as db:
                return db.execute(sql, args).lastrowid
        except (sqlite3.Error, OverflowError):
            self.write_errors += 1
            return None

    def visit(self, uid, op, pkg=None):
        if op not in ("visit","hall","arcade"):
            raise ValueError("无效访问事件")
        game = pkg["game"] if pkg else {}
        self.write("INSERT INTO visits(uid,stamp,op,game,title) VALUES(?,?,?,?,?)",
                   (uid,time.time(),op,game.get("id"),game.get("title")))

    def begin(self, uid, op, service, entry):
        if op not in JOBS:
            return None
        return self.write("""INSERT INTO job_stats(uid,stamp,op,service,entry,status)
                          VALUES(?,?,?,?,?,'pending')""",
                          (uid,time.time(),op,service if op in AI else "",entry))

    def end(self, key, result, seconds, blocked):
        if key is None:
            return
        data = result.get("data",{})
        status = "blocked" if blocked else "failed" if "error" in result else "ready"
        usage = data.get("usage") or []
        try:
            tokens = sum(r.get("input",0)+r.get("output",0) for r in usage) if usage else None
            low, high = data.get("estimatedCny") or (None,None)
        except (ValueError,TypeError,AttributeError):
            self.write_errors += 1
            tokens = low = high = None
        self.write("""UPDATE job_stats SET status=?,seconds=?,tokens=?,usd=?,cny_low=?,cny_high=?
                      WHERE id=?""",
                   (status,round(seconds,2),tokens,data.get("estimatedUsd"),low,high,key))

    def report(self, uid, days, exclude_owner):
        if uid != hall.OWNER:
            raise PermissionError("只有本机作者可查看运营统计。")
        if type(days) is not int or days not in (1,7,30) or type(exclude_owner) is not bool:
            raise ValueError("统计范围无效")
        now = time.time()
        today = date.fromtimestamp(now)
        first = today-timedelta(days=days-1)
        start = datetime.combine(first,datetime.min.time()).timestamp()
        daily = {str(first+timedelta(days=i)):Counter() for i in range(days)}
        seen = {day:set() for day in daily}
        users, games, recent, jobs = {}, {}, [], []
        counts, spend, results = Counter(), Counter(), Counter()
        # The journal remains authoritative for production, including pre-upgrade jobs.
        # Only discussions and tests have no journal entry.
        query = """
            SELECT uid,stamp,op,game,title,'ready' status,'' service,NULL seconds,
                   NULL tokens,NULL usd,NULL cny_low,NULL cny_high
              FROM visits WHERE stamp BETWEEN :start AND :now AND uid>:skip
            UNION ALL
            SELECT uid,stamp,op,NULL,NULL,status,service,seconds,tokens,usd,cny_low,cny_high
              FROM job_stats WHERE entry IS NULL AND stamp BETWEEN :start AND :now AND uid>:skip
            UNION ALL
            SELECT j.uid,j.stamp,j.op,j.game,j.title,j.status,j.service,
                   s.seconds,s.tokens,s.usd,s.cny_low,s.cny_high
              FROM journal j LEFT JOIN job_stats s ON s.entry=j.id
              WHERE j.stamp BETWEEN :start AND :now AND j.uid>:skip
            ORDER BY stamp DESC
        """
        with self.store.db() as db:
            since = db.execute("SELECT MIN(stamp) FROM monitoring_start").fetchone()[0]
            for row in db.execute(query, dict(start=start,now=now,skip=hall.OWNER if exclude_owner else 0)):
                user, op, status = row["uid"], row["op"], row["status"]
                day = str(date.fromtimestamp(row["stamp"]))
                stats = daily[day]
                person = users.setdefault(user,Counter())
                if not person:
                    person["last"] = row["stamp"]
                counts[op] += 1
                stats[op] += 1
                person[op] += 1
                if op=="visit":
                    seen[day].add(user)
                if op in AI:
                    stats["messages"] += 1
                    person["messages"] += 1
                    counts["messages"] += 1
                    if status=="blocked":
                        counts["blocked"] += 1
                        stats["blocked"] += 1
                        person["blocked"] += 1
                    if row["tokens"] is not None:
                        spend["reported"] += 1
                        for field in ("tokens","usd","cny_low","cny_high"):
                            spend[field] += row[field] or 0
                if op in hall.CREATION:
                    results[op+"_"+status] += 1
                    if status=="ready":
                        field = {"generate":"created","author":"updated","commit":"saved"}[op]
                        stats[field] += 1
                        person[field] += 1
                        counts[field] += 1
                if op=="arcade" or (op in hall.CREATION and status=="ready"):
                    game = games.setdefault(row["game"],dict(game=row["game"],title=row["title"],opens=0,players=set(),
                                                              updates=0,saves=0,stamp=row["stamp"]))
                    if op=="arcade":
                        game["opens"] += 1
                        game["players"].add(user)
                    if op=="author":
                        game["updates"] += 1
                    if op=="commit":
                        game["saves"] += 1
                if len(recent)<50 or (op in hall.CREATION and len(jobs)<50):
                    item = dict(actor=self.store.display(user),stamp=row["stamp"],op=op,status=status,
                                seconds=row["seconds"],title=row["title"],service=row["service"])
                    if len(recent)<50:
                        recent.append(item)
                    if op in hall.CREATION and len(jobs)<50:
                        jobs.append(item)
        for day, stats in daily.items():
            stats["visitors"] = len(seen[day])
        counts["visitors"] = sum(1 for p in users.values() if p["visit"])
        counts["authors"] = sum(1 for p in users.values() if p["generate"] or p["author"])
        counts["active"] = sum(1 for p in users.values() if now-p["last"]<=300)
        counts["players"] = sum(1 for p in users.values() if p["arcade"])
        for game in games.values():
            game["players"] = len(game["players"])
        return dict(stamp=now,since=since,days=days,counts=counts,spend=spend,results=results,
                    daily=[dict(day=k,**v) for k,v in daily.items()],
                    users=[dict(actor=self.store.display(k),**v) for k,v in users.items()],
                    games=sorted(games.values(),key=lambda g:-g["opens"]),recent=recent,jobs=jobs,
                    writeErrors=self.write_errors)
