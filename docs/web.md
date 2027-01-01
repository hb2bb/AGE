# AGE Web Studio

## 如何打开

在 Windows 完整解压后双击 Web.cmd，macOS 使用 Web.command。启动器会在本机 127.0.0.1 的 8731 端口运行服务并打开浏览器。使用期间保留终端窗口。按 Ctrl + C 停止本次启动的服务。已启动时可直接打开 http://127.0.0.1:8731/ 。

源码开发者也可以在 AGE 目录运行 `python agent/webstudio.py --no-open --port 8731`。使用已配置的 Godot、Python 和 QuickJS 环境。发行包已包含浏览器虚拟机，使用时无需 Node.js 或前端开发服务器。

## AI 设置

在对话框下方点击「AI 设置」。桌面版通过浏览器打开同一份本机设置，保存后切回桌面即可。工作台默认使用原有 Codex CLI。在同一台电脑上，同一系统用户的各个 AGE 工作区共用选择。切换服务后请刷新其他已打开的网页。

- **Codex 本机登录**沿用 CLI 已有账号。用 ChatGPT 登录后可以点击「查询额度」，读取 [Codex 主额度周期](https://developers.openai.com/codex/app-server/) 的剩余比例。保留订阅额度默认 0，表示不检查。填写 1 到 100 的整数后，每次讨论、生成、修复发起新的 Codex CLI 调用前都会查询。任一周期剩余比例小于或等于该值，或查询失败，AGE 会停止本次调用。比如填 30，表示剩余 30% 时暂停。单次调用可能包含多轮推理，已开始的任务、其他应用或并发请求仍可消耗额度。此设置只约束 AGE，无法锁定账户余额。
- **OpenAI API 直连**使用 GPT-6.3 Astra 的 Responses API，推理强度为中等，适用于[已领取订阅赠额的组织](https://help.openai.com/en/articles/20001626-api-credits-benefit-for-eligible-chatgpt-subscriptions)。密钥需要 Responses 写入权限。在 Windows 的密码框填写，或为服务设置 `OPENAI_API_KEY`。保存的密钥与 CLI 分开，不自动切换。成功任务的美元估算按[标准文本费率](https://developers.openai.com/api/docs/models/gpt-6.3-astra)分别计算普通输入、读取缓存、写入缓存和输出。失败或中断的任务也可能计费，最终以 API 账单为准。赠额耗尽后受 API 账户计费设置约束。
- **Codex API Key**使用 [OpenAI 平台密钥](https://platform.openai.com/api-keys)。两种 Codex 模式都需要安装 CLI。模型 ID 留空沿用 CLI 默认值，也可填写 API 项目可用的 Codex 模型。只有本次 CLI 进程接收密钥，使用临时登录目录，不改变本机登录。[API 用量与 ChatGPT 订阅分开计费](https://developers.openai.com/codex/auth/)。要单独统计 AGE 用量，可以为 AGE 建立独立的 API 项目。支持环境变量 `CODEX_API_KEY`，其次是 `OPENAI_API_KEY`。
- **DeepSeek API**使用 [DeepSeek 开放平台](https://platform.deepseek.com/) 的密钥或 `DEEPSEEK_API_KEY`。初次配置默认用 Flash 讨论、V4 Pro 编程。成功请求汇总 token，费用按接入时的[官方空闲及高峰价格](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)估算，包含返回用量的修复轮次。

Windows 在密码框粘贴密钥，已有密钥可留空复用。各模式的密钥分开保存，由当前用户的 DPAPI 加密后写入 `%LOCALAPPDATA%\AGE\ai.json`，优先于环境变量。macOS 和 Linux 通过环境变量提供密钥，偏好写入 `~/.config/age-studio/ai.json`。修改环境变量后需从同一环境重启服务和桌面工作台。

「测试连接」仅发送简短测试请求，不附带项目。测试和未完成任务也可能计费，实际以服务商账单为准。「保存设置」后生效，出错不会自动换用其他服务。「移除密钥」只清除所选服务在 AGE 保存的副本，若它正在使用则切回 Codex 本机登录。此操作不会撤销平台密钥或删除外部环境变量。请勿把密钥发到对话框或加入项目。

## 制作一个游戏

1. 点击右上角「新建游戏」。在右侧描述你想要的玩法、画面、声音。讨论模式只整理创意。「创意方案」可以查看最新决定。Enter 发送，Shift + Enter 换行。
2. 点击「生成游戏」或发送“开始制作”。也可以把输入框左下角的「讨论」切换为「开发」，直接发送完整需求。生成会按需多轮调用所选模型，自动检查代码、资源和回放。
3. 点击左侧画面或按游戏按键开始。试玩支持鼠标、触屏、键盘和声音。选择「回放」查看预设操作，切回「试玩」可重新开局。切换标签页后游戏会暂停。
4. 继续在开发模式提出修改，或切回讨论后选择「按方案修改」。通过验证的游戏先进入草稿，确认后点击「保存游戏」。修改已保存的游戏时会保留上一个版本。
5. 「我的游戏」与桌面版共用 Agent 游戏、草稿、创意和历史版本。打开右上角的更多菜单，选择「无渲染试玩」快速评估玩法，或用「画面抽查」对照绘图前后的模拟结果。评估独立运行，后续修改会附带本轮评估结果。旧版模板游戏仍用桌面工作台打开。

## 分享

在对话面板的「…」中选择「导出网页游戏」。下载的单个 HTML 包含当前作品的游戏代码、媒体数据、浏览器播放器和相应许可。可以离线打开游玩，不包含创作对话、历史、账号和工作台。文件包含可读的游戏代码，请确认可以分享。移动端请使用支持 WebAssembly 和 Web Worker 的浏览器，聊天软件内置预览器可能无法运行脚本。

## 使用范围

创作服务仅监听本机，面向单个创作者。局域网或公网用户无法通过此地址连接。不要通过端口映射或代理公开拥有本机文件与 Codex 权限的创作服务。本版本没有提供多人账户、在线托管或跨设备同步。

发送讨论或开发请求需要配置 DeepSeek API、OpenAI API 直连、Codex API Key 或登录 Codex CLI。提交的资料会包含需求、近期对话、当前方案，讨论现有作品会提供标题、操作和配置。开发时还会提交项目代码、记忆、测试数据和状态摘要。仅在本机试玩、回放、验证、管理项目或导出文件不调用模型。

## 开发与测试

浏览器和桌面共用 agent/js_worker.py 中的模拟与绘制协议。web/vm.js 用 QuickJS WebAssembly 创建两个独立上下文，游戏脚本只接触序列化数据和宿主绘图接口。页面根据指令绘制 Canvas 并用 Web Audio 播放音效。浏览器构建脚本依赖的确切版本在 web/package-lock.json 中，第三方许可见 web/static/license.txt。

修改虚拟机时在 web 目录运行 `npm ci` 和 `npm run build`。回到根目录运行 `python -m unittest tests.test_webstudio`。浏览器验收需要设置 AGE_BROWSER 为 Chrome 或兼容 Chromium 的可执行文件绝对路径，运行 `python tools/test_web.py`。测试使用独立临时项目和本地模拟回复。
