# 可组合事件规则

适用于 grid 和 lane-flight。运行 age.cmd capabilities 查询支持的事件、比较条件、操作和皮肤。在游戏目录内只编辑 game.json 及 replay.json，两个新字段 logic 和 skin 都可省略。现成示例见 games/fox-garden 和 games/nova-rush。将以下对象放在 game.json 的 logic 字段内。

~~~json
{
  "attributes": {
    "energy": 0
  },
  "rules": [
    {
      "on": "collect",
      "actions": [
        {
          "add": "energy",
          "value": 1
        }
      ]
    },
    {
      "on": "cast",
      "when": {
        "attribute": "energy",
        "op": "gte",
        "value": 2
      },
      "cooldown": 4000,
      "actions": [
        {
          "add": "energy",
          "value": -2
        },
        {
          "status": "guard",
          "ms": 1800
        },
        {
          "status": "double",
          "ms": 2600
        }
      ]
    }
  ]
}
~~~

attributes 可声明 1 到 8 个整数属性。名称以英文小写字母开头，可带数字或下划线，最长 12 字符。数值限制为 0 到 9999。界面只显示第一个属性和第一条施法规则的就绪状态。完整数值以回放为准。

rules 最多 16 条。每条按 on 匹配 collect、move、hurt、block 或 cast。when 可省略，比较属性时用 eq、gte 或 lte。cooldown 按规则独立计算，单位毫秒。动作最多 5 个，按声明顺序执行。

|动作|作用|
|---|---|
|add 与 value|给已声明属性增加有符号整数，自动限制范围。消耗前需用条件检查余额|
|status 与 ms|guard 阻挡伤害，double 翻倍基础收集分。重复施加取较晚的到期时间|
|bonus|直接加分，不受 double 影响|

技能通过 K、点按能量栏或回放动作 cast 触发。护盾命中发出 block，受伤发出 hurt。飞行跨多行回放时按实际到达时间判定效果。状态到期当毫秒已失效。不得提供外部代码或任意文件路径。规则只响应原始事件，动作不会递归产生新事件。规则可影响得分上限，静态检查不能证明关卡一定可通关。

skin 选择 framework/sprites.json 中已注册的帧动画。引擎维护者新增资源时使用等尺寸、最大 12 × 12 的字符帧，1 到 32 帧，frameMs 范围 30 到 5000 毫秒。点为透明，w 和 i 对应白色与深色，a、r、y 依次取游戏的三种配色。游戏作者仅引用资源名。省略 skin 时保留原始角色。

## 自动试玩

replay.json 的 expect 可附带 attributes，需包含全部声明的属性。age.cmd review 游戏名 根据回放选最多五个时刻，优先捕获前四次技能、碰撞等关键事件后 100 ms 和回放结束帧。每个时刻独立执行可见与无画面回放，核对返回数据。结束时另外检查 expect。结果写入 build/<id>.review.json，含截图路径、事件、规则索引、属性快照及差异。判定不一致时返回非零退出码。校验或 Godot 执行失败则直接返回错误。该命令不会自动判断美术质量、声音响度或未覆盖路线。
