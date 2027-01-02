"""Shared AGE instance behind a local HTTPS authentication proxy."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import sys
import threading
from urllib.parse import urlsplit

from . import age, hall, provider, webstudio


ACCOUNT = re.compile(r"[A-Za-z0-9_.-]{1,48}")


class Gateway:
    def __init__(self,origin,admin,secret):
        url=urlsplit(origin)
        age.check(url.scheme=="https" and origin=="https://"+url.netloc and
                  re.fullmatch(r"[a-z0-9.-]+(?::[0-9]{1,5})?",url.netloc) and
                  url.hostname and url.port!=0,"请填写 https://域名，不带路径或末尾斜杠。")
        age.check(ACCOUNT.fullmatch(admin),"管理员账号格式错误")
        age.check(re.fullmatch("[a-f0-9]{64}",secret),"请配置 AGE_PROXY_SECRET，使用 32 字节随机数的十六进制值。")
        self.host=url.netloc
        self.admin=admin
        self.secret=secret
        self.ids={}
        self.lock=threading.Lock()

    def trusted(self,headers):
        keys=headers.get_all("X-AGE-Proxy",[])
        users=headers.get_all("X-AGE-User",[])
        return (len(keys)==len(users)==1 and keys[0].isascii() and
                secrets.compare_digest(keys[0],self.secret) and ACCOUNT.fullmatch(users[0]) is not None)

    def create(self,db,user):
        uid=db.execute("INSERT INTO creators(credential) VALUES(?)",(secrets.token_hex(32),)).lastrowid
        db.execute("INSERT INTO server_accounts VALUES(?,?)",(uid,user))
        return uid

    def bind(self,db,accounts):
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS server_accounts(uid INTEGER PRIMARY KEY, login TEXT UNIQUE NOT NULL)")
        if not db.execute("SELECT 1 FROM creators").fetchone():
            self.create(db,self.admin)
        accounts.update((row["uid"],row["login"]) for row in db.execute("SELECT * FROM server_accounts"))
        age.check(accounts.get(hall.OWNER)==self.admin and
                  len(accounts)==db.execute("SELECT COUNT(*) FROM creators").fetchone()[0],
                  "数据目录属于其他管理员或本地工作台，禁止接管。")
        self.ids={login:uid for uid,login in accounts.items()}

    def login(self,store,user):
        with self.lock:
            if user not in self.ids:
                with store.db() as db:
                    uid=self.create(db,user)
                self.ids[user]=uid
                store.accounts[uid]=user
            return self.ids[user]


def configure(data,service):
    root=data.resolve()
    age.check(data.is_absolute() and not root.is_relative_to(age.ROOT),"请指定安装目录之外的绝对数据路径")
    age.GAMES=root/"games"
    age.OUT=root/"state"
    for folder in (age.GAMES,age.OUT):
        folder.mkdir(parents=True,exist_ok=True)
    os.environ["AGE_PYTHON"]=sys.executable
    provider.SERVER_SERVICE=service


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--origin",required=True)
    p.add_argument("--admin",required=True)
    p.add_argument("--data",type=Path,required=True)
    p.add_argument("--port",type=int,default=8740)
    p.add_argument("--provider",choices=("deepseek","openai"),default="deepseek")
    args=p.parse_args()
    if os.name=="posix":
        os.umask(0o077)
    try:
        gateway=Gateway(args.origin,args.admin,os.environ.pop("AGE_PROXY_SECRET",""))
        configure(args.data,args.provider)
        for service in {"deepseek",args.provider}:
            provider.credential(provider.load(),service=service)
        age.check(shutil.which(age.GODOT),"未找到 Godot，请设置 AGE_GODOT。")
        catalog=age.ROOT/"web/showcase.json"
        examples=json.loads(catalog.read_text("utf-8")) if catalog.is_file() else {}
        with webstudio.Studio(args.port,gateway,examples) as server:
            server.recover_pending()
            print(f"AGE {server.origin} via 127.0.0.1:{server.server_port}",flush=True)
            server.serve_forever()
    except (ValueError,OSError,provider.RequestError) as exc:
        p.error(str(exc))
    except KeyboardInterrupt:
        pass


if __name__=="__main__":
    main()
