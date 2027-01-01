# AGE Studio 0.12 使用手册

## 从左侧游戏开始

- Windows x64 下先解压整个包到可写目录，保留 .tools。首启会执行 Godot 素材导入。Studio.cmd 默认定位 《潮灯守望》的 15.5 秒处。
- 在左上角选择游戏。回放里可以拖进度条，方向键每次跳转 100 毫秒。空格暂停或继续。倍速按钮循环切换 1、2 和 0.5 倍。黄色刻度指输入时刻。回放静音，试玩才播放声音。
- 点击场景里的角色或投射物选择它并展开 ECS 检查器。滚轮浏览实体列表。检查器只读，显示组件、对局状态、最近十条事件与系统顺序。拳击的选框是示意锚点，其他模板根据位置、格号或航道定位。
- 实时试玩会新开一局。点击游戏或按空格开始。输入框有焦点时游戏不会接收键盘按键，按 Esc 取消输入焦点，再按 Esc 回到回放。切回回放会丢弃试玩进度。
- 美术与音效页读取当前项目生成的图集与音效。点击带 ♫ 的项目试听。修改对比页展示最近一次成功生成的对比图。没有对比记录时该页不可选。文件由其他工具修改后需重开工作台，持续编辑也可以用 watch。

## 右侧对话

新建默认使用 [创意 AI](agent.md)。讨论时只发送创意、方案和最近对话，左侧显示方案。点「生成游戏」或发送“开始制作”后，独立 JS 进程执行生成内容。继续修改时会发送项目代码、资源源码、状态摘要、回放与最近对话。左侧可试玩，右侧可继续提出修改。确认保存后写入，历史目录保留原项目。

## 旧版项目对话

本地工具可分析四组输入，预览另一套配色，或展示当前状态，不发网络请求。示例问题只填入输入框。点击发送或 Ctrl + Enter 调用 Codex CLI，使用本机登录账号及其额度，要求网络可用。可用 codex login status 查看状态。未自动找到程序时请用 AGE_CODEX 指定 codex.exe 绝对路径。发行包不含该程序或账号。

消息将附带当前 game.json、部件库、状态快照（最多 20 个实体、最近 10 条事件）和最近 8 条对话。不会附带屏幕截图或其他游戏源码。临时通信文件位于 build/dialogs，正常完成会清除。游戏切换或关闭工作台时不保留界面聊天历史。不要提交敏感信息。外部服务的记录遵循所用账号和服务设置。

AI 可解释规则和建议配置修改。它以只读模式在临时目录运行，返回文字和 JSON 合并补丁。宿主不执行回复中的代码。预览会渲染原版与候选版本的同一帧并校验整段已录制回放，可能短暂出现 Godot 窗口。左右图在左侧切换为并排模式，右侧显示候选补丁。若变更确实需要新的预期值，先按设计独立核算并更新 replay.json，工具不会自行放宽断言。

点击应用会重新校验，检测源配置和加载的部件是否变化。成功后重载当前关卡。写回前的 game.json 副本在 build/history/<id>/。若需回退，关闭预览，将对应副本复制回 games/<id>/game.json，然后运行 validate 和 test。点击放弃不写源文件。工作台还能新建游戏和提交受限规则，签名、行为与多文件回滚方式见 [gameplay.md](gameplay.md)。

## Agent SDK

在 AGE 根目录使用 Python 3.12。便携版可执行 .tools\runtime\python.exe。示例创建新游戏时已有同名目录会被拒绝。

~~~python
from agent.sdk import Game

demo = Game.create("garden-demo", template="grid")
print(demo.inspect()["game"]["modules"])
print(demo.run("sample", 600)["entities"])
patch = {"palette": ["#57DFBB", "#F15483", "#FFDC72"]}
print(demo.edit(patch, ms=1600))  # 默认预览
# 确认后保存
demo.edit(patch, ms=1600, save=True)
demo.run("play")
~~~

已有游戏使用 Game("ember-patrol")。run 支持 replay、sample、plan、capture、play、analyze、review 和 build。edit 只修改 game.json，按 JSON Merge Patch 合并，数组整体替换，null 删除字段。游戏 ID 不允许修改。命令行等价操作如下，changes 文件应放在游戏目录外。

~~~powershell
.\age.cmd edit ember-patrol --changes .\docs\palette.json --ms 12600
.\age.cmd edit ember-patrol --changes .\docs\palette.json --ms 12600 --save
~~~

PNG 比较逐像素检查 RGBA 数值，不评价美术质量。保存以源码检查及已有回放断言为门槛，不能证明所有关卡路径都可玩。build 目录仅供本地使用，包含项目快照、对比报告和历史副本。请勿直接公开该目录。
