# 台账、拉黑公式与巡检汇报

配合 [`SKILL.md`](../SKILL.md) 使用。仅在需要读写 `moderation-ledger.jsonl`、判定累犯拉黑或生成巡检简报时加载本页。

若运行环境可执行本地 Python，**优先**调用 [`scripts/ledger.py`](../scripts/ledger.py) 读写台账；无命令执行权限时按本页手工规则降级。

---

## 1. 台账文件 `moderation-ledger.jsonl`

定时巡检每次都是新会话。累犯判定**只认本地追加台账**，不靠对话记忆，也不把单次巡检里同一账号的多条刷屏算作“历史多次累犯”。

- 路径：与生效的 `config.yaml` 同目录，默认 `./meta-moderation/moderation-ledger.jsonl`（或 `$META_MODERATION_CONFIG` 所在目录）。**不要**写到 Skill 安装目录。文件不存在则在首次需要追加时创建。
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
- 命中 `allowlist_accounts` 的账号不删除、不拉黑，也不为拉黑目的追加 `deleted`。

---

## 2. `scripts/ledger.py` 用法

零第三方依赖，纯 Python 3 标准库。在 Skill 目录或仓库根目录执行：

```bash
python3 social-meta-comment-moderation/scripts/ledger.py check-config ./meta-moderation/config.yaml
python3 social-meta-comment-moderation/scripts/ledger.py append \
  --ledger ./meta-moderation/moderation-ledger.jsonl \
  --platform instagram --post-url "https://..." --account-name "user_xyz" \
  --account-id "https://..." --category "2-变体咒骂" --excerpt "Catch canZer" \
  --action deleted --run-id "2026-12-29-am" --timestamp "2026-12-29T10:00:00+08:00"
python3 social-meta-comment-moderation/scripts/ledger.py check-repeat \
  --ledger ./meta-moderation/moderation-ledger.jsonl \
  --account-id "https://..." --threshold 2
python3 social-meta-comment-moderation/scripts/ledger.py summary \
  --ledger ./meta-moderation/moderation-ledger.jsonl --run-id "2026-12-29-am"
```

| 子命令 | 作用 |
| :--- | :--- |
| `check-config <config.yaml>` | 检查 `<Your Brand>` / `<Business Suite...>` / `<URL>` 等占位符是否仍未替换，并打印生效的 `policy_profile` 与 `dry_run_mode`。文件缺失或占位符残留时非零退出 |
| `append ...` | 校验必填字段与 ISO-8601 时间戳后原子追加一行合法 JSONL。`--dry-run` 或 `--config` 中 `dry_run_mode: true` 时拒绝写入 `deleted` / `blocked` |
| `check-repeat ...` | 输出该账号命中 `deleted` 的去重 `run_id` 列表、计数与 `should_block`。`--account-id` 为空或空白时拒绝触发拉黑。JSONL 损坏行报错且不改写文件 |
| `summary ...` | 汇总指定 `run_id` 的核实删除、拉黑、`block_unavailable` 与异常条数，供填写下方简报 |

自测：

```bash
python3 social-meta-comment-moderation/scripts/test_ledger.py
```

---

## 3. 拉黑判定（公式）

同时满足以下全部条件，才对主页执行 Block：

1. 已用 `account_id_or_url` **核验为同一账号**（打开主页或核对唯一链接 / ID），排除同名仿冒或重名路人。
2. 台账中该 `account_id_or_url` 的 `action: "deleted"` 记录，分布在 **不少于 `repeat_troll_block_threshold` 个不同的 `run_id`**（默认阈值 `2`，即至少 2 次独立巡检）。同一次 `run_id` 内删了多条，只计 1 次。优先用 `check-repeat` 计算。
3. 当前 `dry_run_mode: false`，且已有常驻删评 / 拉黑授权。
4. 该账号不在 `allowlist_accounts` 中，且 `account_id_or_url` 非空。

执行结果：

- 菜单有 `Block` 且操作成功：追加 `action: "blocked"`（`category` 可写 `repeat-troll`，`excerpt` 可写累计次数与涉及的 `run_id`）。
- Meta Business Suite 收件箱评论菜单常不提供 `Block`：不要用隐藏或举报代替，追加 `action: "block_unavailable"`，汇报中注明「无拉黑入口」。
- 未达阈值：不拉黑，汇报写明该账号跨次累计次数与阈值。

---

## 4. 执行核验与汇报格式

### 删评核验
- **删前记录**：先记下账号名、`account_id_or_url`、原文或图片摘要（外语附中文翻译）、所在帖子及删除理由。
- **删后核实**：按 SOP 等待列表刷新，确认评论确实从列表消失（平台顶部的评论总数经常延迟或不准，只汇报**已核实**的删除）。核实后追加台账 `action: "deleted"`。
- **Dry-Run**：`dry_run_mode: true` 时不执行真实删除。输出「拟删清单与理由」（账号、帖子、原文/摘要、命中类别、若执行是否可能连带官回），供运营抽检；不写删除台账，不拉黑。样例见 [`examples/sample-dry-run-report.md`](../examples/sample-dry-run-report.md)。

### 汇报要求
- **静默原则**：定时巡检若本次 **0 删除且无执行障碍**（Dry-Run 则为 0 条拟删且无障碍），保持安静不发消息打扰。
- **有删除、有拟删、有拉黑或有障碍时**，使用下方固定 Markdown 模板，不要改标题层级或另起一套栏目。可用 `summary` 的计数填写摘要行。

```markdown
## Meta 社媒控评巡检简报（YYYY-MM-DD HH:MM）
- **巡检范围**：FB / IG 近 7 天帖子 + 固定帖 N 条 | **已核实删除**：X 条 | **拉黑**：Y 人 | **暂留待人工**：Z 条

### 1. 已核实删除清单
| 平台 | 帖子 | 账号 | 原文/摘要（含译文） | 命中类别 | 备注（如是否连带官回） |
| :--- | :--- | :--- | :--- | :--- | :--- |

### 2. 拉黑执行情况
- （列出账号、`account_id_or_url`、跨次累计 `deleted` 的不同 `run_id` 数及是否成功；若无 Block 菜单注明 `无拉黑入口`）

### 3. 暂留与未覆盖范围
- （语义不明 / 加载失败 / 超出展开上限的帖子 / 未能打开的 Dark Posts / 风控或界面异常中止，严禁虚报全部清理完成）
```

Dry-Run 时沿用同一模板，但将摘要行中的「已核实删除」改为「拟删」，第 1 节标题改为 `### 1. 拟删清单与理由`，且不执行真实删除。`scan_window_days` 不是 7 时，把摘要里的「近 7 天」改成配置中的天数。
