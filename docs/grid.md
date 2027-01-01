# grid 运行器

使用 age.cmd create my-level --template grid 初始化，参照 games/moon-garden 和 games/rain-guard。只允许定义数据。modules 是能力清单，顺序不改变系统运行次序。age.cmd capabilities 中的 grid.modules 列出全部可选项。

|模块|配置和依赖|
|---|---|
|move|必选。movement 为 four 或 horizontal，按键或滑动一次走一格，不穿墙、不环绕|
|collision|必选。objects 中每种小写字母指定一个 icon、motion、effect 和正整数 value。接触后物件消失|
|goal|必选。duration 单位毫秒，score 目标必须提供 target，survive 目标禁止 target|
|health|配置 health 初始兼最大生命值时启用。damage 与 heal 需要此模块。无生命玩法在回放中返回 hp 1|
|score|有 score 碰撞效果时启用。获胜要求可用总分不低于 target，实际可达性由回放验证|
|patrol|任一物件的 motion 非 still 时启用。chase 按最短可行路径追击，fall、rise、left、right 沿指定方向移动，碰墙或越界移除|
|spawn|提供 spawners 时启用。每个生成器从 start 步开始，每 every 步按 cells 循环生成一个 token。静止和追击类新增物件总计最多 256 个|
|skill|提供 skill 时启用。pulse 清除曼哈顿距离不超过 power 的伤害物件，shield 抵挡 power 步时长内的伤害。cooldown 按步数换算，冷却中输入忽略|

board 固定 9 行，每行 7 格。@ 唯一出生点，# 是墙，点号表示空地。小写字母必须与 objects 对应。格号从左上角 0 到右下角 62，逐行递增。icon 可选 star、slime、heart、meteor。相同位置可放多个物件，按创建顺序结算。图标独立于效果。

tick 指每步毫秒数，范围 200 到 3000。移动无需等待下一步。迈到时间边界时先处理追击、生成、碰撞和终局，再处理同毫秒输入。护盾区间左闭右开。零生命优先判 KO，其次分数达标判 WIN，截止时生存判 WIN，分数不足判 TIME。

回放 inputs 是毫秒与动作组成的有序数组。同毫秒按输入顺序处理。动作可选 left、right、up、down、skill，受移动模式和技能配置限制。expect 断言 cell、hp、score、result，未结束用空字符串。完整通关路线见 tests/test_age.py。
