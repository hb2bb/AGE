"""Exercise full authoring with local fixture replies. No account, model or network."""
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
from unittest.mock import patch
import wave

from agent import age,dialog,js_worker


def echo_game():
    return dict(title="回声环",controls="点击声源",palette=["#efefef","#111111","#55aaaa"],config={"value":3},
        simulation="""function init(c){return {pulse:0,value:c.value}}
function input(s,e){if(e.type==='press'){s.pulse+=s.value;emit('echo')}}
function update(s,dt){}""",
        view="""function draw(s,ms){rect(0,0,W,H,'#171721');circle(260,260,s.pulse+ms%10,'#fadede');
sprite('spark',260,260,25);s.pulse=444}""",
        art="""function assets(){return {sprites:{spark:{colors:['#ffffff'],frames:[['0.'],['.0']],frameMs:80}},
sounds:{echo:pcm(60,(t,u)=>Math.sin(t*3530)*(1-u))}}}""",
        replay=dict(inputs=[[0,"press:260:260"],[60,"press:250:250"]],until=100,expect=dict(pulse=6)))


class AuthorTest(unittest.TestCase):
    def setUp(self):
        root=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(age,"OUT",root/"build"))
        self.enterContext(patch.object(age,"GAMES",root/"games"))
        age.GAMES.mkdir()

    def test_project_from_scratch(self):
        code=echo_game()
        with patch.object(dialog,"ask",side_effect=[
            ("初稿",{**code,"view":"function draw(s){missing()}"}),
            ("修改",{"view":code["view"]}),("调整",{"title":"双环"}),
            ("重绘",{"art":code["art"].replace("#ffffff","#ffccee")})]) as ask:
            req=dict(op="author",id="rings",message="声波小游戏")
            draft=dialog.dispatch(req)
            self.assertIn("missing",ask.call_args.args[0]["repair"])
            self.assertTrue(ask.call_args.kwargs["author"])
            req.update(message="改名",draft=draft["draft"])
            draft=dialog.dispatch(req)
            self.assertFalse(age.directory("rings").exists())
            dialog.dispatch(dict(op="commit",draft=draft["draft"]))
            pkg=age.load("rings")
            self.assertEqual(pkg["game"]["title"],"双环")
            self.assertEqual(pkg,age.load(age.run(pkg,"build")["file"]))
            self.assertEqual(age.run(pkg,"capture",100)["pulse"],6)
            revision=dialog.dispatch(dict(op="author",edit=True,game="rings",message="重绘"))
            dialog.dispatch(dict(op="commit",draft=revision["draft"]))
            self.assertTrue(list((age.OUT/"history"/"rings").glob("*/assets.js")))
            self.assertIn("#ffccee",age.load("rings")["game"]["art"])
            age.content.export(age,"rings",age.OUT/"media")
            with wave.open(str(age.OUT/"media/echo.wav")) as audio:
                self.assertEqual(audio.getframerate(),24000)
                self.assertEqual(audio.getnframes(),1440)
            self.assertEqual(age.png_size((age.OUT/"media/spark.png").read_bytes(),2), (2,1))

    def test_timeout_does_not_request_code_repair_or_replace_draft(self):
        work=age.OUT/"dialogs"
        work.mkdir(parents=True)
        drafts=age.OUT/"agent-drafts"
        drafts.mkdir()
        token="3"*32
        fields=echo_game()
        game=dict(**age.content.META,id="rings")
        replay=fields.pop("replay")
        game.update(fields)
        path=drafts/(token+".json")
        age.write(path,dict(pkg=dict(game=game,replay=replay),base=""))
        before=path.read_bytes()
        age.write(work/"19.in",dict(op="author",message="改变颜色",draft=token))
        with patch.object(sys,"argv",["dialog.py","19"]),patch.object(dialog.sdk,"codex_path",return_value="private-path/codex.exe"), \
             patch.object(dialog.subprocess,"run",side_effect=subprocess.TimeoutExpired(["private-path/codex.exe","exec"],600)) as run:
            dialog.main()
        run.assert_called_once()
        self.assertEqual(run.call_args.kwargs["timeout"],600)
        self.assertIn("edits",run.call_args.kwargs["input"].decode())
        msg=age.read(work/"19.out")["error"]
        self.assertIn("超时",msg)
        for part in ["private-path","代码未通过验证","Command","--sandbox"]:
            self.assertNotIn(part,msg)
        self.assertEqual(before,path.read_bytes())
        self.assertFalse((work/"19.stage").exists())

    def test_partial_edits_are_atomic(self):
        old=dict(view="old text",simulation="two two")
        first=dict(field="view",find="old",replace="new")
        good=dict(edits=[first,dict(field="view",find="new text",replace="final")])
        self.assertEqual(age.content.apply_changes(old,good)["view"],"final")
        for delta in [dict(edits=[first,dict(field="simulation",find="two",replace="three")]),
                      dict(edits=[first],view="direct"),dict(edits=[dict(first,find="")]),
                      dict(edits=[dict(first,field="../x")]),dict(edits=[first,first])]:
            with self.assertRaises(ValueError):
                age.content.apply_changes(old,delta)
            self.assertEqual(old,dict(view="old text",simulation="two two"))

    def test_repair_after_invalid_edit(self):
        stages=[]
        with patch.object(dialog,"ask",side_effect=[
            ("初稿",echo_game()),
            ("错误",dict(edits=[dict(field="view",find="wrong",replace="x")])),
            ("修改",dict(edits=[dict(field="view",find="#fadede",replace="#abcdef")]))]) as ask:
            initial=dialog.dispatch(dict(op="author",id="rings",message="回声"))
            revised=dialog.dispatch(dict(op="author",message="修改",draft=initial["draft"]),stages.append)
            self.assertEqual(stages,["generate","validate","repair","validate"])
            self.assertIn("未唯一匹配",ask.call_args.args[0]["repair"])
            self.assertIn("#abcdef",revised["pkg"]["game"]["view"])
            self.assertNotIn("#abcdef",initial["pkg"]["game"]["view"])
            self.assertFalse(age.directory("rings").exists())

    def test_unreviewed_data(self):
        with self.assertRaises(ValueError):
            dialog.dispatch(dict(op="commit",draft="../../forbidden"))
        for change in [dict(art="function assets(){return {sprites:{},sounds:{hit:{samples:[1]}}}}"),
                       dict(media={}),dict(simulation=None),dict(palette=[])]:
            game=echo_game()
            replay=game.pop("replay")
            with self.assertRaises(ValueError):
                age.validate(dict(game={**game,**age.content.META,"id":"bad",**change},replay=replay))

    def test_isolated_context_and_limits(self):
        self.assertEqual(js_worker.vm("function probe(){return JSON.stringify([typeof process,typeof require,typeof OS])}","","probe")({}),["undefined"]*3)
        with self.assertRaisesRegex(Exception,"interrupted"):
            js_worker.vm("function stuck(){while(true){}}","","stuck")({})
        with self.assertRaisesRegex(ValueError,"invalid"):
            js_worker.validate_frame([["sprite","missing",2,3,55,0,False,1,-1]],{})
