# Social & Meta Comment Moderation（社媒 / Meta 控评与回复 Skill）

AI skill for moderating Facebook & Instagram comments in Meta Business Suite: auto-delete spam, trolls, hate speech, and political/religious noise without hurting real leads, and draft human-like multilingual replies for approval.

## 解决痛点

出海社媒和投流帖常被垃圾广告、宗教/政治刷屏、隐晦咒骂淹没，人工删不过来又怕误删客户提问；用普通 AI 起草回复又容易太像客服或乱编卖点。

## 核心能力

- **六类实战删评边界**：明确覆盖人身攻击/辱骂、变体拼写咒骂、独立否定短评、垃圾广告引流、政治刷屏、宗教文字及表情/国旗组合。第 3 / 6 类严格度由 `config.yaml` 的策略开关控制。
- **防误删与跨次累犯拉黑**：保护真实业务提问、正向互动、白名单账号与官方回复；用独立数据目录中的 `moderation-ledger.jsonl` 跨巡检累计，仅对核验后的重复作恶账号拉黑。
- **去 AI 感多语种回复起草**：按评论者语言起草自然口语化的官方回复，附中文参考译文，严守已授权产品事实，先审后发。

## 安装

把 **`social-meta-comment-moderation/` 这一层目录本身**复制到对应 Skill 路径，不要把外层仓库再套进去（避免出现 `.../skills/meta-comment-moderation-skill/social-meta-comment-moderation/` 这种双层目录）。

| 环境 | 目标路径 |
| :--- | :--- |
| 通用 Agents | `~/.agents/skills/social-meta-comment-moderation/` |
| Codex | `~/.codex/skills/social-meta-comment-moderation/` |
| Claude | `.claude/skills/social-meta-comment-moderation/`（项目内）或 `~/.claude/skills/social-meta-comment-moderation/` |

复制完成后，该目录下应直接看到 `SKILL.md`，而不是再套一层文件夹。

## 快速开始

1. 在**当前工作区**建立独立数据目录，复制配置模板：`mkdir -p meta-moderation && cp social-meta-comment-moderation/config.example.yaml meta-moderation/config.yaml`。也可用环境变量 `META_MODERATION_CONFIG` 指向该文件。
2. 只改数据目录里的 `config.yaml`：品牌名、Facebook / Instagram 评论收件箱、固定帖、已授权产品事实、白名单。**不要改 `SKILL.md`。**
3. **不要**把真实 `config.yaml` 或 `moderation-ledger.jsonl` 放进 Skill 安装目录（如 `~/.agents/skills/social-meta-comment-moderation/`）。升级或重装 Skill 会覆盖该目录。把这两类文件加入 `.gitignore`，避免误提交。
4. 首次接入保持 `dry_run_mode: true`，跑 1–2 次只检不删，抽检「拟删清单与理由」后再改为 `false` 并授予常驻删评权限。
5. 将 Skill 交给支持 Skill 的 AI 助手，执行定时删评巡检或评论回复起草。后台操作细节见 [`social-meta-comment-moderation/references/meta-suite-sop.md`](social-meta-comment-moderation/references/meta-suite-sop.md)，边界回归见 [`social-meta-comment-moderation/examples/boundary-cases.md`](social-meta-comment-moderation/examples/boundary-cases.md)。

若本机可执行 Python，可用零依赖脚本校验配置并读写台账：

```bash
python3 social-meta-comment-moderation/scripts/ledger.py check-config meta-moderation/config.yaml
python3 social-meta-comment-moderation/scripts/test_ledger.py
```

## 文件结构

```
.
├── .gitignore
├── README.md
└── social-meta-comment-moderation/
    ├── SKILL.md                      # 配置读取、安全边界、六类删评与按需路由
    ├── config.example.yaml           # 品牌、收件箱、策略开关、白名单模板
    ├── scripts/
    │   ├── ledger.py                 # 配置检查、原子追加 JSONL、跨 run_id 计数
    │   └── test_ledger.py            # 零依赖自测
    ├── references/
    │   ├── meta-suite-sop.md         # 排序、Dark Posts、展开预算、删评节流、风控熔断
    │   ├── reply-drafting.md         # 多语种回复起草与去 AI 客服腔对照
    │   └── ledger-and-reporting.md   # 台账字段、拉黑公式、固定汇报模板
    └── examples/
        ├── boundary-cases.md         # 脱敏边界回归用例
        ├── sample-dry-run-report.md  # Dry-Run 汇报样例
        └── sample-ledger.jsonl       # 合法 JSONL 台账样例
```

运行后会在生效 `config.yaml` 同目录（默认 `./meta-moderation/`）追加 `moderation-ledger.jsonl`，无需手工创建。样例台账可用：

```bash
python3 social-meta-comment-moderation/scripts/ledger.py summary \
  --ledger social-meta-comment-moderation/examples/sample-ledger.jsonl \
  --run-id 2026-12-29-am
python3 social-meta-comment-moderation/scripts/ledger.py check-repeat \
  --ledger social-meta-comment-moderation/examples/sample-ledger.jsonl \
  --account-id https://example.com/u/shade_writer --threshold 2
```
