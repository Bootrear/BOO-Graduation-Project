# 人工核验与数据集划分规范

依据[开题报告](../../docs/开题报告_整理版.md)，至少构建 120 道人工核验题，开发集 80 题、冻结测试集 40 题。当前目录尚无正式题目或完成核验的数据集。

## 题目范围与字段

优先使用与英文 DPR 模型匹配的 CWE 英文原文和英文问题，覆盖定义、后果、检测与缓解。中文题需另行验证并单独记录结果。每题建议以 JSONL 保存：

| 字段 | 内容 |
| --- | --- |
| `question_id`、`question`、`language` | 题号、问题及语言 |
| `intent`、`record_ids` | 题型与所有支持来源条目 ID |
| `answer_type` | `single_span` 或 `multi_passage` |
| `answer_variants`、`gold_facts` | 可接受答案与需要核对的关键事实 |
| `required_evidence_ids`、`optional_evidence_ids` | 必要和补充知识段；事实与支持段的对应关系须可追溯 |
| `source_snapshot` | 固定知识库版本与清单引用 |
| `split` | `dev` 或 `test` |
| `annotator`、`reviewer`、`status` | 实际标注、核验人员及状态，不虚构独立复核 |

## 划分与冻结

1. 人工检查问题可由指定快照回答，核对答案、必要事实与来源原文。
2. **按来源条目分组划分**，同一 CWE 条目不得同时出现在开发集和测试集；多条目题的全部支持条目应在同一组，避免跨集泄漏。
3. 保存题目 ID、条目 ID、划分清单及文件哈希。先满足 80／40 题及题型覆盖要求，再冻结测试集。
4. MMR λ、分数尺度、模型配置、证据不足规则及提示词只在开发集确定；冻结测试集不用于调参。
5. 单跨度题可补充 EM/F1；综合题以事实、完整性及来源支持核验为主。证据编号存在不能替代支持关系检查。

## 探针集 probe-v1（STEP1，尚未标注）

[probe-v1/](probe-v1/README.md) 是 40 道**探针**题骨架，用来先判定"在需要多段证据的题型上
MMR 能否赢 Reader Top-K"，再决定是否值得投入正式 120 题。它 `split` 为 `probe`，
**不属于**开发集 80 / 冻结测试集 40，不参与调参记账。

骨架已填条目、题型模板、`answer_type` 与候选段落 ID；问句与 `gold_facts` 目前是
**机器起草、待人工复核**的草稿（`qa.v1.jsonl`，`status=auto_drafted_needs_human_review`，
`reviewer=null`）。生成方式、复核标准与管线命令见该目录 README。

## 本次技术冒烟题

`baseline_smoke.v1.json` 保存 12 道来自固定 CWE 4.20 描述字段的英文题与支持原文。Codex 逐条核查，未进行独立人工复核；不属于正式 120 题或开发/测试划分，未用于调参。实际结果与明显质量限制见 [ACCEPTANCE.md](../../docs/ACCEPTANCE.md)。

## STEP2 中文平行稿

[probe-v1-zh](probe-v1-zh/README.md) 从冻结英文40题离线派生中文question，非question标注字段保持原样，机器翻译未经人工复核。该离线组件不进入在线QA链路。P3按文件顺序取前10题真实生成，原始回答、引用检查失败和Codex核对见[路线记录](../../docs/CROSSLINGUAL_RAG.md)及[核对表](../../docs/STEP2_P3_REVIEW.md)；后者不能冒充独立人工抽查，也未将题集改标为human_reviewed。

## STEP2 正式双语评测数据准备

[formal-crosslingual-v1](formal-crosslingual-v1/README.md) 说明 120 个语义问题对（开发80、冻结测试40）、无需微调时的 dev/test 用法、可选 validation 子集、中英逐对平衡、JSONL字段契约及检索/生成评估方法。目录中的 `.sample.jsonl` 只示范格式，复用未复核 probe 草稿并标记 `sample_only=true`，不是正式数据。
