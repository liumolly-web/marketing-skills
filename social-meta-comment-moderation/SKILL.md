---
name: social-meta-comment-moderation
description: >-
  Moderate Facebook & Instagram comments in Meta Business Suite: auto-delete
  spam, trolls, hate speech, and political/religious noise (text, GIFs, flag
  combos) without hurting real leads, and draft human-like multilingual replies
  for approval. 适用于出海社媒/投流账号的 Meta（FB/IG）恶评删评与去 AI 感回复。
---

# Social & Meta Comment Moderation (通用社媒 / Meta 评论清理与回复指南)

适用于 Facebook、Instagram（Meta Business Suite）及其他社媒平台的评论日常清理与官方回复起草。规则去除了品牌硬编码；账号、收件箱与策略开关写在工作区数据目录的 `config.yaml`，不要改本文件。

---

## 1. 使用前配置（复制 `config.example.yaml`，不要改 `SKILL.md`）

品牌名、收件箱、巡检范围、策略开关与已授权产品事实一律放在配置文件中。直接改 `SKILL.md` 会在上游更新删评规则时产生合并冲突。

**不要把真实 `config.yaml` 或 `moderation-ledger.jsonl` 放进 Skill 安装目录**（例如 `~/.agents/skills/social-meta-comment-moderation/`）。升级或重装会覆盖该目录，导致历史台账丢失或私密数据泄露。

1. 在工作区建立独立数据目录，将 [`config.example.yaml`](config.example.yaml) 复制为 `./meta-moderation/config.yaml`。也可用环境变量 `META_MODERATION_CONFIG` 指向该文件。
2. 只编辑该 `config.yaml`：填入真实品牌名、Facebook / Instagram 评论收件箱 URL、固定巡检帖、已授权产品事实。
3. 运行时按此顺序读取配置：`$META_MODERATION_CONFIG` → `./meta-moderation/config.yaml` → 工作区根目录 `config.yaml` → Skill 目录 `config.yaml`（仅兼容旧布局，发现后提示迁出）。都没有时停止巡检并提示先复制模板。
4. 台账 `moderation-ledger.jsonl` 与生效的 `config.yaml` 同目录。
5. 首次接入保持 `policy_overrides.dry_run_mode: true`。若本机可执行 Python，先运行 `scripts/ledger.py check-config <config.yaml>`。

| 字段 | 用途 |
| :--- | :--- |
| `brand_name` | 品牌 / 主页名称 |
| `inboxes.facebook_comments_url` / `inboxes.instagram_comments_url` | Business Suite 评论收件箱入口 |
| `pinned_posts` | 高消耗投流帖、Dark Posts、长期高互动旧帖的直达 URL |
| `scan_window_days` | 默认巡检窗口（模板为 7 天）；不翻更早且未登记在 `pinned_posts` 的历史帖 |
| `report_language` | 汇报语言，默认 `zh-CN` |
| `policy_profile` | `strict_ad_ops` 或 `balanced_community`，决定第 3 类 / 第 6 类默认严格度 |
| `policy_overrides` | 覆盖档案默认值：独立否定短评、友善宗教问候、累犯拉黑阈值、Dry-Run |
| `allowlist_accounts` | 合作 KOL、官方小号、客服同事等；命中则跳过删除与拉黑 |
| `custom_delete_hints` / `custom_keep_hints` | 品牌自定义必删 / 保留提示词 |
| `authorized_product_facts` | 回复时唯一允许引用的价格、权益与功能 |

`policy_overrides` 中已写出的键覆盖 `policy_profile` 的默认值。未写出的键跟随档案：

| `policy_profile` | 第 3 类 `delete_standalone_short_negatives` | 第 6 类 `delete_friendly_religious_greetings` |
| :--- | :--- | :--- |
| `strict_ad_ops`（投流号默认） | `true`：独立 `"No"` / `"No no"` 删除 | `true`：哪怕语气友善的 `"Jesus is King"` / `"God bless"` 也删除 |
| `balanced_community`（社区 / 消费品） | `false`：独立短否定先保留，除非同时命中其他必删类 | `false`：纯友善宗教问候保留；传教、口号、宗教符号 / 国旗组合仍按第 6 类其余条款删除 |

`repeat_troll_block_threshold` 默认 `2`；`dry_run_mode` 模板默认为 `true`。

---

## 2. 权限与安全边界

- **删评与拉黑**：获得账号所有者常驻授权、且 `dry_run_mode: false` 后，命中删除标准的评论**直接删除、事后汇报**。拉黑仍须满足跨会话台账公式。
- **官方回复**：默认**只起草、不代发**，经人工确认最终文案后再发布。
- **巡检禁区**：执行删评巡检时，**不要**点赞、回复、隐藏或用“举报”替代拉黑；不要退出或切换账号。
- **登录失效**：若后台要求重新登录，立即停止并通知人工处理，不猜测也不承诺自动填写密码。
- **首次接入 Dry-Run**：新账号先跑 **1–2 次** Dry-Run。只检查、只输出「拟删清单与理由」，**不执行真实删除、不拉黑、不向台账写入 `deleted` / `blocked`**。
- **风控熔断**：遇到 CAPTCHA、2FA、Action Blocked、连续两次删除失败或菜单结构变更时，立即中止本轮剩余删除，严禁循环重试，并写入「未覆盖范围」。详见 [`references/meta-suite-sop.md`](references/meta-suite-sop.md) 第 5 节。

执行删评前阅读 [`references/meta-suite-sop.md`](references/meta-suite-sop.md)。摘要如下，细节以 SOP 为准：

1. **排序防漏**：进入评论区后，把默认的 `Most relevant / 最相关` 切换为 `All comments / 全部评论` 或 `Newest / 最新`。
2. **Dark Posts vs 自然帖**：高消耗投流帖须登记在 `pinned_posts`，或从 Ads Manager 预览入口打开；看不到的写入未覆盖范围。
3. **展开预算**：单帖最多展开 **3 轮**「查看更多评论 / 回复」。超出预算必须写入「未覆盖范围」。
4. **删评节流**：连续删除之间停顿，等待列表 DOM 刷新并核实该条消失后，再打开下一条菜单。
5. **异常退避**：CAPTCHA、限流或界面改版时立即停止本轮剩余删除，不要循环重试。

---

## 3. 删评标准（核心规则）

1. **明确命中即删**：六类明确删除规则优先级高于“不确定时保留”。第 3 类、第 6 类中受策略开关约束的子项，以当前 `config.yaml` 生效值为准。`custom_delete_hints` 可作为额外必删提示，但仍须符合对应类别。
2. **对事不对人**：按评论内容本身判断，不按账号身份、地区或头像判断。`allowlist_accounts` 除外。

| 类别 | 判定标准 | 典型示例 | 例外 / 边界 |
| :--- | :--- | :--- | :--- |
| **1. 人身攻击、辱骂与明显恶评** | 侮辱、脏话、骚扰、仇恨言论、贬低品牌/创作者能力的嘲讽，或明显的无理差评 | `"What about getting a real talent"`、粗口辱骂 | 理性产品吐槽或具体改进建议属于中性反馈，应保留 |
| **2. 变体拼写与隐晦咒骂** | 故意改写拼写绕过审核的咒骂、诅咒或恶意祝愿 | `"Catch canZer"`（咒人得癌症） | 不得以“拼写奇怪、意思不清”为由保留 |
| **3. 独立否定 / 排斥短评** | 无上下文、单独发出的纯否定或唱反调短评。**仅当 `delete_standalone_short_negatives: true` 时删除** | `"No"`、`"No no"` | 正常对话中针对具体问题的真实否定回答不机械删除。开关为 `false` 时保留，除非同时命中其他必删类 |
| **4. 垃圾广告与引流推广** | 收购账号/API 密钥、留 WhatsApp/Telegram、互粉、无关课程/认证推广、竞品引流、垃圾外链 | `"Certification courses,"`、收购密钥广告 | 与帖子内容强相关的正常资源分享需结合语境判断 |
| **5. 政治言论与无关刷屏** | 政治宣泄、政治攻击、与帖子毫无关系的梗图、GIF、新闻截图或恶意刷屏 | 无关时政图、刷屏梗图 | 普通应景的情绪表情/GIF 保留 |
| **6. 宗教相关内容（不限形式）** | 宗教宣泄、传教、口号、信仰宣言、宗教问候；宗教符号/贴纸/GIF；宗教国旗组合。友善问候 **仅当 `delete_friendly_religious_greetings: true` 时删除** | `"Jesus is King"`、`"God bless"`、宗教国旗组合 | 开关为 `false` 时仅保留纯友善宗教问候；传教、口号、符号与宗教国旗组合仍删除。普通爱心/表情保留 |

---

## 4. 保留标准（避免误删）

- **正常正向互动**：常规夸赞、非宗教日常问候、普通点赞/爱心/表情贴纸。`delete_friendly_religious_greetings: false` 时，纯友善宗教问候亦保留。`custom_keep_hints` 命中且未同时构成辱骂/仇恨时保留。
- **有效讨论**：真实的产品或业务提问、理性意见与中性反馈。`delete_standalone_short_negatives: false` 时，独立短否定若未命中其他必删类，亦保留。
- **白名单账号**：`allowlist_accounts` 中的展示名或 `account_id_or_url` 直接跳过删除与拉黑。
- **官方回复**：品牌/主页作者自己的评论绝不删除。删除父评论可能连带移除官回，须先确认层级并在汇报中说明。
- **已隐藏且不可读、或真正无法判断的评论**：保持原样，暂不删除，在汇报中单独列出。

---

## 5. 拉黑、台账与按需查阅

若运行环境可执行本地 Python，**优先**调用 [`scripts/ledger.py`](scripts/ledger.py) 读写台账并计算跨 `run_id` 累犯；无命令执行权限时按 [`references/ledger-and-reporting.md`](references/ledger-and-reporting.md) 手工规则降级。同一已核验 `account_id_or_url` 在不少于阈值个不同 `run_id` 中有 `deleted` 才可拉黑；同一次 `run_id` 多条只计 1 次；空 ID 或白名单账号不得触发拉黑。

- 后台操作与风控熔断：[`references/meta-suite-sop.md`](references/meta-suite-sop.md)
- 回复起草（仅回复任务加载）：[`references/reply-drafting.md`](references/reply-drafting.md)
- 台账字段、`ledger.py` 用法与固定汇报模板：[`references/ledger-and-reporting.md`](references/ledger-and-reporting.md)
- 脱敏边界用例：[`examples/boundary-cases.md`](examples/boundary-cases.md)
