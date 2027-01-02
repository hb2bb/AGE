"""Offline 1.0 acceptance. All writes go to temporary projects."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from agent import age, dialog, workspace, qa
from tests.test_agent_project import echo_game


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        self.root=Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(age,"GAMES",self.root/"games"))
        self.enterContext(patch.object(age,"OUT",self.root/"build"))
        age.GAMES.mkdir()

    def test_discuss_stage_recover_revise_rollback(self):
        fields=echo_game()
        fields["modules"]=dict(simulation=dict(actions="function amount(s){return s.value}"))
        fields["simulation"]=fields["simulation"].replace("+=s.value","+=amount(s)")
        art={k:fields.pop(k) for k in ("view","art")}
        art["cover"]="function cover(){sprite('spark',256,144,90)}"
        art["art"]="""function assets(){return {sprites:{spark:AGE.sheet(8,8,['#bb8844'],2,90,
        (p,i)=>{p.disk(4,4,3,0);p.box(2,2,3,2,'.');p.dot(3+i,3,0)})},sounds:{echo:AGE.fx(100,560,230,.1)}}}"""
        with patch.object(dialog,"ask",side_effect=[("讨论",dict(title="双环",idea="双击")),
            ("玩法",fields),("表现",art),("改名",dict(title="新环",edits=[dict(field="simulation/actions",
                find="s.value",replace="s.value*1")]))]) as ask:
            turn=dialog.dispatch(dict(op="discuss",message="点击",remember=True))
            items=workspace.shelf(age)["items"]
            self.assertEqual(len(items),1)
            resumed=dialog.dispatch(dict(items[0],op="resume"))
            self.assertEqual(resumed["brief"],turn["brief"])
            self.assertEqual(resumed["history"][0]["text"],"点击")
            stages=[]
            draft=dialog.dispatch(dict(op="generate",id="rings",message="确认双击",brief=turn["brief"],
                                       staged=True),stages.append)
            self.assertEqual(stages,["simulation","test","presentation","validate"])
            report=ask.call_args.args[0]["playtest"]
            self.assertEqual(report["mode"],"headless")
            self.assertEqual(report["runs"][0]["event_counts"],{"echo":2})
            self.assertIn("simulation",ask.call_args.args[0]["source"])
            self.assertFalse(age.directory("rings").exists())
            restored=dialog.dispatch(dict(op="resume",kind="draft",token=draft["draft"]))
            self.assertEqual(restored["pkg"],draft["pkg"])
            dialog.dispatch(dict(op="commit",draft=draft["draft"]))
            initial=age.load("rings")
            self.assertTrue((age.directory("rings")/"simulation/actions.js").is_file())
            rev=dialog.dispatch(dict(op="author",game="rings",edit=True,message="改名"))
            self.assertEqual(ask.call_args.args[0]["memory"]["brief"],turn["brief"])
            dialog.dispatch(dict(op="commit",draft=rev["draft"]))
            current=age.load("rings")
            self.assertEqual(current["game"]["title"],"新环")
            self.assertIn("*1",current["game"]["modules"]["simulation"]["actions"])
            version=next(x for x in workspace.shelf(age)["items"] if x["kind"]=="version")
            old=dialog.dispatch(dict(version,op="resume"))
            self.assertTrue(old["edit"])
            self.assertEqual(age.load("rings"),current)
            dialog.dispatch(dict(op="commit",draft=old["draft"]))
            self.assertEqual(age.load("rings"),initial)
            self.assertNotIn("改名",workspace.memory(age,"rings")["decisions"])
            path=age.run(initial,"build")["file"]
            self.assertNotIn("确认双击",Path(path).read_text("utf8"))
            duplicate=dialog.dispatch(dict(op="import",path=path))
            self.assertNotEqual(duplicate["pkg"]["game"]["id"],"rings")
            self.assertFalse(duplicate["edit"])

    def test_paths_and_budgets(self):
        for modules in [dict(os=dict(run="x")),dict(view={"../hidden":"x"}),dict(test={"con":"x"}),
                        dict(art={"a":""}),dict(simulation={"a"+str(i):"x" for i in range(25)})]:
            with self.assertRaises(ValueError):
                list(age.content.scripts(dict(modules=modules)))
        for kind in ["version","draft","concept"]:
            with self.assertRaises(ValueError):
                workspace.dispatch(age,dict(op="resume",kind=kind,token="../etc",game="rings"))

    def test_checkpoint_is_not_rechecked_at_late_game_over(self):
        fields=echo_game()
        fields["simulation"]+="""
function update(s){s.tick=(s.tick||0)+1;if(s.tick>=60){s.pulse=42;s.result='END'}}
"""
        fields["simulation"]=fields["simulation"].replace("function update(s,dt){}","")
        pkg=dict(replay=fields.pop("replay"),game=dict(fields,**age.content.META,id="rings"))
        report=qa.run(age,pkg)["report"]
        self.assertEqual(report["runs"][0]["ms"],1000)
        self.assertEqual(report["mismatches"],[])
        pkg["replay"]["until"]=2000
        self.assertIn("实际 42",qa.run(age,pkg)["report"]["mismatches"][0])

    def test_logic_repair_before_presentation(self):
        fields=echo_game()
        art={k:fields.pop(k) for k in ("view","art")}
        good=fields["simulation"]
        fields["simulation"]=good.replace("+=s.value","+=1")
        stages=[]
        with patch.object(dialog,"ask",side_effect=[("初稿",fields),("修复",dict(simulation=good)),("表现",art),
                ("封面",dict(cover="function cover(){circle(256,144,80,'#ffaa33')}"))]) as ask:
            result=dialog.dispatch(dict(op="generate",id="rings",message="双击",staged=True),stages.append)
        self.assertEqual(stages,["simulation","test","repair","test","presentation","validate","cover"])
        self.assertIn("cover",result["pkg"]["game"])
        self.assertEqual(ask.call_args.args[0]["phase"],"cover")
        self.assertIn("pulse 预期 6，实际 2",ask.call_args_list[1].args[0]["repair"])
        self.assertEqual(result["pkg"]["game"]["simulation"],good)
        self.assertFalse(age.directory("rings").exists())

    def test_playtest_isolated_from_game(self):
        game,replay=age.source.read_source(age.ROOT/"games/tide-watch",age.read)
        pkg=dict(game=game,replay=replay)
        runs=qa.run(age,pkg)["report"]["runs"]
        self.assertEqual([r["result"] for r in runs],["WIN","WIN","WIN","LOSE","WIN"])
        self.assertNotIn("modules",age.gameplay.runtime(game))
        self.assertGreater(runs[4]["inputs"],1)
        game["modules"]["test"]["pilot"]='function play(s){s.result="WIN";return "evil"}'
        with self.assertRaisesRegex(ValueError,"invalid play action"):
            qa.run(age,pkg,pilot_only=True)

    def test_conflict_recovers_as_copy(self):
        with patch.object(dialog,"ask",side_effect=[("初稿",echo_game()),("编辑",dict(title="编辑版"))]):
            draft=dialog.dispatch(dict(op="author",message="new",id="rings"))
            dialog.dispatch(dict(op="commit",draft=draft["draft"]))
            edit=dialog.dispatch(dict(op="author",edit=True,game="rings",message="edit"))
        path=age.directory("rings")/"game.json"
        age.write(path,dict(age.read(path),title="外部修改"))
        with self.assertRaisesRegex(ValueError,"更改"):
            dialog.dispatch(dict(op="commit",draft=edit["draft"]))
        restored=dialog.dispatch(dict(op="resume",kind="draft",token=edit["draft"]))
        self.assertFalse(restored["edit"])
        self.assertNotEqual(restored["pkg"]["game"]["id"],"rings")
        self.assertEqual(age.load("rings")["game"]["title"],"外部修改")
