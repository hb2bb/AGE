"""Browser end-to-end test using fixture replies. Install web development dependencies first."""
import sys
import shutil
import tempfile
from pathlib import Path
import subprocess
import threading

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from agent import webstudio,age,dialog
from tests.test_webstudio import respond


def main():
    with tempfile.TemporaryDirectory() as tmp:
        age.GAMES=Path(tmp)/"games"
        age.OUT=Path(tmp)/"build"
        shutil.copytree(root/"games/star-candy",age.GAMES/"star-candy")
        dialog.ask=respond
        def review(op,message,*args):
            if message=="无关话题测试":
                raise webstudio.topic.Rejected("这里只讨论游戏创作。")
        webstudio.topic.review=review
        with webstudio.Studio(0) as server:
            threading.Thread(target=server.serve_forever,daemon=True).start()
            try:
                subprocess.run(["node","web/smoke.cjs",server.origin],cwd=root,check=True,timeout=110)
            finally:
                server.shutdown()


if __name__=="__main__":
    main()
