"""Exercise user-data migration and platform discovery without a Mac SDK."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from agent import age,sdk


class MacPaths(unittest.TestCase):
    def setUp(self):
        self.base=Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()/"测试 AGE"
        self.base.mkdir()

    @unittest.skipUnless((age.ROOT/"tools/macos/launch.py").is_file(),"Source distributions only")
    def test_install_keeps_user_games_and_survives_relaunch(self):
        from tools.macos.launch import prepare
        kit=self.base/"kit"
        data=self.base/"Library/Application Support/AGE Studio"
        project=kit/"games"/"demo"
        project.mkdir(parents=True)
        (project/"game.json").write_text("seed")
        (kit/"project.godot").write_text("first")
        old=data/"versions/old/build/agent-drafts"
        old.mkdir(parents=True)
        (old/"draft.json").write_text("old")
        root,games=prepare(kit,data,"one")
        self.assertEqual((data/".age-studio/drafts/draft.json").read_text(),"old")
        self.assertTrue((root/"build").is_dir())
        self.assertFalse((root/"games").exists())
        game=games/"demo/game.json"
        self.assertEqual(game.read_text(),"seed")
        game.write_text("edited")
        (games/"my-own-game").mkdir()
        self.assertEqual(prepare(kit,data,"one"),(root,games))
        (kit/"project.godot").write_text("second")
        (kit/"games"/"new").mkdir()
        newroot,newgames=prepare(kit,data,"two")
        self.assertEqual(newgames,games)
        self.assertEqual(game.read_text(),"edited")
        self.assertTrue((games/"new").is_dir() and (games/"my-own-game").is_dir())
        self.assertEqual((root/"project.godot").read_text(),"first")
        self.assertEqual((newroot/"project.godot").read_text(),"second")

    def test_discover_mac_runtime(self):
        binary=self.base/".tools/Godot.app/Contents/MacOS/Godot"
        binary.parent.mkdir(parents=True)
        binary.touch()
        with patch.object(age,"ROOT",self.base),patch.object(age.sys,"platform","darwin"),patch.dict(os.environ,{"AGE_GODOT":""}):
            self.assertEqual(age.godot_binary(),str(binary))
            os.environ["AGE_GODOT"]="/custom/godot"
            self.assertEqual(age.godot_binary(),"/custom/godot")
        with patch.dict(os.environ,{"AGE_CODEX":"","CODEX_APP_RUNTIME_CLI_PATH":""}),patch.object(sdk.sys,"platform","darwin"),patch.object(sdk.shutil,"which",return_value="/opt/homebrew/bin/codex") as find:
            self.assertEqual(sdk.codex_path(),"/opt/homebrew/bin/codex")
            find.assert_called_once_with("codex")
