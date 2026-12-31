# 评论回复起草规范

配合 [`SKILL.md`](../SKILL.md) 使用。仅在用户发来评论截图或文字、要求起草官方回复时加载本页。删评巡检不要加载本页。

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

边界对照可查阅 [`examples/boundary-cases.md`](../examples/boundary-cases.md) 中的关键词互动与理性吐槽用例。
