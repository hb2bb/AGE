# AGE Studio 1.1.0 · macOS 测试版

## 安装

在苹果菜单的「关于本机」里查看芯片，选择对应的 ZIP 包。Apple 芯片使用 arm64 版，需要 macOS 13 或更高版本。Intel 处理器使用 x86_64 版，需要 macOS 11 或更高版本。

完整解压，把 AGE Studio.app 拖入「应用程序」，双击启动。首次需要准备工作目录并导入资源。已内置 Godot 4.8、Python 3.12、JavaScript 运行库和 15 款示例。无需另装 Godot 或 Python。Apple 芯片包使用 quickjs-ng 0.18.0.2，Intel 包使用 quickjs 1.19.4。

此测试版未使用 Apple Developer ID 签名、未公证。macOS 可能阻止打开。请核实下载来源和校验值，遵循 Apple 的说明 [在 Mac 上安全地打开 App](https://support.apple.com/zh-cn/102445)。不要关闭系统安全保护。若系统报告软件有害或文件损坏，请停止使用。

## 创作与试玩

- Web.command 启动本地浏览器工作台，支持讨论、生成、试玩及导出独立 HTML 游戏。使用时保持终端窗口打开。详见 docs/web.md。

- 「新建游戏 → 创意 AI」进入多轮讨论。按 ⌘ + Return 或点击发送。点「生成游戏」开始制作，试玩后确认保存。可用 Ctrl + Return。
- AI 对话可在已设置 DEEPSEEK_API_KEY 的终端启动工作台并选择 [DeepSeek](web.md#ai-设置)，或安装 Codex CLI 后使用本机登录或 Codex API Key（从设置了 CODEX_API_KEY 或 OPENAI_API_KEY 的终端启动）。工作台会搜索 PATH、Homebrew、用户本地命令目录及已安装的 Codex.app。可在终端使用 AGE_CODEX 指定可执行文件路径。讨论会提交创意、方案和近期对话，编辑时还会提交项目源码、状态、项目记忆与测试数据。不要提交敏感信息。
- 没有 Codex 也可以试玩、使用离线示例或直接开发。Arcade.command 打开大厅，Verify.command 对当前的 15 款示例运行回放验证。两个入口会在解压目录和 /Applications 查找应用。
- 项目目录在 ~/Library/Application Support/AGE Studio/games。Finder 按 ⇧⌘G，粘贴路径即可打开。更新应用不会覆盖同名游戏。备份请复制整个 games 目录。
- 「我的游戏」可继续讨论、恢复草稿和历史版本。创意、草稿、记忆和版本在 ~/Library/Application Support/AGE Studio/.age-studio 下，首次启动会尝试复制旧版草稿。
- 「分享游戏」在 ~/Library/Application Support/AGE Studio/exports 生成 .age 及同架构 macOS 播放包，完整解压后用 Play.command 打开。分享包未签名，需真机验证。
- 导入缓存与构建结果在 ~/Library/Application Support/AGE Studio/versions/<版本与内容编号>/ 下。启动日志为 ~/Library/Logs/AGE Studio/launch.log。
- 从 Windows 迁移时，先在 Mac 启动一次，再把 Windows games 下的自建游戏子目录复制到 Mac 项目目录。备份同名项目，重开应用。不要复制 Windows 运行库。

## 终端

```sh
AGE="/Applications/AGE Studio.app/Contents/MacOS/AGEStudio"
"$AGE" --verify
"$AGE" --cli test tide-watch --visible
"$AGE" --cli play iron-dawn
"$AGE" --cli export-media star-candy
```

## 源码构建

仓库内用 Python 3.12 运行 python tools/release_macos.py。构建机需要已初始化的项目依赖和 Zig 0.14.1。macOS 上也可以在仓库根目录创建 .tools/venv，安装 requirements.txt，设置 AGE_PYTHON 为该环境解释器的绝对路径，使用 .tools/venv/bin/python3 agent/age.py studio tide-watch 启动。通过 AGE_GODOT 指定 Godot 4.8 可执行文件。

跨平台打包使用 tools/macos/manifest.json 的摘要校验官方发行文件。每个版本在 release 下提供 ZIP 和 SHA256 校验文件。包内第三方许可在 Contents/Resources/licenses、python/lib/python3.12 及相关包的 dist-info 目录中。正式分发前仍需在对应 Mac 上验证启动、输入、音频、AI 对话、保存与重开，并完成签名、公证。
