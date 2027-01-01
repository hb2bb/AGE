import sys
from pathlib import Path
import tempfile
from unittest.mock import patch
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from agent import age, dialog, sdk


class LocalSDK(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.enterContext(patch.object(age,"GAMES",root))
        self.enterContext(patch.object(age,"OUT",root.parent/root.name/"artifacts"))
        self.game = sdk.Game.create("sdk-demo","grid")
        self.request = {"game":"sdk-demo","op":"ask","ms":1000,"frame":{},
                        "message":"Change the color","history":[]}

    def test_sample(self):
        snap = self.game.run("sample",600)
        self.assertEqual(snap["state"]["score"],1)
        self.assertEqual(snap["entities"][0]["components"].get("cell"),0)
        self.assertEqual(snap["ms"],600)

    def test_no_invalid_edits(self):
        original = self.game.inspect()
        for changes in [{"id":"new"},{"script":"run.gd"},{"board":[]},{"tick":-1}]:
            with self.assertRaises(ValueError):
                self.game.edit(changes,save=True)
        self.assertEqual(original,self.game.inspect())

    def test_chat_preview_save(self):
        current = self.game.inspect()
        with patch.object(dialog,"ask",return_value=("Demo",{"palette":["#F0B155","#AA2344","#2EFA91"]})):
            preview = dialog.dispatch(self.request)
        self.assertGreater(preview["diff"]["percent"],0)
        self.assertEqual(current,self.game.inspect())
        req = {**self.request,"op":"save","revision":preview["revision"],"patch":preview["patch"]}
        reply = dialog.dispatch(req)
        self.assertTrue(reply["diff"]["saved"])
        self.assertEqual(self.game.inspect()["game"]["palette"],req["patch"]["palette"])
        with self.assertRaises(ValueError):
            dialog.dispatch(req)

    def test_save_block(self):
        prior = self.game.inspect()
        with self.assertRaisesRegex(ValueError,"replay expectations"):
            self.game.edit({"health":10},save=True)
        self.assertEqual(self.game.inspect(),prior)

    def test_cannot_bypass(self):
        with patch.object(dialog,"ask",return_value=("bad",{"script":"invalid.gd"})):
            with self.assertRaises(ValueError):
                dialog.dispatch(self.request)


if __name__=="__main__":
    unittest.main()
