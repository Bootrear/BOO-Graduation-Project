# STEP2 中英平行问答数据集准备说明

这个目录提供字段样例和数据集设计建议，**不是正式数据集，也不能作为实验结果**。三个 `.sample.jsonl` 文件从现有 probe-v1 机器草稿拷贝并改成示例文件名，只展示字段组织方式；内容未经人工核验，`sample_only=true`，不得拿来训练、调参或报告测试指标。原 probe 文件没有修改。

## 推荐规模和划分

当前项目已冻结的正式评测目标是 **120 个语义问题对**：开发集 80 对、冻结测试集 40 对。每个语义问题对恰好含一条英文原问和一条人工复核的中文对应问，因此合计为 240 条语言记录：

| 集合 | 语义问题对 | 英文记录 | 中文记录 | 用途 |
| --- | ---: | ---: | ---: | --- |
| Development | 80 | 80 | 80 | 开发/选择检索策略、prompt、证据规则 |
| Frozen test | 40 | 40 | 40 | 最终一次性评估；不据此挑参数、改prompt或反复试验 |
| 合计 | 120 | 120 | 120 | 每对包含中、英文各一条 |

当前路线使用固定的预训练检索和生成模型，不做微调，因此**不需要传统意义上的 train 集**。80 对开发数据可直接称为 `dev`，用来改进和比较系统方案。如果需要多轮筛选方案，可在开始前把 dev 固定拆为 development 60 对与 validation 20 对；validation 是可选的开发集子集，不是训练集。若模型、prompt、阈值和方案都预先冻结，只做一次最终对照评估，则无需单独 validation，直接使用 80 对 dev 与 40 对 frozen test。若未来确实做监督微调，再另行准备规模足够的训练数据，不能把这 120 对小型评测集当作微调语料。

## 划分和双语配对

1. 先以**语义问题对**为单位分配 dev、test；如开发阶段需要独立验证，再把 dev 划为 development、validation 两部分。之后再生成或翻译双语问句。同一问题的英文/中文记录、答案事实、必需证据和所有相关 CWE 必须始终在同一集合。
2. 按 CWE 条目/来源分组切分；同一 CWE 尽量只在一个 split。若一道题依赖多个 CWE，先把这些条目连成一个组再切分，避免近重复或来源泄漏。完成分配后冻结 manifest 和文件 SHA-256。
3. 中英应是语义等价的人工核验对，不是逐词直译。保留源英文问句、中文问句、翻译/编写者、复核者和复核状态。不能只保证总记录数 1:1；要保证每个 `question_pair_id` 恰好各有一条 `en` 和一条 `zh`。
4. CWE passage ID 必须来自同一冻结快照（当前是 CWE 4.20）；必需证据应能直接支持标注的每个事实。保留多个合理支持段，区分必需和补充证据。
5. 当前生成、检索模型没有从此集训练。Dev 用于开发集决策；可选 validation 用于有限轮次的方案选择；test 保持封存，所有指标按语义问题对配对比较中英表现。

## 文件格式与字段

使用 UTF-8 JSON Lines（每行一个语言记录），不把整个数据集放进单个 JSON 数组。建议每个 split 一份文件。问题对共享 `question_pair_id`；`question_id` 在一个问题对中也可共享，但唯一键是 `(question_id, language)`。文件名样例：

- `dev.jsonl`：开发集，`split=dev`、`development_role=development`；
- 如需在开发中另设验证子集，可保存 `development.jsonl`（80 对中的60对）和 `validation.jsonl`（20对），两者的 `split` 均为 `dev`，`development_role` 分别为 `development` 和 `validation`；
- `test.jsonl`：冻结测试集，`split=test`、`development_role=null`。

每条记录沿用现有 QA 契约并增加配对/划分元数据：

- 标识：`question_id`、`question_pair_id`、`language`、`split`、`development_role`；
- 问题：`question`、`intent`、`answer_type`；
- 来源：`record_ids`、`source_snapshot`；
- 证据：`required_evidence_ids`、`optional_evidence_ids`；
- 参考事实：`gold_facts`，每个事实有稳定 `fact_id`、事实文本及 `supported_by` passage ID；
- 可接受答案：`answer_variants`；抽取题可填 `answer_span`，不可回答题需标注预期拒答及原因；
- 标注质量：`annotator`、`reviewer`、`status`、中文问句来源/翻译复核字段；
- 示例文件另有 `sample_only=true`，真实正式数据不能带此标记。

`gold_facts_language=en` 表示本样例的 fact 文本以英文为规范表述，两种语言记录共用同一事实 ID 和证据关系。正式项目可继续使用规范英文事实并由双语评审核验中文回答，也可增加 `localized_text`；不要因翻译而生成不同的 fact ID 或改变证据映射。

模型输入与 gold 标注分开。推理时只给模型问题和实际检索得到的证据，不能把 `gold_facts`、必需证据列表或答案变体放入 prompt。预测结果另存 `predictions.jsonl`，记录模型/配置版本、实际候选、所选证据、回答、引用、延迟和失败状态；不要回写覆盖标注文件。

## 样例文件

- `development.sample.jsonl`：一个 dev 语义问题对，含 en/zh 两行。
- `validation.sample.jsonl`：一个 validation 问题对。
- `test.sample.jsonl`：一个 test 问题对。

所有样例明确标为 `sample_only` 且沿用未复核 probe 草稿标签，只用于说明 schema。准备正式语料时重新人工核验并另建正式文件与 manifest，不要把样例改名后当作正式标注。

## 结果评估

### 检索

使用 `required_evidence_ids`（必要时也单独报告包含 optional 的结果）计算 Recall@N、Hit@N、MRR、Evidence Recall@K 和全部必需证据覆盖率。同时报告候选池召回上限，以及中英各自指标、同一问题对的配对差值和 bootstrap 置信区间。检索指标衡量证据是否找到，不衡量回答是否正确。

### 答案和引用

- 把模型输出原样保存，逐条核对每个 `gold_fact` 是否被正确表达、是否被所引 passage 直接支持；统计事实 precision/recall、无支持陈述比例、引用有效率、引用支持率、答案完整性和拒答正确率。
- 对引用同时报告编号/ID 是否存在、引用段是否支持所附陈述、是否覆盖必要事实。编号合法或词面重合不能单独证明语义蕴含。
- `single_span` 抽取答案可报 EM/F1；自由生成问答不把 BLEU/ROUGE 当主指标。可把自动语义分数或 LLM judge 作为辅助筛查，但测试集结论要由盲评人工标注支持，并报告评审人数和一致性（如 Cohen's kappa 或 Krippendorff's alpha）。
- 分别列出 English、Chinese 和中英配对差异；以语义问题对为 bootstrap 单位，不能把两种语言记录当成相互独立样本。
- 所有失败、空输出和拒答都留在分母，不能删除失败项或只统计成功回答。

## 执行顺序

先锁定 CWE 快照和标注指南 → 生成问题骨架 → 按条目分组分配 80/40 个 dev/test 语义问题对 → 写英文问题/事实/证据 → 生成或人工编写中文对应问 → 双语独立复核 → 冻结 test 和哈希 → 只在 dev 开发（如需可预留 validation 子集） → 一次性报告 frozen test。当前探针集尚未人工复核，不能替代这些正式步骤。
