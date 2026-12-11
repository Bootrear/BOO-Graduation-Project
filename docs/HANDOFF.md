# 跨会话交接

当前本机资源状态见本文末尾“2026-12-11 本机 CWE 与跨语言索引恢复”；后续 P3 输出契约工作仍遵循“STEP2-P4 当前交接”的未通过边界。此前章节保留历史状态。

## 当前仓库状态

- 分支：`step1/dataset-optimization`，远端 `origin/step1/dataset-optimization`。
- 本轮 R01 开始时 HEAD：`16fc82aa57bd67684eaad182654bd9f9bfb5b3a3`，开始时工作区除保护文件外干净；`install.sh` 原有未跟踪且保持未改动。
- 新增独立检索实验，不修改原 DPR 主线、baseline 配置、原评测代码/文件、DPR 向量索引或冻结 MMR 公式。变更及算法契约见 [RETRIEVAL_EXPERIMENTS.md](RETRIEVAL_EXPERIMENTS.md)。
- R01 主提交：`56208ff358d7196e8c7aa2698c3f1e0634adfc0c`；文档收尾提交：`28277b2d1c2c4277ee32c5979a207d4930409c87`。推送后 `git fetch origin step1/dataset-optimization`、`git rev-parse HEAD`、`git rev-parse origin/step1/dataset-optimization` 与 `git ls-remote --heads origin step1/dataset-optimization` 均核验为 `28277b2d1c2c4277ee32c5979a207d4930409c87`。本次核验收尾文档写入时 HEAD 与最近已核验提交均为该哈希。

## R01 交付内容

- `src/cyber_qa/experiments/retrieval.py`：保留基线 DPR 的独立 BM25+DPR RRF、规则子问题 DPR RRF、预测 CWE 条目内排序+全库保底。
- `src/cyber_qa/experiments/comparison.py`：逐题共享 Reader/Top-K/MMR/普通回答，宏/微指标、分组、配对 bootstrap、失败记账与历史基线核对。
- `scripts/compare_retrieval.py`：一键四方案，默认 N=20/50/100，每次建立新输出目录，复制只读旧基线，逐题 JSONL 与汇总 JSON/CSV/Markdown。
- `tests/test_retrieval_experiments.py`：20 项实验边界、检索隔离、指标及 CLI 回归。
- `docs/RETRIEVAL_EXPERIMENTS.md` 及 README/导航/计划/进度：命令、算法参数、控制变量、结果与限制。
- 用户要求的远端更新前置 Git 状态：当前分支起始 HEAD=`16fc82aa57bd67684eaad182654bd9f9bfb5b3a3`，`origin/step1/dataset-optimization` 同步；无远端新提交。

## 验证与真实实验

- `.venv/bin/python -m pytest -q tests/test_retrieval_experiments.py`：`20 passed`。
- `.venv/bin/python -m pytest -q`：`155 passed in 5.18s`。
- `compileall`、比较脚本 `--help`、`git diff --check`：通过。
- `.venv/bin/python scripts/compare_retrieval.py --device cuda --output outputs/retrieval-comparison-v1-final`：完成 480/480，manifest 为 `completed`，12 组×40 题均成功。第二次运行与首轮非计时汇总完全相同。
- 每个 N 的 DPR replay 为 `matched`；候选池、gold ID、Top-K/MMR 顺序与历史逐题一致，Reader logit 最大差异为 0，logit 容差字段也通过。
- 最终运行 stdout/stderr：`outputs/retrieval-comparison-v1-final.log`。所有 outputs 被 gitignore；旧 `probe-eval-N20/50/100.json`、原 eval 脚本、`docs/theprompt.md` 与 `install.sh` SHA-256 在实现前后保持不变。
- 已完成首轮结果的核心表已写进 PROGRESS；探针 40 题全部 `auto_drafted_needs_human_review`。结论仅作探索性诊断，不能声称答案准确率或正式算法有效性。

## 已知实测与限制

最终运行仍为四方案×N20/50/100 共 480 题全部成功；新 DPR 与历史 20/50/100 的 pool、Top-K/MMR 顺序逐题相同，Reader relevance 最大差值为 0。混合检索将 Recall@N 从 DPR 的 27.50/43.75/50.00% 提高到 73.75/85.00/91.25%，而 MMR Recall@5 为 38.75/33.75/22.50%；CWE 层级 Recall@N 为 40/60/70%，MMR Recall@5 为 26.25/22.50/26.25%；子问题 Recall@N 为 30/45/52.5%，MMR Recall@5 为 20/21.25/25%。差异与 CI 的完整数字、全覆盖率与方法限制见 PROGRESS 和运行产物。单段/多段与普通答案语义正确性不可从未复核标签推出。

复核发现并修正 `historical_check` 的判定：现同时区分候选/选择结构一致和 Reader logit 在 1e-6 内一致；对应测试避免浅拷贝造成的假阳性。最终完整重跑刷新 manifest 的源码哈希。

## 阶段状态

R01 已完成、提交并推送核验。实验 manifest `status=completed`、12 个组合全部在 `completed_runs`、逐题均成功、DPR replay 三个 N 均 matched；全套测试和受保护哈希检查通过。`install.sh` 仍为原有未跟踪文件，不纳入提交。

最终完成后，无新的实现工作。下一阶段是否人工复核标注或拓展正式评测，待用户指定；不可把本机机器草稿结果当作正式测试。

## 恢复检查命令

```bash
git status --short
git branch -vv
git log -1 --format=fuller
.venv/bin/python -m pytest -q
cat outputs/retrieval-comparison-v1-final/manifest.json
cat outputs/retrieval-comparison-v1-final/comparison.md
git push origin step1/dataset-optimization
git fetch origin step1/dataset-optimization
git rev-parse HEAD
git rev-parse origin/step1/dataset-optimization
git ls-remote --heads origin step1/dataset-optimization
```

更新时间：2026-11-24T10:26:16+08:00（北京时间）。

## STEP2 当前交接

### 当前分支与提交

- 分支：`step2/crosslingual-rag`，远端：`origin/step2/crosslingual-rag`。
- STEP2-DOC 提交：`f6d68e86286a53c6517e69a50815b1fd87977c84`，时间 `2026-11-26T16:19:25+08:00`。
- `git push -u origin step2/crosslingual-rag`、`git fetch origin step2/crosslingual-rag` 后，`git rev-parse HEAD`、`git rev-parse origin/step2/crosslingual-rag` 与 `git ls-remote --heads origin step2/crosslingual-rag` 均为 `f6d68e86286a53c6517e69a50815b1fd87977c84`。
- 本收尾提交会更新交接文件；提交后其 HEAD 使用 `git rev-parse HEAD` 获取，不在内容中自引用。

### 本阶段目标

完成 STEP2-DOC：冻结跨语言免翻译规格、拆分可恢复小阶段、记录阶段 0 自检结果，并先提交推送恢复文档；不实现模型或新代码。

### 已修改文件

- `docs/BASELINE_SPEC_V2.md`：新增 STEP2 完整规格，包含跨语言余弦、Rel/Sim 归一化、MMR、索引/候选/作答/引用字段、边界、提示词、平行题集与 P0–P4 门禁。
- `docs/BASELINE_SPEC.md`：顶部新增 v2 链接，v1 原文未重写。
- `docs/IMPLEMENTATION_PLAN.md`：追加 STEP2-DOC、P0A/P0B、P1、P2A/P2B、P3、P4。
- `docs/PROGRESS.md`：追加 STEP2 五类状态、文件用途和北京时间时间线。
- `docs/HANDOFF.md`：追加本 STEP2 交接信息。
- `docs/README.md`：新增 v2 规格导航。
- `docs/COMMIT_LOG.md`：回填 STEP2-DOC 提交短哈希并追加远端核验提交行。

### 已运行命令及结果

- `git fetch origin && git switch step1/dataset-optimization && git pull --ff-only`：首次 pull 遇 TLS 中断，重试后 `Already up to date`。
- `test -f docs/theprompt_2.md`、`git show 92b1543 -- docs/theprompt_2.md`：通过，文件由 `92b1543` 引入。
- `git status --short`：仅有受保护未跟踪 `install.sh`。
- `git branch -vv`、`git remote -v`、`git log --oneline -5`：分支/远端/最近历史已登记。
- `git switch -c step2/crosslingual-rag && git push -u origin step2/crosslingual-rag`：成功。
- 阶段 0 硬件/资源检查：磁盘约 27G 可用；torch `2.9.1+cu128`；`torch.cuda.is_available()` 为 `False`；`nvidia-smi -L` 无 GPU 行；`models/` 只有 DPR；`data/processed` 已有 v1 快照和索引。
- `git diff --check`、`git diff --cached --check` 通过；冻结文件 SHA-256 未变化；STEP2-DOC 提交已推送且三值核验一致。本收尾提交尚未创建。

### 当前失败或阻塞

- 本机没有可见 NVIDIA GPU，内存约 4 GiB；STEP2 Qwen3/Qwen2.5 真实索引和 7B 推理不能在此环境宣称通过。
- STEP2 两个模型资源尚未获取，必须等待可用 GPU/服务和上游资源访问；不能用模拟模型或本地自记哈希替代。
- `install.sh` 是已有保护项，必须保持未跟踪，不得清理或提交。

### 下一步应执行的唯一具体动作

开始 STEP2-P0A：核查两个固定 Qwen 模型仓库的上游 revision、权重文件大小/SHA-256 与 tokenizer 元数据，并据此实现独立资源校验/获取契约；若无法获得可真实推理的硬件或服务，只完成可验证的上游资源部分并如实保持后续推理受阻。

## STEP2 当前恢复记录（2026-11-27，取代上方旧环境快照作为当前状态）

### 当前分支与提交

- 分支：`step2/crosslingual-rag`，跟踪 `origin/step2/crosslingual-rag`。这是恢复时已存在的分支，本次从 `step1/dataset-optimization` 切换并确认 `git pull --ff-only` 为 `Already up to date`；没有重复创建分支。
- P0A/P0B 主提交 `758e5cf9cf15e2ceb5d33769f8cfda34ca4051ef` 已推送；`git fetch origin step2/crosslingual-rag` 后本地 HEAD、`origin/step2/crosslingual-rag` 和 `git ls-remote --heads origin step2/crosslingual-rag` 三值均为该哈希。
- P1A 提交 `2d8c1975086adecf338b84f219d22a2f601e7020` 已推送；`git fetch origin step2/crosslingual-rag` 后本地 HEAD、`origin/step2/crosslingual-rag` 与 `git ls-remote --heads origin step2/crosslingual-rag` 三值均为该哈希。
- P1B 门禁提交 `4cedbcaf46d6a03b771d54826ff0b9bc1cf576e3` 已推送；`git fetch origin step2/crosslingual-rag` 后本地 HEAD、`origin/step2/crosslingual-rag` 与 `git ls-remote --heads origin step2/crosslingual-rag` 三值均为该哈希。
- 本次门禁核验文档收尾提交创建前 HEAD：`4cedbcaf46d6a03b771d54826ff0b9bc1cf576e3`；本次文档提交自身哈希提交后用 `git rev-parse HEAD` 获取并再次核验。

### 本阶段目标

- 刷新阶段 0 环境记录，保留现有 STEP2 恢复文档和 P0A 草稿；然后按计划核验资源清单/校验器及两个固定模型的上游元数据。

### 已修改文件

- `docs/BASELINE_SPEC_V2.md`：追加 2026-11-27 硬件/磁盘/CUDA 实测，保留 11-26 历史快照。
- `docs/PROGRESS.md`：区分 P0A 元数据验证、单元测试、尚未完成的 7B 权重获取和未执行的模型推理。
- `docs/HANDOFF.md`：记录 P0A 命令结果、下载中断、当前远端核验和唯一下一步。
- `docs/COMMIT_LOG.md`：补录恢复文档提交并追加 P0A checkpoint 行。
- `configs/crosslingual-models.v2.json`：记录两个模型 ID 与不可变 Hugging Face revision。
- `scripts/check_crosslingual_resources.py`：查 Hugging Face 上游 LFS 元数据、核对本地字节数/SHA-256，增加固定 revision 下载入口。
- `tests/test_crosslingual_resources.py`：验证上游身份/LFS 元数据、本地哈希及固定 revision 下载参数。
- `requirements-crosslingual.txt`：单独固定 `huggingface_hub==0.36.2`。
- `src/cyber_qa/crosslingual_resources.py`：抽取共享 Hugging Face pinned revision 上游 LFS 元数据核验逻辑。
- `src/cyber_qa/retrieval/crosslingual.py`、`src/cyber_qa/retrieval/__init__.py`：Qwen3 last-token 编码、索引文件写入/哈希/加载校验、同空间 cosine 检索。
- `scripts/build_crosslingual_index.py`：真实快照索引构建 CLI。
- `tests/test_crosslingual_index.py`：索引兼容性、哈希篡改、非法向量和排序回归。
- `src/cyber_qa/experiments/chinese_probe.py`、`scripts/make_chinese_probe.py`、`tests/test_chinese_probe.py`、`data/annotations/probe-v1-zh/README.md` 与 `qa.v1.zh.jsonl`：用固定 Qwen2.5-7B 离线派生中文问题平行集，核对所有非 question 字段/source hash，标为机器翻译且未人工复核。
- `install.sh` 未修改且未纳入提交；模型目录保持忽略。

### 已运行命令及结果

- `git switch step2/crosslingual-rag && git pull --ff-only`：成功；分支已存在且当时与远端一致。
- 阶段 0 自检：RTX 4090 24GB、磁盘可用 25G、Torch `2.9.1+cu128 True`；`models/dpr`、`cwe-v1`、`dpr-index-v1` 存在。
- `.venv/bin/python -m pytest -q tests/test_crosslingual_resources.py`：先 `5 passed`，补充下载路径回归后 `7 passed`。
- `.venv/bin/python scripts/check_crosslingual_resources.py --config configs/crosslingual-models.v2.json --model-root models/crosslingual`：退出 0。两个 Hugging Face revision 身份匹配；Embedding 模型权重和 tokenizer 文件均匹配上游大小/SHA-256；7B 四个分片上游大小/摘要已读取，本地缺失。
- `.venv/bin/python scripts/check_crosslingual_resources.py --help`：退出 0，`--download` 帮助显示正常。
- `.venv/bin/python scripts/check_crosslingual_resources.py --config configs/crosslingual-models.v2.json --model-root models/crosslingual --download`：已启动后按用户要求中断，退出 130；只留下约 512MB 的两个 `.incomplete` 分片缓存，未有完整 7B 权重。当前无下载进程。
- `git check-ignore -v models/crosslingual/Qwen--Qwen2.5-7B-Instruct`：命中 `.gitignore:21:models/`。
- 7B 模型已由用户从 ModelScope 获取；资源检查器实测四个 `model-0000*-of-00004.safetensors` 字节数/SHA-256 全部与 Hugging Face pinned revision 上游 LFS 元数据一致，Qwen3 权重与 tokenizer 也一致。
- 两套 tokenizer 用 Transformers `4.57.1`、`local_files_only=True` 加载成功；Qwen3 的真实 CUDA 试编码输出 2×1024 有限单位向量。Qwen2.5-7B `bfloat16` 在 RTX 4090 加载成功并完成 80-token 贪心生成探针（不是 P3 端到端或质量验收）。
- `.venv/bin/python -m pytest -q tests/test_crosslingual_index.py tests/test_crosslingual_resources.py`：`14 passed`；构建器 `--help` 和相关 `compileall` 通过。
- `.venv/bin/python scripts/build_crosslingual_index.py --snapshot data/processed/cwe-v1 --model-dir models/crosslingual/Qwen--Qwen3-Embedding-0.6B/97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3 --config configs/crosslingual-models.v2.json --output data/processed/crosslingual-index-v2-final --device cuda --batch-size 16`：退出 0，真实编码 5748 段、1024维 float32，0 段截断；最终 `vectors_sha256=734393d803ed2a31de8c39a17f09e69b61462191d34d27009e3337f39c8b9fa2`，索引目录被 `.gitignore` 排除。较早的 `crosslingual-index-v2` 是归一化试建产物，后续只使用 `crosslingual-index-v2-final` 原始向量索引。
- 新进程调用 `load_index` 通过文件哈希、snapshot 和 model revision 检查；再用真实 Qwen3 对英文 `What causes SQL injection?` 和中文 `SQL 注入是如何产生的？` 查询，Top-3 都包含 CWE-89 description；未计作 P1 Recall 门禁。
- `.venv/bin/python -m pytest -q`：`169 passed in 4.82s`；`.venv/bin/python -m compileall -q src scripts` 和 `git diff --check` 均通过。
- `.venv/bin/python -m pytest -q tests/test_chinese_probe.py`：`9 passed in 1.41s`；平行题 CLI help 与 compileall 通过。
- `.venv/bin/python scripts/make_chinese_probe.py --input data/annotations/probe-v1/qa.v1.jsonl --output data/annotations/probe-v1-zh/qa.v1.zh.jsonl --model-dir models/crosslingual/Qwen--Qwen2.5-7B-Instruct/a09a35458c702b33eeacc393d103063234e8bc28 --device cuda --max-new-tokens 96`：退出 0，真实 Qwen2.5-7B 翻译 40/40 条。实际产物 `validate_parallel` 全字段检查通过；英文源 SHA-256=`bdc2999481cf8680ecfa5cc2ba621947f41bade931e7e23057d54ec3ceca7ebf`，源文件没有差异。翻译题未经人工复核。
- `.venv/bin/python -m pytest -q tests/test_crosslingual_gate.py tests/test_chinese_probe.py tests/test_crosslingual_index.py`：`22 passed`；评测 CLI `--help`、compileall 通过。
- `.venv/bin/python scripts/eval_crosslingual_retrieval.py --english data/annotations/probe-v1/qa.v1.jsonl --chinese data/annotations/probe-v1-zh/qa.v1.zh.jsonl --index data/processed/crosslingual-index-v2-final --snapshot data/processed/cwe-v1 --model-dir models/crosslingual/Qwen--Qwen3-Embedding-0.6B/97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3 --output outputs/crosslingual-gate-v2 --device cuda --n 20 50 100`：退出 0，英语/中文各 40 题真实直接编码；Recall@20/50/100 英语 `.650/.725/.8125`，中文 `.5875/.6875/.775`；中英等价性 `.9371428571`；门禁 verdict `retrieval_gate_pass_exploratory_only`。英文 DPR 历史基线 `.275/.4375/.5` 的 90%线 `.2475/.39375/.45` 均超过。平均池余弦英语 `.6364/.6188/.5986`、中文 `.6306/.6151/.5981`，低于历史对照 `.857`。详细逐题结果只在忽略的 `outputs/crosslingual-gate-v2/`。
- `.venv/bin/python -m pytest -q`：`184 passed in 5.04s`；`compileall` 和 `git diff --check` 通过。
- P1B 实际输出保存在 `outputs/crosslingual-gate-v2/summary.json` 与 `per_question.jsonl`，均在忽略的 outputs 中，不提交模型/索引/运行结果。
- 恢复文档提交 `69676b4265cb19622ba7625961ac6ede46b0d9b1` 已推送；首次 fetch 遇 TLS 握手中断，重试后 `HEAD`、跟踪分支与 `ls-remote` 三值一致。
- 首次 Git 提交因未设置 author identity 失败；重试使用 `Codex <codex@localhost>` 的单次 `git -c` 参数，未修改全局 Git 配置。

### 当前失败或阻塞

- P0A/P0B/P1A 实测通过，P1B 按探索性探针指标达到工作单门槛；P2 MMR 与 P3 ≥10 题回答/引用校验仍待实现和验证。中文题集未经人工复核，P1 数字不能作为论文结论。当前无已知硬件阻塞。
- 磁盘剩余约 11GB；后续 P1/P2 输出应继续写入被忽略的 `outputs/`，不得复制模型或索引。

### 下一步应执行的唯一具体动作

进入 STEP2-P2A：新增 v2 配置/适配器，显式从 Qwen 检索余弦一次性归一化完整候选池相关性，并用 Qwen 同空间段向量生成 Sim；默认对所有非对角 Sim_raw pair 值池内 min-max。用适配器显式构造现有 `PreparedPool` 并调用冻结的 `select_mmr()`，不得改写 `selection/mmr.py`。测试空池、K=0、不足 K、单候选、全同分、NaN/Inf、零向量、lambda 两端、lambda=1 Top-K 完全一致及 Sim 增量等价；本步不扫描真实题集，也不改英文 baseline-v1。

更新时间：2026-11-27T10:57:00+08:00（北京时间）。

## STEP2-P2A 交接（2026-11-27）

### 当前分支与提交

- 分支：`step2/crosslingual-rag`，跟踪 `origin/step2/crosslingual-rag`。
- P2A 代码提交 `5d89c3cbe9e650dace94bbd3bb9b486e4343329c` 已推送；`git fetch origin step2/crosslingual-rag` 后本地 HEAD、`origin/step2/crosslingual-rag` 和 `git ls-remote --heads origin step2/crosslingual-rag` 三值均为该哈希。
- 本次远端核验文档提交创建前 HEAD：`5d89c3cbe9e650dace94bbd3bb9b486e4343329c`；文档提交自身哈希将在提交后更新到 HANDOFF。

### 本阶段目标与已修改文件

- 目标：把 Qwen 检索余弦和同空间向量显式适配到既有 `PreparedPool`/`select_mmr()`，不修改冻结 `src/cyber_qa/selection/mmr.py`。
- `src/cyber_qa/selection/crosslingual_mmr.py`：新增 `crosslingual-rag-v2` 配置对象、完整候选池检索相关性归一化、Qwen 冗余构造及既有 MMR 调用适配；支持默认池内 min-max 与 raw 两种 Sim 尺度。
- `configs/crosslingual-rag.v2.json`：记录 v2 默认参数，`lambda_weight=0.5` 且 `untuned`。
- `tests/test_crosslingual_mmr.py`：7 项测试覆盖空池、K=0、不足 K、单候选、全同分、NaN/Inf、零向量、归一化溢出、lambda=1 Top-K 等价、两种 Sim 尺度及增量/逐轮参考等价。
- `docs/PROGRESS.md`、`docs/HANDOFF.md`、`docs/COMMIT_LOG.md`：本阶段验证分类、交接信息和提交记录。

### 已运行命令及结果

- `.venv/bin/python -m pytest -q tests/test_crosslingual_mmr.py`：`7 passed`。
- `.venv/bin/python -m pytest -q`：`191 passed in 4.85s`。
- `.venv/bin/python -m compileall -q src scripts`：退出 0。
- `git diff --check`：通过。
- 本阶段验证为适配器单元/选择器参考实现回归；没有执行真实模型/真实题集筛选，真实推理和真实端到端状态不变。

### 当前失败或阻塞

- 无代码或硬件阻塞。P1 探针题未经人工复核，后续结果仍只能作为探索性诊断；磁盘/模型索引约束沿用上文记录。

### 下一步应执行的唯一具体动作

进入 STEP2-P2B：新增评测脚本，读取现有索引和中英平行探针，对同一批真实 Qwen3 检索候选池比较 Retrieval Top-K 与 MMR；扫描 lambda=0 到 1，并在默认 pool-minmax 与 raw Sim 下记录逐题结果、Recall@5/全覆盖/Hit/冗余/分歧及配对 bootstrap 95% CI。先只完成评测实现和可验证的脚本/指标测试，再按阶段计划运行真实双语评测；不得把未复核 40 题写成论文结论。

更新时间：2026-11-27T11:10:00+08:00（北京时间）。

## STEP2-P2B 交接（2026-11-27）

### 当前分支与最新已核验提交

- 分支：`step2/crosslingual-rag`，远端为 `origin/step2/crosslingual-rag`。
- P2B 主提交 `9a99364064c97a07de8b4a4f661805b087e6640d` 已推送；推送后本地 HEAD、跟踪分支与 `git ls-remote` 三值均为该哈希。
- 本次文档收尾提交创建前 HEAD：`9a99364064c97a07de8b4a4f661805b087e6640d`；此处为最近一次远端核验哈希。

### 本阶段目标与已修改文件

- 目标：在同一真实检索候选池上，对中英 Top-K/MMR 比较两种相似度尺度和 lambda 0.0–1.0，并报告配对 bootstrap CI。
- `src/cyber_qa/experiments/crosslingual_mmr_eval.py`：新增逐题指标、lambda/scale 汇总及确定性配对 bootstrap。
- `scripts/eval_crosslingual_mmr.py`：新增真实双语评测 CLI；直接编码原问题、加载固定 Qwen3 与索引。
- `tests/test_crosslingual_mmr_eval.py`：新增评测统计、lambda=1 选择一致和空选择序列化测试。
- `docs/PROGRESS.md`、`docs/HANDOFF.md`、`docs/COMMIT_LOG.md`：记录阶段实测、边界与提交。
- `outputs/crosslingual-mmr-v2/`：真实逐题/汇总结果，受 `.gitignore` 排除，不提交。

### 已运行命令及结果

- `.venv/bin/python scripts/eval_crosslingual_mmr.py --english data/annotations/probe-v1/qa.v1.jsonl --chinese data/annotations/probe-v1-zh/qa.v1.zh.jsonl --index data/processed/crosslingual-index-v2-final --snapshot data/processed/cwe-v1 --model-dir models/crosslingual/Qwen--Qwen3-Embedding-0.6B/97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3 --output outputs/crosslingual-mmr-v2 --device cuda --n 20 --k 5`：退出 0；真实 Qwen3 英/中各 40 题；11 个 lambda × 两个 Sim 尺度；每个语言/尺度的 lambda=1 与 Top-K 逐题同序。
- lambda=.5 英文 pool-minmax Recall@5 `.450` vs Top-K `.4375`，paired diff `.0125`，95% CI `[-.0753,.1000]`；英文 raw `.475` vs `.4375`，diff `.0375`，CI `[-.025,.100]`。中文 pool-minmax `.4125` vs `.4625`，diff `-.050`，CI `[-.125,.0125]`；中文 raw `.4375` vs `.4625`，diff `-.025`，CI `[-.0625,0]`。没有任一结果支持 MMR 的正向显著优势；不能声称优于 Top-K。40 题机器译稿未复核，所有结论仅探索性。
- `.venv/bin/python -m pytest -q tests/test_crosslingual_mmr_eval.py`：`3 passed`；`.venv/bin/python -m pytest -q`：`194 passed in 4.97s`。
- `.venv/bin/python scripts/eval_crosslingual_mmr.py --help`、`.venv/bin/python -m compileall -q src scripts`、`git diff --check`：通过。
- 首次真实 CLI 运行在将索引额外元数据直接传给 `Passage` 时失败（`embedding_truncated` 非 dataclass 字段）；适配器已改为按 `Passage` 契约字段筛选，回归通过，后续真实运行退出 0。没有当前失败/阻塞。

### 当前失败或阻塞

- 无当前代码/资源阻塞。探针题未人工复核，结果不得用于论文结论或调优测试集。

### 下一步应执行的唯一具体动作

进入 STEP2-P3：实现独立中文问答 CLI/模块，使用本地 Qwen3 对中文原问题直接检索，不调用翻译器；调用 P2A MMR 选证据；加载本地 pinned Qwen2.5-7B-Instruct 生成中文答案；实现确定性逐句编号/范围/词面弱支持校验。先做纯函数回归与 CLI help，再用至少 10 个中文探针真实端到端运行并记录逐条抽查事实；题集未人工复核的限制必须保留。

更新时间：2026-11-27T11:17:00+08:00（北京时间）。

## STEP2-P3 恢复进行中（2026-12-01T09:30:18+08:00）

- 写入时 HEAD / 最近远端三值核验：`01f23c41ee2b103ece0a4937af5cd94faaf06d1c`；分支 `step2/crosslingual-rag`。
- 目标：只新增中文原问检索→共享 MMR→本地固定 Qwen2.5-7B 生成→确定性引用检查及专属 CLI，先纯函数回归再真实至少 10 题；不修改 v1/R01 保护资产。
- 当前实测：RTX 4090 24GB、torch 2.9.1+cu128 / transformers 4.57.1、CUDA 可用、内存 64GiB、磁盘余量 11G；两模型与索引目录在场，仍须本轮上游及加载复验。
- 保护文件 SHA-256 已保存于忽略的 `outputs/step2-resume-20261201/protected-hashes.json`；`install.sh` 保持原有未跟踪状态。
- 唯一下一步：实现 P3 新模块/CLI/纯函数回归，完成后真实推理并逐条记账。独立人工抽查未完成，不能由代码或 Codex 原文核对冒充。

## STEP2-P3 当前唯一交接：未通过检查点（2026-12-01T10:05:27+08:00）

此节取代上方历史的“下一步”作为当前恢复入口；此前P0–P2仍按历史事实记录。

### 分支、写入时HEAD及远端

- 当前分支：`step2/crosslingual-rag`，远端：`origin/step2/crosslingual-rag`。
- 写入时HEAD / 最近实际三值核验提交：`01f23c41ee2b103ece0a4937af5cd94faaf06d1c`（2026-12-01恢复时fetch、HEAD、跟踪分支、ls-remote一致）。本检查点尚未提交；提交后的实际HEAD必须用`git rev-parse HEAD`取得，再推送核验，不自引用。

### 阶段目标与文件

- P3原始目标：原问直接Qwen检索→共享MMR→本地固定Qwen中文生成→确定性引用校验及至少10题事实抽查。**代码/单元/真实模型推理已完成，当前10/10引用门禁失败，独立人工抽查未完成，整体未验收。**
- 新增：`src/cyber_qa/answering/citations.py`，`generation/__init__.py`、`generation/crosslingual.py`，`pipeline/crosslingual.py`，`scripts/query_crosslingual.py`，`configs/crosslingual-generation.v2.json`，三份对应tests。
- 修改：`crosslingual_resources.py`及其tests（上游Git blob元数据/至多3次有限重试）；根/docs/scripts/configs/data annotations导航；PROGRESS/HANDOFF/COMMIT_LOG。
- 文档：`docs/CROSSLINGUAL_RAG.md`包含路线/契约/固定参数/命令/全部运行数字；`docs/STEP2_P3_REVIEW.md`包含10条Codex原文核对，明确不是独立人工审核。
- `install.sh`仍原有未跟踪；23保护资产hash一致，模型/索引/原始数据/输出/日志未提交，未修改机器网络配置。

### 验证命令与实际结果

- `.venv/bin/python -m pytest -q tests/test_citations.py tests/test_crosslingual_generation.py tests/test_crosslingual_pipeline.py tests/test_crosslingual_resources.py`：最终`36 passed in 2.96s`。
- `.venv/bin/python -m pytest -q`：最终`223 passed in 6.11s`；`.venv/bin/python -m compileall -q src scripts`、`git diff --check`通过。
- `check_crosslingual_resources.py`：上游两个revision匹配，全部LFS本地存在且SHA-256/大小匹配；新查询加载核对Qwen3的6个、Qwen2.5的11个运行文件的上游LFS/Git身份。
- 两模型真实精确state dict加载，5748×1024索引/快照/corpus/tokenizer/revision重新检查通过；本地`server_model_id=null`，没有虚构服务端返回。
- 新旧9个CLI help均退出0（详见`outputs/step2-resume-20261201/cli-help.json`）。
- `.venv/bin/python scripts/check_baseline_smoke.py --device cuda --output outputs/step2-resume-20261201/v1-smoke`：退出0，12题+新进程重载passed；支持召回4/12、两策略选中3/12，历史质量限制保持。
- `.venv/bin/python scripts/eval_probe.py --device cuda --n 20 --out outputs/step2-resume-20261201/v1-probe-N20.json`：退出0，40题，Recall@N=.275、Top-K/MMR Recall@5=.2、0胜0负40平，pool cosine=.8571025692；40题pool/Top-K/MMR顺序与本机历史N20结果逐项一致。
- `.venv/bin/python scripts/eval_retrieval.py --device cuda --out outputs/step2-resume-20261201/v1-retrieval.json`：退出0，Recall@20/50/100=.275/.4375/.5。
- P3真实命令（三次同样前10题，完整命令见路线文档）：`query_crosslingual.py --questions data/annotations/probe-v1-zh/qa.v1.zh.jsonl --limit 10 --language zh --index data/processed/crosslingual-index-v2-final --snapshot data/processed/cwe-v1 --model-root models/crosslingual --device cuda --output <新目录>`。
- `outputs/step2-p3-zh10-20261201`：v2，10条推理完成/引用通过0；数字编号率100%、无引句率16.22%、弱支持12.90%。
- `outputs/step2-p3-zh10-v3-20261201`：v3，10条推理完成/引用通过8；数字编号率100%、无引句率6.06%、弱支持100%。仍有漏引/长英文引文切句，不是验收通过，不以此替代当前版本。
- `outputs/step2-p3-zh10-v4-20261201`：上游API TLS EOF，初始化退出1，无推理；修复有限重试后下一次完整运行。
- **当前源码对应**`outputs/step2-p3-zh10-v4-retry-20261201`：10条推理完成/引用通过0；48句、数字引用32/32范围有效、无有效引用16/48、弱支持3/32，退出1；全部EOS结束。manifest的56份Python源码hash与当前源码一致。

### 阻塞与下一步（唯一）

当前阻塞不是资源：prompt输出没有稳定遵守逐句有效编号/英文原文锚点，且原文核对发现无直接支持的推断、否定与遗漏；独立人工抽查10条未完成。按AGENTS无法完成阶段时停止扩展，保存未完成checkpoint；P4只登记现有文档/英文回归事实，不标完成。

**唯一下一步：恢复P3，在独立开发语义下定位并解决生成输出契约问题，然后用不按结果筛选的至少10道中文原问重跑`query_crosslingual.py`并逐条核验引用直接支持；所有失败完整留档，独立人工抽查保持待完成，验收通过前不进入新功能或关闭P4。** 不得放宽冻结引用规则、静默修答案、挑出中间v3的8题冒充10题通过，或继续在未复核probe上挑最优参数并声称泛化。

新目录示例：`outputs/step2-p3-resume-new`。若仅恢复同步：`git push -u origin step2/crosslingual-rag` → `git fetch origin step2/crosslingual-rag` → 比较`git rev-parse HEAD`、`git rev-parse origin/step2/crosslingual-rag`、`git ls-remote --heads origin step2/crosslingual-rag`。

### P3检查点推送已核验（2026-12-01T10:08:09+08:00）

- P3未完成检查点提交：`3218709250e29632d8e3dc20bcb6f80b60fa17e2`，提交时间`2026-12-01T10:06:25+08:00`，已推送`origin/step2/crosslingual-rag`。
- `git push -u origin step2/crosslingual-rag`和`git fetch origin step2/crosslingual-rag`退出0；`git rev-parse HEAD`、`git rev-parse origin/step2/crosslingual-rag`、`git ls-remote --heads origin step2/crosslingual-rag`均为`3218709250e29632d8e3dc20bcb6f80b60fa17e2`。
- 本次同步核验文档写入时HEAD/最近实际核验提交为上述完整hash；包含本条的文档提交自身hash提交后用`git rev-parse HEAD`取得并再次推送/核验，不在内容自引用。
- 当时阶段为P3未通过检查点；后续P4审计状态见本文末尾。工作区保护文件均保留。

## STEP2-P4 当前交接：交付审计已完成（2026-12-03）

### 分支、HEAD 与工作区

- 分支：`step2/crosslingual-rag`，跟踪 `origin/step2/crosslingual-rag`。
- 本次P4核验文档写入时HEAD：`3b044dc2a4b8cdbbf8f8cf80b7435706d3916e2f`；该提交为P4审计提交，且已推送和完成远端三值核验。
- 开始时工作区有未跟踪的 `D:answers.md` 和受保护的 `install.sh`。二者均未改动、未暂存、未提交。

### P4完成内容

- `docs/CROSSLINGUAL_RAG.md`：补充资源/索引复核、英文路径回归命令、实际数字及P3/整体验收限制。
- `README.md`、`docs/README.md`：标示P4交付审计完成，同时标示STEP2整体验收未通过。
- `docs/PROGRESS.md`、`docs/HANDOFF.md`、`docs/COMMIT_LOG.md`：记录验证、文件用途、时间线和P3唯一恢复动作。
- `scripts/README.md`、`data/annotations/README.md` 已含P3在线/离线边界和CLI用途，审计确认与当前实现一致，无需改写。

### 本次验证结果

- `.venv/bin/python -m pytest -q`：`223 passed in 65.64s`；`.venv/bin/python -m compileall -q src scripts`：通过。
- 10个用户CLI入口的 `--help` 均通过。`validate_raw_data.py` 是数据校验辅助脚本，不作为CLI入口。
- `check_crosslingual_resources.py` 对两固定revision完成上游身份和所有本地权重文件大小/SHA-256检查，退出0。
- 新进程重新加载5748×1024跨语言索引，校验快照、revision、索引文件哈希；加载Qwen3后实际CUDA编码查询，返回1×1024向量，Top-3包含CWE-89 description。
- 英文12题普通问答及新进程重载通过，支持段入池4/12、两策略选中3/12；40题旧检索 Recall@20/50/100=`.275/.438/.500`；旧筛选评测 Recall@20=`.275`、Top-K/MMR Recall@5均`.200`、40/40平局、池余弦`.857`。这些题集未经人工复核，结果只是探索性诊断。
- `git diff --check` 通过。真实模型/索引/结果均留在本地忽略目录，没有加入提交。

### P4提交与远端核验

- P4审计提交：`3b044dc2a4b8cdbbf8f8cf80b7435706d3916e2f`，提交说明 `docs(step2): complete P4 delivery audit`。
- `git push -u origin step2/crosslingual-rag` 与 `git fetch origin step2/crosslingual-rag` 均退出0。随后 `git rev-parse HEAD`、`git rev-parse origin/step2/crosslingual-rag` 和 `git ls-remote --heads origin step2/crosslingual-rag` 均为 `3b044dc2a4b8cdbbf8f8cf80b7435706d3916e2f`。
- 后续记录此远端核验结果的文档提交哈希，在提交后通过 `git rev-parse HEAD` 获取并再次推送核验；不制造自引用。

### 状态与唯一下一步

P4交付审计完成。P3仍未通过：当前中文输出版本10/10引用门禁失败，独立人工抽查未完成；因此STEP2整体仍未验收。

**唯一下一步：恢复P3输出契约问题，对至少10道不按结果筛选的中文原问重新运行真实链路，逐条检查引用是否直接支持陈述，再完成独立人工事实抽查。** 不得放宽冻结规则、静默修答案或用中间版本替代当前失败结果。

## 跨语言评测集说明样例（2026-12-03补充）

### 当前题集方案（后续用户确认，优先于下方早期方案记录）

- dev 160对、冻结test 40对；每对包含英文和中文各一条，总计400条语言记录。
- dev题型配额：单方向可回答96、多问题融合32、近域拒答16、远域乱提问16。test配额：24、8、4、4。
- 固定预训练模型不微调；当前不设置train或validation。只用dev开发，方案冻结后一次性评估test。
- 13个来源方向用于分层抽样；是否“语料可回答”须依据冻结CWE快照中的实际支持证据判断。多问题融合题需标注子问题、事实和各自支持段；近域/远域拒答分别标注与统计。
- 细则已写入 `data/annotations/formal-crosslingual-v1/README.md`。正式题集尚未创建；既有 `.sample.jsonl` 均为未复核probe格式样例。

### 早期方案记录（已由上方当前方案取代）

- 当前项目的正式评测规模沿用既定目标：120个语义问题对，开发80对、冻结test 40对；每对各一条英文和中文记录。当前不微调模型，不需要train集；validation是可选的dev子集。
- 目录 `data/annotations/formal-crosslingual-v1/` 新增 schema 说明及development/validation/test三份中英配对 `.sample.jsonl`。样例基于未复核 probe 草稿，标记 `sample_only=true`，不构成正式数据。用户澄清不做微调后，样例已去掉train命名；dev为主推荐，validation为可选子集。
- 本补充写入时HEAD为 `241890fc8ca946b2096b45c250f1fa50a8858ab3`。格式检查和 `git diff --check` 通过；没有新增或运行模型评估。
- 样例文件提交 `d67016b7b00f73486357a147be0b323a2a03a1f6` 已推送；push/fetch后 `git rev-parse HEAD`、`git rev-parse origin/step2/crosslingual-rag`、`git ls-remote --heads origin step2/crosslingual-rag` 三值一致。
- 划分说明修正提交 `9bb00792d133ab6d4a1fc1afcd786dc1cb2211c6` 已推送，dev/test修订后本地 HEAD、跟踪分支和 `ls-remote` 三值一致。
- P3仍是STEP2唯一需要恢复的实施阶段：按前述下一步修复引用/支持门禁并完成人工抽查。

本轮更新记录：用户确认dev 160对/test 40对及四类题型配额。修改正式评测集README、目录导航、PROGRESS和HANDOFF，说明validation样例为旧格式遗留并将早期120对方案标为历史。验证 `git diff --check` 通过；未运行模型评估。写入时HEAD/最近远端核验提交为 `a9b23c3098537a43f7480586b01687fa0254526b`。方案提交 `7684bc4254662f49e1eadb5a27ff39ff831ae4a5` 已推送；随后更新交接核验记录的提交 `2a6107664774b2442406dd1d0801d43207deca11` 也已推送，push/fetch后本地HEAD、`origin/step2/crosslingual-rag` 与 `git ls-remote` 三值均为该哈希。

## 2026-12-11 本机 CWE 与跨语言索引恢复

- **本轮目标**：用户要求按文档补齐本机 CWE 数据及 STEP2 索引；恢复完成，不扩展 P3 prompt/引用修复。
- **分支与提交**：`step2/crosslingual-rag`。本记录写入前 HEAD/跟踪分支为 `066095a5ba216c3bd32b4dc847373942d51a582b`，本轮 `git ls-remote --heads origin step2/crosslingual-rag` 核验相同。包含此记录的提交自身哈希在提交后用 `git rev-parse HEAD` 读取并核验远端。
- **运行环境**：`/usr/local/miniconda3/envs/py312/bin/python`，以 `PYTHONPATH=src` 导入本项目；torch 2.9.1+cu128、transformers 4.57.1、tokenizers 0.22.2、numpy 2.5.4，RTX 4090/CUDA 可用。`.venv` 缺推理依赖且隔离，不能直接用 `.venv/bin/python` 执行查询；本轮未修改两个环境。
- **资源结果**：现有 CWE 4.20 ZIP 哈希通过；`fetch_dpr_resources.py` 获取三角色各 4 个配置/分词器文件，未获取 DPR 权重；`preprocess_cwe.py --raw data/raw/cwe/cwec_v4.20.xml.zip --output data/processed/cwe-v1` 退出 0，5748 段、冻结 snapshot ID/语料 SHA-256 完全一致。无可靠收据，acquired_at 保持 null/unknown。
- **建库结果**：`build_crosslingual_index.py` 按路线文档使用固定 Qwen3、CUDA、batch-size=16 输出 `data/processed/crosslingual-index-v2-final`；退出 0，5748×1024、0 截断、向量 SHA-256 与历史完全一致。新进程校验 `load_snapshot/load_index`、所有段落内容、ID 顺序、文件哈希和模型 revision 通过；详细 JSON 在 `outputs/cwe-index-restore-20261211/`。
- **单题结果**：`query_crosslingual.py --question 'SQL注入的定义是什么？' --language zh --device cuda --output outputs/cwe-index-restore-20261211/sql-query` 完成检索、MMR、生成及校验，Top-3 包含 CWE-89 description；退出 1 的原因是末句无引用，状态 `citation_validation_failed`，不是资源缺失。5 句中 4 句的编号范围/词面检查通过。原始回答及所有失败记录保留，不改写答案、不放宽门禁，P3 仍未通过。
- **变更与验证**：仅修改路线文档、PROGRESS/HANDOFF/COMMIT_LOG；数据/分词器/索引/输出在忽略目录，`install.sh` 及源码/配置不变。没有重跑全套单元测试；使用实际资源复现、字节校验和单题运行验证，`git diff --check` 通过。
- **实际时间线（Asia/Shanghai）**：2026-12-11 15:59–16:01:40 完成资源校验、预处理、CUDA 建库、新进程重载和真实单题。原先 `outputs/manual-test-1/` 是用户已有失败记录，保留不动；再次查询须换新输出目录。
- **下一步**：本次补资源任务已完成。后续开发恢复仍为 P3 输出契约问题：定位末句缺引等现象，按已有规则完成至少 10 道无结果筛选的中文问题复验及独立人工核查；不得把本次资源恢复称为 P3 整体验收通过。
