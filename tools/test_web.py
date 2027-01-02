"""Browser end-to-end test using fixture replies. Install web development dependencies first."""
import sys
import shutil
import tempfile
from pathlib import Path
import subprocess
import threading

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from agent import webstudio,age,dialog,shared
from tests.test_webstudio import respond


def main():
    with tempfile.TemporaryDirectory() as tmp:
        age.GAMES=Path(tmp)/"games"
        age.OUT=Path(tmp)/"build"
        gateway=None
        smoke="web/smoke.cjs"
        if "--shared" in sys.argv:
            shared.configure(Path(tmp),"deepseek")
            gateway=shared.Gateway("https://games.example.test","operator","a"*64)
            smoke="web/shared_smoke.cjs"
        else:
            shutil.copytree(root/"games/star-candy",age.GAMES/"star-candy")
        dialog.ask=respond
        def review(op,message,*args):
            if message=="无关话题测试":
                raise webstudio.topic.Rejected("这里只讨论游戏创作。")
        webstudio.topic.review=review
        with webstudio.Studio(0,gateway) as server:
            if gateway:
                # Test-only origin for Chromium. No TLS proxy or real accounts involved.
                server.host=f"127.0.0.1:{server.server_port}"
                server.origin="http://"+server.host
            threading.Thread(target=server.serve_forever,daemon=True).start()
            try:
                subprocess.run(["node",smoke,server.origin],cwd=root,check=True,timeout=110)
            finally:
                server.shutdown()


if __name__=="__main__":
    main()
