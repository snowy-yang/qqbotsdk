# 更新日志

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/) 格式，
版本号遵循[语义化版本](https://semver.org/lang/zh-CN/)。

## [2.5.0] - 2026-11-29

对齐官方 2026-11-27 变更：群消息撤回现在能区分「已被其他成员撤回」与「已被本机器人撤回」。

### 新增

- **消息撤回错误码**（`qqbotsdk.errors.codes`）：`RECALL_PARAM_INVALID`(`40061001`)、`RECALL_MSG_ID_INVALID`(`40061002`)、`RECALL_NO_PERMISSION`(`40062003`)、`RECALL_TIME_LIMIT`(`40064004`)、`RECALL_BY_OTHER`(`40064009`)、`RECALL_BY_BOT`(`40064010`)、`RECALL_FAILED`(`50065001`)、`USER_OPENID_INVALID`(`306009`)
- **`ALREADY_RECALLED`**：`frozenset({40064009, 40064010})`。命中说明目标消息已经不在，撤回可以按幂等成功处理：

  ```python
  try:
      await recall_group_messages(group_openid, message_id)
  except QQBotAPIError as exc:
      if exc.err_code not in codes.ALREADY_RECALLED:
          raise
  ```

### 文档

- `docs/api/group.md` 的 `recall_group_messages` 补齐权限（管理员可撤回成员消息、成员只能撤回自己的）、10 QPS 限频、2 分钟时限与失败码表
- `docs/api/user.md` 的「发送与撤回」补单聊撤回的 `306009` / `40061002` / `40064004`，并注明 `40064009` / `40064010` 只在群聊撤回接口返回
- `docs/errors.md` 新增「消息撤回」小节

### 说明

- `40064009` / `40064010` 目前只出现在官方群聊撤回接口页，单聊撤回页（2026-07-22 版）仍是旧的四条错误码，所以别把这两个码当单聊契约

## [2.4.0] - 2026-11-21

### 修复

- **被动回复的锚点与官方事件清单对齐**：此前 `build_reply` 一律「信封 `payload.id` 优先」，于是连消息事件也用 `event_id` 回复、还同时带上只与 `msg_id` 配套的 `msg_seq`；而官方 `event_id` 只支持 `INTERACTION_CREATE` / `GROUP_ADD_ROBOT` / `GROUP_MSG_RECEIVE` / `C2C_MSG_RECEIVE` / `FRIEND_ADD`。现在按事件选锚点：消息事件（`GROUP_AT_MESSAGE_CREATE` / `GROUP_MESSAGE_CREATE` / `C2C_MESSAGE_CREATE`）取 `d.id` 作 `msg_id` 并自增 `msg_seq`，其余五个事件取信封 `id` 作 `event_id` 且不带 `msg_seq`
- **被动回复覆盖面补齐**：`ctx.reply` / `reply_markdown` / `reply_media` / `send_reply` / `build_reply` 现在对 8 个事件生效，新增进群欢迎（`GROUP_ADD_ROBOT`）、群消息接收（`GROUP_MSG_RECEIVE`）、单聊消息接收（`C2C_MSG_RECEIVE`）、加好友欢迎（`FRIEND_ADD`）与按钮回调（`INTERACTION_CREATE`，群聊 / 单聊按 `group_openid` / `user_openid` 落场景，频道互动仍返回 `None`）

### 新增

- 导出常量 `GROUP_EVENT_REPLY_EVENTS`、`C2C_EVENT_REPLY_EVENTS`、`INTERACTION_REPLY_EVENT`，与既有的 `GROUP_REPLY_EVENTS` / `C2C_REPLY_EVENTS` 一起构成可回复事件清单

### 迁移提示

- 本次把消息事件的锚点从 `event_id` 换成 `msg_id + msg_seq`。如果自己拼请求调过 `bot.next_msg_seq(payload.id)`（用信封 id 当锚点），计数键要改成事件体 `d.id`，否则 `ctx.reply` 与手工请求各排一套序号、撞上 `40054005`
- 依赖「非回复事件返回 `None`」来判分支的代码需要复查：`GROUP_ADD_ROBOT` 这类事件现在会真的发出去一条被动回复

### 文档

- `docs/api/user.md` 新增「从哪里拿 `user_openid`」：`member_openid` 与 `user_openid` 是两个不同标识，平台没有互转接口，群事件体里也没有 `user_openid`；列出 `C2C_MESSAGE_CREATE` / `FRIEND_ADD` / `union_openid` 三条正规途径
- `docs/api/group.md` 写明成员列表与成员详情接口**不返回** `avatar` / `member_nickname`（这两个字段只在事件里下发），`GroupMember` 相应不加字段
- `docs/app.md` 重写「reply 的锚点规则」，`docs/events.md` 新增「哪些事件可以被动回复」对照表

## [2.3.0] - 2026-11-21

对齐官方 2026-11-16 / 11-17 两批变更。

### 新增

- **`get_user_info()` 与 `UserInfo`**：`GET /v2/users/{user_openid}/info`。返回 `union_openid` / `username` / `avatar`（头像原图）/ `allow_proactive_msg`——最后一个能直接回答「能不能给这个人发主动消息」，此前只能靠试发。接口 10 QPS，与用户无好友关系时平台返回 `40184001`
- **群消息私聊回复**：群消息事件（`GROUP_AT_MESSAGE_CREATE` / `GROUP_MESSAGE_CREATE`）的 `d.id` 现在可以填进 `SendUserMessagesRequest.msg_id`，私聊回复该群消息的发送者。前置条件（好友关系、`user_openid` 必须是发送者）与配额规则（按群消息算 60 分钟 / 5 次，开发者是群主或管理员时 50 次，且与群内回复共用同一 `msg_id` 的上限）已写进字段描述与 `docs/api/user.md`
- **事件新字段**：`EventUser.avatar` 与 `EventUser.member_nickname`（消息事件自 2026-11-16 起下发发送者头像与群昵称，群昵称可能不同于 `username`）；新模型 `EventMentionUser`（`EventUser` 子类）带 `is_you`（是不是 @ 的机器人自己）与 `scope`（`all` / `single`），`GroupMessageEventBase.mentions` 相应用该类型
- **`union_group_openid`（群统一标识）**：`GroupMessageEventBase`、`GroupRobotOperationEvent`、`GroupMemberChangeEvent` 与 `GroupInfo` 都补了这个字段，跨应用关联同一群时可用它对齐
- **新错误码**：`MSG_NO_FRIENDSHIP`(`40054004`)、`MSG_FRIEND_VERIFY_FAILED`(`40054006`)、`MSG_USER_REJECTED`(`40054013`)、`MSG_TOO_LONG_OR_ABNORMAL`(`40054018`)、`MSG_INPUT_TYPE_INVALID`(`50059`)、`MSG_SUBSCRIBE_BUTTON_LIMIT`(`304062`)、`USER_NO_FRIENDSHIP`(`40184001`)

### 变更（平台规则调整，SDK 只同步文档）

- **群消息被动回复窗口 5 分钟 → 60 分钟**，回复次数 **5 → 50**（机器人开发者是该群群主 / 管理员时）。`Context.reply` / `Context.build_reply` 的 docstring、`MSG_PASSIVE_LIMIT` 与 `MSG_ID_EXPIRED_ALT` 的说明、`docs/app.md`、`docs/errors.md`、`docs/api/group.md` 全部同步。`msg_seq` 的自增逻辑不变

### 兼容性

- 新增字段全部可选，旧事件 / 旧响应解析结果不变；`mentions` 的元素类型是 `EventUser` 的子类，原有属性（`id`、`member_openid`、`member_role` 等）继续可用

### 测试

- 新增 `tests/test_new_apis_20261117.py`（9 例）：新接口路由与字段、全字段缺省、事件新字段、`mentions` 元素类型、`union_group_openid` 在四类模型上的落点、注册表解析不丢新字段、新错误码取值。265 passed

## [2.2.1] - 2026-11-06

### 修复

- **`QQBotSession.request()` 支持 `async with`**：2.2.0 把它写成 `async def`，返回的是协程而不是可重试上下文，`async with session.request(...)` 会抛 `TypeError: 'coroutine' object does not support the asynchronous context manager protocol`，与同一版本文档宣称的「与 `get`/`post` 完全同构」不符。现已改回普通 `def`，`async with` 与 `await` 两种写法都成立，与其余 verb 方法真正一致
- **启动日志写明订阅位来源**：`INTENTS` 环境变量对代码是静默覆盖，误设会让 `Bot()` 收窄订阅且不报错。现在 `Bot` 创建时打一条 info 日志（`订阅位 intents=<掩码> 来源=<显式入参|INTENTS 环境变量|默认值>`），排查「收不到某类事件」时先看这一行

## [2.2.0] - 2026-11-06

### 新增

- **被动回复补齐 Markdown / 富媒体 / 卡片**：`Context.reply_markdown()`、`Context.reply_media()`、`Context.send_reply()`、`Context.build_reply()`（`SceneApi` 同名转发）。此前 `ctx.reply()` 只支持纯文本，`SceneApi.send_*` 全是主动消息，中间那层是空的——发「带按钮的 Markdown 题面」只能绕开框架手拼 `SendGroupMessagesRequest`。现在四种内容共用同一套锚点与 `msg_seq` 逻辑
- **`msg_type` 自动推导与内容互斥校验**：`SendGroupMessagesRequest` / `SendUserMessagesRequest` 继承新的 `MessageSendRequestBase`，按填入的内容字段推导 `msg_type`（`content`→0、`markdown`→2、`input_notify`→6、`media`→7、`card`→8），并把 `markdown`/`media`/`card`/`input_notify` 四者互斥、`content` 与 `markdown` 互斥从 docstring 变成真校验。此前 `SendGroupMessagesRequest(markdown=...)` 的 `msg_type` 是 `None`，语义全靠平台默认推断
- **`qqbotsdk.errors.codes`**：业务错误码常量模块（`MSG_DEDUPLICATED`、`EVENT_NOT_REPLYABLE`、`MSG_ID_EXPIRED`、`APP_PRIVILEGE_NOT_PASS` 等），`errors` 由模块改为包。下游不用再写魔法数字
- **事件便捷属性**：`sender_openid`（`GroupMessageEventBase` / `C2CMessageCreateEvent`，自动在 `member_openid` / `user_openid` / `id` 之间回退）、`InteractionCreateEvent.button_data` / `.button_id` / `.clicker_openid`
- **`GROUP_BOT_INTENTS`**：只做群聊 / 单聊时的订阅位预设（`GROUP_AND_C2C_EVENT | INTERACTION`），不含任何频道位
- **`INTENTS` 环境变量恢复**：优先级 `Bot(intents=...)` > `INTENTS`（十进制或 `0x` 十六进制）> `DEFAULT_INTENTS`，运维可不发版收窄订阅。同时新增只读属性 `Bot.intents` 便于确认最终生效值
- **`Bot.dispatch()` 与 `qqbotsdk.testing`**：公开的「喂一帧」入口，配合 `make_payload` / `dispatch_frame` / `parse_frame`，单元测试不需要再造假网关或假 registrar；与 `api.core.use_session` 一起构成完整离网测试面
- **`docs/migration-2.0.md`**：0.x / 1.x → 2.x 逐条代码对照迁移指南，含自查清单

### 变更（行为）

- `QQBotSession.request()` 改为与 `get` / `post` 等完全同构，**同样走 429 重试**；此前它裸走 aiohttp，是唯一绕过重试的入口。返回值仍是未读取 body 的响应，建议用 `async with`
- `RenderData.label` 不再校验 `max_length=10`：超长 label 会被平台裁剪，SDK 拦下只会逼下游二选一（截断业务数据或放弃类型化 API）。热词 / 标题直接当按钮文案不再 `ValidationError`

### 修复

- 网关致命关闭码 4013 / 4014 的异常文案补充原因与处置建议（intents 未开通、去开放平台申请或改用 `GROUP_BOT_INTENTS`），不再只有「网关拒绝连接，不可重连」
- `README.md` 补充 pyright 报 `Import "qqbotsdk.app" could not be resolved` 的排查说明（venv 未配置，与安装无关）
- 修复 3.12 / 3.13 上 `SceneApi.build_reply` 的返回值注解直接引用 `TYPE_CHECKING` 名字导致的 `NameError`（3.14 起注解惰性求值，本地测不出来）。`Scene` / `PreparedReply` 抽到叶子模块 `qqbotsdk.app.types` 解开 `api` 与 `context` 的循环依赖，并新增 AST 静态守卫 `tests/test_annotations_resolvable.py`

### 构建与发布

- 三个发行包版本号统一由 2.1.0 升至 **2.2.0**，包间依赖约束同步收紧为 `>=2.2.0`
- 新增能力属 minor 变更，无破坏性 API 变更；两处行为变更为 `request()` 走 429 重试与 `RenderData.label` 放宽校验

## [2.1.0] - 2026-11-05

### 新增

- **`Intents.GROUP_MEMBER_EVENT` (1<<24)**：`GROUP_MEMBER_ADD` / `GROUP_MEMBER_REMOVE` / `GROUP_JOIN_REQUEST` 的订阅位。官方「事件订阅与通知」总表没有收录这一位（官方 botpy 至今也没有），此前只能 `Intents(1 << 24)` 手工构造，没有名字也没有类型保护。它不在 `DEFAULT_INTENTS` 里，需要时显式按位或
- **`Context.reply(..., keyboard=...)` / `SceneApi.reply(..., keyboard=...)`**：被动回复支持内嵌键盘，不必再绕开框架直连 `send_group_messages` 才能发带按钮的消息
- **`Context.reply(..., seq_key=...)` / `Bot.next_msg_seq(..., seq_key=...)`**：可以显式指定 msg_seq 计数用的键。自己拼请求直连发消息时先登记一次，之后的 `ctx.reply` 不会从 1 重来而撞 40054005
- **会话注入**：`qqbotsdk.api.core` 新增 `get_session()` / `set_session()` / `reset_session()` / `use_session()`，`qqbotsdk.app.bot` 新增 `reset_msg_seq_cache()`。单测里整体替换会话即可让业务模块与 `ctx.api` 都走假服务端，不再需要猴补模块属性，也不会误连真实域名

### 变更（行为）

- **`msg_seq` 计数改为按锚点全局共享**：原先计数存在 `Bot` 实例上，同进程内多个 `Bot` 实例（分片 / 多机器人代管同一批会话）命中同一锚点会各自从 1 开始，平台按 `msg_id + msg_seq` 去重直接返回 40054005。现在是模块级计数，`Bot` 实例不持有该状态
- **`qqbotsdk.api.core.session` 改为稳定转发代理**：`from ... import session` 的名字不再随注入变化，`async with session.get(...)` 等用法完全不变。注意代理只转发读取与调用，往 `session.xxx` 赋值不会写到真实会话上，改内部状态请用 `get_session()`

### 修复

- `docs/events.md` 把 `GROUP_MEMBER_ADD/REMOVE`、`GROUP_JOIN_REQUEST` 错归到 `GROUP_AND_C2C_EVENT (1<<25)` 名下，现已拆到 1<<24 一行
- `docs/app.md` 补充被动回复的平台上限（群聊 5 次、单聊 4 次）与 `keyboard` 用法
- `README.md` 新增「安装不完整怎么办」：`qqbotsdk` 是 PEP 420 隐式命名空间包，基座包缺 `.py` 时报的是 `No module named 'qqbotsdk.api.core'` 且 `pip check` 不报错，给出排查顺序与 `--no-cache-dir` 重装步骤

### 构建与发布

- 三个发行包版本号统一由 2.0.0 升至 **2.1.0**，包间依赖约束同步收紧为 `>=2.1.0`（`qqbotsdk-py` 依赖 `qqbotsdk-base-py`，`qqbotsdk-guild-py` 依赖 `qqbotsdk-base-py`，`[guild]` extra 依赖 `qqbotsdk-guild-py`）

## [2.0.0] - 2026-11-02

### 变更（破坏性）

- **拆分为 uv workspace 三发行包**：单一发行包拆为 `qqbotsdk-base-py`（基座：模型基类、共享消息模型、鉴权与 HTTP 会话、`qqbotsdk.ws` 网关客户端）、`qqbotsdk-py`（群聊 / 单聊 / 素材 / 互动 / 菜单 / 面板 + 上层框架 `qqbotsdk.app`）、`qqbotsdk-guild-py`（频道域）。三者共享 `qqbotsdk` 命名空间（PEP 420 隐式命名空间包），可任意组合安装；`pip install "qqbotsdk-py[guild]"` 一次装齐核心与频道
- **版本号统一为 2.0.0**：`qqbotsdk-py` 由 1.0.0 升至 2.0.0；`qqbotsdk-base-py`、`qqbotsdk-guild-py` 首次发布即 2.0.0；包间依赖统一约束为 `>=2.0.0`
- 源码按发行包重组：频道域模块迁入 `qqbotsdk-guild-py`，`qqbotsdk.api` / `qqbotsdk.model` 按域归属拆分到对应发行包

### 新增

- **按钮权限语法糖**：`qqbotsdk.app` 新增 `everyone()` / `only_admin()` / `only_users(*openids)` / `only_roles(*role_ids)`，返回 `Permission` 供 `button(permission=...)` 使用；空参数抛 `ValueError`；不传 `permission` 时行为不变（等同于所有人）
- **文档重构**：`docs/api.md` 收敛为总览 + 通用约定 + 接口索引，新增 `docs/api/` 下 auth / bot / group / user / media / menu-panel / interaction / guild 八篇分域接口文档，覆盖全部 105 个公开接口的签名、`METHOD /path`、请求/响应模型与字段说明；补齐各响应对象字段表

### 构建与发布

- `publish.yml` 改用 `uv build --all-packages`（工作区根目录裸 `uv build` 只会产出 `unknown-0.0.0` 空包），并按 `qqbotsdk-base-py → qqbotsdk-guild-py → qqbotsdk-py` 的依赖顺序串行发布，任一步失败即中止，避免出现依赖不满足的线上坏链
- 发布凭证改由仓库 Secret `UV_PUBLISH_TOKEN`（PyPI 账户级 API token）提供，`uv publish --check-url` 保证重跑幂等

### 修复

- 文档分片上传示例补齐逐片 `finish_*_upload_part` 调用与 `part_index` / `block_size` / `md5` 传参
- `RemoveGroupMembersResponse` 字段按真实模型更正为 `remove_members_result` 与 `add_to_member_blacklist_fail_openids`

## [1.0.0] - 2026-10-24

### 移除

- **移除 Webhook 接入**：删除 `WebhookConnecter`、`WebhookProtocol`、Ed25519 验签模块（`crypto.py`）与 `cryptography` 依赖；同时移除 `CONNECTER`、`WEBHOOK_HOST`/`WEBHOOK_PORT`/`WEBHOOK_PATH` 配置项。SDK 自此固定使用 WebSocket 长连接接入，`Bot`/handler/API 用法不变；仍在使用 `CONNECTER=webhook` 的部署需迁回 WebSocket

### 变更（破坏性）

- **类名去掉 WebSocket 前缀**：`WebsocketConnecter` → `Connecter`，`WebsocketProtocol` → `Protocol`；`protocol.py` 现在承载具体的协议处理器，`BaseProtocol` 抽象删除，`Connecter` 不再是 `typing.Protocol`。包顶层导出相应改为 `Connecter`/`Protocol`

### 新增

- **素材管理（官方 2026-10-21 新增能力对齐）**：Markdown 图片预上传平台，获得 `qqbot-media://` 引用后写入 Markdown，无需公网图床（发送时平台自动转存，图片可反复引用，90 天滑动过期，单机器人 100 张、单张 ≤10MB、仅 png/jpeg/gif/webp）。新增 `media` 域组合进 `BotApi`——`upload_media_image(data, file_name, content_type)` 一步上传（prepare → PUT 预签名 URL 直传 → complete，md5/sha1 自动计算并校验 ETag）；`prepare_media_image`/`complete_media_image` 分步透传；`get_media_images(cursor)` 分页查询与 `delete_media_image(image_id)` 释放配额；`MEDIA_IMAGE_*` 常量与 `MEDIA_IMAGE_MAX_BYTES` 随模块导出。文档新增 [docs/api/media.md](docs/api/media.md)

### 修复

- **连接健壮性**：HELLO 未到达时按 30s 握手期限重连，不再按 50 分钟寿命余量空等；HELLO 的 `heartbeat_interval` 非法（非正数/非数字）按协议错误重连；网关响应与 WS 帧非 JSON/非对象时显式报错或断开重连，不再让异常穿出进程
- **生命周期与错误语义**：`Bot.start()` 在连接器失败时显式取消分发任务并回收，防止在已关闭的连接池上继续运行；429/401 重试路径不再解析响应体；非 JSON 响应统一抛 `ApiError`/`TokenError`（带 HTTP 状态与 body 片段）
- **事件与配置细节**：`background=True` 按"事件名 + 函数"隔离；handler 支持 `T | None` 标注

### 优化

- intents 在 `Protocol` 构造时解析并缓存，重连不再重复读 `intents.toml`；`Event.typed` 直接解析原始 `d`，省去一次浅拷贝；`Retry-After` 负值钳制为 0
- token 响应校验 `access_token`/`expires_in` 的存在性与类型，缺失或非法统一抛 `TokenError`；`TIMEOUT` 非法值给出明确的 `ValueError`

## [0.2.1] - 2026-10-03

### 修复

- **群成员禁言对齐官方请求结构**：`POST /v2/groups/{group_openid}/restrict_chat_setting` 的请求体实为 `{"members": [{"op": "add"/"update"/"del", "member_openid": …, "mute_expire_at": RFC3339}]}`（单次最多 20 人、最长 30 天、仅可操作普通成员、需群管理员身份、60 QPM），0.2.0 误发顶层 `{"mute_expire_at": …}` 且签名无法指定被禁成员。签名变更：`mute_group_member(group_openid, member_openid, mute_expire_at)`（op=add 单人禁言）；新增 `mute_group_members(group_openid, members)` 批量透传与 `unmute_group_member(group_openid, member_openid)`（op=del 解禁，解禁不再走"传过去时间"）、`MUTE_OP_ADD`/`MUTE_OP_UPDATE`/`MUTE_OP_DEL` 常量

## [0.2.0] - 2026-10-03

### 新增

- **intents 掩码直传**：`Bot(intents=…)` 参数（推荐用顶层导出的 `Intent` 枚举 OR 出掩码）与 `INTENTS` 环境变量（十进制/0x 十六进制），优先级 Bot 参数 > 环境变量 > intents.toml；掩码含未收录位仅告警不拦截
- **`Bot` 门面类（新启动方式）**：`bot = Bot()` 构造即读 .env 校验配置，`@bot.on(...)` 注册 handler，`bot.run()` 同步启动；`await bot.start()` 供嵌入外部 asyncio 应用。`bot.call_api(method, path, **kwargs)` 通用 REST 入口（带鉴权/429 重试/401 自愈），`bot.api` 为类型化 API 面，`bot.services` 登记自定义组件；handler 可标注 `bot: Bot` 注入实例
- **CI 与发布**：CI 新增构建 job（`uv build` 产出 sdist/wheel 冒烟）；新增 `publish.yml`——打 `v*` 标签自动构建并经 Trusted Publishing（OIDC，无需 token）发布到 PyPI
- **文档模块化重构**：`docs/GUIDE.md`/`docs/API.md` 拆为 `docs/guide/` 五页（start/config/handlers/messaging/ops）与 `docs/api/` 七页（core/v2/group/guild/panel/audio-forum/events），侧边栏分组折叠，旧链接经 docsify alias 映射；安装指引改为 `pip install qqbotsdk-py`，README 重写为快速开始入口并加 CI/PyPI 徽章
- **文档站迁移 GitHub Pages（Actions 部署）**：不再同步 `docs` 孤儿分支（已删除），`pages.yml` 组装纯文档产物经 `deploy-pages` 直部署；弃用 Cloudflare Pages 托管，自定义域名 qqbotsdk.4i.hk 改由 CNAME 指向 GitHub Pages
- **旧版（频道侧）OpenAPI 对齐（对照旧版 wiki 全集核对）**：私信（`create_dms` 建会话、`post_dms_message` 发信、`withdraw_dms_message` 撤回）；身份组增删改与成员授予/收回；频道成员列表/踢出（可拉黑+撤回历史消息）/身份组成员列表/子频道在线成员数；全员与批量成员禁言；子频道用户/身份组权限查改；频道消息频率设置；接口权限列表与授权链接申请；新增 `audio` 域（播放控制、上/下麦）与 `forum` 域（帖子列表/详情/发帖/删帖）组合进 `BotApi`（`AUDIO_STATUS_*`、`FORUM_FORMAT_*` 常量随模块导出）
- **事件全量对齐**：新增 `GROUP_MEMBER_ADD`/`GROUP_MEMBER_REMOVE`（共用 `GroupMemberChange`）、`GROUP_JOIN_REQUEST`（入群申请，含验证问答与自动审批命中信息，仅机器人是群管理员时推送）、`SUBSCRIBE_MESSAGE_STATUS`（订阅消息授权状态）四个 payload；`Intent` 枚举与 intents.toml 补上此前缺失的 `GROUP_MEMBER_EVENT (1<<24)` 分组（默认 false，需订阅请手动开启）
- **v2 OpenAPI 全量对齐（对照官方 2026-09 新版文档站逐页核对）**：新增 `group` 域方法集组合进 `BotApi`——群信息/成员列表/成员详情/机器人群内状态、入群申请列表与审批、群黑名单增删查、群成员批量移除、群禁言状态查询、入群自动审批策略（增删改查/执行/白名单，机器人维度全局配置）
- v2 消息扩展：`post_c2c_stream_message` 流式分批发送单聊消息（AI 逐段下发，`STREAM_*` 常量取值）；`prepare_group_upload`/`finish_group_upload_part` 与 `prepare_c2c_upload`/`finish_c2c_upload_part` 大文件分片上传（预上传拿预签名 URL，分片 PUT 后逐片确认，最后携 `upload_id` 走原上传接口合并）；`generate_url_link` 生成机器人分享链接（`callback_data` 透传）
- 频道域补充：`create_channel`/`update_channel`/`delete_channel` 子频道增删改（私域接口）、`get_me_guilds` 机器人加入的频道列表（分页）
- **斜线指令管理**：新增 `panel` 域方法集组合进 `BotApi`——指令面板（聊天输入框输入 `/` 唤起的指令列表）的增删改查与关联对象管理（`create_panel`/`get_panels`/`get_panel`/`update_panel`/`delete_panel`/`update_panel_targets`，支持 c2c/group/channel/dm 四场景，c2c/group 可按指定对象生效）；附全局自定义菜单 `get_menu`/`update_menu`（仅 C2C，`send_message` 类型点击后把 `/指令` 填入输入框）；`SCOPE_*`/`TARGET_*`/`ITEM_*` 等取值常量随模块导出
- Markdown 与内嵌按钮一等支持：`post_group_message`/`post_c2c_message` 新增 `markdown`/`keyboard` 参数（自动置 msg_type=2，与 content 互斥）；新增 `respond_interaction()` 回应按钮回调；`Interaction` payload 补齐 `chat_type`/`scene`/`group_openid` 等官方字段
- `Event` 新增 `event_id` 属性（推送信封顶层的事件 id，与 op/t/d 平级）：非消息事件（GROUP_ADD_ROBOT 等）的被动回复不再需要手动 `event.raw["id"]`
- 按钮快捷构造与点击处理：`button()`/`keyboard()` 生成内嵌按钮（免手写嵌套 dict）；`Interaction` 新增 `button_data` 属性（被点按钮的 action.data）；examples/group_bot 补 `/btn` 卡片与 `INTERACTION_CREATE` 回调示例
- handler 后台并发：`@ee.on(..., background=True)` 把 handler 放进后台任务，不阻塞事件流（同事件内失去先后保证，返回值不回流）；`run_loop` 退出经 `emitter.close()` 统一取消在飞任务
- OpenAPI 限流与鉴权自愈：`BotApi.request` 对 429 自动重试（最多 3 次，优先 `Retry-After`，脏值容错解析，退避封顶 30s）；401 强制刷新 token 后重试一次，token 被服务端提前作废不再直接抛错
- 群消息全量模式：新增 `GROUP_MESSAGE_CREATE` 事件接收，与 `GROUP_AT_MESSAGE_CREATE` 共用 `GroupAtMessage`（需在开放平台开通"接收所有消息"权限，不限 @机器人）；`GroupAtMessage` 补齐官方新增的 `message_type`/`message_scene`/`attachments`/`mentions`/`ark_data`/`msg_elements` 字段
- **连接寿命主动重连**：服务端约 1 小时后会无预警断开连接（实测），故连接存活到 `_SERVER_LIFETIME - _RECONNECT_MARGIN`（默认 60min − 10min = 50min）时由 SDK 主动收尾重连——走正常 RESUME 续传、期间消息由网关补发，而不是被服务端掐断后由看门狗判成异常断开；收帧超时在"静默阈值"与"寿命余量"两个截止里取先到者，静默仍归看门狗处理
- GitHub Actions：push/PR 自动执行 `ruff check`、`pyright` 与 pytest；文档文件变更时自动把纯文档组装进 `docs` 分支（与源码历史无关的孤儿分支），供 Cloudflare Pages 直连 GitHub 仓库部署（生产分支 `docs`，零构建）
- 文档站点：基于 docsify（侧边栏、全文搜索、代码复制、mermaid 图渲染、分页），`npx docsify-cli serve` 本地预览；新增 `examples/README.md` 示例索引

### 变更

- **Python 基线降至 3.12**：`requires-python = ">=3.12"`（PEP 695 `type` 语句、`typing.override` 等既有写法本就 3.12 可用，代码无需改动）；ruff/pyright 目标版本同步 py312；CI 改为 3.12/3.13 双版本矩阵并补 `ruff format --check` 格式检查
- **移除 dishka 依赖，改为内置参数注入**：handler 形参直接标注组件类型（`api: BotApi`）即注入，不再需要 `Inject[T]` 包装；组件改在 `run_loop` 显式装配并按类型登记到 `emitter.services`（自定义组件同样登记即可注入）。破坏性变更：`Inject`、`make_container`、`use_container` 随之移除，原 `api: Inject[BotApi]` 写法改为 `api: BotApi`
- `EventEmitter` 的 `queue` 参数改为可选：不传自动创建队列，`EventEmitter()` 即可直接注册 handler；需多处共享队列时仍可显式传 `EventQueue`（`ee.queue` 取实例）。文档与示例统一改为无参构造
- **`api.py` 拆分为 `api/` 包**：`core.py` 请求内核（鉴权/限流重试/错误归一）+ `v2.py`（群/单聊与按钮构造）、`channel.py`（频道消息）、`guild.py`（频道管理与查询）三个域方法集组合成 `BotApi`；方法名与导入路径不变（`from qqbotsdk.api import BotApi, button, keyboard` 照旧），新增域加模块即可
- **心跳归传输层**：心跳从 `WebsocketProtocol`（定时调度任务）迁入 `WebsocketConnecter`（asyncio 任务随连接生灭），断线期间不再往 reply 队列堆积过期心跳，重连也不会先冲出陈旧心跳
- 重连退避只在连接稳定存活（≥60s）后才重置归一，抖动的服务端不再被 1s 间隔反复探测
- `AccessToken` 并发安全：换取过程持 `asyncio.Lock` 双重检查（并发首调只发一次请求）；到期判断改用 monotonic 时钟并预留 30s 提前刷新余量；新增 `invalidate()` 供 401 时强制作废
- 组件构造签名瘦身：`WebsocketProtocol(config, session, token)` 移除未使用的 `queue`；`WebsocketConnecter` 改收 `(config, http, token, session, queue)`；`WebhookConnecter` 改收 `(config, queue, handle_event)`，op=13 应答经注入的回调取得，不再依赖具体 `EventEmitter`；`Session` 合并 `sequence_id`/`seq` 双属性为 `seq`（心跳序列号无历史时发 0 而非 null）；移除服务端不会推送的 HEARTBEAT 死代码 handler；`ApiError`/`TokenError` 的错误响应解析合并为 `model.error_parts`
- **intents.toml 改为只按大类订阅**：配置项从"`[分组]` 表内逐事件开关"简化为"`分组名 = true/false`"（如 `GROUP_AND_C2C_EVENT = true`）——网关只接受分组位掩码，组内事件本就无法单独订阅，此前的逐事件开关只是"组内任一为 true 即订阅整组"的装饰。破坏性变更：旧格式（表内逐事件开关）不再兼容，与拼错的分组名、非布尔值一样在启动时直接抛 `ValueError`，而非静默少订阅
- 形参注入缓存化：handler 的签名与类型标注解析结果（此前每条事件都重新跑 `inspect.signature`/`get_type_hints`）合并缓存，`services` 命中改为每条事件实时判定——先注册 handler、后登记组件的既有装配顺序不受影响
- **协议帧与业务事件分流，各接入方式配专有协议处理器**：`BaseProtocol` 从 `emitter.py` 移入新模块 `protocol.py`，接口由 `register(emitter)` 改为 `async on_frame(payload)`（返回需回送的响应体）；协议处理器不再注册进 emitter，而是由 `run_loop` 构造后**注入对应的 connecter**（`WebsocketConnecter(..., protocol)` / `WebhookConnecter(config, queue, protocol)`），由适配器逐帧调用。破坏性变更：只有 op=0 的业务事件进事件队列交给 `EventEmitter`，HELLO/READY/INVALID_SESSION/op=13 等协议帧在连接器内就地处理——用户 handler 不再收到协议帧；`EventEmitter.register_protocol()`、`EventEmitter.handle()`、`emitter._protocol`/`on_payload` 机制随之删除，协议类不再需要 `register()` 注册 handler。附带修掉一处时序耦合：`INVALID_SESSION` 的会话重置此前依赖分发泵在重连前消费掉该事件，现在在 connecter `break` 重连前同步完成，不会误 RESUME 已死会话
- 事件分发热路径减负：`emit()` 先取事件名、无 listener 时不再构造 `Event`（每条未订阅事件/协议帧省一次对象与 dict 拷贝）；`Event.data` 改为惰性拷贝（只用 `.typed`/`.raw` 的 handler 不再触发 `dict(d)`）
- ws 重连收尾补 `await`：取消 `reply`/`heartbeat` 任务后 `gather(..., return_exceptions=True)` 取回结果，避免 "Task exception was never retrieved" 并确保它们在下一轮重连前真正停下
- `EventQueue.put_event`/`put_reply` 去掉多余的 `return await`
- `EventQueue` 收敛为**单向业务事件通道**：删除 `reply_queue` 与 `put_reply`/`get_reply`（协议分流后引用它的只剩 `WebsocketConnecter`）。ws 的出站帧（心跳 + 协议应答）改由 `WebsocketConnecter` 私有出站缓冲承载、`send_helper` 单任务发送（维持 aiohttp ws 单写者不变量）；webhook 的应答直接写 HTTP 响应体。破坏性变更：`EventQueue.reply_queue` 与 `put_reply`/`get_reply` 不再存在
- **移除 pyee 依赖**：`EventEmitter` 改为内置的 `事件名 → handler 列表` 注册表（`on()` 追加、`emit()` 顺序遍历），不再需要 pyee 的 `once`/`new_listener`/错误事件机制。注册语义保持不变（同函数重复注册只生效一次、按注册顺序串行执行）。破坏性变更：`once`/`remove_listener` 等 pyee 装饰性 API 不再提供（SDK 与公开文档本就不涉及）
- 热路径去掉重复计算（不改语义）：`payloads` 按类缓存解析计划（不再每次事件重跑 `dataclasses.fields` 与联合类型解包，实测 7.5µs→2.5µs；未收录字段照旧忽略）；`crypto` 按 AppSecret 缓存派生私钥（验签每请求省约 40µs 的密钥派生）
- `WebsocketConnecter` 的 `reply_helper` 更名为 `send_helper`（它从出站缓冲取帧发送，原名会让人以为还有 reply 队列）；`Connecter` 由 `typing.Protocol` 改为 `abc.ABC`，与 `BaseProtocol` 的接口风格一致
- webhook 去重改为摊还清理：过期判定按当前 id 做（O(1)，TTL 外重发的同一 id 仍按新事件处理），整表清过期项只在表长到阈值时执行（原先每请求全表扫描，O(n)）

### 移除

- **`main()` / `run_loop()` 与 `qqbotsdk` 控制台脚本入口**（破坏性变更）：启动方式统一为 `Bot` 门面——原 `ee = EventEmitter()` + `main(ee)` 改为 `bot = Bot()` + `@bot.on(...)` + `bot.run()`；原 `await run_loop(ee)` 嵌入场景改用 `await bot.start()`。pyproject 的 `[project.scripts]` 随之删除
- **`Event` 的字段名映射属性 `user_id`/`group_id`/`content`/`message_id`**（含旧版群消息 payload 顶层 `from_user_id` 字段的回退）：`Event` 收敛为推送信封封装，只保留 `.raw`/`.data`/`.typed`/`.type`/`.event_id`；事件体字段一律标注 payload dataclass（如 `msg: GroupAtMessage`）获取解析结果，或经 `.data`/`.raw` 自取。破坏性变更：原 `event.group_id` 改为 typed payload 的 `msg.group_openid`，`event.message_id` 改为 `msg.id`，以此类推
- `EventEmitter.register_protocol()`、`EventEmitter.handle()` 与 `emitter` 持有协议层的机制（协议处理器改为由 connecter 持有并逐帧调用，见上文"变更"）
- apscheduler 依赖（心跳迁入 connecter 后不再需要调度器）
- 音乐插件示例（`plugins/`、根目录 `main.py`）已拆分为独立的点歌 bot 项目（含 Markdown 卡片、按钮回调与内置短网址多线程下载代理），不再随 SDK 仓库分发

### 修复

- **INVALID_SESSION 可续传标记失效**：op=9 的 `d` 是布尔值（true=可 RESUME），此前参数注入回退把 d 字典化成 `{}`（恒 falsy），任何 INVALID_SESSION 都会清空会话——RESUME 续传永远走不到，断线期间本可回放的消息丢失。现协议帧不再经参数注入，`WebsocketProtocol` 直接读取 `d` 的真值，`resumable=true` 正确保留会话（协议帧处理测试覆盖）
- **会话重置时序**：`INVALID_SESSION` 的会话清空此前依赖分发泵在重连前消费掉该事件（慢 handler 会推迟它，导致带着已死 session_id 去 RESUME）；现在连接器在 `break` 重连前同步调用协议处理器完成重置
- token 请求失败时抛出 `TokenError`（携带 QQ 返回的 `code`/`message`），不再抛出掩盖真实原因的 `KeyError: 'access_token'`
- 修正被动回复 `event_id` 的指引：官方要求取网关帧最外层的 id（`Event.event_id`），事件体里的裸 UUID（`Interaction.id` 等）不能作 `event_id`，此前文档与 docstring 的说法有误
- 响应 `Content-Type` 非 JSON 时不再抛 `ContentTypeError`（个别接口如回应互动返回 200 text/plain + `{}` body）；JSON 解析统一切换 ujson
- 文档站点子页面左侧目录不加载：docsify 进入子目录页面会先请求 `<目录>/_sidebar.md`、请求失败才回退根目录，而 Cloudflare Pages 对缺失路径回退返回 `index.html`（状态 200），侧栏被当作 Markdown 解析成空白；`index.html` 的 alias 现将 `docs/`、`examples/` 的 `_sidebar.md` 请求映射回根目录

## [0.1.0] - 2026-09-14

首个公开版本：QQ 官方机器人 Python SDK（Python 3.13 / asyncio / aiohttp）。

### 新增

- **双接入方式**：WebSocket 长连接与 Webhook HTTP 回调，由 `.env` 的 `CONNECTER` 切换，handler 写法完全一致
- **协议层**：HELLO 鉴权（IDENTIFY/RESUME 自动切换）、apscheduler 定时心跳、READY 会话捕获、INVALID_SESSION 处理；断线指数退避重连 + 心跳/静默双看门狗，重连自动 RESUME 续传
- **Webhook**：Ed25519 验签、op=13 验证请求自动应答、60s TTL 事件去重
- **事件分发**：`EventEmitter` 按 op/t 名路由，payload dataclass 类型化参数、`Event` 封装与 dishka 依赖注入（`Inject[T]`）三种 handler 写法，异常就地隔离
- **事件订阅**：`intents.toml` 声明式控制订阅掩码
- **业务 API**（`BotApi`）：v2 群/单聊消息收发与撤回、富媒体上传、群禁言；频道消息/表态/撤回、公告、精华、日程、频道禁言、频道与成员信息查询；HTTP ≥400 统一抛 `ApiError`
- **文档**：使用指南、API 参考、架构说明与可运行示例（`examples/`）
- **测试**：纯逻辑单测 + 假网关 WebSocket 端到端 + Webhook 验签/去重端到端

[Unreleased]: https://github.com/snowy-yang/qqbotsdk/compare/v2.2.1...HEAD
[2.2.1]: https://github.com/snowy-yang/qqbotsdk/releases/tag/v2.2.1
[2.2.0]: https://github.com/snowy-yang/qqbotsdk/releases/tag/v2.2.0
[2.1.0]: https://github.com/snowy-yang/qqbotsdk/releases/tag/v2.1.0
[2.0.0]: https://github.com/snowy-yang/qqbotsdk/releases/tag/v2.0.0
[1.0.0]: https://github.com/snowy-yang/qqbotsdk/releases/tag/v1.0.0
[0.2.1]: https://github.com/snowy-yang/qqbotsdk/releases/tag/v0.2.1
[0.2.0]: https://github.com/snowy-yang/qqbotsdk/releases/tag/v0.2.0
[0.1.0]: https://github.com/snowy-yang/qqbotsdk/releases/tag/v0.1.0
