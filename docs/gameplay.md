# AGE 0.10 游戏规则代码规范

除下方固定签名的普通函数外，还可以编写 [自定义 ECS 系统](systems.md)。系统声明使用 # @system，具备独立的阶段、读写集和组件状态。以下两参数限制仅适用于普通函数。

游戏目录中唯一允许的源码文件为 gameplay.gd。先查 age.cmd capabilities 的 gameplay.gd 项。可以修改配置解决的需求先改配置。数字规则需要条件、组合运算时，再写对应函数。缺少宿主接口时报告所需输入和输出，由引擎层单独扩展，不把新的 Godot 节点或系统藏进游戏文件。

## 权限和职责

- 输入层将键鼠或触摸转换为带时间戳的意图。模拟层拥有实体、组件、伤害、分数和事件。视图只读快照。普通规则函数只读自己的两个整数参数，返回一个整数，不持有世界或节点。
- 游戏作者只能修改本游戏的协议数据、允许的规则函数及相应输入测试。禁止为通过测试而修改引擎、检查器、其他游戏、共享模板或降低验收条件。预期值由设计推导，不能拿本次运行结果自动覆盖。
- 文件使用 UTF-8 无 BOM，最多 4096 字节。首行固定为 extends RefCounted。普通函数必须匹配下方签名，顺序不限，每个最多写一次。函数体仅允许一行以一个 Tab 缩进的 return 表达式。可在独立行以 # 写说明。
- 表达式最多 240 字符，语法树最多 64 节点。允许十进制整数 0 到 1000、形参、括号、加减乘、两个参数的 mini 和 maxi、带单一比较的条件表达式。中间整数绝对值不超过一百万。禁止其他调用、赋值、反射、循环、递归、时间、随机数、文件、网络及动态加载。
- 本地编译器只解析受限语法，检查所有分支的结构，对声明范围内全部参数组合计算返回值，发现错误会报告行号和反例。每个钩子被编译成有界整数表。运行时只读表，不加载投稿脚本。检查器不等同于通用 GDScript 沙箱。不要在受信任工程中直接运行外部投稿或给予投稿者宿主写权限。

## 已登记函数

| 玩法 | 签名 | 参数范围 | 返回值和生效点 |
| --- | --- | --- | --- |
| sling | static func impact(power: int, chain: int) -> int: | 0..5，0..8 | 0..12，撞击时的直接伤害，未定义时等于力度 |
| sling | static func bonus(chain: int, remaining: int) -> int: | 0..8，0..12 | 0..100，晶石破坏的基础 100 分以外的奖励 |
| rhythm-boxing | static func punch(grade: int, combo: int) -> int: | 0..3，0..3 | 0..20，命中附加伤害，反击的连段参数为 0 |
| grid、lane-flight、arena | static func reward(index: int, boost: int) -> int: | 0..32，0..1 | 0..20，在基础分和双倍加成后加分，序号从 1 开始，第 32 次以后按 32 处理 |

chain 为本局累计破坏数。impact 在当前击碎前读取，bonus 在击碎后读取。其余奖励函数缺省为 0。未写函数时保留宿主默认行为。

~~~gdscript
extends RefCounted

static func impact(power: int, chain: int) -> int:
	return power + mini(chain, 2)

static func bonus(chain: int, remaining: int) -> int:
	return chain * 5 + remaining * 2
~~~

例如 impact 返回 power + chain，在输入 5 和 8 时得到 13，会被拦截。用 mini(12, power + chain) 可明确上限。若关卡设计需要更高上限，应由引擎开发者评估。

## 开发和验收

~~~powershell
.\age.cmd capabilities
.\age.cmd design crystal-demo --idea "用弹弓击碎六颗晶石" --save
.\age.cmd lint crystal-demo
.\age.cmd validate crystal-demo
.\age.cmd check
.\age.cmd test crystal-demo --visible
.\age.cmd capture crystal-demo --ms 780
~~~

lint 输出每个函数覆盖的输入组合数。test 对含规则的项目比较直接回放和插入 16 ms 采样点后的报告，加 --visible 还会比较真实画面模式。SDK 和创作对话保存前复核预期。SDK 修改的旧文件在 build/history 中。首次新增代码的备份目录用 added.json 记录新增文件名。回滚时恢复原配置，并仅移除清单记录的新增文件。

AI 共创可以在 patch 中提交完整 script 字符串。游戏源目录由宿主拆分为 gameplay.gd。框架模板、草稿和 .age 可包含字符串，运行配置中只含派生 tables。禁止自行提交 tables。使用工作台的 AI 模式时，当前规则源码会与消息一并提交给 Codex。

## 弹射示例

《星锤裂晶》采用竖屏。向下拖动后松手发射，A / D 调节角度，W / S 调节力度，空格发射。回放输入 fire:-18:4 表示向左 18 度、力度 4。击破底座后上层晶石失去支撑并落地破碎。每个底座 4 点生命。当前仅模拟竖直叠放的晶塔，未实现任意刚体拼装。

本例三次发射，六次击碎。基础分 600，累计数量奖励 5 × (1+2+3+4+5+6) = 105，弹药奖励 2 × (4+4+3+3+2+2) = 36，共 741 分。引擎回归测试独立核对该值。
