"""Local CLI fixture. Used only by the isolated Studio integration test."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tests.test_agent_project import echo_game

raw = sys.stdin.buffer.read().decode("utf-8")
data = json.loads(raw.splitlines()[-1])
if "source" not in data:
    assert "创意搭档" in raw and "simulation 必须" not in raw
    if not data["brief"]:
        changes = dict(title="回声环", idea="在黑暗中听见道路。每次点击都会发出声波，短暂照亮周围。",
                       play="观察回声，判断方向，找到藏在迷雾中的出口。", controls="点击屏幕发射脉冲。",
                       visual="深海蓝背景，发光的同心圆向外扩散。")
        reply = "声波照亮道路的瞬间可以很有悬念。你更喜欢限时逃生，还是慢慢探索？"
    else:
        assert data["brief"]["title"]=="回声环" and "时间" in data["request"]
        changes = dict(flow="自由探索，没有时间限制。触发两次回声即可开启出口。", audio="短促的水滴声，逐渐衰减的回响。")
        reply = "保留缓慢探索的节奏。每次触发声波，水滴声会从清晰逐渐消散。可以继续补充，也可以生成游戏。"
elif data.get("request")=="本地错误测试":
    sys.exit(1)
elif not data["source"]:
    assert data["complete"] and "完整可运行项目" in raw
    assert data["brief"]["title"]=="回声环" and "时间" in data["brief"]["flow"]
    assert "青色" in data["request"]
    changes = echo_game()
    changes["simulation"]=changes["simulation"].replace("emit('echo')","emit('echo');if(s.pulse>=6)s.result='WIN'")
    changes["view"]=changes["view"].replace("#fadede","#73efde")
    changes["replay"]["expect"]["result"]="WIN"
    reply = "点击两次，开启出口。"
else:
    changes = {"title":"声波港"}
    reply = "已改名。"
Path(sys.argv[sys.argv.index("-o")+1]).write_text(json.dumps(dict(reply=reply,patch=json.dumps(changes))),"utf8")
