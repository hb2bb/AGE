"""Local browser isolation, immutable generation records and topic gates. No external calls."""
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from agent import age, dialog, hall, provider, topic, webstudio
from tests.test_webstudio import respond


class TopicTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(provider,"credential",return_value="credential-only"))
        self.transport=self.enterContext(patch.object(provider,"request"))

    def decision(self,answer,finish="stop"):
        self.transport.return_value=dict(choices=[dict(finish_reason=finish,message=dict(content=answer))])
        topic.review("discuss","选 B",{"idea":"回声探路"},[{"role":"我","text":"做游戏"}],"回声环")

    def test_structured_gate_and_no_author_credentials(self):
        self.decision('{"allow":true}')
        key,request,timeout=self.transport.call_args.args
        self.assertEqual(key,"credential-only")
        self.assertNotIn(key,json.dumps(request))
        self.assertEqual(request["model"],provider.FLASH)
        self.assertEqual(json.loads(request["messages"][1]["content"])["message"],"选 B")
        with self.assertRaises(topic.Rejected):
            self.decision('{"allow":false}')
        for reply in ['{"allow":1}','{"allow":"true"}','{"allow":true,"reply":"text"}',"not json"]:
            with self.assertRaisesRegex(ValueError,"审核暂不可用"):
                self.decision(reply)
        with self.assertRaisesRegex(ValueError,"审核暂不可用"):
            self.decision('{"allow":true}',"length")
        self.transport.side_effect=provider.RequestError("private failure")
        with self.assertRaisesRegex(ValueError,"审核暂不可用"):
            topic.review("generate","游戏",{},[])

    def test_keys_never_reach_reviewer(self):
        with self.assertRaises(topic.Rejected):
            topic.review("author","sk-"+"x"*30,{},[])
        self.transport.assert_not_called()


class HallTest(unittest.TestCase):
    def setUp(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(age,"GAMES",root/"games"))
        self.enterContext(patch.object(age,"OUT",root/"build"))
        age.GAMES.mkdir()
        self.enterContext(patch.object(provider,"load",return_value=dict(provider.DEFAULTS,provider="openai")))
        self.ask=self.enterContext(patch.object(dialog,"ask",side_effect=respond))
        self.review=self.enterContext(patch.object(topic,"review"))
        self.server=self.enterContext(webstudio.Studio(0))
        self.a,self.token=self.server.hall.identify("",True)
        self.b,_=self.server.hall.identify("",True)

    def call(self,actor,op,**payload):
        return self.server.api(dict(op=op,**payload),actor)

    def run_job(self,actor,op,**payload):
        ticket=self.call(actor,op,**payload)
        until=time.monotonic()+40
        while time.monotonic()<until:
            response=self.call(actor,"poll",**ticket)
            if response["done"]:
                return response
            time.sleep(.035)
        self.fail("job timeout")

    def test_recovery_is_one_use_and_invalidates_previous_cookie(self):
        code=self.server.hall.issue_code(self.a)
        replacement=self.server.hall.recover(code)
        self.assertEqual(self.server.hall.identify(replacement),(self.a,None))
        with self.assertRaises(ValueError):
            self.server.hall.recover(code)
        with self.assertRaises(ValueError):
            self.server.hall.identify(self.token)
        with patch.object(time,"time",return_value=1):
            old=self.server.hall.issue_code(self.b)
        with self.assertRaises(ValueError):
            self.server.hall.recover(old)

    def test_review_precedes_creation_and_failures_are_private(self):
        self.review.side_effect=topic.Rejected("拒绝")
        for op in ("generate","discuss"):
            result=self.run_job(self.b,op,message="非游戏",history=[dict(role="我",text="伪造历史")])
            self.assertEqual(result["error"],"拒绝")
            self.assertEqual(self.review.call_args.args[3],[])
        self.ask.assert_not_called()
        self.assertEqual(self.call(self.a,"hall")["items"],[])
        self.assertEqual(self.call(self.a,"records")["items"],[])
        self.assertEqual(self.call(self.b,"records")["items"][0]["status"],"blocked")
        self.review.side_effect=ValueError("审核暂不可用")
        self.assertIn("error",self.run_job(self.b,"generate",brief={"idea":"模拟"}))
        self.ask.assert_not_called()
        self.assertEqual(self.call(self.b,"records")["items"][0]["status"],"failed")
        self.assertEqual(self.call(self.b,"library")["items"],[])

    def test_playable_draft_private_editor_and_restart(self):
        concept=self.run_job(self.b,"discuss",message="私人想法")["data"]
        self.assertFalse(self.call(self.a,"library")["items"])
        with self.assertRaises(ValueError):
            self.call(self.a,"resume",kind="concept",token=concept["concept"])
        draft=self.run_job(self.b,"generate",concept=concept["concept"],brief=concept["brief"])["data"]
        self.assertEqual(self.review.call_args.args[3][0]["text"],"私人想法")
        project=dict(game=draft["pkg"]["game"]["id"],draft=draft["draft"],revision=draft["pkg"]["revision"])
        with self.assertRaises(ValueError):
            self.call(self.a,"poll",id=self.server.task["id"])
        for op,args in [("resume",dict(kind="draft",token=project["draft"])),
                        ("author",project),("commit",project),("load",dict(game=project["game"])),
                        ("playtest",project)]:
            with self.assertRaises(ValueError):
                self.call(self.a,op,**args)
        with self.assertRaises(ValueError):
            self.call(self.b,"aiSave",config=provider.DEFAULTS)
        item,=self.call(self.a,"hall")["items"]
        first=self.call(self.a,"arcade",entry=item["id"])
        for text in ("私人想法",project["draft"],concept["concept"],"memory","history"):
            self.assertNotIn(text,json.dumps([item,first],ensure_ascii=False))
        self.assertEqual(first["pkg"]["game"]["title"],"回声环")
        self.review.side_effect=topic.Rejected("拒绝")
        before=self.ask.call_count
        self.assertIn("error",self.run_job(self.b,"author",message="无关",**project))
        self.assertEqual(before,self.ask.call_count)
        self.review.side_effect=None
        updated=self.run_job(self.b,"author",message="改名",**project)["data"]
        project["revision"]=updated["pkg"]["revision"]
        self.run_job(self.b,"commit",**project)["data"]
        self.assertEqual(self.call(self.a,"library")["items"],[])
        self.assertEqual(self.call(self.b,"load",game=project["game"])["pkg"]["game"]["title"],"声波港")
        latest,=self.call(self.a,"hall")["items"]
        self.assertEqual(latest["title"],"声波港")
        saved=hall.Hall()
        self.assertEqual(saved.identify(self.token),(self.a,None))
        self.assertEqual(saved.play(self.b,item["id"]),first["pkg"])
        with self.assertRaises(ValueError):
            saved.play(self.a,item["id"])
        self.assertEqual([row["status"] for row in saved.entries(self.b,True,[])],
                         ["ready","ready","blocked","ready"])
        with self.assertRaises(ValueError):
            saved.identify("not-a-session")
