# AGE 共享工作台部署交接

交付目标是一个专用 HTTPS 域名、一套持久化数据和一个管理员账号。所有人通过该域名登录，用户电脑无需安装 AGE。请把域名交给项目负责人，管理员的初始凭据通过独立安全渠道交付。请勿将密钥、数据库或代理配置发到聊天或代码仓库。

## 运行条件

以下示例适合 Linux 单机、小范围邀请使用，假设已具备专用域名及 HTTPS 证书，安装 Python 3.12、venv、Godot 4.8 标准版、systemd、Nginx、htpasswd 和 unzip。Godot 可执行文件路径示例为 /usr/local/bin/godot。需要能访问模型服务。话题审核使用 OpenAI GPT-6 Luna（`gpt-6-luna`）。选择 OpenAI 创作时，仅需一个有权调用 Luna 和创作模型的 `OPENAI_API_KEY`。选择 DeepSeek 创作时还要设置 `DEEPSEEK_API_KEY`。用专用密钥，事先设置供应商预算及网关限流。部署包附带 9 款「AGE 精选」只读游戏，供新站点直接试玩。新发布的游戏排在精选之前。示例不会写入个人项目或生成历史。包内不含运行时、API 密钥、私有草稿或用户记录。

## 首次安装

以下命令在服务器上用 root 执行。假设 Nginx 工作进程的组为 www-data，请按实际调整。安装目录与数据目录分开。每个数据目录只启动一个服务进程。

```sh
useradd --system --user-group --home-dir /var/lib/age --shell /usr/sbin/nologin age-studio
install -d -m 0755 /opt/age
install -d -m 0700 -o age-studio -g age-studio /var/lib/age
install -d -m 0750 -g www-data /etc/age
unzip AGE-Server.zip -d /opt/age
cd /opt/age
python3.12 -m venv /opt/age/venv
touch venv/.gdignore
venv/bin/python -m pip install -r requirements.txt
venv/bin/python -I -c 'import jsonschema, quickjs'
/usr/local/bin/godot --headless --path /opt/age --import
test -d /opt/age/.godot/imported
chmod -R a+rX /opt/age
```

把下一条命令的域名替换为浏览器实际访问的 HTTPS 地址，末尾不带斜杠。首次配置工具会交互读取密钥，生成随机代理凭据并写入 /etc/age/server.env 和 /etc/age/proxy-secret.conf。下方示例使用 OpenAI 创作和审核。需要 DeepSeek 创作时改用 `--provider deepseek`，这也是省略参数时的默认创作服务。自定义 Godot 路径可加 `--godot /绝对路径`，同时调整上面的导入命令。

```sh
python3.12 deploy/configure.py https://games.example.com --admin operator --provider openai
umask 027
htpasswd -Bc /etc/age/users operator
htpasswd -B /etc/age/users alice
htpasswd -B /etc/age/users bob
chgrp www-data /etc/age/users
chmod 0640 /etc/age/users
install -m 0644 deploy/age.service /etc/systemd/system/age.service
systemctl daemon-reload
systemctl enable --now age
systemctl status age
```

每人一个账号。仅新建密码文件时使用 -c，后续添加账号或改密码使用 `htpasswd -B /etc/age/users 用户名`。账号只能包含英文字母、数字、下划线、短横线和点，最长 48 字符，区分大小写。禁止将旧账号名分配给新用户。首次启动已预留 operator 管理员，服务拒绝使用其他管理员接管同一目录。从旧版升级时，先检查 `/etc/age/server.env` 中的 `OPENAI_API_KEY` 是否有 Luna 的 Responses 调用权限。保留原有 `AGE_PROVIDER` 可继续使用现有创作服务。只有 `AGE_PROVIDER=deepseek` 时才需要 DeepSeek 密钥。更新部署包和环境文件后用 `systemctl restart age` 重启。

## 连接现有网关

在该域名专属的 HTTPS server 块中引入以下配置。保证没有其他 location 绕过认证或转发到其他后端，HTTP 仅转 HTTPS。检查 `nginx -t` 后运行 `systemctl reload nginx`。

```nginx
include /opt/age/deploy/age-location.conf;
```

示例用 [Nginx 账号认证](https://nginx.org/en/docs/http/ngx_http_auth_basic_module.html) 和 [代理请求头](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_set_header)。若已有统一登录，可替换认证部分。代理必须逐请求验证身份，覆盖客户端传入的 X-AGE-User 和 X-AGE-Proxy，分别写入稳定的内部账号和本机代理凭据，转发真实 Host，保留浏览器 Origin，清除 Authorization 与 Cookie。代理和 AGE 在同一主机。禁止开放 8740、转发本机工作台、缓存接口、静态托管数据目录或记录请求正文和密钥。使用独立浏览器配置登录不同账号，避免共用已登录的浏览器。

## 上线验收

1. 未登录打开域名应要求登录。先用 alice 登录，确认首页列出可玩的精选游戏且没有管理入口。点击顶部「创作游戏」，发送一条游戏创意，再点击生成。审核与生成会实际使用模型额度。仅讨论、拒绝或失败均不会发布游戏。
2. 用另一个浏览器配置登录 bob。大厅打开时每 10 秒检查新作品，也可重新打开立即查看。确认能试玩 alice 的作品，不能编辑她的私有草稿、查看对话或生成历史。可玩版本包括运行代码和资源。
3. 用 operator 直接访问同域名的 `/admin`，点击「对话与代码」，按 alice 筛选，检查需求、回复和每轮源码。也可在后台「作品」列表点「查看记录」定位到具体版本。确保 alice、bob 访问 `/admin` 返回 403，大厅和创作界面均无管理按钮。代理应将 `/admin`、`/admin/` 下的资源与 `/api/admin` 转发到同一个受认证的服务。访问人数按登录账号去重，日期按服务器时区统计。拒绝和失败记录也在后台。
4. 等任务完成再重启 age，确认同一账号跨设备仍能继续创作，且大厅与档案保留。若启动失败，先查 `journalctl -u age -n 60`，不要外传包含敏感配置的日志。

## 运维与数据

- 单进程按顺序处理任务，每账号同时受理一项，最多 1 项执行和 23 项等待。等待中的创作请求已归档。重启后未完成的任务标为中断，需用户决定是否重试，不会自动重复扣费。
- /var/lib/age/games 保存已确认项目，/var/lib/age/state/.age-studio 保存私有工作区与 hall.sqlite3。数据库含账号映射、访问和制作记录、对话、源码、修改过程及可玩版本。默认长期保留，部署方应告知用户并制定保留及删除周期。限制服务器和备份访问，监控磁盘容量。停服后备份整个 /var/lib/age，另行保护 /etc/age 的认证配置。升级时替换应用文件并重做依赖安装与 Godot 导入，保留原数据、账号与配置。
- 只记录该共享服务受理的网页请求。旧本机工作台和其他服务器的数据不会自动合并。网页端不会向其他玩家提供对话存档，具有主机文件读取权限的运维人员也可能读取档案。
