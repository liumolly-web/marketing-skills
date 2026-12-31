# Dry-Run 样例汇报

以下为虚构数据，对应 `dry_run_mode: true` 的一次抽检。未执行真实删除，未写 `deleted` / `blocked` 台账。

## Meta 社媒控评巡检简报（2026-12-29 10:15）
- **巡检范围**：FB / IG 近 7 天帖子 + 固定帖 2 条 | **拟删**：3 条 | **拉黑**：0 人 | **暂留待人工**：2 条

### 1. 拟删清单与理由
| 平台 | 帖子 | 账号 | 原文/摘要（含译文） | 命中类别 | 备注（如是否连带官回） |
| :--- | :--- | :--- | :--- | :--- | :--- |
| instagram | https://example.com/p/dark-ad-01 | shade_writer | Catch canZer（咒人得癌症） | 2-变体咒骂 | 无官方回复 |
| facebook | https://example.com/p/organic-02 | lone_no | No | 3-独立否定短评 | `strict_ad_ops` 开启独立短否定删除 |
| instagram | https://example.com/p/dark-ad-01 | promo_bot | Certification courses, DM for API keys | 4-垃圾广告 | 父评论下无官回 |

### 2. 拉黑执行情况
- Dry-Run 不拉黑。`https://example.com/u/shade_writer` 若在后续真实巡检中再次被核实删除，再用台账核对是否达到阈值 2。

### 3. 暂留与未覆盖范围
- instagram / https://example.com/p/organic-02：一条无法判断语义的小语种残句，暂留待人工。
- facebook Dark Post `https://example.com/p/missing-dark`：Ads Manager 预览未能打开，未声称全量巡检完成。
