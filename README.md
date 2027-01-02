# AGE · Agent Game Engine 1.1.0

[macOS 版安装与使用](docs/macos.md) · Apple 芯片与 Intel 分包提供。

Windows x64 本地游戏工作台，基于 Godot 4.8、QuickJS 和 Python 3.12。解压便携包，双击 Studio.cmd。源码版先执行 .\setup.ps1。

## 浏览器工作台

多用户共用同一个网站请按[共享服务部署说明](docs/server.md)安装。`python tools/package_server.py` 生成供运维人员使用的 `release/AGE-Server.zip`。服务器按登录账号归档创作请求、回复和代码，通过验证的作品自动进入共享大厅。

双击 Windows 的 Web.cmd 或 Mac 的 Web.command。首页是游戏大厅，点封面直接试玩，点顶部「创作游戏」讨论与制作新作品，或从「我的游戏」继续编辑。验证通过的网页作品自动进入本机「游戏大厅」，在「我的生成记录」可试玩历次版本。网页使用 OpenAI GPT-6 Luna 进行[话题审核](docs/web.md#话题审核)，可与 OpenAI 直连创作共用一把密钥。本机作者可在同一地址的 `/admin` 打开独立[管理后台](docs/web.md#运营统计)查看访客、交互和制作进度，并导出日报。网页创作会将对话和生成代码保存在本地，管理员可以[按轮次查看](docs/web.md#对话与代码)。右侧「…」可以导出离线 HTML 游戏。[网页使用说明](docs/web.md)

## 桌面版

左侧「我的游戏」可打开作品、恢复创意与草稿、预览历史版本、导入 Agent 项目。编辑时可用「无渲染试玩」比较四种输入节奏及项目自定义的测试玩家。「画面抽查」额外检查绘图指令和模拟一致性。「分享游戏」同时生成可编辑 .age 和当前系统的独立玩家 ZIP。详见[使用与升级](docs/studio.md)。

## 让 AI 操作游戏

在源码目录运行 `age.cmd simulate beat-boxing` 或 `age.cmd simulate tide-watch`。AI 通过标准输入按时间提交动作，读取状态和新事件，无需截屏。自动评估 Agent 项目用 `age.cmd playtest tide-watch`。[控制协议与示例](docs/agent.md#无渲染试玩)

## 从创意开始

选择「新建游戏 → 创意 AI」。在右侧描述想法，例如“用声波探路，黑暗中寻找出口”。在讨论中可以比较选项、修改决定或撤回上一轮。左侧显示最新方案。点「生成游戏」或发送“开始制作”，Agent 会根据方案编写代码、制作美术与音效并运行回放。通过测试后左侧直接进入试玩。右侧可以继续改，满意后点「保存游戏」。

本机管理员可在工作台网址末尾加 `#ai` 打开「AI 设置」，选择 DeepSeek API、OpenAI API 直连、Codex API Key 或 Codex 本机登录。支持为 ChatGPT 登录设置订阅额度保留比例。DeepSeek 模式直接连接官方接口，不依赖 Codex。[配置与用量](docs/web.md#ai-设置)。讨论时发送需求、方案和近期对话。修改现有项目时会附带当前项目源码、项目记忆和已运行的试玩摘要。

[开发协议与命令](docs/agent.md) · [潮灯守望](games/tide-watch) · [赤砂擂台](games/iron-dawn) · [云礁突围](games/sky-reef) · [星河糖坊](games/star-candy)

五个旧版模板仅用于兼容已有游戏和「离线示例」模式。新玩法使用统一脚本接口。[旧版离线创作流程](docs/creation.md)

## 事件驱动的玩法系统

打开《踏星》，向上移动两次，按 J 冲过危险格。右侧 ECS 检查器的系统页可以查看阶段、写入字段、执行次数和最近输出。也可以在离线示例中说“小狐狸蓄能冲刺，收集八颗星星”。[系统规范](docs/systems.md) · [示例代码](games/spark-trail/gameplay.gd)

## 受限游戏代码

Agent 可以编写 gameplay.gd 纯函数，主机验证函数签名与所有输入组合，转换为整数表。示例见 [星锤裂晶](games/sky-forge/gameplay.gd)。运行 `.\age.cmd lint sky-forge` 检查规则，运行 `.\age.cmd test sky-forge --visible` 验证回放。[接口、规范和测试](docs/gameplay.md)

## 工作台

左侧是游戏，右侧是 AI 对话。左上角切换游戏，拖动时间轴或进入实时试玩。选择“试一套新配色”即可离线体验修改对比，只有点击“应用修改”才写入。联网对话使用所选的 AI 服务。点击游戏实体或 ECS 检查器可查看当前组件和事件。

[工作台、AI 对话与 Python SDK](docs/studio.md) · [部件与热加载](docs/workflow.md) · [引擎架构](docs/architecture.md)

~~~powershell
.\age.cmd studio ember-patrol --ms 12600
.\age.cmd sample ember-patrol --ms 12600
.\age.cmd check
.\Verify.cmd --no-pause
~~~

便携包制作脚本为源码中的 tools/release.py，在已执行标准 setup.ps1 的 Windows x64 开发机上运行。首次打包需要联网获取 Python 嵌入版与 Godot 署名文件，并验证固定摘要。脚本会包含 framework 中注册的资源及十五个指定示例。分发前自行核对新增资源的授权。

## Ember Patrol 与 Agent 开发

双击 EmberPatrol.cmd，空格开局，方向键、WASD 或拖动走位，角色向最近可见的敌人发射三枚散射弹。每击杀一名敌人获得一点能量，按 K、空格或点击底部技能区消耗两点，获得 1.8 秒护盾与 2.6 秒双倍得分。紫色重型敌人接触造成两点伤害。坚持 24 秒通关。

~~~powershell
.\age.cmd parts
.\age.cmd plan ember-patrol
.\age.cmd analyze ember-patrol
.\age.cmd tune ember-patrol
.\age.cmd watch ember-patrol
~~~

[部件、热加载与难度分析](docs/workflow.md)

## Neon Watch

双击 NeonWatch.cmd 或从 Arcade.cmd 大厅进入。按空格或点击开局，WASD、方向键或拖动移动。角色向最近的可见敌人自动开火。每击杀一只敌人获得一点能量，消耗三点按 K、空格或点击底部技能区开盾。坚持 24 秒获胜。

~~~powershell
.\age.cmd generate outpost-42 --seed 42
.\age.cmd play outpost-42
.\age.cmd review neon-watch
~~~

[关卡、战斗与 PNG 资源协议](docs/arena.md)

## 共享技能试玩

双击 Arcade.cmd，用上下键选 Fox Garden 或 Nova Rush，回车进入，空格开局。两款游戏每收集一次增加一点能量。攒够两点按 K 或点击能量栏，获得 1.8 秒护盾和 2.6 秒双倍收集分，冷却 4 秒。Fox Garden 原有的 J 键脉冲仍可独立使用。Esc 回到大厅。

~~~powershell
.\age.cmd capabilities
.\age.cmd review fox-garden
.\age.cmd review nova-rush
~~~

参考 [事件规则、皮肤和自动试玩](docs/rules.md)。review 会启动可见的 Godot 窗口，输出位于 build 目录。

## 格子玩法

双击 Arcade.cmd，使用上下键和回车或点击卡片选游戏。按空格或点击开始，Esc 或左上角返回。方向键或 WASD 走一格，触摸可滑动，或点击角色所在方向。按 J、空格或点底部技能条放技能。

- Moon Garden 限时 30 秒收集 5 颗星。躲开粉色怪物，爱心可回血，脉冲清除两格内的怪物。
- Rain Guard 只能横移，躲避陨石 20 秒。护盾持续 1.2 秒，冷却 4 秒。

两款游戏共用 grid 运行器。改变地图、生成器、碰撞效果和目标只需修改游戏目录里的 JSON。详见 [格子玩法协议](docs/grid.md)。

~~~powershell
.\age.cmd create orchard --template grid
.\age.cmd inspect orchard
.\age.cmd check
.\age.cmd test orchard --visible
.\age.cmd play orchard
~~~

## 大厅和三轨飞行

双击 Arcade.cmd 打开本地大厅。方向键上下选择，回车或点击卡片进入游戏。空格或点击开局。Esc 或点左上角返回。大厅每次启动时扫描 games 下的游戏目录，任一无效包都会中止加载并报告错误。

Star Drift 用 A/D、方向键、左右半屏点击或横滑逐格换道，收集金色宝石并躲开红色路障。护盾归零结束，穿过全部路段通关。轨道行从左至右写三个字符，o 是宝石，X 是障碍，点号是空位。首行在 1500 ms 到达，此后每隔 interval 毫秒一行。到达同一毫秒先判碰撞再换道。飞行使用连续计时，无需踩拍。

~~~powershell
.\age.cmd capabilities
.\age.cmd create sky-run --template lane-flight
.\age.cmd check
.\age.cmd test sky-run --visible
.\age.cmd lobby
~~~

## 拳击试玩

双击 Play.cmd，空格或点击开局。J/K 或点左右半屏出拳，A/D 或左右滑闪避，S 或下滑下蹲，方向键也可用。H 隐藏或显示提示。结算后点击或空格重新开始。

音轨和音效来自本机 BeatBoxing 项目，画面由 Godot 程序绘制。当前提示文字为英文。节拍条由右向左移动，音符到达白圈时操作。L/R/D 分别表示向左、向右、向下躲避，+ 表示任意拳，* 表示可出拳打断下一击，点号休息。非判定时输入仍有视听反馈。连续三个进攻拍按 J K J 触发两拍上勾拳。

## 开发

在 AGE 根目录使用 PowerShell。命令失败返回非零退出码。CLI 默认游戏为 beat-boxing。

~~~powershell
.\age.cmd create my-ring
.\age.cmd inspect my-ring
.\age.cmd validate my-ring
.\age.cmd replay my-ring
.\age.cmd test my-ring --visible
.\age.cmd capture my-ring --ms 5170
.\age.cmd play my-ring
.\age.cmd build my-ring
.\age.cmd play build/my-ring.age
python tests/test_age.py -v
~~~

create 从 framework/template、framework/flight、framework/arena 或 framework/grid 初始化游戏目录。编辑 games/my-ring/game.json 和 replay.json，协议见 framework/package.schema.json。拳击谱面每个字符 500 ms，首字符为第 0 拍。回放时间单位为毫秒，输入 L/R 表示左右拳，left/right/down 表示躲避。默认完美、优秀窗口分别为 ±50、±100 ms，普通攻击和闪避窗口分别为 ±150、±225 ms。拳伤为基础值加评级 1 至 3，再加对应技能奖励。时间到时按剩余生命比例判胜。

build 生成依赖本宿主的 .age 数据包。capture 将指定回放时间的 PNG 输出到 build。拳击回放覆盖开局 7.1 秒，飞行回放覆盖 6.1 秒。Godot 编辑器直接运行默认加载仓库内拳击样例，创作流程使用 CLI 以确保校验。当前不支持执行外部脚本、导入任意场景或导出独立 APK。更多边界见 docs/architecture.md。
