import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent import age, dialog


class CreativeTest(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(age, "OUT", root / "build"))
        self.enterContext(patch.object(age, "GAMES", root / "games"))

    def test_brief_is_cumulative_and_never_runs_code(self):
        with patch.object(dialog, "ask") as ask, patch.object(age.content, "author") as author:
            ask.side_effect = [("选哪种？", {"idea":"回声", "notes":"限时", "play":"寻路"}),
                               ("取消计时", {"notes":"", "audio":"水滴"})]
            first = dialog.dispatch(dict(op="discuss", message="回声寻路"))
            second = dialog.dispatch(dict(op="discuss", message="取消计时", brief=first["brief"]))
            self.assertEqual(second["brief"], dict(idea="回声",play="寻路",audio="水滴"))
            self.assertTrue(ask.call_args.kwargs["discuss"])
            author.assert_not_called()
            self.assertFalse(age.OUT.exists())
            self.assertFalse(age.GAMES.exists())
            dialog.dispatch(dict(op="generate",brief=second["brief"],game="existing",draft="bad",edit=True,fork="another",
                                 message="改成青色",history=[{}]*20))
            sent=author.call_args.args[1]
            self.assertEqual(sent["brief"], second["brief"])
            self.assertEqual(len(sent["history"]),8)
            self.assertEqual(sent["message"],"改成青色")
            self.assertFalse({"game","draft","fork","edit"}.intersection(sent))

    def test_invent_generates_only_once(self):
        args=["age","invent","harbor","--idea","回声游戏","--idea","改成青色"]
        with patch.object(sys,"argv",args), patch.object(dialog,"ask",return_value=("好",{"idea":"回声"})), \
             patch.object(age.content,"author",return_value=dict(draft="token",pkg={},reply="已验证")) as author:
            self.assertEqual(age.main()["draft"],"token")
            author.assert_called_once()
            request=author.call_args.args[1]
            self.assertEqual(request["id"],"harbor")
            self.assertEqual(request["brief"]["idea"],"回声")
            self.assertEqual(request["message"],"改成青色")

    def test_brief_validation(self):
        with patch.object(dialog,"ask") as ask:
            for req in [dict(op="generate"),dict(op="discuss",message="x",brief={"art":"script"}),
                        dict(op="generate",brief={"title":7}),dict(op="generate",brief={"play":" "})]:
                with self.assertRaises(ValueError):
                    dialog.dispatch(req)
            ask.assert_not_called()
            ask.return_value=("ignored",{"simulation":"function init(){}"})
            with self.assertRaises(ValueError):
                dialog.dispatch(dict(op="discuss",message="x"))

    def test_repair_keeps_brief_and_requires_input(self):
        with patch.object(dialog,"ask",return_value=("draft",dict(replay={"inputs":[]}))) as ask, \
             patch.object(age.content,"test_project",return_value=dict(data={},events=[])), \
             patch.object(age,"run",return_value=dict(data={},events=[])):
            with self.assertRaisesRegex(ValueError,"无操作"):
                dialog.dispatch(dict(op="generate",brief={"idea":"echo"}))
            self.assertEqual(ask.call_count,2)
            self.assertEqual(ask.call_args.args[0]["brief"],{"idea":"echo"})
            self.assertFalse(list(age.OUT.rglob("*.json")))
