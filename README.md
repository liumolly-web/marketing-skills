# marketing-skills

Practical AI skills for marketers | 营销人的 AI 工具箱

面向营销与运营场景的可复用 AI Skill 合集。每个 Skill 以独立目录存放，核心文件为 `SKILL.md`，可直接交给支持 Skill 的 AI 助手加载使用。

## 如何使用

1. 打开下方目录中的目标 Skill，阅读 `SKILL.md`。
2. 按该 Skill 的「使用前配置」替换占位符（账号名、后台入口、巡检范围等）。
3. 将配置后的 Skill 提供给 AI 助手，按其中的权限边界与输出规范执行。

## Skill 目录

### Social & Meta Comment Moderation (`social-meta-comment-moderation`)

- **文档**：[social-meta-comment-moderation/SKILL.md](social-meta-comment-moderation/SKILL.md)
- **做什么**：面向 Facebook、Instagram（Meta Business Suite）及其他社媒平台，按统一规则清理违规评论、处理边界情况、对重复作恶账号执行拉黑，并起草需人工确认的官方回复。
- **使用前需配置**：品牌 / 账号名称、各平台评论收件箱入口、默认巡检范围（最近 7 天）、可选的重点固定帖 URL、可选的已授权产品事实清单，以及默认汇报语言。
- **输出内容**：命中删除标准的评论清理结果、拉黑情况说明、暂留与未覆盖范围汇报，以及供人工审核的自然语言官方回复草稿（默认只起草、不代发）。
