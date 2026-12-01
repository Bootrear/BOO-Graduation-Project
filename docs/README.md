# 文档导航

跨会话继续基线任务时，先读根目录 [AGENTS.md](../AGENTS.md)，再依次读取下列四份文档；从交接记录的唯一下一步继续，不依赖聊天记录。

| 恢复文档 | 用途 |
| --- | --- |
| [完整基线规格](BASELINE_SPEC.md) | 全部原始技术要求、公式、契约及验收边界 |
| [STEP2 跨语言规格](BASELINE_SPEC_V2.md) | 中英跨语言免翻译路线的公式、字段、边界、门禁与结论口径 |
| [STEP2 路线与复现](CROSSLINGUAL_RAG.md) | 固定 Qwen 资源、索引/查询/双语评测命令、P3 失败检查点和指标边界 |
| [STEP2 十条原文核对](STEP2_P3_REVIEW.md) | Codex 对真实答案/引用的事实核对；不是独立人工抽查 |
| [实施计划](IMPLEMENTATION_PLAN.md) | P00–P10 小阶段及验证/提交边界 |
| [进度](PROGRESS.md) | 分开记录实现、验证、进行中、待办及受阻 |
| [交接](HANDOFF.md) | Git 状态、执行证据、失败和唯一下一步 |
| [提交记录](COMMIT_LOG.md) | 每次提交的时间、任务名称与主要内容；新提交在表末追加一行 |
| [实验运行手册](EXPERIMENT_RUNBOOK.md) | GPU 机器上重跑 STEP1 探针集门禁的完整命令、判读规则与失败处理 |
| [检索四方案对照](RETRIEVAL_EXPERIMENTS.md) | 保留 DPR，独立比较混合检索、子问题检索、CWE 条目检索；一键运行与结果说明 |
| [原始任务输入](theprompt.md) | 用户给定的完整原始需求 |
| [STEP2 工作单](theprompt_2.md) | 交给远端实现会话的跨语言免翻译路线要求、约束、门禁与提交规范 |
| [环境记录](RUNTIME.md) | 独立环境、依赖与资源验证 |
| [CWE 契约](CWE_CONTRACT.md) | 实际支持格式、字段映射、稳定 ID 和真实解析统计 |

第一阶段执行依据为 BASELINE_SPEC；开题报告与技术路线图保持原样，属于更广的研究规划。

| 文档 | 用途 |
| --- | --- |
| [开题报告整理版](开题报告_整理版.md) | 研究目标、方法、实验及月度安排的依据 |
| [研究范围](研究范围.md) | 当前最低交付、约束与复用边界 |
| [总体技术路线图](figure1.png) | 报告图 1 |
| [Reader、MMR 与双模式衔接图](figure2.jpeg) | 报告图 2 |
| [主 README](../README.md) | 实际目录、实现状态与基础验证入口 |
| [模块职责](../src/cyber_qa/README.md) | 现有代码与待实现模块 |
| [数据规范](../data/README.md) | CWE 知识段、版本与更新计划 |
| [标注规范](../data/annotations/README.md) | 人工核验与按条目划分 |
| [实验规范](../experiments/README.md) | 两组对照、指标与复现记录 |
| [贡献记录](../CONTRIBUTIONS.md) | 前期基础、个人工作与完成证据 |

当前不包含正式实验结果、论文终稿或答辩材料；后续产生后再登记。

- [DPR 索引与资源恢复](RETRIEVAL.md)：P05 接口、完整性校验、建库与召回验收命令；执行状态见 PROGRESS。

- [Reader 对齐与跨度](READER.md)：P06 输入布局、分数、原文映射及真实验收。

- [普通回答与回退](ANSWERING.md)：P07 排序、选定证据边界与未校准规则。

- [统一 CLI 与运行记录](CLI.md)：P08 命令、共享编排、时间与失败产物。

- [真实端到端验收及质量限制](ACCEPTANCE.md)：P09 12 题、支持证据命中与新进程重载结果。

- [部署与复现](DEPLOYMENT.md)：P10 Linux 环境、资源、建库、查询与失败恢复。
