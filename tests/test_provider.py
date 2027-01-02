"""AI settings and provider integration tests. No real API connection or user preferences."""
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
        self.enterContext(patch.object(webstudio.topic,"review"))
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
        media["cover"]="function cover(){rect(0,0,W,H,'#264684');circle(256,144,90,'#ffc688')}"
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

    def test_codex_key_is_only_sent_to_child(self):
        secret="sk-proj-"+"test"*7
        cfg=dict(provider.DEFAULTS,provider="codex_api",codexModel="codex-example",reserve=100)
        def fake_cli(args,**kw):
            self.assertNotIn(secret,str(args))
            self.assertNotIn(secret,kw["input"].decode())
            self.assertEqual(kw["env"]["CODEX_API_KEY"],secret)
            for name in ("OPENAI_API_KEY","OPENAI_BASE_URL","DEEPSEEK_API_KEY"):
                self.assertNotIn(name,kw["env"])
            self.assertTrue(Path(kw["env"]["CODEX_HOME"]).is_dir())
            self.assertEqual(args[args.index("--model")+1],"codex-example")
            age.write(Path(args[args.index("-o")+1]),dict(reply="OK",patch="{}"))
            return dialog.subprocess.CompletedProcess(args,0)
        with patch.dict(os.environ,OPENAI_API_KEY=secret,CODEX_API_KEY="",OPENAI_BASE_URL="bad"), \
                patch.object(dialog.sdk,"codex_path",return_value="codex"), \
                patch.object(dialog.subprocess,"run",side_effect=fake_cli) as run, \
                patch.object(provider,"codex_limits") as quota, webstudio.Studio(0) as server:
            self.assertTrue(server.api(dict(op="aiTest",config=cfg,key=secret))["connected"])
            self.assertFalse(self.path.exists())
            status=server.api(dict(op="aiSave",config=cfg))
            self.assertTrue(status["ai"]["codexEnv"])
            self.assertNotIn(secret,json.dumps(status)+self.path.read_text())
            self.assertEqual(dialog.ask({},author=True),("OK",{}))
            self.assertEqual(run.call_count,2)
            quota.assert_not_called()
            self.request.assert_not_called()
            os.environ["OPENAI_API_KEY"]=""
            with self.assertRaisesRegex(provider.RequestError,"OpenAI"):
                dialog.ask({})
            self.assertEqual(run.call_count,2)
            self.assertFalse(Path(run.call_args.kwargs["env"]["CODEX_HOME"]).exists())
            with self.assertRaises(provider.RequestError):
                provider.save(dict(cfg,codexModel=secret))

    @unittest.skipUnless(sys.platform=="win32","DPAPI")
    def test_separate_keys_migrate_and_remove(self):
        provider.save(self.cfg,self.fake)
        raw=json.loads(self.path.read_text())
        for field in ("codexModel","reserve"):
            raw.pop(field)
        self.path.write_text(json.dumps(raw))
        other=self.fake+"codex"
        cfg=dict(provider.DEFAULTS,provider="codex_api")
        public=provider.save(cfg,other)
        self.assertTrue(public["saved"] and public["codexSaved"])
        self.assertNotIn(self.fake,json.dumps(public)+self.path.read_text())
        self.assertEqual(provider.credential(provider.load(),service="codex_api"),other)
        self.assertEqual(provider.credential(provider.load()),self.fake)
        self.assertEqual(provider.save(self.cfg,forget=True)["provider"],"codex_api")
        self.assertNotIn("protected",provider.load())
        self.assertTrue(provider.public()["codexSaved"])
        self.assertEqual(provider.save(cfg,forget=True)["provider"],"codex")
        self.assertFalse(provider.public()["codexSaved"])

    def test_codex_key_errors_never_fall_back_or_leak(self):
        cfg=dict(provider.DEFAULTS,provider="codex_api")
        with patch.object(dialog.sdk,"codex_path",return_value="codex"), \
                patch.object(dialog.subprocess,"run") as run:
            for reason,hint in [("insufficient_quota","额度不足"),("invalid_api_key","验证失败"),
                                ("403 Forbidden","权限"),("429","限流"),("unknown","请求失败")]:
                run.return_value=dialog.subprocess.CompletedProcess([],1,stderr=(reason+" "+self.fake).encode())
                with self.assertRaisesRegex(provider.RequestError,hint) as error:
                    dialog.codex_connection(cfg,self.fake)
                self.assertNotIn(self.fake,str(error.exception))
            self.assertEqual(run.call_count,5)
            self.request.assert_not_called()
            self.assertFalse(self.path.exists())

    def test_openai_direct(self):
        def response(reply,patch):
            text=json.dumps(dict(reply=reply,patch=json.dumps(patch)))
            return dict(status="completed",usage=dict(input_tokens=15,output_tokens=8),
                        output=[dict(type="reasoning"),dict(type="message",content=[dict(type="output_text",text=text)])])
        cfg=dict(provider.DEFAULTS,provider="openai")
        self.request.side_effect=[response("OK",{}),response("好",dict(title="回声环")),response("玩法",echo_game()),
                                  dict(status="incomplete"),response(self.fake,{})]
        with patch.dict(os.environ,OPENAI_API_KEY=self.fake),webstudio.Studio(0) as server:
            self.assertTrue(server.api(dict(op="aiTest",config=cfg))["connected"])
            self.assertTrue(server.api(dict(op="aiSave",config=cfg))["ai"]["openaiEnv"])
            result=webstudio.job(dict(op="discuss",message="回声环"),lambda p:None)
            self.assertEqual(result["usage"][0]["input"],15)
            self.assertNotIn("estimatedCny",result)
            self.assertEqual(result["estimatedUsd"],0.00044)
            self.assertEqual(provider.estimate_usd([dict(model="gpt-6.3-astra",input=12000,cached=4000,
                              cacheWrite=7000,cacheWrite12h=2000,output=500)]),0.1196)
            self.assertEqual(dialog.ask({},author=True)[1],echo_game())
            self.assertTrue(self.request.call_args.kwargs["openai"])
            body=self.request.call_args.args[1]
            self.assertFalse(body["store"])
            self.assertEqual(body["model"],"gpt-6.3-astra")
            self.assertEqual(body["reasoning"],{"effort":"medium"})
            self.assertTrue(body["text"]["format"]["strict"])
            self.assertNotIn(self.fake,json.dumps(body))
            for _ in range(2):
                with self.assertRaises(provider.RequestError):
                    dialog.ask({})
        with patch.object(provider.http.client,"HTTPSConnection") as conn:
            res=conn.return_value.getresponse.return_value
            res.status=429
            res.read.return_value=b"credit_balance_exhausted"
            with self.assertRaisesRegex(provider.RequestError,"额度不足"):
                transport(self.fake,{},10,openai=True)
            self.assertEqual(conn.call_args.args[0],"api.openai.com")
            self.assertEqual(conn.return_value.request.call_args.args[1],"/v1/responses")

    def test_subscription_guard(self):
        bucket=dict(primary=dict(usedPercent=60,windowDurationMins=300),
                    secondary=dict(usedPercent=70,windowDurationMins=10080))
        windows=provider.quota_windows(dict(rateLimitsByLimitId=dict(codex=bucket)))
        self.assertEqual([w["remaining"] for w in windows],[40,30])
        self.assertEqual(provider.quota_windows(dict(rateLimits=bucket)),windows)
        with self.assertRaises(ValueError):
            provider.quota_windows(dict(rateLimits=dict(primary=None)))
        for value in (True,-1,101,"10",None):
            with self.assertRaises(provider.RequestError):
                provider.save(dict(provider.DEFAULTS,reserve=value))
        provider.save(dict(provider.DEFAULTS,reserve=30))
        with patch.object(dialog.sdk,"codex_path",return_value="codex"), \
                patch.object(dialog.subprocess,"run") as run, \
                patch.object(provider,"codex_limits",return_value=windows) as limits, webstudio.Studio(0) as server:
            self.assertEqual(server.api(dict(op="aiQuota"))["windows"],windows)
            provider.check_reserve("codex",29)
            with self.assertRaisesRegex(provider.RequestError,"30%"):
                dialog.ask({},author=True)
            limits.side_effect=provider.RequestError("查询失败")
            with self.assertRaisesRegex(provider.RequestError,"查询失败"):
                dialog.ask({})
            run.assert_not_called()
            limits.reset_mock()
            provider.check_reserve("codex",0)
            limits.assert_not_called()
            self.request.assert_not_called()
        with patch.dict(os.environ,CODEX_API_KEY=self.fake,OPENAI_API_KEY=self.fake):
            self.assertNotIn("CODEX_API_KEY",provider.cli_env())
            self.assertNotIn("OPENAI_API_KEY",provider.cli_env())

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
