# AGE 0.6 创作与验收

## 引用部件

在 game.json 里加入 loadout。保持同一数值只有一个来源。age.cmd parts 列出部件，capabilities 列出模板支持的槽位。可使用命名部件或等价的内联 JSON 对象。源文件先展开，再按 framework/package.schema.json 校验。inspect 返回展开结果，build 将其固化到 .age 文件。动画和纹理仍然按 ID 引用宿主资源。

~~~json
{
  "loadout": {
    "hero": "scout",
    "ability": "overdrive",
    "weapon": "fan",
    "enemies": [
      "runner",
      "crawler",
      "runner",
      "tank"
    ]
  }
}
~~~

- hero 定义 hp、可选 skin 和 animation。在 arena 保留 player.speed 并删除 player.hp，在 grid 删除 health 并保留 health 模块，在 lane-flight 删除 track.shields。引用 hero 的 skin 或 animation 时删除同名顶层字段。
- ability 使用 rules.md 的技能定义，替代顶层 logic。reward 在 arena 映射为 kill，在 grid 和 lane-flight 映射为 collect。格子原生的 pulse 或 shield 依然可以独立使用。
- weapon 仅适用于 arena，替代顶层 weapon。pellets 可取 1、3 或 5，与 spread 成对指定。spread 表示相邻弹道间隔角度。每枚投射物独立结算。
- enemies 仅适用于 arena。保留 enemy.interval 和 enemy.ports，删除 enemy.hp 与 enemy.speed。按数组循环生成 1 到 32 个条目的序列。每个定义包含 hp、speed、damage、color。敌人入场时记录变体编号，事件快照保留来源 ID 和编号。
- 动画需要基础 skin，按 move、cast、hurt、guard 或 arena 的 shot 选择已注册的字符帧皮肤。最近有效动作优先，随后是持续保护、移动、默认皮肤。PNG 角色或敌人的导入仍见 arena.md。拳击继续使用独立的判定和程序动画。

## 热加载

通过 age.cmd watch ember-patrol 启动。命令监听游戏的两份 JSON、部件库、字符帧和注册纹理，按文件时间戳检查更新。校验通过才原子替换临时预览文件。Godot 保留窗口和进程，更新标题里的版本号，回收音频、视图和旧世界。运行中的关卡从头开始，待机时保持待机。无效编辑只在终端报告并保留上一次有效预览。退出窗口结束监听。引擎脚本、协议与已打包文件不参与热加载。

## 验收

1. check 校验边界，plan 执行无画面回放，报告实际注册的系统顺序及回放末的实体和组件数量。组件数没有包含已经销毁的实体。
2. analyze 在相同截止时间下比较原回放、无操作、移除技能和所有输入推迟 150 毫秒四条路线。超出截止时间的输入舍弃。PARTIAL 表示回放没有覆盖结局。死亡事件记录受伤时刻，arena 附敌人快照信息。报告位于 build/<id>.analyze.json。
3. tune 只接受覆盖整局的 arena 回放。试算当前生成间隔及上下 40、80 毫秒，限制在协议范围。筛选原路线获胜且站立失败的候选，优先选择剩余生命接近初始一半、间隔变化较小的方案。无候选时返回 null。输出 build/<id>.tune.json，绝不自动修改原配置。
4. review 核对预期值并比较关键帧。以上均为确定性脚本回放，不能估计真人胜率。
