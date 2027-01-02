# AGE 1.0 开发入口

工作台新建默认先讨论，讨论只更新解释性文字字段，禁止运行游戏代码。明确生成后才进入开发。

优先按 [Agent 自由开发协议](docs/agent.md) 创建游戏。游戏作者只能写自己项目的 game.json、simulation.js、view.js、assets.js、cover.js 和 tests/replay.json，或在 simulation、view、art、test 子目录编写符合协议的 JS 模块。自定义玩法、状态、关卡、原创美术、动画和音效都属于游戏。新游戏单独创作横版 cover.js，主题或角色变化时同步更新封面。无需增加模板或修改宿主。模拟是唯一权威，表现只能读快照，素材独立生成，预览与保存分开。禁止协议外脚本、宿主路径和外部调用。更新玩法时按设计推导回放预期。提交前运行 check、lint、validate、test --visible 和 capture 确认关键帧。

引擎开发先读 docs/architecture.md、docs/gameplay.md 和 docs/systems.md。同步更新检查与测试，包括 tests/test_agent_project.py、tests/test_gameplay.py、tests/test_systems.py、tests/studio.gd 和 tests/designer.gd。

## 旧版项目兼容规则

先读 docs/gameplay.md 和 docs/systems.md 了解规则权限与测试方法。引擎层的接口或编译器改动需同步维护 tests/test_gameplay.py 和 tests/test_systems.py。

新建游戏建议按 docs/creation.md 使用 design 创建，编辑 games/<id>/ 下的协议分组文件和 tests/replay.json。design.json 是初始设计记录，游戏实际运行以分组配置为准。经典双文件布局使用 .\age.cmd create <id> 创建，仅编辑 game.json 和 replay.json。按 framework/package.schema.json 选择能力。允许额外编写唯一的 gameplay.gd，必须遵守 docs/gameplay.md 和 capabilities 中的函数签名。自定义系统必须声明事件阶段和唯一输出，读集由形参确定，跨阶段状态使用 state_ 组件。禁止其他脚本、动态路径或额外文件。修改游戏时不得为绕过检查而改协议、引擎、测试或模板。回放期望值须由设计参数独立推导。

提交前执行 check、lint、validate、test --visible 和 capture，检查对应玩法关键帧。可用 capabilities 查询模板，创建飞行游戏追加 --template lane-flight。格子玩法追加 --template grid，按 docs/grid.md 组合能力并补充通关输入验证。需要新能力时先说明现有协议缺口。引擎开发按 docs/architecture.md 更新权威数据、系统、协议、模板和回归测试，保持无画面模拟独立。

涉及 grid 或 lane-flight 共享能力时参考 docs/rules.md。先查 capabilities，调整事件规则时用 review 检查属性、状态和关键帧。游戏包只引用已注册的皮肤。

arena 玩法见 docs/arena.md。通过 generate 创建已验证通关的随机布局。游戏包只能引用注册纹理，使用宿主 import-sprite 导入 PNG，不在游戏目录放图片或任意宿主脚本。

0.6 部件协议见 docs/workflow.md。游戏作者用 parts 和 capabilities 查看部件，使用 plan 检查实际系统，调整数值时结合 analyze 和 review。watch 在有效更新后重新开局。

工作台、对话与 SDK 参见 docs/studio.md。预览与保存必须分开。新增调试界面不得直接改 ECS 权威数据。涉及该路径运行 tests/test_sdk.py 和 tests/studio.gd。创作流程改动还应运行 tests/test_design.py 和 tests/designer.gd。
