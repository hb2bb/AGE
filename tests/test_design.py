import subprocess
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from agent import age, designer, dialog, sdk


class DesignTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(dir=age.ROOT/"build" if age.OUT.exists() else age.ROOT)
        self.addCleanup(tmp.cleanup)
        self.games=Path(tmp.name)/"games"
        self.games.mkdir()
        self.original=age.GAMES

    def test_physics(self):
        result=subprocess.run([age.GODOT,"--headless","--path",str(age.ROOT),"--script","tests/physics.gd"],
                              capture_output=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertIn(b"PHYSICS_ERRORS []",result.stdout)
        self.assertNotIn(b"ERROR:",result.stderr)

    def test_conversation_and_save(self):
        with patch.object(age,"GAMES",self.games):
            one=dialog.dispatch(dict(op="design",message="月下武士，抓住机会拔刀反击"))
            two=dialog.dispatch(dict(op="design",message="简单一点，改成夕阳",draft=one["draft"]))
            self.assertEqual(two["design"]["plan"]["target"],3)
            three=dialog.dispatch(dict(op="design",message="改名为《黄昏》，先闪避三次，再打一次上勾拳，最后反击两次",draft=two["draft"]))
            self.assertEqual(list(self.games.iterdir()),[])
            game=three["pkg"]["game"]
            name=game["id"]
            self.assertEqual(game["title"],"黄昏")
            self.assertEqual(game["rhythm"]["attack"],220)
            self.assertEqual(game["palette"],designer.COLORS["sunset"])
            self.assertEqual(game["objectives"],[dict(event="evade",count=3),dict(event="uppercut",count=1),dict(event="counter",count=2)])
            result=dialog.dispatch(dict(op="publish",draft=three["draft"]))
            self.assertEqual(result["pkg"],age.load(name))
            folder=self.games/name
            self.assertTrue((folder/"tests/replay.json").is_file())
            self.assertEqual(age.read(folder/"ui.json")["title"],"黄昏")
            with self.assertRaises(FileExistsError):
                designer.publish(three["draft"])
            g=sdk.Game(name)
            report=g.edit(dict(title="归途"),ms=825,save=True)
            self.assertTrue(report["saved"])
            self.assertEqual(g.inspect()["game"]["title"],"归途")
            self.assertTrue((Path(report["backup"])/"ui.json").is_file())
            age.write(folder/"ui.json",dict(title="x",template="arena"))
            with self.assertRaises(ValueError):
                g.inspect()

    def test_families(self):
        for text,genre,n in [("简单的拳击游戏，左右左两次","boxing",2),("三轨飞船收集八颗星星","flight",8),
                             ("小狐狸穿过花园，收集五颗星星，使用护盾","garden",5),("生存射击，用重炮击杀六个敌人","arena",6)]:
            with self.subTest(text=text):
                result=designer.propose(dict(message=text,seed=17))
                self.assertEqual(result["design"]["plan"]["genre"],genre)
                self.assertEqual(result["pkg"]["game"]["objectives"][0]["count"],n)
                no_actions={**result["pkg"],"replay":dict(result["pkg"]["replay"],inputs=[])}
                self.assertNotEqual(age.run(no_actions,"replay")["result"],"WIN")

    def test_ai_and_invalid_input(self):
        with patch.object(dialog,"ask",return_value=("好",dict(genre="duel",title="月影",target=2))) as model:
            result=dialog.dispatch(dict(op="design",message="侠客过招",ai=True))
            self.assertEqual(result["pkg"]["game"]["scene"],"moon-duel")
            self.assertTrue(model.call_args.kwargs["design"])
        with patch.object(dialog,"ask",return_value=("",dict(genre="duel",script="bad"))):
            with self.assertRaises(ValueError):
                dialog.dispatch(dict(op="design",message="x",ai=True))
        self.assertNotIn("pkg",designer.propose(dict(message="想开餐厅")))
        with self.assertRaises(ValueError):
            designer.propose(dict(message="武士决斗，反击99次"))
        with self.assertRaises(ValueError):
            designer.publish("../draft")

    def test_remix(self):
        original=age.load("ember-patrol")
        result=designer.propose(dict(message="换成夕阳配色",base="ember-patrol"))
        self.assertEqual(result["pkg"]["replay"],original["replay"])
        self.assertNotEqual(result["pkg"]["game"]["id"],"ember-patrol")
        self.assertEqual(age.load("ember-patrol"),original)
        self.assertEqual(result["pkg"]["game"]["palette"],designer.COLORS["sunset"])
