# STEP2 中英跨语言路线与当前验收

当前状态：**P0–P2 已完成探索性验证；P3 已实现并完成真实推理，但引用门禁未通过；P4 交付文档与旧路径审计已完成；STEP2 整体验收仍未通过。**
规格见 [BASELINE_SPEC_V2](BASELINE_SPEC_V2.md)，原始要求见 [theprompt_2](theprompt_2.md)。英文 DPR/Reader 抽取路径继续通过原 CLI 使用。本路线不替代其“答案为原文子串”的结构保证。

## 准备与建库

按 [原部署指南](DEPLOYMENT.md) 准备 Python 3.12、固定 CWE 4.20 快照和既有依赖，再安装独立资源依赖：

```bash
.venv/bin/python -m pip install -r requirements-crosslingual.txt
.venv/bin/python scripts/check_crosslingual_resources.py --download
.venv/bin/python scripts/build_crosslingual_index.py \
  --snapshot data/processed/cwe-v1 \
  --model-dir models/crosslingual/Qwen--Qwen3-Embedding-0.6B/97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3 \
  --config configs/crosslingual-models.v2.json \
  --output data/processed/crosslingual-index-v2-final --device cuda --batch-size 16
```

索引输出目录必须不存在；已有最终索引直接加载，不重建或删除。冻结资源：

| 资源 | revision / 摘要 |
| --- | --- |
| Qwen/Qwen3-Embedding-0.6B | `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3` |
| Qwen/Qwen2.5-7B-Instruct | `a09a35458c702b33eeacc393d103063234e8bc28` |
| CWE 快照 | `cwe:88e4eab3cc54f16611040a0e528d7a128253426e90ee5054327fd28449fee393` |
| 5748×1024 float32 原始向量文件 | `734393d803ed2a31de8c39a17f09e69b61462191d34d27009e3337f39c8b9fa2` |

新查询入口每次向 Hugging Face 请求固定 revision 元数据，核对所有 LFS 文件的长度/SHA-256，并用上游 Git blob ID 核对运行配置、tokenizer、词表和权重分片映射。权重不匹配、缺失、模型输出 missing/unexpected keys、索引/语料/revision 不兼容均拒绝加载。元数据网络错误最多尝试 3 次；不接受仅本地自签收据。模型文件通过 `local_files_only=True` 加载，无服务、无凭据。

2026-12-01 实测：RTX 4090 24GB，Python 3.12.11、torch 2.9.1+cu128、transformers 4.57.1。Qwen3 6 个、Qwen2.5 11 个运行文件通过上游 LFS/Git 核对；两个真实模型 state dict 精确加载，索引重新加载通过。无需新增推理依赖，`requirements-inference.txt` 保持冻结。2026-12-03 P4 复验时，两个固定 revision 的全部本地 LFS 权重文件仍与上游大小和 SHA-256 一致；5748×1024 索引哈希/快照/revision 校验及重载通过，Qwen3 CUDA 查询真实输出 1024 维向量。

### 2026-12-11：在现有 Conda 环境恢复数据与索引

本次机器的依赖安装在 `/usr/local/miniconda3/envs/py312/bin/python`：torch 2.9.1+cu128、transformers 4.57.1、tokenizers 0.22.2、numpy 2.5.4、huggingface_hub 0.36.2；RTX 4090/CUDA 可用。项目 `.venv` 隔离且缺少这些推理依赖，不能混用两个 Python。下面使用已有 Conda 环境和 `PYTHONPATH=src`，无需重复安装依赖。

仓库根目录执行以下命令；两个输出目录必须尚不存在。固定 CWE 4.20 ZIP 已在本地，其 SHA-256 与部署指南一致，因此复用文件。若文件缺失，先按部署指南下载并核对 SHA-256。没有可靠下载收据，本次不传 `--receipt`，保留 `acquired_at=null`、`acquired_at_basis=unknown`。

```bash
# 固定快照的分段依赖 DPR 分词器；此命令只获取配置/分词器，不下载 DPR 权重。
PYTHONPATH=src /usr/local/miniconda3/envs/py312/bin/python scripts/fetch_dpr_resources.py
PYTHONPATH=src /usr/local/miniconda3/envs/py312/bin/python scripts/preprocess_cwe.py \
  --raw data/raw/cwe/cwec_v4.20.xml.zip --output data/processed/cwe-v1
PYTHONPATH=src /usr/local/miniconda3/envs/py312/bin/python scripts/build_crosslingual_index.py \
  --snapshot data/processed/cwe-v1 \
  --model-dir models/crosslingual/Qwen--Qwen3-Embedding-0.6B/97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3 \
  --config configs/crosslingual-models.v2.json \
  --output data/processed/crosslingual-index-v2-final --device cuda --batch-size 16
```

实测：969 条 CWE、5454 个来源单元、5748 段；快照 ID 与上表一致，`passages.jsonl` SHA-256 为 `a20e52c87054121dcfe3dfbf78f5399df3deb2d5c638e747f145facc82c71525`，与原冻结语料字节一致。索引为 5748×1024 float32 原始向量、零段落截断，向量 SHA-256 与上表历史索引完全一致。新进程通过快照、文件哈希、全部段落及 ID 顺序对齐校验。

真实查询命令（再次运行时换一个尚不存在的输出目录）：

```bash
PYTHONPATH=src /usr/local/miniconda3/envs/py312/bin/python scripts/query_crosslingual.py \
  --question 'SQL注入的定义是什么？' --language zh --device cuda \
  --output outputs/cwe-index-restore-20261211/sql-query
```

两模型上游身份校验、加载、20 候选检索、5 段 MMR 和中文生成完成；Top-3 包含 CWE-89 description。退出码 1、`citation_validation_failed`：5 句中 4 句的引用范围及词面检查通过，末句“现有资料无法确认”无引用。资源恢复完成不等于 P3 引用/语义验收通过；本轮未改代码、参数、prompt 或校验规则。校验记录和原始回答保存在忽略目录 `outputs/cwe-index-restore-20261211/`，用户先前的 `outputs/manual-test-1/` 保留。

## 查询与输出

单题：

```bash
.venv/bin/python scripts/query_crosslingual.py \
  --question '用户控制的文件名如何影响文件系统操作？' \
  --language zh --device cuda --output outputs/crosslingual-query-new
```

固定按文件顺序取前 10 题（不按结果挑题）：

```bash
.venv/bin/python scripts/query_crosslingual.py \
  --questions data/annotations/probe-v1-zh/qa.v1.zh.jsonl --limit 10 \
  --language zh --index data/processed/crosslingual-index-v2-final \
  --snapshot data/processed/cwe-v1 --model-root models/crosslingual \
  --device cuda --output outputs/crosslingual-zh10-new
```

`--language en` 接受英文原问，输出仍用中文；`--n` 和 `--lam` 可覆盖检索数和未调优 lambda。所有输出目录必须是新目录。

- `manifest.json`：开始/结束、源码 SHA-256、数据哈希、加载时间、上游文件核对、真实设备、模型身份与版本。
- `per_question.jsonl`：每题原问、候选、MMR 步骤、连续编号的选中证据/完整来源、原始回答、逐句校验、prompt、token IDs、输入/输出 token 数和耗时。每题立即落盘。
- `summary.json`：按全部生成句子做 micro 汇总，另外保留失败题数与状态分布；不能用仅成功题作完整验收。
- `answers.md`：中文原始回答与编号英文原文/URL/locator 并排表格，保留失败状态。

退出码 0 仅表示全部查询通过当前结构及词面检查；否则为 1，结果仍保存。初始化失败保存 manifest 和失败原因。已有目录不覆盖。证据不足、空候选、K=0、候选不足 K、引用失败、输出长度用尽分别记录；数量不代表充分性。

## 实现契约

在线模块只接收原始 `question`，与离线 `chinese_probe` 翻译器无导入/调用关系；QA 不读取 gold 标签。trace 的原问和 UTF-8 SHA-256 必须一致，直接构造 Qwen3 指令前缀后编码。8192-token 检索预算，超长明确失败，不截断原问。

`Rel` 是 Qwen3 问题/英文段落余弦，完整候选池一次 min-max；`Sim` 为同模型段向量的非负余弦，默认对全部非对角 pair 池内 min-max，epsilon=1e-12。`PreparedPool` 适配共享 `selection/mmr.py:select_mmr()`，逐轮最大冗余逻辑未复制。适配器内使用 v1 兼容字段，但新 JSON 显式输出 `relevance_normalized/relevance_raw`，没有 Reader 分数字段；不加载 Reader 或由 LLM 打分。N=20/K=5/λ=.5 未调优。

生成只读取最终 MMR 证据，编号按选择顺序从 1 开始。固定配置 [crosslingual-generation.v2.json](../configs/crosslingual-generation.v2.json)：temperature=0、top_p=1、max_tokens=512、do_sample=false、num_beams=1、repetition_penalty=1、top_k=50（贪心时采样参数不参与选择），输入上限 7680 token，总预算 8192；超长失败，原文不截断。Transformers 对 temperature=0 的贪心模式发出 ignored 警告，实际由 `do_sample=False` 确定贪心。

当前 prompt ID 为 `cwe-evidence-zh-v4-sentence-atomic`，要求仅依据给定原文、简体中文、每句编号、证据不足明说“现有资料无法确认”，并请求逐句简短英文原文锚点。模型未稳定遵循，**未验收**。prompt 没有使用 gold；本轮在同一探索性 probe 上排查输出契约，不能作为独立提示词效果评测或宣称调优成功。

本地 provider 为 `local_transformers`。`response_model_id/revision` 来自与上游核对一致且精确加载的本地模型；`runtime_model_path` 记录实际对象路径，身份不匹配失败。没有服务器返回值，故 `server_model_id=null`，不伪造服务器声明。每次保存实际渲染 prompt/hash、原始响应/token IDs、finish_reason 和关联 response ID。

确定性引用规则冻结于 `answering/citations.py`，版本 `citation-lexical-v2`：按中文句界/换行和后接空白或结尾的 ASCII 句点切句，紧随句末的 `[n]` 归前句；提取长度≥3的 ASCII 字母数字词、CWE ID 和汉字二字窗口，过滤固定小停用词表，只与所引段落的 `text` 比较。元数据标题/ID 不制造重合；多引用句按所引原文并集做弱检查，同时保留每个引用的重合词。范围内编号率、无引句率、有引句弱支持率分别按冻结分母计算；分母为 0 返回 null 及原因。逐句保留越界、缺引、格式错误、无词面支持，绝不改写或自动补引用。

## 门禁结果与失败记录

P1 与 P2 是 2026-11-27 的历史真实模型结果，本轮没有改写/重算历史产物：

| 门禁 | 数字 | 状态 |
| --- | --- | --- |
| P1 英语 Recall@20/50/100 | .650/.725/.8125，高于旧 DPR 的 90% 线 | 探索性通过 |
| P1 中文 Recall@20/50/100 | .5875/.6875/.775；中英等价性 .9371428571 | 探索性通过 |
| P1 池内余弦 | .599–.636，对照 DPR .857 | 已报告 |
| P2 λ=.5 英语 pool-minmax / raw 的 Recall 差及95% CI | +.0125 `[-.0753,.1000]` / +.0375 `[-.025,.100]` | 无显著正向优势 |
| P2 λ=.5 中文 pool-minmax / raw 的 Recall 差及95% CI | −.050 `[-.125,.0125]` / −.025 `[-.0625,0]` | 无显著正向优势 |
| P2 双语×两尺度×11档 λ | λ=1 均与 Top-K 完全同序 | 已完成 |

P3 本轮真实运行全部使用相同前 10 题 probe-001…010、相同索引/MMR 和生成解码参数；只改变显式版本化 prompt。原始产物均保留在忽略的 outputs，不提交：

| 输出目录 | prompt | 生成/检查题数 | 全检查通过题数 | 有效编号率 | 无引句率 | 带引句弱支持率 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `outputs/step2-p3-zh10-20261201` | v2 | 10/10 | 0/10 | 37/37=100% | 6/37=16.22% | 4/31=12.90% |
| `outputs/step2-p3-zh10-v3-20261201` | v3-grounded-anchor | 10/10 | 8/10 | 31/31=100% | 2/33=6.06% | 31/31=100% |
| `outputs/step2-p3-zh10-v4-20261201` | v4-sentence-atomic | 0/0 | 0 | null | null | null |
| `outputs/step2-p3-zh10-v4-retry-20261201` | v4-sentence-atomic | 10/10 | 0/10 | 32/32=100% | 16/48=33.33% | 3/32=9.375% |

第三行因上游 API TLS EOF 在加载校验前失败，无生成；有限重试后第四行完成真实推理，不能把重试成功当引用验收通过。当前源码对应最后一行，而非表现更好的中间 v3。所有完成推理的题均 EOS 结束，没有用 token 截断掩盖输出失败。v4 的 probe-004/008/010 输出了字面 `[n]`，按 malformed/无有效编号记录；有效编号率的 100% 仅是**数字 citation occurrence** 的范围检查，不能掩盖其它格式失败。

原文核对见 [10 条 Codex 核对记录](STEP2_P3_REVIEW.md)，明确不是用户要求的独立人工抽查。P3 未通过且人工抽查未完成。P4 已完成路线文档、导航、资源/索引加载审计和英文旧路径回归；这不会改变 P3 或 STEP2 整体验收状态。后续恢复动作仍是解决输出约束/直接支持问题，并对至少10道中文原问重新做真实验收和独立人工抽查。

## 可重放评测与恢复

以下历史 P1/P2 入口保留，重跑时换新输出目录：

```bash
.venv/bin/python scripts/eval_crosslingual_retrieval.py \
  --device cuda --n 20 50 100 --output outputs/crosslingual-gate-new
.venv/bin/python scripts/eval_crosslingual_mmr.py \
  --device cuda --n 20 --k 5 --output outputs/crosslingual-mmr-new
```

第一条默认中英文都直接编码，第二条两种语言/尺度均扫描 λ=0…1，结果包含逐题及配对 bootstrap CI。中文平行题是离线机器翻译稿，全部原英文标注字段保留，未人工复核；在线无翻译。40 题不是论文测试集，英文基线与历史产物不得改写。

验证与英文路径恢复命令：

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m compileall -q src scripts
git diff --check
.venv/bin/python scripts/check_baseline_smoke.py \
  --device cuda --output outputs/v1-smoke-new
.venv/bin/python scripts/eval_probe.py \
  --device cuda --n 20 --out outputs/v1-probe-new.json
.venv/bin/python scripts/eval_retrieval.py \
  --device cuda --out outputs/v1-retrieval-new.json
```

### STEP2-P4 交付审计（2026-12-03）

本阶段运行记录（RTX 4090/CUDA；运行产物写入被忽略的 `outputs/`）：

- `.venv/bin/python -m pytest -q`：`223 passed in 65.64s`；`.venv/bin/python -m compileall -q src scripts`：退出 0。
- 本文列出的10个用户入口 `--help` 检查：全部退出 0。仓库脚本目录还包含 `validate_raw_data.py` 数据校验辅助程序，它不是带 `--help` 的 CLI，不属于入口扫描。
- `.venv/bin/python scripts/check_crosslingual_resources.py --config configs/crosslingual-models.v2.json --model-root models/crosslingual`：退出 0；固定 Qwen3 与 Qwen2.5 revision 身份一致，所有本地权重分片大小/SHA-256 匹配上游。
- 新进程调用 `load_index` 后实际加载本地 Qwen3 并 CUDA 编码 `What causes SQL injection?`：索引 5748×1024，快照/revision 检查通过，查询向量为 1×1024，前三条为 CWE-943 extended description、CWE-89 description、CWE-89 common consequences。
- `.venv/bin/python scripts/check_baseline_smoke.py --device cuda --output outputs/p4-final-v1-smoke`：12题普通英文流程及新进程重载均通过；必选支持段入池 4/12，两策略各选中 3/12；不代表语义准确率已校准。
- `.venv/bin/python scripts/eval_retrieval.py --device cuda --out outputs/p4-final-v1-retrieval.json`：40题真实英文 DPR 检索退出 0，Recall@20/50/100 = `.275/.438/.500`。
- `.venv/bin/python scripts/eval_probe.py --device cuda --n 20 --out outputs/p4-final-v1-probe-N20.json`：40题真实英文筛选流程退出 0；Recall@20=`.275`，Top-K/MMR Recall@5 均 `.200`，MMR 与 Top-K 平局40/40，平均池余弦 `.857`；与历史指标一致。题集未人工复核，结果仅作探索性诊断。
- `git diff --check` 通过。`D:answers.md` 和 `install.sh` 是原有未跟踪文件，均保留且未纳入提交。

P4 的文档、导航、复现命令和英文旧路径回归审计完成。P3 引用门禁仍是当前版本10/10失败，独立人工抽查仍未完成；因此只能关闭 P4 交付审计，不能宣布 STEP2 或中文生成链路验收通过。

目前部署/CLI 是可运行的未通过检查点，不能标记完整 STEP2 验收通过。弱重合尤其无法评价中英语义蕴含；即便加英文锚点能提高该比率，也不能证明中文陈述受支持。正式 120 题、人工题集复核、开发集参数/提示词确定和独立测试仍在后续范围。
