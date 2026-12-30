---
name: social-meta-comment-moderation
description: >-
  Moderate Facebook & Instagram comments in Meta Business Suite: auto-delete
  spam, trolls, hate speech, and political/religious noise (text, GIFs, flag
  combos) without hurting real leads, and draft human-like multilingual replies
  for approval. 适用于出海社媒/投流账号的 Meta（FB/IG）恶评删评与去 AI 感回复。
---

# Social & Meta Comment Moderation (通用社媒 / Meta 评论清理与回复指南)

适用于 Facebook、Instagram（Meta Business Suite）及其他社媒平台的评论日常清理与官方回复起草。规则去除了品牌硬编码；账号、收件箱与策略开关写在 `config.yaml`，不要改本文件。

---

## 1. 使用前配置（复制 `config.example.yaml`，不要改 `SKILL.md`）

品牌名、收件箱、巡检范围、策略开关与已授权产品事实一律放在配置文件中。直接改 `SKILL.md` 会在上游更新删评规则时产生合并冲突。

1. 将本目录下的 [`config.example.yaml`](config.example.yaml) 复制为 `config.yaml`。`config.yaml` 可放在 **Skill 目录** 或 **当前工作区根目录**。
2. 只编辑 `config.yaml`：填入真实品牌名、Facebook / Instagram 评论收件箱 URL、需要固定巡检的帖子、已授权产品事实。
3. 运行时按此顺序读取配置：Skill 目录 `config.yaml` → 工作区 `config.yaml`。两者都没有时，停止巡检并提示先复制模板，不要回退到改写本文件。
4. 首次接入保持 `policy_overrides.dry_run_mode: true`（见第 2 节）。

`config.yaml` 字段与用途：

| 字段 | 用途 |
| :--- | :--- |
| `brand_name` | 品牌 / 主页名称 |
| `inboxes.facebook_comments_url` / `inboxes.instagram_comments_url` | Business Suite 评论收件箱入口 |
| `pinned_posts` | 高消耗投流帖、Dark Posts、长期高互动旧帖的直达 URL，每次巡检一并打开 |
| `scan_window_days` | 默认巡检窗口（模板为 7 天）；不翻更早且未登记在 `pinned_posts` 的历史帖 |
| `report_language` | 汇报语言，默认 `zh-CN` |
| `policy_profile` | `strict_ad_ops` 或 `balanced_community`，决定第 3 类 / 第 6 类的默认严格度 |
| `policy_overrides` | 覆盖档案默认值：第 3 类独立否定短评、第 6 类友善宗教问候、累犯拉黑阈值、Dry-Run |
| `authorized_product_facts` | 回复时唯一允许引用的价格、权益与功能 |

`policy_overrides` 中已写出的键覆盖 `policy_profile` 的默认值。未写出的键跟随档案：

| `policy_profile` | 第 3 类 `delete_standalone_short_negatives` | 第 6 类 `delete_friendly_religious_greetings` |
| :--- | :--- | :--- |
| `strict_ad_ops`（投流号默认） | `true`：独立 `"No"` / `"No no"` 删除 | `true`：哪怕语气友善的 `"Jesus is King"` / `"God bless"` 也删除 |
| `balanced_community`（社区 / 消费品） | `false`：独立短否定先保留，除非同时命中其他必删类 | `false`：纯友善宗教问候保留；传教、口号、宗教符号 / 国旗组合仍按第 6 类其余条款删除 |

`repeat_troll_block_threshold` 默认 `2`；`dry_run_mode` 模板默认为 `true`。

---

## 2. 权限与安全边界

- **删评与拉黑**：获得账号所有者常驻授权、且 `dry_run_mode: false` 后，命中删除标准的评论**直接删除、事后汇报**，无需逐条请示。拉黑仍须满足第 5 节跨会话台账公式。
- **官方回复**：默认**只起草、不代发**，经人工确认最终文案后再发布。
- **巡检禁区**：执行删评巡检时，**不要**点赞、回复、隐藏（已隐藏项保持原样即可）或用“举报”替代拉黑；不要退出或切换账号。
- **登录失效**：若后台要求重新登录，立即停止并通知人工处理，不猜测也不承诺自动填写密码。
- **首次接入 Dry-Run**：新账号或新授权后，先跑 **1–2 次** Dry-Run（`dry_run_mode: true`）。此模式下只检查、只输出「拟删清单与理由」，**不执行真实删除、不拉黑、不向 `moderation-ledger.jsonl` 写入 `deleted` / `blocked`**。运营抽检拟删清单、确认无误删后，再把 `dry_run_mode` 改为 `false`，并授予常驻删评权限。

---

## Meta Business Suite 巡检操作要点

执行删评前阅读 [`references/meta-suite-sop.md`](references/meta-suite-sop.md)。摘要如下，细节以 SOP 为准：

1. **排序防漏**：进入评论区后，把默认的 `Most relevant / 最相关` 切换为 `All comments / 全部评论` 或 `Newest / 最新`，否则垃圾 / 恶意评论会被折叠导致漏检。
2. **Dark Posts vs 自然帖**：`Inbox → Comments` 经常漏掉暗投广告帖。高消耗投流帖须登记在 `pinned_posts`，或从 Ads Manager 预览入口打开；看不到的写入未覆盖范围。
3. **展开预算**：单帖最多展开 **3 轮**「查看更多评论 / 回复」。超出预算的内容必须写入汇报「未覆盖范围」，严禁声称全量巡检完成。
4. **删评节流**：连续删除之间停顿，等待列表 DOM 刷新并核实该条消失后，再打开下一条菜单，避免误点相邻评论。

---

## 3. 删评标准（核心规则）

### 判定总原则
1. **明确命中即删**：下方六类明确删除规则优先级高于“不确定时保留”，不得以“内容太短”或“含义模糊”为由放过。第 3 类、第 6 类中受策略开关约束的子项，以当前 `config.yaml` 的生效值为准。
2. **对事不对人**：对所有立场、宗教与群体一视同仁，**按评论内容本身判断**，不按账号身份、地区或头像判断。

### 六大必删类别

| 类别 | 判定标准 | 典型示例 | 例外 / 边界 |
| :--- | :--- | :--- | :--- |
| **1. 人身攻击、辱骂与明显恶评** | 侮辱、脏话、骚扰、仇恨言论、贬低品牌/创作者能力的嘲讽，或明显的无理差评 | `"What about getting a real talent"`、粗口辱骂 | 理性产品吐槽或具体改进建议属于中性反馈，应保留 |
| **2. 变体拼写与隐晦咒骂** | 故意改写拼写绕过审核的咒骂、诅咒或恶意祝愿 | `"Catch canZer"`（咒人得癌症） | 不得以“拼写奇怪、意思不清”为由保留 |
| **3. 独立否定 / 排斥短评** | 无上下文、单独发出的纯否定或唱反调短评。**仅当生效配置 `delete_standalone_short_negatives: true` 时删除**（`strict_ad_ops` 默认开启） | `"No"`、`"No no"` | 正常对话中针对具体问题的真实否定回答不机械删除。开关为 `false` 时（`balanced_community` 默认），独立短否定保留，除非同时命中第 1/2/4/5 类或第 6 类其余必删条款 |
| **4. 垃圾广告与引流推广** | 收购账号/API 密钥、留 WhatsApp/Telegram 等外部联系方式、互粉（follow-for-follow）、无关课程/认证推广、竞品引流、垃圾外链 | `"Certification courses,"`、收购密钥广告 | 与帖子内容强相关的正常资源分享需结合语境判断 |
| **5. 政治言论与无关刷屏** | 政治宣泄、政治攻击、与帖子毫无关系的梗图、GIF、新闻截图或恶意刷屏 | 无关时政图、刷屏梗图 | 普通应景的情绪表情/GIF 保留 |
| **6. 宗教相关内容（不限形式）** | **文字类**：宗教宣泄、传教、口号、简短信仰宣言、宗教问候。<br>**非文字与组合类**：宗教符号、贴纸、GIF，以及带有宗教文字或作为宗教表达使用的国旗/表情组合。<br>**友善问候子项**：`"Jesus is King"`、`"God bless"` 等语气友善的宗教问候，**仅当生效配置 `delete_friendly_religious_greetings: true` 时删除**（`strict_ad_ops` 默认开启） | `"Jesus is King"`、`"Jesus Christ is our Lord and Savior"`、含宗教铭文的国旗与其他国旗组合（如孟加拉国旗 + 含清真言的沙特国旗） | 开关为 `true` 时，不得以“只是国旗组合”或“友善问候”为由保留。开关为 `false` 时（`balanced_community` 默认），**仅保留纯友善宗教问候**；传教、宗教口号、宗教符号 / 贴纸 / GIF、宗教国旗组合仍删除。**普通无宗教含义的表情、爱心、点赞保留** |

---

## 4. 保留标准（避免误删）

以下内容应保留不动：
- **正常正向互动**：常规夸赞、非宗教日常问候、普通点赞/爱心/表情贴纸。`delete_friendly_religious_greetings: false` 时，纯友善宗教问候亦保留。
- **有效讨论**：真实的产品或业务提问、理性意见与中性反馈。`delete_standalone_short_negatives: false` 时，独立短否定若未命中其他必删类，亦保留。
- **官方回复**：品牌/主页作者自己的评论绝不删除。*注意：删除某条父评论可能连带移除其下的官方回复，删除前先确认层级，若连带移除须在汇报中说明。*
- **已隐藏且不可读的评论**：若评论已被主页隐藏且看不到原文，保持隐藏，不取消隐藏也不强行删除。
- **真正无法判断的评论**：看不懂语义的小语种或残缺内容，以及后台只显示用户名、加载不出正文/图片的评论，暂不删除，在汇报中单独列出。

---

## 5. 拉黑规则（Repeat Troll）与跨会话台账

定时巡检每次都是新会话。累犯判定**只认本地追加台账**，不靠对话记忆，也不把单次巡检里同一账号的多条刷屏算作“历史多次累犯”。

### 台账文件 `moderation-ledger.jsonl`

- 路径：与生效的 `config.yaml` 同目录（Skill 目录或工作区）。文件不存在则在首次需要追加时创建。
- **只追加、不改写、不删行**。每条已核实删除、以及每次拉黑结果各占一行 JSON。
- 每条记录必须包含以下字段：

```json
{"timestamp":"2026-12-29T10:00:00+08:00","platform":"instagram","post_url":"https://...","account_name":"user_xyz","account_id_or_url":"https://...","category":"2-变体咒骂","excerpt":"Catch canZer","action":"deleted","run_id":"2026-12-29-am"}
```

| 字段 | 说明 |
| :--- | :--- |
| `timestamp` | ISO-8601，含时区 |
| `platform` | `facebook` / `instagram` / 其他平台小写名 |
| `post_url` | 评论所在帖子 URL |
| `account_name` | 展示名，仅供人读 |
| `account_id_or_url` | 稳定身份：主页 URL、用户数字 ID 或平台提供的唯一账号链接。拉黑核对只认此字段 |
| `category` | 命中的删除类别，如 `2-变体咒骂` |
| `excerpt` | 原文或图片摘要（宜短） |
| `action` | `deleted` / `blocked` / `block_unavailable` |
| `run_id` | 本次独立巡检 ID，同一次运行内保持不变，例如 `2026-12-29-am` |

- 真实删除并核实评论已从列表消失后，立即追加一行 `action: "deleted"`。
- Dry-Run 不写 `deleted` / `blocked` / `block_unavailable`。
- 无法取得稳定 `account_id_or_url` 时，仍可记录删除，但**不得**据此触发拉黑。

### 拉黑判定（公式）

同时满足以下全部条件，才对主页执行 Block：

1. 已用 `account_id_or_url` **核验为同一账号**（打开主页或核对唯一链接 / ID），排除同名仿冒或重名路人。
2. 台账中该 `account_id_or_url` 的 `action: "deleted"` 记录，分布在 **不少于 `repeat_troll_block_threshold` 个不同的 `run_id`**（默认阈值 `2`，即至少 2 次独立巡检）。同一次 `run_id` 内删了多条，只计 1 次。
3. 当前 `dry_run_mode: false`，且已有常驻删评 / 拉黑授权。

执行结果：

- 菜单有 `Block` 且操作成功：追加 `action: "blocked"`（`category` 可写 `repeat-troll`，`excerpt` 可写累计次数与涉及的 `run_id`）。
- Meta Business Suite 收件箱评论菜单常不提供 `Block`：不要用隐藏或举报代替，追加 `action: "block_unavailable"`，汇报中注明「无拉黑入口」。
- 未达阈值：不拉黑，汇报写明该账号跨次累计次数与阈值。

---

## 6. 评论回复起草规范

当用户发来评论截图或文字，要求起草官方回复时遵循以下原则：
1. **语种匹配**：用评论者使用的语言写回复；若不是汇报语言，同时附上**回复的中文参考翻译**（必要时附原评论中文大意，方便审核）。
2. **自然去 AI 感**：简短、友好、口语化、像真人运营。避免客服腔、长篇说教、堆砌感叹号或生硬套话；每条可自然带约 1 个贴合语境的 emoji。
3. **严守事实边界**：只引用 `config.yaml` 中 `authorized_product_facts` 已列出的品牌/产品信息，不编造功能、价格、折扣或数据。价格未知时不要填写具体金额。
4. **免回复类型**：纯关键词触发互动帖的留言（如仅回复 `"Prompt"`、`"Link"` 等）无需起草回复，直接跳过或标记已读。
5. **先审后发**：输出文案供人工审核，未经明确确认不代为发布。

正反对照（生成时对齐右列，禁止左列腔调）：

| 场景 | 典型 AI 客服腔（❌ 禁止） | 自然真人运营风（✅ 推荐） |
| :--- | :--- | :--- |
| 夸赞效果 | "Thank you so much for your wonderful feedback! We are thrilled you love our product! 🎉✨" | "Glad it helped! Let us know if you try the new mode too 🙌" |
| 询问价格 | "Great question! You can visit our website to explore our comprehensive pricing tiers tailored to your needs!" | "There's a free tier to try it out, and Pro starts at $X/mo — link in bio!" |
| 理性吐槽 | "We sincerely apologize for any inconvenience caused and truly value your constructive feedback." | "Fair point — that step is still clunkier than we want. Flagging this to the team 👀" |
| 西语 / 葡语好评 | "¡Muchísimas gracias por tu comentario tan maravilloso! Estamos encantados de que disfrutes nuestro producto. ¡Que tengas un día excelente! 🎉" | "¡Qué bien que te sirvió! Si pruebas lo nuevo, cuéntanos 🙌" |

`$X` 必须换成 `authorized_product_facts` 中的真实价格；清单没有价格就改口为引导查看简介链接，不要编造数字。非英语评论用评论者的语言写右列那种短句，不要先写成英文客服腔再翻译。

---

## 7. 执行核验与汇报格式

### 删评核验
- **删前记录**：先记下账号名、`account_id_or_url`、原文或图片摘要（外语附中文翻译）、所在帖子及删除理由。
- **删后核实**：按 SOP 等待列表刷新，确认评论确实从列表消失（平台顶部的评论总数经常延迟或不准，只汇报**已核实**的删除）。核实后追加台账 `action: "deleted"`。
- **Dry-Run**：`dry_run_mode: true` 时不执行真实删除。输出「拟删清单与理由」（账号、帖子、原文/摘要、命中类别、若执行是否可能连带官回），供运营抽检；不写删除台账，不拉黑。

### 汇报要求
- **静默原则**：定时巡检若本次 **0 删除且无执行障碍**（Dry-Run 则为 0 条拟删且无障碍），保持安静不发消息打扰。
- **有删除、有拟删、有拉黑或有障碍时**，使用下方固定 Markdown 模板，不要改标题层级或另起一套栏目。

```markdown
## Meta 社媒控评巡检简报（YYYY-MM-DD HH:MM）
- **巡检范围**：FB / IG 近 7 天帖子 + 固定帖 N 条 | **已核实删除**：X 条 | **拉黑**：Y 人 | **暂留待人工**：Z 条

### 1. 已核实删除清单
| 平台 | 帖子 | 账号 | 原文/摘要（含译文） | 命中类别 | 备注（如是否连带官回） |
| :--- | :--- | :--- | :--- | :--- | :--- |

### 2. 拉黑执行情况
- （列出账号、`account_id_or_url`、跨次累计 `deleted` 的不同 `run_id` 数及是否成功；若无 Block 菜单注明 `无拉黑入口`）

### 3. 暂留与未覆盖范围
- （语义不明 / 加载失败 / 超出展开上限的帖子 / 未能打开的 Dark Posts，严禁虚报全部清理完成）
```

Dry-Run 时沿用同一模板，但将摘要行中的「已核实删除」改为「拟删」，第 1 节标题改为 `### 1. 拟删清单与理由`，且不执行真实删除。`scan_window_days` 不是 7 时，把摘要里的「近 7 天」改成配置中的天数。
