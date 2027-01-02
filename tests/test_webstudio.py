"""Browser API and creator tests without network providers or personal projects."""
import http.client
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch

from agent import webstudio as web, age, dialog
from tests.test_agent_project import echo_game


def respond(payload,**opts):
    if opts.get("discuss"):
        return "讨论记录已更新",dict(title="回声环",idea="点击两次",flow=payload["request"])
    if payload.get("phase")=="simulation":
        return "模拟完成",{k:v for k,v in echo_game().items() if k not in ("view","art")}
    if payload.get("phase")=="presentation":
        return "完成",dict(view=echo_game()["view"],art=echo_game()["art"],
                            cover="""function cover(c){rect(0,0,W,H,'#101539');
                            for(let i=7;i>0;i--)circle(W/2,H/2,20*i,i%2?'#38dcca':'#101539');
                            sprite('spark',W/2,H/2,30)}""")
    return "已编辑",dict(title="声波港",edits=[dict(field="cover",find="#38dcca",replace="#ff8256")])


class BrowserTest(unittest.TestCase):
    def setUp(self):
        root=Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(patch.object(age,"GAMES",root/"games"))
        self.enterContext(patch.object(age,"OUT",root/"build"))
        self.enterContext(patch.object(dialog,"ask",side_effect=respond))
        age.GAMES.mkdir()
        self.review=self.enterContext(patch.object(web.topic,"review"))

    def test_http(self):
        with patch.object(web.sdk,"codex_path",return_value=None):
            server=web.Studio(0)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.shutdown)
        def request(path,method="GET",op="init",**extra):
            conn=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=3)
            headers={"Origin":server.origin,"Content-Type":"application/json","X-Age":"studio",**extra}
            conn.request(method,path,json.dumps(dict(op=op)) if method=="POST" else None,headers)
            res=conn.getresponse()
            out=(res.status,res.read())
            conn.close()
            return out
        _,owner=server.hall.identify("",True)
        _,guest=server.hall.identify("",True)
        auth={"Cookie":server.hall.cookie+"="+owner}
        other={"Cookie":server.hall.cookie+"="+guest}
        self.assertEqual(request("/api/admin-session",**other)[0],403)
        self.assertEqual(request("/api/admin-session",**auth)[0],303)
        self.assertEqual(request("/admin",**auth)[0],200)
        self.assertEqual(request("/admin",**other)[0],403)
        for filename in web.ADMIN_FILES:
            self.assertEqual(request("/"+filename)[0],404)
            self.assertEqual(request("/admin/"+filename,**other)[0],403)
            self.assertEqual(request("/admin/"+filename,**auth)[0],200)
        self.assertEqual(request("/api/admin","POST","init",**auth)[0],403)
        self.assertEqual(request("/api/admin","POST","monitor")[0],403)
        for op in web.ADMIN_OPS:
            self.assertEqual(request("/api/admin","POST",op,**other)[0],403)
            self.assertEqual(request("/api","POST",op,**auth)[0],403)
        report=json.loads(request("/api/admin","POST","monitor",**auth)[1])
        self.assertEqual(report["counts"].get("visit",0),0)
        for filename in web.FILES:
            self.assertEqual(request("/"+filename)[0],200)
        for path in ("/../games","/agent/dialog.py","/.age-studio","/node_modules"):
            self.assertEqual(request(path)[0],404)
        self.assertEqual(request("/api","POST",Origin="https://example.org")[0],403)
        self.assertEqual(request("/api","POST",Host="other.local")[0],403)
        self.assertEqual(request("/api","POST",**{"X-Age":""})[0],403)
        self.assertEqual(json.loads(request("/api","POST")[1])["items"],[])
        dialog.ask.assert_not_called()

    def test_author(self):
        stages=[]
        def request(**q):
            return web.job(q,stages.append)
        one=request(op="discuss",message="做回声游戏")
        two=request(op="discuss",message="不限时间",brief=one["brief"],concept=one["concept"])
        self.assertEqual(web.library()[0]["kind"],"concept")
        draft=request(op="generate",brief=two["brief"])
        self.assertIn("presentation",stages)
        self.assertEqual(draft["pkg"]["game"]["title"],"回声环")
        self.assertNotIn("art",draft["pkg"]["game"])
        args=dict(game=draft["pkg"]["game"]["id"],draft=draft["draft"],revision=draft["pkg"]["revision"])
        with patch.object(age.content,"compile_media",side_effect=AssertionError("compiled media")):
            qa=request(op="playtest",**args)
            self.assertEqual(qa["report"]["mode"],"headless")
        with self.assertRaisesRegex(ValueError,"已更改"):
            request(op="playtest",**dict(args,revision="outdated"))
        self.assertEqual(request(op="playtest",visual=True,**args)["report"]["mode"],"visual")
        original=request(op="commit",**args)
        saved=dict(game=args["game"],revision=original["pkg"]["revision"])
        edit=request(op="author",message="改名",**saved)
        self.assertEqual(edit["pkg"]["game"]["title"],"声波港")
        self.assertEqual(web.read_project(args["game"])["game"]["title"],"回声环")
        with self.assertRaisesRegex(ValueError,"已更改"):
            request(op="commit",draft=edit["draft"],**saved)
        request(op="commit",draft=edit["draft"],game=args["game"],revision=edit["pkg"]["revision"])
        self.assertEqual(web.read_project(args["game"])["game"]["title"],"声波港")

    def test_reject_unexpected_requests(self):
        for q in [dict(op="import",path="test.age"),dict(op="author",game="../../x"),dict(op="commit",game="x",draft="../"),
                  dict(op="generate",game="example"),dict(op="discuss",message="a"*1201)]:
            with self.assertRaises(ValueError):
                web.job(q,lambda phase:None)
        dialog.ask.assert_not_called()
