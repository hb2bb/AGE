"""Real loopback HTTP, independent upstream login identities, offline model fixtures."""
import http.client
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import time
import unittest
from unittest.mock import patch

from agent import age, dialog, hall, provider, shared, topic, webstudio
from tests.test_webstudio import respond


class SharedTest(unittest.TestCase):
    def setUp(self):
        root=Path(self.enterContext(TemporaryDirectory())).resolve()
        for module,attr in ((age,"OUT"),(age,"GAMES"),(provider,"SERVER_SERVICE")):
            self.enterContext(patch.object(module,attr))
        self.enterContext(patch.dict(os.environ))
        shared.configure(root,"deepseek")
        self.assertEqual(provider.load()["provider"],"deepseek")
        self.enterContext(patch.object(dialog,"ask",side_effect=respond))
        self.review=self.enterContext(patch.object(topic,"review"))
        self.origin="https://games.example.test"
        self.key="a"*64
        self.start()

    def test_openai_only_deployment_starts_without_deepseek(self):
        args=["agent.shared","--origin",self.origin,"--admin","owner","--provider","openai",
              "--data",str(age.OUT.parent/"second"),"--port","0"]
        with patch.dict(os.environ,AGE_PROXY_SECRET=self.key,OPENAI_API_KEY="sk-"+"a"*20), \
                patch.object(shared.sys,"argv",args),patch.object(shared.os,"umask"), \
                patch.object(webstudio.Studio,"serve_forever") as serve:
            os.environ.pop("DEEPSEEK_API_KEY",None)
            shared.main()
            serve.assert_called_once()
            self.assertEqual(provider.load()["provider"],"openai")

    def start(self):
        gateway=shared.Gateway(self.origin,"owner",self.key)
        self.server=self.enterContext(webstudio.Studio(0,gateway))
        self.server.recover_pending()
        threading.Thread(target=self.server.serve_forever,daemon=True).start()
        self.addCleanup(self.server.shutdown)

    def call(self,user,op,*,status=200,headers=None,**data):
        conn=http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=8)
        hdr={"Host":self.server.host,"Origin":self.origin,"Content-Type":"application/json",
             "X-Age":"studio","X-AGE-Proxy":self.key,"X-AGE-User":user,**(headers or {})}
        try:
            conn.request("POST","/api/admin" if op in webstudio.ADMIN_OPS else "/api",json.dumps(dict(op=op,archiveNotice=1,**data)),hdr)
            res=conn.getresponse()
            body=json.loads(res.read())
            self.assertIsNone(res.getheader("Set-Cookie"))
            self.assertEqual(res.status,status,body.get("error"))
            return body
        finally:
            conn.close()

    def wait(self,user,ticket):
        until=time.monotonic()+50
        while time.monotonic()<until:
            result=self.call(user,"poll",**ticket)
            if result["done"]:
                self.assertNotIn("error",result,result.get("error"))
                return result["data"]
            time.sleep(.05)
        self.fail("timeout")

    def test_trusted_proxy_and_reserved_admin(self):
        for bad in [{"Host":"elsewhere"},{"Origin":"http://games.example.test"},{"X-AGE-Proxy":""},
                    {"X-AGE-User":""},{"X-AGE-User":"a b"}]:
            self.call("owner","init",headers=bad,status=403)
        guest=self.call("player","init",uid=1,admin=True)
        self.assertTrue(guest["shared"])
        self.assertFalse(guest["admin"])
        self.assertTrue(self.call("owner","init")["admin"])
        for op in ("monitor","turnSource","conversation","conversations"):
            self.call("player",op,id=1,uid=1,status=403)
        for op in ("aiStatus","aiTest","aiSave","aiForget","aiQuota","recover"):
            self.call("owner",op,status=403)
        with self.assertRaises(ValueError):
            hall.Hall()
        with self.assertRaises(ValueError):
            hall.Hall(shared.Gateway(self.origin,"player",self.key))

    def test_production_and_publication(self):
        first=self.call("alice","init")
        idea=self.wait("alice",self.call("alice","discuss",message="回声游戏需求"))
        self.assertEqual(self.call("bob","hall")["items"],[])
        draft=self.wait("alice",self.call("alice","generate",message="实现游戏",
                                        brief=idea["brief"],concept=idea["concept"]))
        public,=self.call("bob","hallSync")["items"]
        self.assertTrue(self.call("bob","hallSync",latest=public["id"])["unchanged"])
        self.assertNotIn("turn",public)
        self.assertNotIn("thread",public)
        self.assertNotIn("alice",str(public))
        play=self.call("bob","arcade",entry=public["id"])
        self.assertEqual(play["pkg"],draft["pkg"])
        self.assertNotIn("回声游戏需求",str(play))
        self.call("bob","resume",kind="draft",token=draft["draft"],status=400)
        self.assertFalse(self.call("bob","library")["items"])
        self.server.shutdown()
        self.server.server_close()
        self.start()
        self.assertEqual(first["creatorId"],self.call("alice","init")["creatorId"])
        self.assertTrue(self.call("alice","library")["items"])
        listing,=self.call("owner","hall")["items"]
        self.assertNotIn("thread",listing)
        self.assertNotIn("alice",str(listing))
        record,=self.call("owner","monitor")["games"]
        self.assertEqual(record["creator"],"alice")
        turns=self.call("owner","conversation",id=record["thread"])["items"]
        self.assertEqual([r["message"] for r in turns],["回声游戏需求","实现游戏"])
        self.assertEqual(turns[-1]["id"],record["turn"])
        files=self.call("owner","turnSource",id=record["turn"])["files"]
        self.assertIn("simulation.js",files)
        counts=self.call("owner","monitor")["counts"]
        self.assertEqual((counts["created"],counts["hall"],counts["arcade"]),(1,2,1))

    def test_queued_requests_are_archived_before_execution(self):
        release=threading.Event()
        self.review.side_effect=lambda *args:release.wait(8)
        try:
            first=self.call("alice","discuss",message="第一款游戏")
            second=self.call("bob","discuss",message="第二款游戏")
            self.assertEqual(self.call("bob","poll",**second)["stage"],"queued")
            self.assertEqual(self.call("owner","monitor")["queued"],1)
            self.call("alice","poll",status=400,**second)
            self.call("bob","discuss",message="重复提交",status=400)
            self.assertEqual(len(self.call("owner","conversations")["items"]),2)
        finally:
            release.set()
        for user,ticket in (("alice",first),("bob",second)):
            self.wait(user,ticket)
            self.assertEqual(len(self.call(user,"library")["items"]),1)
