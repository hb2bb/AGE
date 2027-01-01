"""DeepSeek integration tests. No real API connection or user preferences."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from agent import age,dialog,provider,webstudio
from tests.test_agent_project import echo_game


transport=provider.request


def result(obj):
    return {"choices":[dict(message=dict(content=json.dumps(obj)),finish_reason="stop")],
            "usage":{"prompt_tokens":16,"completion_tokens":8,"prompt_cache_hit_tokens":4}}


class ProviderTest(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(TemporaryDirectory())).resolve()
        self.path=self.root/"profile/ai.json"
        self.enterContext(patch.object(provider,"settings_path",return_value=self.path))
        self.enterContext(patch.object(age,"GAMES",self.root/"games"))
        self.enterContext(patch.object(age,"OUT",self.root/"build"))
        age.GAMES.mkdir()
        self.fake="sk-"+"fakeForOfflineTest"*2
        self.enterContext(patch.dict(os.environ,DEEPSEEK_API_KEY=self.fake))
        self.cfg=dict(provider.DEFAULTS,provider="deepseek")
        self.request=self.enterContext(patch.object(provider,"request"))
        self.enterContext(patch.object(dialog.sdk,"codex_path",return_value=None))

    def test_api_and_switch(self):
        with webstudio.Studio(0) as server:
            self.assertEqual(server.api(dict(op="aiStatus"))["ai"]["provider"],"codex")
            self.request.return_value=result({"ok":True})
            self.assertTrue(server.api(dict(op="aiTest",config=self.cfg))["connected"])
            self.assertFalse(self.path.exists())
            self.assertEqual(server.api(dict(op="aiSave",config=self.cfg))["ai"]["provider"],"deepseek")
            self.assertNotIn(self.fake,self.path.read_text())
            self.assertNotIn(self.fake,json.dumps(server.api(dict(op="init"))))
            with self.assertRaises(ValueError):
                webstudio.job(dict(op="discuss",expectedProvider="codex",message="旧窗口"),lambda p:None)
            with self.assertRaises(ValueError):
                server.api(dict(op="aiSave",config=dict(self.cfg,code="invalid")))
            self.assertEqual(provider.load()["provider"],"deepseek")
            server.api(dict(op="aiForget",config=self.cfg))
            self.assertEqual(provider.load()["provider"],"codex")

    @unittest.skipUnless(sys.platform=="win32","DPAPI")
    def test_local_credential(self):
        secret=self.fake+"stored"
        self.assertTrue(provider.save(self.cfg,secret)["saved"])
        self.assertNotIn(secret,self.path.read_text())
        self.assertNotIn("protected",provider.public())
        self.assertEqual(provider.credential(provider.load()),secret)
        self.assertFalse(provider.save(self.cfg,forget=True)["saved"])
        self.assertNotIn("protected",provider.load())

    def test_direct_creation_and_web_chat(self):
        provider.save(self.cfg)
        sample=echo_game()
        media={k:sample.pop(k) for k in ("view","art")}
        self.request.side_effect=[result(dict(reply="方案",patch=dict(title="回声环"))),
                                  result(dict(reply="玩法",patch=sample)),
                                  result(dict(reply="画面",patch=media))]
        web=webstudio.job(dict(op="discuss",message="做个声波游戏"),lambda p:None)
        self.assertEqual(web["usage"][0]["model"],provider.FLASH)
        draft=dialog.dispatch(dict(op="generate",id="demo",brief=web["brief"],staged=True))
        self.assertEqual([u["model"] for u in draft["usage"]],[provider.PRO,provider.PRO])
        self.assertEqual(draft["pkg"]["game"]["title"],"回声环")
        req=self.request.call_args.args[1]
        self.assertEqual(req["response_format"],{"type":"json_object"})
        self.assertIn("playtest",json.loads(req["messages"][1]["content"]))
        self.assertNotIn(self.fake,json.dumps(req))
        self.assertFalse((age.GAMES/"demo").exists())

    def test_normalize_colors_and_estimate(self):
        self.assertEqual(provider.expand_view_colors("x='#f0a'; y='#fffc'; z='#abcd11'"),
                         "x='#ff00aa'; y='#ffffffcc'; z='#abcd11'")
        self.assertEqual(provider.estimate([dict(model=provider.FLASH,input=1000000,cached=0,output=1000000)]),[5,10])

    def test_fail_closed(self):
        provider.save(self.cfg)
        for data in [result({"reply":"ok","patch":[]}),result({"patch":{}}),{},
                     {"choices":[{"finish_reason":"length"}]},
                     {"choices":[dict(finish_reason="stop",message=dict(content=" "))]}]:
            self.request.return_value=data
            with self.assertRaises(provider.RequestError):
                dialog.dispatch(dict(op="discuss",message="一局小游戏"))
        self.request.return_value=result(dict(reply="bad",patch={"id":"bad"}))
        with self.assertRaises(ValueError):
            dialog.ask({})
        with patch.object(provider,"request",side_effect=provider.RequestError("余额不足")) as ask:
            with self.assertRaisesRegex(provider.RequestError,"余额不足"):
                dialog.dispatch(dict(op="generate",message="开始",staged=True))
            ask.assert_called_once()

    def test_http_errors_do_not_echo_credentials(self):
        with patch.object(provider.http.client,"HTTPSConnection") as connection:
            connection.return_value.getresponse.return_value.status=401
            with self.assertRaises(provider.RequestError) as exc:
                transport(self.fake,{},5)
            self.assertNotIn(self.fake,str(exc.exception))
            self.assertIn("401",str(exc.exception))
            connection.return_value.close.assert_called_once()
