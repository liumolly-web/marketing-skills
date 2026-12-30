# Social & Meta Comment Moderation（社媒 / Meta 控评与回复 Skill）

AI skill for moderating Facebook & Instagram comments in Meta Business Suite: auto-delete spam, trolls, hate speech, and political/religious noise without hurting real leads, and draft human-like multilingual replies for approval.

## 解决痛点

出海社媒和投流帖常被垃圾广告、宗教/政治刷屏、隐晦咒骂淹没，人工删不过来又怕误删客户提问；用普通 AI 起草回复又容易太像客服或乱编卖点。

## 核心能力

- **六类实战删评边界**：明确覆盖人身攻击/辱骂、变体拼写咒骂、独立否定短评、垃圾广告引流、政治刷屏、宗教文字及表情/国旗组合。第 3 / 6 类严格度由 `config.yaml` 的策略开关控制。
- **防误删与跨次累犯拉黑**：保护真实业务提问、正向互动与官方回复；用 `moderation-ledger.jsonl` 跨巡检累计，仅对核验后的重复作恶账号拉黑。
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

1. 进入 Skill 目录，复制配置模板：`cp config.example.yaml config.yaml`（也可把 `config.yaml` 放在工作区根目录）。
2. 只改 `config.yaml`：品牌名、Facebook / Instagram 评论收件箱、固定帖、已授权产品事实。**不要改 `SKILL.md`。**
3. 首次接入保持 `dry_run_mode: true`，跑 1–2 次只检不删，抽检「拟删清单与理由」后再改为 `false` 并授予常驻删评权限。
4. 将 Skill 交给支持 Skill 的 AI 助手，执行定时删评巡检或评论回复起草。后台操作细节见 `references/meta-suite-sop.md`。

## 文件结构

```
social-meta-comment-moderation/
├── SKILL.md                      # 删评 / 保留 / 拉黑 / 回复 / 汇报规则
├── config.example.yaml           # 品牌、收件箱、策略开关模板（复制为 config.yaml）
└── references/
    └── meta-suite-sop.md         # Meta Business Suite 排序、Dark Posts、展开预算、删评节流
```

运行后会在配置文件同目录追加 `moderation-ledger.jsonl`（跨会话累犯台账），无需手工创建。
