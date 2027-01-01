"""Registration, scheduling, input, replay isolation and editable authoring."""
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent import age, designer, dialog, gameplay

HEADER = "extends RefCounted\n"


def system(phase,write,name,inputs,expr):
    args=", ".join(k+": int" for k in inputs.split())
    return f"\n# @system {phase} -> {write}\nstatic func sys_{name}({args}) -> int:\n\treturn {expr}\n"


class Systems(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.enterContext(patch.object(age,"OUT",self.root/"build"))

    def test_agent_determinism(self):
        for name in ("star-candy","iron-dawn","sky-reef","tide-watch"):
            pkg=age.load(name)
            report=age.regression(pkg)
            for k,v in pkg["replay"]["expect"].items():
                self.assertEqual(report[k],v)
            self.assertTrue(report["events"])
            self.assertTrue(set(age.gameplay.runtime(pkg["game"])["media"]["sounds"]) & {e["kind"] for e in report["events"]})

    def test_controller_matches_game_replays(self):
        from agent import simulate
        for name in ("beat-boxing","sky-forge","spark-trail","ember-patrol","star-drift","tide-watch"):
            pkg=age.load(name,simulation_only=True)
            with self.subTest(name=name),simulate.session(age,pkg) as (initial,step):
                self.assertEqual(initial["time"],0)
                self.assertEqual(step({"op":"info"})["template"],pkg["game"]["template"])
                events=initial["events"].copy()
                for ms,action in pkg["replay"]["inputs"]:
                    events.extend(step(dict(ms=ms,action=action))["events"])
                end=step(dict(ms=pkg["replay"]["until"]))
                events.extend(end["events"])
                expected=age.run(pkg,"replay")
                self.assertEqual(events,expected["events"])
                self.assertEqual(end["time"],expected["ms"])
                for key,value in pkg["replay"]["expect"].items():
                    self.assertEqual(end["state"][key],value)
                self.assertEqual(step({"op":"reset"}),initial)
                for invalid in ({"ms":0,"action":"hack"},{"ms":True},{"ms":0,"state":{}},{"ms":-1}):
                    with self.assertRaises(ValueError):
                        step(invalid)
                self.assertEqual(step(dict(ms=0))["time"],0)

    def test_bad_systems(self):
        first=system("move","state_a","a","state_b","state_b")
        writer=system("move","state_b","b","state_b","mini(8, state_b + 1)")
        cycle=system("move","state_b","b","state_a","state_a")
        samples=[
            first, first+cycle, writer+writer.replace("sys_b","sys_c"),
            writer+writer.replace("move","collect"),
            system("move","health","cheat","","3"),
            system("move","state_bad","bad","Input","Input"),
            system("collect","state_bad","bad","clock","clock"),
            system("move","state_bad","bad","hp","hp"),
            system("hit","state_bad","bad","","1"),
            system("move","state_a","bad","hp score row col","1"),
            system("move","state_a","bad","","OS.execute()"),
            system("move","state_a","bad","hp hp","0"),
            system("skill","dash","bad","row","row"),
            system("move","state_a","a","hp score row","0")+system("collect","state_b","b","hp score row","0"),
            "".join(system("move","state_"+x,"x"+x,"","1") for x in "abcde"),
            "# @system move -> state_bad\n",
        ]
        for src in samples:
            with self.subTest(src=src),self.assertRaisesRegex(ValueError,"gameplay.gd:"):
                gameplay.compile_bundle("grid",HEADER+src)
        pkg=age.load("spark-trail")
        pkg["game"]["agent_systems"]={}
        with self.assertRaises(ValueError):
            age.validate(pkg)
        pkg=age.load("spark-trail")
        pkg["game"]["script"]=HEADER+writer
        with self.assertRaises(ValueError):
            age.validate(pkg)

    def test_out_of_order(self):
        pkg=age.load("moon-garden")
        pkg["game"]["script"]=HEADER+system("move","state_copy","copy","state_counter","state_counter")+system(
            "move","state_counter","count","state_counter","mini(8, state_counter + 1)")
        pkg["replay"]["inputs"]=[[100,"up"],[200,"up"]]
        pkg["replay"]["until"]=200
        age.validate(pkg)
        plan=age.run(pkg,"plan")
        self.assertEqual([s["name"] for s in plan["agent_systems"]],["sys_count","sys_copy"])
        self.assertEqual(age.regression(pkg)["agent_state"],{"state_copy":2,"state_counter":2})

    def test_live(self):
        pkg=age.load("spark-trail")
        report=age.regression(pkg)
        self.assertEqual(report["system_calls"],dict(sys_charge=7,sys_spend=3,sys_dash=3,sys_protect=3))
        self.assertEqual(report["agent_state"],dict(state_charge=1))
        self.assertEqual(sum(e["kind"]=="block" for e in report["events"]),3)
        for args in (["--script","tests/systems.gd","--","play",str(age.OUT/"spark-trail.runtime.json")],
                     ["--script","games/spark-trail/gameplay.gd","--check-only"]):
            p=subprocess.run([age.GODOT,"--headless","--path",str(age.ROOT),*args],capture_output=True,timeout=20)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertNotIn(b"ERROR:",p.stderr)
        self.assertEqual(pkg,age.load(age.run(pkg,"build")["file"]))
        pkg["game"]["script"]=designer.dash_code().replace("return 3 if","return 0 if")
        lost=age.regression(age.validate(pkg))
        self.assertEqual((lost["result"],lost["hp"],lost["cell"]),("KO",0,40))

    def test_cross_template(self):
        cases=[
            ("star-drift","contact","guard","1","block"),
            ("beat-boxing","strike","extra_damage","3","counter"),
            ("sky-forge","impact","extra_damage","2","hit"),
            ("neon-watch","volley","extra_damage","4","kill"),
        ]
        for name,phase,key,value,expected in cases:
            with self.subTest(template=name):
                pkg=age.load(name)
                pkg["game"]["script"]=pkg["game"].get("script",HEADER)+system(phase,key,"extra","",value)
                result=age.regression(age.validate(pkg))
                self.assertGreater(result["system_calls"]["sys_extra"],0)
                self.assertTrue(any(e["kind"]==expected for e in result["events"]))
                if name=="beat-boxing":
                    self.assertLess(result["rival"],206)
                if name=="sky-forge":
                    self.assertEqual(next(e["damage"] for e in result["events"] if e["kind"]=="hit"),6)

    def test_round_trip(self):
        folder=self.root/"games"
        folder.mkdir()
        with patch.object(age,"GAMES",folder):
            draft=designer.propose(dict(message="让狐狸蓄能冲刺收集八颗星星",seed=7))
            self.assertFalse(list(folder.iterdir()))
            new=designer.dash_code().replace("sys_charge","sys_store")
            with patch.object(dialog,"ask",return_value=("修改",{"script":new})) as ask:
                changed=dialog.dispatch(dict(op="design",draft=draft["draft"],message="给蓄能系统改名",ai=True))
                self.assertIn("systems",ask.call_args.args[0])
            later=designer.propose(dict(message="改成月夜",draft=changed["draft"]))
            self.assertEqual(later["pkg"]["game"]["script"],new)
            other=designer.propose(dict(message="技能换成护盾",draft=draft["draft"]))
            self.assertNotIn("script",other["pkg"]["game"])
            result=designer.publish(later["draft"])
            self.assertEqual(age.load(result["pkg"]["game"]["id"]),result["pkg"])
            with self.assertRaises(ValueError):
                designer.propose(dict(message="简单一些",draft=draft["draft"]))
