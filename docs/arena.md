# 俯视生存射击

通过 age.cmd create my-arena --template arena 复制标准配置。通过 age.cmd generate my-level --seed 42 生成不同墙体和入口顺序。生成器最多尝试 16 张地图，检查全部空地连通，再用随模板提供的路线跑完整局，确认 WIN 且至少击杀一个敌人后才创建目录。命令不会覆盖已有游戏。种子复现依赖相同模板和 Python 随机算法版本。通关验证只覆盖这一条路线。

## 数值与输入

场地为 9 × 13 个 56 像素方块，编号 0 到 116，从左到右逐行递增。角色出生于 58。walls 是实心块编号，enemy.ports 必须位于边缘。角色和子弹使用连续坐标。按住方向键、WASD 或向任意方向拖动超过 12 像素时，按八方向移动，松开停止。回放可传 up、down、left、right、up-left、up-right、down-left、down-right、stop 和 cast。方向保持到下次改变。输入不覆盖已经完成的模拟步。

player 与 enemy 的 hp 为初始生命，speed 为像素每秒。enemy.interval 与 weapon.interval 为毫秒，到达时间向上对齐到 20 毫秒模拟步。weapon.damage 和 weapon.speed 在开火时复制给子弹。duration 为 20 的倍数。接触敌人消耗该敌人，受伤后有 650 毫秒保护。截止时生命大于零判 WIN。规则可订阅 kill、hurt、cast 和 block，共享属性与状态定义见 rules.md。默认规则每次击杀积一能量，三点开盾 2.8 秒，冷却 3.6 秒。

## 主机资源导入

~~~powershell
.\age.cmd import-sprite ranger --png D:\art\ranger.png
.\age.cmd import-sprite drone --png D:\art\drone-strip.png --frames 4 --frame-ms 100
.\age.cmd import-sprite crawler --png D:\art\a.png D:\art\b.png --frame-ms 140
.\age.cmd capabilities
~~~

支持单张 PNG、等宽横向图集或按参数顺序排列的等尺寸 PNG 序列。只读源文件，每帧不超过 256 × 256，至多 32 帧，归一化后含编码的注册文件不超过 512 KB。Godot 解码成功后在 framework/textures 中独占新建 ID.json。ID 最长 12 字符，以小写字母开头，后续可用小写字母、数字或下划线。游戏作者在 game.json 增加以下字段即可使用对应资源。

~~~json
"texture": {"hero":"ranger","enemy":"crawler"}
~~~

角色不能同时指定 skin 和 texture.hero。未指定的角色使用默认绘制。帧动画等比缩放至 44 像素内，切换帧不改碰撞或开火。资源由本地宿主提供，.age 包只携带 ID，跨机器部署要一并提供注册文件。当前 PNG 接口仅用于 arena 的玩家与敌人。

