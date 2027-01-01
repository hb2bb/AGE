from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from agent import age, designer, dialog, gameplay, sdk


def code(name,expr):
    return f"extends RefCounted\n\n{gameplay.signature(name)}\n\treturn {expr}\n"


class GameplayContracts(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.enterContext(patch.object(age,"OUT",self.root/"build"))

    def test_agent_api_is_independent(self):
        self.assertIn("agent",age.capabilities())
        for name in ("star-candy","iron-dawn","sky-reef","tide-watch"):
            game=age.load(name)["game"]
            self.assertEqual(game["template"],"agent")
            self.assertNotIn(name,age.TEMPLATES)
            self.assertNotIn("tables",gameplay.runtime(game))
            assets=gameplay.runtime(game)["media"]
            self.assertTrue(assets["sprites"] and assets["sounds"])

    def test_simulation_is_independent_of_draw(self):
        pkg=age.load("tide-watch")
        baseline=age.qa.run(age,pkg)["report"]
        view=age.qa.run(age,pkg,visual=True)["report"]
        self.assertEqual(view["mode"],"visual")
        for a,b in zip(baseline["runs"],view["runs"],strict=True):
            self.assertGreater(b["checks"],b["frames"])
            self.assertGreater(b["frames"],0)
            for key in ("ms","profile","result","inputs","events","event_counts","stats","entities"):
                self.assertEqual(a[key],b[key])
        pkg["game"]["view"]="function draw(){throw Error('missing view')}"
        with self.assertRaisesRegex(ValueError,"missing view"):
            age.qa.run(age,pkg,visual=True)

    def test_closed_language(self):
        program=code("impact","mini(power * 2, 9) if chain >= 2 else power")
        table=gameplay.compile_program("sling",program)["impact"]
        self.assertEqual([table[4][1],table[4][2],table[5][8]],[4,8,9])
        for bad in ("Time.get_ticks_msec()","OS.execute()","self.hp","world.damage()",
                    "load('foo')","print(1)","power / 0","chain ** 4","1 if chain > 0 else other",
                    "0 - 1","power + chain","mini(0, 999 * 999 * 999)","true","1\n\tpass"):
            with self.subTest(expr=bad),self.assertRaisesRegex(ValueError,r"gameplay.gd:\d"):
                gameplay.compile_program("sling",code("impact",bad))
        for source in (program.replace("static func","func"),program+"var hp = 1\n",
                       program.replace("power: int","power"),program.replace("\t","    "),
                       program+program.split("\n",1)[1],program.replace("RefCounted","Node2D"),
                       code("punch","grade"),program+"#"*4096):
            with self.assertRaises(ValueError):
                gameplay.compile_program("sling",source)

    def test_sling_inputs_and_determinism(self):
        pkg=age.load("sky-forge")
        report=age.regression(pkg)
        self.assertEqual((report["broken"],report["score"],report["shots"]),(6,741,3))
        runtime=age.read(age.OUT/"sky-forge.runtime.json")
        self.assertNotIn("script",runtime["game"])
        self.assertIn("tables",runtime["game"])
        with self.assertRaises(ValueError):
            age.validate(runtime)
        for args in (["--script","tests/sling.gd","--","play",str(age.OUT/"sky-forge.runtime.json")],
                     ["--script","games/sky-forge/gameplay.gd","--check-only"]):
            p=subprocess.run([age.GODOT,"--headless","--path",str(age.ROOT),*args],capture_output=True,timeout=20)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertNotIn(b"ERROR:",p.stderr)
        self.assertEqual(age.load(age.run(pkg,"build")["file"]),pkg)
        pkg["replay"]["inputs"]=[]
        self.assertEqual(age.regression(pkg)["result"],"")

    def test_codegen_and_persistence(self):
        folder=self.root/"games"
        folder.mkdir()
        with patch.object(age,"GAMES",folder):
            first=designer.propose(dict(message="我想做个弹弓抛射的小游戏",seed=42))
            self.assertEqual(first["pkg"]["game"]["template"],"sling")
            script=code("impact","power")+code("bonus","chain * 2").split("\n",1)[1]
            with patch.object(dialog,"ask",return_value=("加分",{"script":script})):
                second=dialog.dispatch(dict(op="design",draft=first["draft"],message="按击碎数量加分",ai=True))
            result=designer.propose(dict(message="改成夕阳风格",draft=second["draft"]))
            self.assertEqual(result["pkg"]["game"]["script"],script)
            saved=designer.publish(result["draft"])
            game=sdk.Game(saved["pkg"]["game"]["id"])
            self.assertEqual(game.run()["score"],642)
            original=(game.folder/"gameplay.gd").read_bytes()
            with self.assertRaises(ValueError):
                game.edit({"script":code("impact","other")},save=True)
            with self.assertRaisesRegex(ValueError,"replay expectations"):
                game.edit({"script":code("impact","0")},ms=1200,save=True)
            self.assertEqual((game.folder/"gameplay.gd").read_bytes(),original)
            response=game.edit({"script":code("impact","power")},ms=1200,save=True)
            self.assertEqual((Path(response["backup"])/"gameplay.gd").read_bytes(),original)
            self.assertEqual(game.run()["score"],600)

    def test_cross_template_rules(self):
        for name in ("neon-watch","moon-garden","star-drift","beat-boxing"):
            pkg=age.load(name)
            before=age.run(pkg,"replay")
            if name=="beat-boxing":
                pkg["game"]["script"]=code("punch","grade if combo == 3 else 0")
                self.assertLess(age.run(age.validate(pkg),"replay")["rival"],before["rival"])
            else:
                pkg["game"]["script"]=code("reward","2 if index == 1 else 0")
                self.assertGreater(age.run(age.validate(pkg),"replay")["score"],before["score"])

    def test_invalid_program_never_runs(self):
        pkg=age.load("sky-forge")
        with patch.object(age,"run") as run:
            with self.assertRaisesRegex(ValueError,"gameplay.gd:4"):
                designer.propose(dict(message="弹弓"),lambda *a,**k:("",dict(genre="sling",script=code("impact","power + 30"))))
            run.assert_not_called()
        pkg["game"]["tables"]={}
        with self.assertRaises(ValueError):
            age.validate(pkg)
