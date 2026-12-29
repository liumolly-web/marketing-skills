# marketing-skills

Practical AI skills for marketers | 营销人的 AI 工具箱

面向营销与运营场景的可复用 AI Skill 合集。每个 Skill 以独立目录存放，核心文件为 `SKILL.md`，可直接交给支持 Skill 的 AI 助手加载使用。

## 如何使用

1. 打开下方目录中的目标 Skill，阅读 `SKILL.md`。
2. 若该 Skill 写明了使用前配置，按说明替换占位符；未要求配置的 Skill 可直接使用。
3. 将 Skill 提供给 AI 助手，按其中的规则与输出规范执行。

## Skill 目录

### Social & Meta Comment Moderation（社媒 / Meta 控评与回复）

- **文档**：[social-meta-comment-moderation/SKILL.md](social-meta-comment-moderation/SKILL.md)
- **解决痛点**：出海社媒和投流帖常被垃圾广告、宗教/政治刷屏、隐晦咒骂淹没，人工删不过来又怕误删客户提问；AI 回复又容易太像客服或乱编卖点。
- **核心能力**：内置 6 类实战删评边界与防误删规则（适配 Meta Business Suite 巡检），支持多语种去 AI 感回复起草（附中文译文、先审后发）。
- **使用前配置**：替换 `SKILL.md` 中的品牌名、FB/IG 评论收件箱链接、巡检范围及已授权产品信息即可。

### KOL Clip Edit (`kol-clip-edit`)

- **文档**：[kol-clip-edit/SKILL.md](kol-clip-edit/SKILL.md)
- **功能**：KOL / 达人竖屏视频短切片剪辑规则，含 5 个轻量无版权音效，支持钩子前置、按帧精剪和片尾 CTA 拼接；无需额外配置；输出可直接发布的竖屏 MP4 切片
- **素材**：`kol-clip-edit/assets/sfx/` 中的 `whoosh.wav`、`whoosh_down.wav`、`pop.wav`、`click.wav`、`ding.wav`
