# 脚本入口

统一用户入口为 `python -m cyber_qa`，见 [部署指南](../docs/DEPLOYMENT.md)。脚本和 CLI 复用同一核心实现。

| 脚本 | 用途 |
| --- | --- |
| fetch_dpr_resources.py | 固定 revision tokenizer/权重下载、上游 LFS 校验、续传恢复 |
| preprocess_cwe.py | 固定 CWE 快照处理；同 CLI preprocess |
| build_dpr_index.py | DPR 原始向量索引；同 CLI build-index |
| check_dpr_retrieval.py | 真实双编码器、保存向量、重载召回校验 |
| check_dpr_reader.py | 单条/分批/反序对齐、原文跨度与真实选择校验 |
| check_baseline_smoke.py | 12 题真实普通问答、双策略、独立新进程重载 |
| make_probe_skeleton.py | 生成 probe-v1 的 40 题标注骨架与候选段落索引（确定性，仅标准库 + 项目解析器） |
| apply_probe_annotations.py | 把 `draft.v1.json` 合并进骨架，严格校验后写出 `qa.v1.jsonl` 并刷新清单哈希 |
| verify_probe_ids.py | 首次预处理后用真实 `passages.jsonl` 核对 probe-v1 的 `passage_id` |
| eval_retrieval.py | 纯检索诊断：必选证据的排名分布与 Recall@N 曲线（不跑 Reader） |
| eval_probe.py | 门禁评测：同一候选池下 Reader Top-5 与 MMR 的 Evidence Recall@5、冗余度、配对 bootstrap；支持 `--n` / `--lam` 覆盖 |
| compare_retrieval.py | 一键按顺序运行 DPR、混合检索、子问题检索、CWE 条目检索，默认 N=20/50/100；保留历史结果，输出 JSON/CSV/Markdown 对比；见[四方案实验说明](../docs/RETRIEVAL_EXPERIMENTS.md) |
| check_crosslingual_resources.py | STEP2 两个固定 Qwen revision 的上游 LFS 校验/下载 |
| build_crosslingual_index.py | STEP2 英文 CWE 的 Qwen3 原始向量余弦索引 |
| make_chinese_probe.py | 只用于离线派生未复核中文平行题；在线查询不导入/调用 |
| eval_crosslingual_retrieval.py | 中英文直接编码的 N20/50/100 召回、等价性和冗余门禁 |
| eval_crosslingual_mmr.py | 双语/两尺度/11档lambda的Top-K/MMR配对指标和95%CI |
| query_crosslingual.py | STEP2 单题或JSONL原问→检索/MMR→本地Qwen中文作答→确定性引用校验；JSON与英文原文并排Markdown；失败返回1且保留原始输出 |
| validate_raw_data.py | 旧完整起始快照校验（含 NVD/CAPEC/ATT&CK/KEV），不属于本基线必需资源 |

`make_probe_skeleton.py` 只读 `data/raw/cwe/cwec_v4.20.xml.zip`，输出
[probe-v1](../data/annotations/probe-v1/README.md) 的骨架、段落索引与清单；不需要 GPU、模型或索引。

真实验收脚本需要本地模型/数据/索引，缺失不能用合成结果代替。完整日志和 JSON 存 outputs/，不上传原始数据、权重或大索引。

STEP2 P3 当前为可运行的未通过检查点，详见[路线与失败记录](../docs/CROSSLINGUAL_RAG.md)，不能把成功生成或编号存在当成引用语义支持。
