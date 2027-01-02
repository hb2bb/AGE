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
        self.enterContext(patch.object(provider,"selected",return_value=dict(provider.DEFAULTS,provider="deepseek")))
        self.credential=self.enterContext(patch.object(provider,"credential",return_value="credential-only"))
        self.transport=self.enterContext(patch.object(provider,"request"))

    def decision(self,answer,finish="completed"):
        self.transport.return_value=dict(status=finish,output=[
            dict(type="message",content=[dict(type="output_text",text=answer)])])
        topic.review("discuss","选 B",{"idea":"回声探路"},[{"role":"我","text":"做游戏"}],"回声环")

    def test_structured_gate_and_no_author_credentials(self):
        self.decision('{"allow":true}')
        key,request,timeout=self.transport.call_args.args
        self.assertEqual(key,"credential-only")
        self.assertNotIn(key,json.dumps(request))
        self.assertEqual(self.credential.call_args.kwargs["service"],"openai")
        self.assertTrue(self.transport.call_args.kwargs["openai"])
        self.assertEqual(request["model"],"gpt-6-luna")
        self.assertFalse(request["store"])
        self.assertTrue(request["text"]["format"]["strict"])
        self.assertEqual(request["text"]["format"]["schema"]["required"],["allow"])
        self.assertEqual(json.loads(request["input"])["message"],"选 B")
        with self.assertRaises(topic.Rejected):
            self.decision('{"allow":false}')
        for reply in ['{"allow":1}','{"allow":"true"}','{"allow":true,"reply":"text"}',"not json"]:
            with self.assertRaisesRegex(ValueError,"审核暂不可用"):
                self.decision(reply)
        with self.assertRaisesRegex(ValueError,"审核暂不可用"):
            self.decision('{"allow":true}',"incomplete")
        self.transport.side_effect=provider.RequestError("private failure")
        with self.assertRaisesRegex(ValueError,"审核暂不可用"):
            topic.review("generate","游戏",{},[])

    def test_missing_openai_key_never_falls_back_to_deepseek(self):
        self.credential.side_effect=provider.RequestError("private failure")
        with self.assertRaisesRegex(ValueError,"Luna.*OpenAI"):
            topic.review("generate","开始制作",{"idea":"解谜"},[])
        self.credential.assert_called_once()
        self.transport.assert_not_called()

    def test_refusal_and_mixed_outputs_do_not_allow(self):
        refusal=dict(type="refusal",refusal="no")
        for parts in ([refusal],[refusal,dict(type="output_text",text='{"allow":true}')]):
            self.transport.return_value=dict(status="completed",output=[dict(type="message",content=parts)])
            with self.assertRaisesRegex(ValueError,"审核暂不可用"):
                topic.review("author","继续",{},[])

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

    def test_monitor_uses_local_days_and_never_counts_report_reads(self):
        from datetime import datetime
        from agent.monitor import Monitor
        with self.assertRaises(PermissionError):
            self.call(self.b,"monitor",admin=True,uid=self.a)
        for invalid in (True,0,31,"7"):
            with self.assertRaises(ValueError):
                self.call(self.a,"monitor",days=invalid)
        with patch.object(time,"time",return_value=datetime(2027,1,4,23,59).timestamp()):
            self.call(self.a,"init")
            self.call(self.b,"init")
            self.call(self.b,"init")
            self.call(self.b,"hall")
            metric=self.server.monitor.begin(self.b,"discuss","openai",None)
            self.server.monitor.end(metric,dict(data=dict(usage=[dict(input=13,output=3)],estimatedUsd=.01)),2,False)
            entry=self.server.hall.begin(self.b,{"op":"generate"},"openai")
            self.server.hall.failed(entry,False)  # projects made before metrics were introduced
        with patch.object(time,"time",return_value=datetime(2027,1,5,0,1).timestamp()):
            self.call(self.b,"init")
            report=self.call(self.a,"monitor",days=7)
            self.assertEqual(report["counts"]["visitors"],2)
            self.assertEqual(report["counts"]["visit"],4)
            self.assertEqual(report["daily"][-2]["visitors"],2)
            self.assertEqual(report["daily"][-1]["visitors"],1)
            self.assertEqual(report["results"]["generate_failed"],1)
            self.assertEqual(report["spend"]["tokens"],16)
            self.assertEqual(report["spend"]["usd"],.01)
            self.assertEqual(self.call(self.a,"monitor",days=1)["counts"]["visit"],1)
            self.assertEqual(self.call(self.a,"monitor",excludeOwner=True)["counts"]["visit"],3)
            restored=Monitor(hall.Hall()).report(self.a,7,False)
            self.assertEqual(report.pop("catalogSize"),0)
            self.assertEqual(restored,report)
            self.assertNotIn(self.token,json.dumps(report))
            self.assertNotIn("credential",json.dumps(report))

    def test_billing_stays_in_monitor_only(self):
        result=dict(reply="创意已更新",usage=[dict(input=890,output=1)],estimatedUsd=.0187,
                    estimatedCny=[.02,.04])
        with patch.object(webstudio,"job",return_value=result):
            response=self.run_job(self.b,"discuss",message="做个游戏")
        self.assertEqual(response["data"],dict(reply="创意已更新"))
        spend=self.call(self.a,"monitor")["spend"]
        self.assertEqual((spend["tokens"],spend["usd"],spend["cny_high"]),(891,.0187,.04))

    def test_transcripts_private_untruncated_and_scoped_to_creator(self):
        token=""
        secret="sk-"+"private"*7
        def talk(payload,**kwargs):
            return "回复"*910,{"title":"第一个项目"}
        self.ask.side_effect=talk
        for i in range(11):
            data=self.run_job(self.b,"discuss",message="发言"+str(i),session="same",concept=token)["data"]
            token=data["concept"]
        self.run_job(self.a,"discuss",message="另一位用户",session="same")
        self.review.side_effect=topic.Rejected("拒绝")
        self.run_job(self.b,"discuss",message="误发 "+secret,session="same")
        groups=self.call(self.a,"conversations")["items"]
        self.assertEqual(len(groups),2)
        thread=next(t for t in groups if t["uid"]==self.b)
        turns=self.call(self.a,"conversation",id=thread["id"])["items"]
        self.assertEqual(len(turns),12)
        self.assertEqual(turns[0]["message"],"发言0")
        self.assertEqual(turns[0]["reply"],"回复"*910)
        self.assertEqual(turns[-1]["status"],"blocked")
        self.assertNotIn(secret,json.dumps(turns))
        self.assertNotIn("另一位用户",json.dumps(turns,ensure_ascii=False))
        for op in ("conversations","conversation","turnSource"):
            with self.assertRaises(PermissionError):
                self.call(self.b,op,id=thread["id"],uid=self.a,admin=True)

    def test_quickjs_repair_preserves_phase_and_is_invisible_to_creator(self):
        calls=[]
        def generate(payload,**kwargs):
            calls.append(payload)
            text,fields=respond(payload)
            if len(calls)==1:
                fields["modules"]={"simulation":{"motion":"function broken(){\nlet n = }"}}
            elif len(calls)==2:
                fields={"modules":{"simulation":{"motion":"function broken(){\nlet n = "}}}
            elif len(calls)==3:
                fields={"modules":{"simulation":{"motion":"function fixed(){return 1}"}}}
            elif len(calls)==4:
                fields["view"]="function draw(){\n const x= }"
            return text,fields
        self.ask.side_effect=generate
        result=self.run_job(self.b,"generate",message="做一个靠回声探索遗迹的游戏")
        self.assertIn("data",result,result.get("error"))
        self.assertEqual([c["phase"] for c in calls],["simulation"]*3+["presentation"]*2)
        self.assertIn("simulation/motion 第2行",calls[1]["repair"])
        self.assertIn("let n = }",calls[1]["repair"])
        self.assertIn("重新写完整",calls[2]["repair"])
        self.assertNotIn("repair",calls[3])
        self.assertIn("view 第2行",calls[4]["repair"])
        self.assertEqual(calls[3]["playtest"],calls[4]["playtest"])
        self.assertNotIn("SyntaxError",json.dumps(result))
        self.review.assert_called_once()
        self.assertEqual(len(self.call(self.a,"hall")["items"]),1)

    def test_exhausted_syntax_repairs_keep_draft_and_private_diagnostics(self):
        first=self.run_job(self.b,"generate",message="回声探索")["data"]
        token=first["draft"]
        path=webstudio.workspace.record(age,"drafts",token)
        before=path.read_bytes()
        self.ask.reset_mock()
        self.ask.side_effect=lambda *a,**kw: ("工作中",{"simulation":"function update(){ const echo= }"})
        pkg=first["pkg"]
        result=self.run_job(self.b,"author",game=pkg["game"]["id"],draft=token,
                            revision=pkg["revision"],message="增加回声范围")
        self.assertEqual(self.ask.call_count,4)
        self.assertEqual(result.get("kind"),"creation")
        self.assertIn("原有内容已保留",result["error"])
        self.assertNotIn("SyntaxError",json.dumps(result))
        self.assertEqual(before,path.read_bytes())
        thread,=self.call(self.a,"conversations")["items"]
        failed=self.call(self.a,"conversation",id=thread["id"])["items"][-1]
        self.assertIn("SyntaxError",failed["reply"])
        self.assertEqual(failed["status"],"failed")

    def test_failed_code_and_repair_survive_without_publication(self):
        fake="sk-"+"fake"*8
        def bad(payload,**kwargs):
            return "正在修改",dict(simulation="function bad(){/*"+fake+"*/}",unknown=True)
        self.ask.side_effect=bad
        result=self.run_job(self.b,"generate",message="生成回声游戏",session="seed")
        self.assertIn("error",result)
        thread,=self.call(self.a,"conversations")["items"]
        turn,=self.call(self.a,"conversation",id=thread["id"])["items"]
        self.assertEqual(turn["status"],"failed")
        output=self.call(self.a,"turnSource",id=turn["id"])
        self.assertEqual([s["stage"] for s in output["steps"]],["simulation","repair"])
        self.assertIn("function bad",output["steps"][0]["patch"]["simulation"])
        self.assertNotIn(fake,json.dumps(output))
        self.assertFalse(output["files"])
        self.assertFalse(self.call(self.a,"hall")["items"])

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
        stats=self.call(self.a,"monitor")
        self.assertEqual(stats["counts"]["blocked"],2)
        self.assertEqual(stats["counts"]["messages"],3)
        self.assertEqual(stats["results"]["generate_failed"],1)
        self.assertNotIn("非游戏",json.dumps(stats,ensure_ascii=False))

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
        with patch.object(age.content,"make_poster",side_effect=AssertionError("must be cached")):
            art=self.call(self.a,"poster",entry=item["id"])
        self.assertEqual(art["kind"],"cover")
        self.assertEqual(art["commands"][0][3:5],[512,288])
        self.assertEqual(set(art["sprites"]),{"spark"})
        self.assertEqual(set(art),{"commands","kind","sprites","ms"})
        first=self.call(self.a,"arcade",entry=item["id"])
        self.assertNotIn("cover",first["pkg"]["game"])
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
        self.assertNotEqual(art,self.call(self.a,"poster",entry=latest["id"]))
        self.assertEqual(art,self.call(self.b,"poster",entry=item["id"]))
        with self.assertRaises(ValueError):
            self.call(self.a,"poster",entry=item["id"])
        self.assertIn("#ff8256",(age.GAMES/project["game"]/"cover.js").read_text("utf-8"))
        report=self.call(self.a,"monitor")
        for field,expected in dict(created=1,updated=1,saved=1,author=2,generate=1,blocked=1,
                                   discuss=1,messages=4,arcade=1,players=1,authors=1).items():
            self.assertEqual(report["counts"][field],expected,field)
        self.assertEqual(len(report["jobs"]),4)
        self.assertEqual(len(report["games"]),1)
        self.assertEqual(report["games"][0]["title"],"声波港")
        self.assertEqual(report["games"][0]["opens"],1)
        for secret in ("私人想法",project["draft"],"改名",concept["concept"]):
            self.assertNotIn(secret,json.dumps(report,ensure_ascii=False))
        thread,=self.call(self.a,"conversations")["items"]
        turns=self.call(self.a,"conversation",id=thread["id"])["items"]
        self.assertEqual([r["op"] for r in turns],["discuss","generate","author","author","commit"])
        self.assertEqual(self.call(self.a,"turnSource",id=turns[0]["id"])["brief"],concept["brief"])
        version=self.call(self.a,"turnSource",id=turns[1]["id"])
        self.assertEqual(set(version["files"]),{"simulation.js","assets.js","view.js","cover.js","game.json","tests/replay.json"})
        self.assertEqual([s["stage"] for s in version["steps"]],["simulation","presentation"])
        self.assertEqual(json.loads(version["files"]["game.json"])["title"],"回声环")
        edit=self.call(self.a,"turnSource",id=turns[3]["id"])
        self.assertIn("#ff8256",edit["changes"]["cover.js"])
        self.assertIn("声波港",edit["changes"]["game.json"])
        self.assertIn("回声环",edit["changes"]["game.json"])
        self.assertEqual(self.call(self.a,"turnSource",id=turns[4]["id"])["files"],edit["files"])
        from agent.transcript import Archive
        self.assertEqual(Archive(hall.Hall()).read(self.a,dict(op="turnSource",id=turns[1]["id"])),version)
        saved=hall.Hall()
        self.assertEqual(saved.identify(self.token),(self.a,None))
        self.assertEqual(saved.play(self.b,item["id"]),first["pkg"])
        with self.assertRaises(ValueError):
            saved.play(self.a,item["id"])
        self.assertEqual([row["status"] for row in saved.entries(self.b,True,[])],
                         ["ready","ready","blocked","ready"])
        with self.assertRaises(ValueError):
            saved.identify("not-a-session")
