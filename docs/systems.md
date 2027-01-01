# 自定义 ECS 系统

从《踏星》开始。双击 Studio.cmd，选中《踏星》，按场景回放或实时试玩。方向键向上走两次，按 J 冲过第一处危险格。触屏可以滑动两次后点底部技能条。在右上角 ECS 检查器中切换到系统页，可以查看执行顺序和每个自定义系统的调用次数。实体页显示自定义组件。倒拖时间轴会从初始状态重建并重放输入。

在新建游戏中选本地引导，发送“小狐狸蓄能冲刺，收集八颗星星”。离线引导会使用已登记的冲刺示例。AI 共创可以生成其他系统，例如“完美闪避累积能量，下一次命中附加伤害并清空能量”。AI 模式需要已登录的 Codex CLI，提交内容包括规则源码与字段约束。

## 作者接口

游戏目录只允许一个 gameplay.gd。普通函数见 [规则规范](gameplay.md)。额外系统用三行声明。第一行明确阶段和唯一输出，第二行函数名以 sys_ 开头，参数名即读集，第三行必须用一个 Tab 缩进。表达式采用同一套受限语法。

~~~gdscript
extends RefCounted

# @system move -> state_charge
static func sys_charge(state_charge: int) -> int:
	return mini(2, state_charge + 1)

# @system skill -> dash
static func sys_dash(state_charge: int) -> int:
	return 2 if state_charge == 2 else 0

# @system skill -> guard
static func sys_protect(state_charge: int) -> int:
	return 3 if state_charge == 2 else 0

# @system used -> state_charge
static func sys_spend() -> int:
	return 0
~~~

- 每个项目最多 8 个系统、4 个自定义状态字段。每个系统接受 0 至 3 个整数参数。全部自定义系统的输入组合总计最多 4096。运行时只查编译后的数值表，不执行外部代码。
- 系统名使用 sys_ 后跟 1 至 20 个小写英文字母、数字或下划线，首字符须是字母。组件名使用 state_ 加相同格式的 1 至 12 个字符，取值 0 到 8。组件初始值为零，只有登记了写入方的字段才能读取。
- 一个阶段内一个字段只能由一个系统写入。根据声明的读集自动安排先写后读，自读获取原值。读写无关时保持源码顺序。拒绝循环依赖、重复名称、直接写生命或位置等越权行为。不同阶段由宿主事件先后决定。
- 新字段分别挂在格子与射击的 hero、飞行的 ship、拳击的 player 或弹射的 launcher 上。每局独立，重新开始或重建回放时初始化。无跨局存档。游戏源码不能控制实体创建、销毁、节点、文件、网络、时钟或随机数。

## 已开放的事件和效果

每个阶段都可写自定义组件，唯一例外是格子 skill 阶段只能输出技能指令。不同阶段读到的值在查表时裁剪到登记的范围，不会改写原数据。可执行 age.cmd capabilities 核对精确的参数名和上限。

| 玩法 | 执行阶段 | 额外输出 |
| --- | --- | --- |
| 格子 | move、collect、hurt、block、contact、used | guard、double_score |
| 格子技能 | skill | dash、pulse、guard |
| 飞行 | move、collect、hurt、block、contact | guard、double_score |
| 射击 | kill、hurt、block、contact、cast、shot | guard、double_score |
| 射击 | volley | extra_damage 0 到 8，写入本轮每发子弹的伤害快照 |
| 节奏 | evade、hurt、hit、uppercut、hook、counter | 仅写自定义组件 |
| 节奏 | strike | extra_damage 0 到 10，在命中结算前使用 |
| 弹射 | launch、break | 仅写自定义组件 |
| 弹射 | impact | extra_damage 0 到 8，在直接碰撞时使用 |

格子、飞行和射击可读 hp、score（上限 15）和 guarded（0 或 1）。格子额外可读 row、col，飞行可读 lane。节奏提供 hp 和 grade，弹射提供 remaining、broken，除 break 外还可读 power。guard 和 double_score 的单位是 100 毫秒，取值 0 至 10，和已有状态取更晚的截止时间。contact 发生在伤害判定前，hurt 与 block 发生在结算后。cast 只在原技能消耗条件满足时发生。shot 每轮一次。

## 格子技能

将 abilities.json 的 skill 设为 {"type":"system","cooldown":1}，保留 skill 模块，移除旧的 power。冷却以 tick 为单位。dash 取值 0 到 3，沿最后一次有效移动方向前进，逐格检查墙体、边界和接触，不能穿墙。pulse 取值 0 到 3，以曼哈顿距离清除伤害对象。dash 与 pulse 互斥。guard 可以独立使用，也能在冲刺前提供保护。技能无效时不进入冷却，不执行 used。used 在成功发出指令后、逐格结算前执行。具体代码见 [踏星](../games/spark-trail/gameplay.gd)。

## 验收命令

~~~powershell
.\age.cmd lint spark-trail
.\age.cmd validate spark-trail
.\age.cmd check
.\age.cmd plan spark-trail
.\age.cmd test spark-trail --visible
.\age.cmd capture spark-trail --ms 1300
~~~

lint 返回系统声明、源行号、读集、输出和验证过的输入组合数。plan 返回运行统计。回放 expect 可加入 agent_state，必须完整覆盖所有登记字段。例子的三次冲刺各消耗两点能量，七次移动结束后剩一点。三处伤害格都有护盾覆盖，生命维持两点。另有测试会移除护盾，预期首次穿过危险格时失败。修改技能或运行时后执行 tests/test_systems.py 和工作台测试。
