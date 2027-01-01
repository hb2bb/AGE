import copy
import subprocess
import sys
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "agent"))
import age


class AgeTests(unittest.TestCase):
    def setUp(self):
        self.pkg = age.load("beat-boxing")
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)
        self.enterContext(patch.object(age, "OUT", self.out))

    def simulate(self, until, *inputs):
        pkg = copy.deepcopy(self.pkg)
        pkg["replay"].update(until=until, inputs=list(inputs))
        return age.run(age.validate(pkg), "replay")

    def test_boundary(self):
        report = self.simulate(4226, [775,"left"], [2226,"right"], [3000,"down"],
                               [3850,"L"], [4000,"L"])
        self.assertEqual([e["kind"] for e in report["events"]],
                         ["evade","hurt","free","evade","hit","free"])
        self.assertEqual((report["player"],report["rival"]), (90,237))

    def test_combo_and_counter(self):
        report = age.run(self.pkg,"replay")
        self.assertEqual([e["kind"] for e in report["events"][-4:]],
                         ["uppercut","hit","evade","counter"])
        self.assertEqual(report["events"][5]["damage"],10)
        self.pkg["replay"]["until"] = 7800
        self.assertEqual(age.run(self.pkg,"replay")["player"],100)

    def test_ko(self):
        self.pkg["game"]["combat"]["player"] = 10
        report = self.simulate(4500,[4000,"L"])
        self.assertEqual((report["result"],report["ms"],len(report["events"])),("KO",1226,1))

    def test_bad_content(self):
        for key, val in [("script","run.gd"), ("modules",["unknown"]), ("id","../bad"),
                         ("combos",{"LRL":"custom"}), ("scene","res://other.tscn")]:
            pkg = copy.deepcopy(self.pkg)
            pkg["game"][key] = val
            with self.assertRaises(ValueError):
                age.validate(pkg)
        self.pkg["game"]["rhythm"]["great"] = 25
        with self.assertRaises(ValueError):
            age.validate(self.pkg)

    def test_creation(self):
        with patch.object(age, "GAMES", self.out), patch.object(sys,"argv",["age","create","test-ring"]):
            self.assertTrue(age.main()["ok"])
            pkg = age.load("test-ring")
            file = age.run(pkg,"build")["file"]
            self.assertEqual(age.load(file),pkg)
            (self.out/"test-ring"/"extra.gd").touch()
            with self.assertRaises(ValueError):
                age.load("test-ring")

    def test_minimal_grid(self):
        pkg = age.load("moon-garden")
        game = pkg["game"]
        for key in ("spawners","skill","health"):
            del game[key]
        game.update(board=["@s....."] + ["......."]*8,
                    modules=["move","goal","collision","score"],
                    objects={"s":game["objects"]["s"]},
                    goal={"type":"score","target":1,"duration":1200})
        pkg["replay"].update(inputs=[[100,"left"],[200,"up"],[300,"right"]],until=1000)
        report = age.run(age.validate(pkg),"replay")
        self.assertEqual((report["result"],report["ms"],report["score"]),("WIN",300,1))
        self.assertEqual(len(report["events"]),2)
        pkg["replay"].update(inputs=[[1200,"right"]],until=1200)
        self.assertEqual(age.run(age.validate(pkg),"replay")["result"],"TIME")

    def test_moon_finish(self):
        pkg = age.load("moon-garden")
        path = "left up up right right left left down down down down right right"
        pkg["replay"]["inputs"].extend([4400+i*180,action] for i,action in enumerate(path.split()))
        pkg["replay"]["until"] = 7000
        report = age.run(age.validate(pkg), "replay")
        self.assertEqual((report["score"],report["result"]), (5,"WIN"))

    def test_rain_finish(self):
        pkg = age.load("rain-guard")
        moves = [[2610,"right"],[5410,"left"],[6610,"left"],[8210,"left"],[9010,"left"],[10610,"right"],[12210,"right"],[13810,"left"],[14610,"left"],[16210,"right"],[17810,"right"],[19410,"left"]]
        pkg["replay"].update(inputs=moves,until=20000)
        report = age.run(age.validate(pkg),"replay")
        self.assertEqual((report["hp"],report["ms"],report["result"]), (3,20000,"WIN"))

    def test_tick_order(self):
        pkg = age.load("rain-guard")
        pkg["game"]["health"] = 1
        pkg["replay"].update(inputs=[[2800,"skill"]],until=4000)
        report = age.run(age.validate(pkg),"replay")
        self.assertEqual((report["result"],report["ms"]), ("KO",2800))
        pkg["game"]["goal"]["duration"] = 3200
        pkg["replay"].update(inputs=[[2700,"skill"],[2799,"skill"]],until=3200)
        report = age.run(age.validate(pkg),"replay")
        self.assertEqual([e["kind"] for e in report["events"]],["shield","block"])
        self.assertEqual(report["result"],"WIN")

    def test_grid_invalid(self):
        for field, value in [("modules",["move","collision","goal"]), ("board",["......."]*9),
                             ("goal",{"type":"score","target":500,"duration":10000}),
                             ("spawners",[{"token":"x","cells":[0],"start":1,"every":2}])]:
            pkg = age.load("moon-garden")
            pkg["game"][field] = value
            with self.assertRaises(ValueError):
                age.validate(pkg)

    def test_grid_creation(self):
        with patch.object(age, "GAMES", self.out), patch.object(sys, "argv", [
                "age", "create", "garden-test", "--template", "grid"]):
            age.main()
            pkg = age.load("garden-test")
            packed = age.load(age.run(pkg, "build")["file"])
            report = age.run(packed, "replay")
            for field, value in pkg["replay"]["expect"].items():
                self.assertEqual(report[field],value)

    def test_cast_controls(self):
        games = [age.load(name)["game"] for name in ("fox-garden","nova-rush")]
        for game in games:
            game["logic"]["attributes"]["energy"] = 2
        catalog = self.out / "cast.json"
        age.write(catalog, {"catalog":games})
        proc = subprocess.run([age.GODOT,"--headless","--path",str(age.ROOT),"--script","tests/cast.gd",
                               "--","lobby",str(catalog)],capture_output=True,timeout=10)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        self.assertNotIn(b"ERROR:",proc.stderr)

    def test_shared_logic(self):
        flight = age.load("nova-rush")
        grid = age.load("fox-garden")
        self.assertEqual(flight["game"]["logic"],grid["game"]["logic"])
        for pkg in [flight,grid]:
            report = age.run(pkg,"replay")
            for k,v in pkg["replay"]["expect"].items():
                self.assertEqual(report[k],v)
            self.assertEqual([e["kind"] for e in report["events"] if e["kind"] in ("cast","block")],
                             ["cast","block"])
            first = next(e for e in report["events"] if "rules" in e)
            self.assertEqual(first["attributes"],{"energy":1})

    def test_rule_boundaries(self):
        pkg = age.load("nova-rush")
        logic = pkg["game"]["logic"]
        logic["attributes"]["energy"] = 5
        logic["rules"][1]["cooldown"] = 800
        logic["rules"][1]["actions"][1]["ms"] = 600
        pkg["replay"]["inputs"].extend([[4100,"cast"],[4700,"cast"]])
        pkg["replay"]["inputs"].sort()
        report = age.run(age.validate(pkg),"replay")
        self.assertEqual([e["ms"] for e in report["events"] if e["kind"]=="cast"],[3900,4700])
        self.assertEqual(report["shields"],2)

    def test_ordered_conditions(self):
        pkg = age.load("nova-rush")
        pkg["game"]["logic"]["rules"].append({"on":"collect","when":{"attribute":"energy","op":"eq","value":1},
                                             "actions":[{"bonus":7}]})
        pkg["replay"].update(inputs=[[200,"cast"]],until=1550)
        report = age.run(age.validate(pkg),"replay")
        self.assertEqual(report["score"],8)
        self.assertEqual(report["events"][0]["rules"],[0,2])
        self.assertEqual(len(report["events"]),1)

    def test_invalid_rules(self):
        for data in [{"skin":"../path"},{"skin":"missing"},{"logic":{"attributes":{"a":1},"rules":[
                {"on":"move","actions":[{"add":"missing","value":1}]}]}},
                {"logic":{"attributes":{"a":1},"rules":[{"on":"move","actions":[{"script":"x"}]}]}}]:
            pkg = age.load("nova-rush")
            pkg["game"].update(data)
            with self.assertRaises(ValueError):
                age.validate(pkg)
        pkg = age.load("star-drift")
        pkg["replay"]["inputs"].append([6000,"cast"])
        with self.assertRaises(ValueError):
            age.validate(pkg)

    def test_review_diff(self):
        pkg = age.load("star-drift")
        pkg["replay"]["expect"]["score"] = 100
        baseline = age.run(pkg,"replay")
        def fake_run(pkg, mode, ms=None):
            if mode=="capture":
                return {**baseline,"png":"sample.png"}
            return baseline
        with patch.object(age,"run",fake_run):
            summary = age.review(pkg)
        self.assertFalse(summary["ok"])
        self.assertEqual(summary["issues"],[{"field":"score","expected":100,"actual":6}])

    def test_arena_controls(self):
        path = self.out/"level.json"
        age.write(path,age.load("neon-watch"))
        proc = subprocess.run([age.GODOT,"--headless","--path",str(age.ROOT),"--script","tests/arena.gd",
                               "--","play",str(path)],capture_output=True,timeout=10)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        self.assertNotIn(b"ERROR:",proc.stderr)

    def test_arena_difficulty(self):
        pkg = age.load("neon-watch")
        report = age.run(pkg,"replay")
        self.assertEqual(report["result"],"WIN")
        self.assertGreater(report["shots"],report["kills"])
        self.assertTrue(any(e["kind"]=="block" for e in report["events"]))
        pkg["replay"]["inputs"] = []
        self.assertEqual(age.run(pkg,"replay")["result"],"KO")

    def test_arena_generation(self):
        original = age.load("neon-watch")["game"]["walls"]
        with patch.object(age,"GAMES",self.out), patch.object(sys,"argv",["age","generate","stage","--seed","42"]):
            age.main()
            pkg = age.load("stage")
            self.assertEqual(age.run(pkg,"replay")["result"],"WIN")
            self.assertNotEqual(pkg["game"]["walls"],original)
            pkg["game"]["walls"] = [49,57,59,67]
            with self.assertRaises(ValueError):
                age.validate(pkg)

    def test_png_frames(self):
        with patch.object(age,"TEXTURES",self.out):
            png = self.out/"pixel.png"
            png.write_bytes(age.base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="))
            before = png.read_bytes()
            age.import_sprite("dot",[png,png],1,100)
            self.assertEqual(age.texture_info("dot")["frames"],2)
            sheet = self.out/"strip.png"
            sheet.write_bytes(age.base64.b64decode(age.texture_info("dot")["png"]))
            self.assertEqual(age.import_sprite("pair",[sheet],2,80)["size"],(1,1))
            self.assertEqual(before,png.read_bytes())
            with self.assertRaises(FileExistsError):
                age.import_sprite("dot",[png],1,100)
            with self.assertRaises(ValueError):
                age.import_sprite("broken",[sheet],3,120)

    def test_parts(self):
        game = age.load("ember-patrol")
        grid = age.load("fox-garden")["game"]
        self.assertEqual(game["game"]["player"]["hp"],grid["health"])
        self.assertEqual(game["game"]["logic"]["rules"][1],grid["logic"]["rules"][1])
        self.assertEqual(game["game"]["weapon"]["pellets"],3)
        self.assertNotIn("loadout",game["game"])
        packed = age.run(game,"build")["file"]
        with patch.object(age, "parts", side_effect=ValueError("no library")):
            self.assertEqual(age.load(packed),game)

    def test_invalid_parts(self):
        for loadout in [{"weapon":"fan"},{"hero":"unknown"},{"enemies":[]},{"scripts":"bad"}]:
            pkg = age.load("neon-watch")
            pkg["game"]["loadout"] = loadout
            with self.assertRaises(ValueError):
                age.validate(pkg)

    def test_preview(self):
        first, second = self.out/"a.json", self.out/"b.json"
        age.publish_preview(first,age.load("ember-patrol"),1)
        age.publish_preview(second,age.load("fox-garden"),2)
        proc = subprocess.run([age.GODOT,"--headless","--path",str(age.ROOT),"--script","tests/preview.gd",
                               "--","watch",str(first),str(second)],capture_output=True,timeout=10)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        self.assertNotIn(b"ERROR:",proc.stderr)

    def test_balance(self):
        pkg = age.load("ember-patrol")
        result = age.balance.analyze(pkg, age.run)
        self.assertIn("timing_sensitive",result["flags"])
        self.assertEqual(result["scenarios"]["authored"]["result"],"WIN")
        self.assertEqual(result["scenarios"]["no_skill"]["death"]["enemy"]["damage"],2)
        self.assertEqual(result["scenarios"]["idle"]["result"],"KO")

    def test_registry(self):
        self.assertTrue(age.check_boundaries()["ok"])

    def test_flight_package(self):
        with patch.object(age, "GAMES", self.out), patch.object(sys, "argv", [
                "age", "create", "new-flight", "--template", "lane-flight"]):
            age.main()
            pkg = age.load("new-flight")
            packed = age.load(age.run(pkg, "build")["file"])
            report = age.run(packed, "replay")
            self.assertEqual([report[k] for k in ("lane","score","shields")], [2,6,2])
            packed["replay"]["inputs"][0][1] = "L"
            with self.assertRaises(ValueError):
                age.validate(packed)

    def test_flight_end(self):
        pkg = age.load("star-drift")
        pkg["game"]["track"].update(rows=["Xo."]*4)
        pkg["replay"].update(inputs=[],until=3750)
        report = age.run(age.validate(pkg), "replay")
        self.assertEqual((report["score"],report["result"]), (4,"CLEAR"))
        pkg["game"]["track"]["rows"] = [".Xo"]*4
        report = age.run(age.validate(pkg), "replay")
        self.assertEqual((report["ms"],report["result"],len(report["events"])), (3000,"CRASH",3))
        pkg["game"]["track"]["rows"][0] = "XXX"
        with self.assertRaises(ValueError):
            age.validate(pkg)

    def test_lobby(self):
        catalog = self.out / "catalog.json"
        age.write(catalog, {"catalog":[age.load(k)["game"] for k in ("beat-boxing","star-drift","moon-garden","rain-guard")]})
        proc = subprocess.run([age.GODOT,"--headless","--path",str(age.ROOT),"--script","tests/lobby.gd",
                               "--","lobby",str(catalog)],capture_output=True,timeout=10)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        self.assertNotIn(b"ERROR:",proc.stderr)

    def test_key_audio(self):
        proc = subprocess.run([age.GODOT,"--headless","--path",str(age.ROOT),"--script","tests/live.gd"],
                              capture_output=True,timeout=10)
        self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
        self.assertNotIn(b"ERROR:",proc.stderr)


if __name__ == "__main__":
    unittest.main()
