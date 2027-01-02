# Agent 自由开发协议 2

Studio.cmd 打开《潮灯守望》。点左上「新建游戏」，默认进入「创意 AI」，在右侧描述想法，按 Ctrl + Enter 讨论。

1. 左侧汇总核心体验、玩法、操作、进程、视觉与音效。可以换方向、纠正某条决定，也可以点「撤回上一轮」。未确定的内容可以交给 AI。讨论阶段只更新方案。
2. 点「生成游戏」或输入“开始制作”。若第一条需求已经完整，可直接在输入框写下要求，点左下角「生成游戏」。生成会带上未发送的补充，失败后可以修改并重试。
3. 测试通过后左侧自动切换到试玩。可在右侧继续调整，点击「保存游戏」才会写入 games。退出后可在「我的游戏」继续创意方案或恢复已通过验证的草稿。

打开已保存的 Agent 项目直接提修改要求会编辑该项目。复制从「复用当前」进入。

可在[AI 设置](web.md#ai-设置)选择 OpenAI API 或 DeepSeek 直连，或安装 Codex CLI 后使用本机登录或 OpenAI API Key。消息、近期对话、当前项目源码（含资源与测试）、状态摘要和必要的修复诊断会发送给模型。工作台会附带项目记忆和本次试玩评估。草稿在 .age-studio/drafts，兼容 build/agent-drafts。备份在 build/history/<id>，记忆和版本保存在 .age-studio。个人记录不进入发行包。建立草稿不会改 games。模型未接入时仍可直接编写项目、运行测试和试玩。只有显式选择「离线示例」才会用旧设计器从现有类型中选玩法。

## 1.0 开发工具

工作台分两阶段生成，先提交玩法和可验证的回放，再依据事件和状态制作画面与资源。首次返回完整项目时直接验证。可在 simulation/、view/、art/、test/ 下分别添加最多 24 个 JS 文件。模块名由小写字母开头，仅使用小写字母、数字或下划线，最多 32 字符。每组按模块名排序，在对应入口前运行。提交时使用 modules 对象，局部编辑可指定 simulation/deploy 这样的字段。

- AGE.hit(a,b) 使用中心点和宽高判断矩形相交。AGE.beat(ms,bpm) 返回拍数。AGE.ease(t) 在 0 到 1 间平滑过渡。
- 资源脚本使用 AGE.sheet(w,h,colors,n,frameMs,(p,i)=>{...}) 返回精灵，可用 p.dot(x,y,c)、p.box(x,y,w,h,c)、p.disk(x,y,r,c)，c 为颜色索引或透明点号。AGE.fx(ms,fromHz,toHz,noise) 返回带衰减的扫频音效，noise 为 0 到 1。
- 测试组可定义 play(s,ms,config)，每 250 ms 按快照返回单个合法动作或空字符串。模拟和玩家包不加载测试组。[主动试玩示例](../games/tide-watch/test/pilot.js)。
- 命令行使用 `age.cmd share tide-watch` 输出当前平台独立游戏和源码包。

## 无渲染试玩

分阶段创作时，先对首轮玩法做无渲染试玩。在回放指定的 until 时刻或提前结束时核对 expect。服务端会自动定位脚本语法错误，将模块名、行列号和附近代码交给模型修复。通过后，美术和音效阶段能读到试玩报告及触发过的事件。完整项目仍需通过资源编译、回放、绘图检查，保存时再次验证。

- `age.cmd playtest tide-watch` 在独立进程中跑标准、慢速、快速、放置，若有 test 组还会启动主动试玩。各组最多模拟 60 到 180 秒，游戏结束即停止。报告包含输入数、前 16 种事件的次数、结局、部分指标、回放断言差异和耗时。frames 为 0，sounds 为 null。
- `age.cmd playtest tide-watch --visible` 对另一份独立模拟送入完全相同的操作，每次推进比较状态、时间和事件。在开始、每两秒及结束时抽查绘图指令，估算文字范围，统计匹配的音效事件。此模式不播放音频。想核对实际渲染结果时使用 `age.cmd test tide-watch --visible` 和 `age.cmd capture tide-watch --ms 15500`。
- 上述两种评估用于协议 2 项目。工作台的游戏预览和后台评估各自独立。已有游戏不会因为评估改变存档或源码。

### 外部 AI 逐步操作

在仓库根目录启动 `age.cmd simulate beat-boxing`。跨平台可用 `python agent/age.py simulate tide-watch`。支持两种协议的游戏 ID 和已编译 .age 路径。每行读写一条 JSON，启动立即输出初始快照。下例在拳击游戏中闪避三次，再重开并退出。

```jsonl
{"op":"info"}
{"ms":1000,"action":"left"}
{"ms":2000,"action":"right"}
{"ms":3000,"action":"down"}
{"ms":3150}
{"op":"reset"}
{"op":"close"}
```

- info 返回项目类型和配置，旧 ECS 返回允许的动作规则，Agent 项目返回操作说明。例如在《潮灯守望》里可以输入 `{"ms":250,"action":"press:200:600"}`。
- ms 是绝对毫秒，允许同一时刻连续输入，省略 action 即只推进模拟。协议 2 单局最多 180000 ms，旧 ECS 最多 1024000 ms，每次重开后最多提交 20000 步。无效请求返回 error，不推进模拟。
- 每步返回 time、state 和自上次响应以来的 events。旧 ECS 另有顶层 entities 组件快照。Agent 项目按自身设计在 state 中组织数据。state.result 非空时本局冻结，继续请求不会重复发送事件。reset 重建初始状态，close 或关闭输入流退出。
- 仅接受时间和游戏动作。控制器无法写回状态、调用绘图或加载脚本。协议 2 通过本地 QuickJS 子进程模拟，旧 ECS 使用 Godot 的无窗口模式。试玩不会自动调用在线模型。

## 从空目录开发

每款游戏在 games/<id>/ 有五份必需文件，新游戏另外交付独立封面。项目名由小写英文开头，最多 40 个小写字母、数字或连字符。新玩法不需要向宿主登记名称、事件或组件。单个项目序列化后限制 380 KB。

| 文件 | 数据与职责 |
|---|---|
| game.json | id、title、controls、palette（三个 #RRGGBB）、config（任意 JSON 对象）。宿主标识固定 template=agent、protocol=2、scene=canvas |
| simulation.js | init(config) 返回状态对象。input(s,e) 和 update(s,dt) 可修改它。随机数用 random()，起始种子由 config.seed 指定。s.result 非空字符串结束游戏。可用 s.entities 列表和 id、x、y 接入检查器 |
| view.js | draw(s,ms,config) 按快照绘制游戏、动画、UI、教程、结算。表现不能反写模拟。第一帧时间为零，首次输入同时开局 |
| assets.js | assets(config) 创建该游戏的 sprites 与 sounds。可用算法生成帧、采样音效或直接写像素行 |
| cover.js | `cover(config)` 绘制本游戏专属的 512×288 横版大厅封面，最多 16000 字符。旧项目可缺省 |
| tests/replay.json | until 为 1 至 180000 的毫秒数。inputs 按时间排列，最多 4096 项，如 [[0,"press:70:180"],[20,"release:70:180"]]。expect 至少一项可核对的顶层标量，须从设计推导。可以是局部操作验证，也可以是终局 |

封面与 view 使用相同的绘图指令和项目精灵。画满背景，突出标志性角色和玩法，右下角避开播放按钮。可参考[星河糖坊](../games/star-candy/cover.js)。封面只接收 config，不能引用游戏状态、时间或其他脚本的函数。平台在表现阶段请求 cover，生成时若缺失或验证失败，仅补做一次封面，可能增加一次模型请求。补做失败或旧作品没有封面时，平台从回放中选取画面。大厅只接收验证过的绘图指令与引用的精灵，按发布版本缓存，不计入试玩。

所有脚本各用独立 QuickJS 上下文，使用同步 JavaScript 函数。封面 W=512、H=288，其余 W=540、H=960，提供 clamp(x,min,max)、lerp(a,b,t)、random()。没有 Godot、Python、DOM、文件、网络接口或模块加载器。资源和绘制由宿主检查后消费。执行预算为每个上下文 32 MiB、一般调用 80 ms、素材调用 900 ms，面向受信任的本地开发。进程和解释器边界不能代替操作系统沙箱。不要直接运行来历不明的工程或开放公共上传服务。

## 编程接口

- 模拟每秒 60 步，dt 为秒。每次处理输入前先推进到对应时间。e 包括 type、ms、raw，键盘 down / up 带小写 key，指针 press / drag / release 带 x、y。右侧输入框获取焦点时先按 Esc。按键测试使用 down:space、up:a 等。工作台保留 Esc 退出试玩。
- emit(kind,data={}) 产生独立事件记录，自动播放 sounds 中同名音效，data.pitch 可调速。每次调用最多产生 256 个事件，单局最多 30000 条。状态和当次事件序列化后应小于 240 KB。
- 每帧最多 2500 个绘图命令。颜色用 #RRGGBB 或 #RRGGBBAA。rect(x,y,w,h,color,radius=0) 用左上角，circle(x,y,r,color) 用中心。另有 line(x1,y1,x2,y2,color,width=2)、poly([x1,y1,x2,y2,x3,y3,...],color)、text(str,centerX,baselineY,size,color) 和 sprite(key,x,y,width,angle=0,flip=false,alpha=1,frame=-1)。精灵以中心定位，角度用弧度，负帧号按时间播放。
- 资源名和事件名匹配 [a-z][a-z0-9_]{0,22}，排除系统设备名。每类最多 64 个，编译后共 395 KB 以内。精灵值为 {colors:["#FFFFFF"],frameMs:90,frames:[["0.",".0"],[".0","0."]]}。每组 1 至 32 帧，一帧最长宽高各 96，帧间隔 25 至 5000 毫秒。点为透明，0123456789abcdef 对应调色板。总面积上限 18 万像素。
- 音效可用 pcm(180,(t,u,i)=>Math.sin(3500*t)*(1-u))。时间 t 为秒，u 为进度，i 为样本编号，返回 -1 到 1，10 至 2000 毫秒，单声道 24 kHz。也可用 {wave:"thump",start:280,end:55,ms:210,gain:85}。wave 可用 thump、triangle、chime、noise、sine，频率 30 至 8000 Hz，时长 35 至 1500 毫秒，音量 1 至 95。
- 「美术与音效」可看动画，点 ♫ 试听。export-media 输出各组 PNG 横向图集、WAV 和 media.json。实时矢量画面用 capture 保存指定时刻的画面。

## 修改与重试

修改现有脚本可返回局部替换。例如 `{"edits":[{"field":"view","find":"#123456","replace":"#abcdef"}]}`。只能替换 simulation、view 和 art 字符串中的唯一原文。每项按顺序匹配，整组校验通过才会更新草稿。同一字段不能在一次修改中同时整段提交和局部替换。

工作台显示当前阶段和等待时间。单次代码生成最长等待 600 秒。玩法和画面分别有一次常规修复机会。遇到连续语法错误时可继续修复，整个任务合计最多请求三次代码修复，仍受原有总时限约束。模型调用可能产生额外费用。修复后重新验证，全部通过才写入草稿。网页创作者只看到制作进度或简短的失败提示。管理员可在创作记录中查看失败诊断和每轮代码。生成超时、连接失败或本地进程超时会停止本轮，不再把执行命令传入修复请求。失败后可在原草稿中重试，新输入不会被覆盖。

## 调试与交付

```powershell
.\age.cmd invent echo-port --idea "开发一个声波探路游戏，点按发送波纹，撞到暗礁会回响" --idea "加海雾与声波扩散动画" --save
.\age.cmd check
.\age.cmd lint tide-watch
.\age.cmd plan tide-watch
.\age.cmd test tide-watch --visible
.\age.cmd capture tide-watch --ms 17500
.\age.cmd watch tide-watch
.\age.cmd export-media tide-watch
.\age.cmd build tide-watch
.\age.cmd play build/tide-watch.age
```

命令行 invent 会调用所选服务。指定多条 --idea 时先逐轮讨论，最后一条作为补充要求触发一次生成。使用 --save 才会写项目。生成时额外对比无输入回放，若最终状态和事件都相同，要求修复操作或测试。工作台的创作过程会验证资源、模拟、绘制命令和回放断言。出错后按上述规则自动修复。保存时再次验证，编辑期间源文件变化会阻止写入。通过自动检查仍需试玩确认节奏、难度、音量和画面。build 生成可供相同版本 AGE 加载的源码包。打包单个游戏时不含解释器和 Godot。

| 项目 | 可查看的自定义实现 |
|---|---|
| [潮灯守望](../games/tide-watch/simulation.js) | 五路放置、生产资源、攻击、减速、撤销返还、三波潮兽 |
| [赤砂擂台](../games/iron-dawn/view.js) | 肢体动作、预警、连击、升龙、格挡、顿帧和震动 |
| [云礁突围](../games/sky-reef/assets.js) | 飞船喷焰、子弹、波形音效、补给和关底散射 |
| [星河糖坊](../games/star-candy/simulation.js) | 交换回退、特殊糖、连锁、破冰、提示和无解重排 |
