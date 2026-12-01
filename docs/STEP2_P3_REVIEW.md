# P3 真实 10 题的原文核对记录

核对者：Codex；**不是独立人工审核**，`independent_human_review=not_performed`。没有修改中文平行题集/gold。

对象是最终当前源码对应 `outputs/step2-p3-zh10-v4-retry-20261201/per_question.jsonl` 的前 10 题；全部运行并记录，未排除失败题。引用编号是每题局部编号，passage ID/英文完整原文/URL/locator/snapshot 在原始 JSONL 和 `answers.md` 中。下表只是逐条可核对事实，未计算“语义准确率”。

| 题号 | 对最终回答和被引英文原文的核对事实 | 局限/失败 |
| --- | --- | --- |
| probe-001 | `[1]` CWE-428 原文含 `C:\Program.exe`、`elevate privileges`、`WinExec`；回答的文件例子/提升权限与此相符；`[2]` CWE-646 含扩展名误分类、PHP 和资源耗尽等后果 | 8句中6句无非停用词重合；相关段落内容不保证所有句子均有直接支持 |
| probe-002 | `[2]` CWE-116 原文说明未正确编码导致数据被解释成控制信息/metadata，与首句含义对应 | 次句用 `[3]` CWE-354 的 checksum 未校验来声明“无法确认不正确编码的直接完整性后果”；该段没有明确支持这种缺失判断；2句均弱检查失败 |
| probe-003 | `[3]` CWE-129 明列 Read Memory、Modify Memory、Crash、Execute Unauthorized Code or Commands，支持这些已列影响 | 最后一句引用 `[5]` 声称无法确认写内存，但 `[3]` 已列 Modify Memory；回答内部存在遗漏/矛盾；6句均无词面重合 |
| probe-004 | `[4]` CWE-134 原文列任意代码、buffer overflows、denial of service、incorrect data representation | 模型5句均输出字面 `[n]`，无法建立数字引用映射；不能替模型改为 `[4]` 或称引用正确 |
| probe-005 | `[1]` CWE-311 明确写省略加密允许向双方通信流注入数据 | 回答却只输出4句“现有资料无法确认”并引其它段落，没有回答可由 `[1]` 支持的数据注入部分；4句均弱失败 |
| probe-006 | 回答引用 `[5]` CWE-826 的 still-used resource 被释放/重新用途内容 | `[5]` 没有直接写 Non-Repudiation；把该资源释放描述连接到问题的非抵赖后果没有直接依据；1句弱失败 |
| probe-007 | `[1]` CWE-601 明写恶意重定向/恶意软件/keylogging/steal credentials；`[2]` CWE-1022 明写修改 window.opener.location；`[4]` CWE-601 明写对输入不可修改的错误假设 | 只有含 window.opener/location 的句子通过词面检查；最后引用 reflection attack 来声明“无法确认关联”没有直接支持此否定判断；6句中5句弱失败 |
| probe-008 | `[3]` CWE-665 明写未初始化 array index 造成 crash/exit；`[5]` CWE-1419 明写隐式初始化、复位寄存器及 fuse 的错误值 | 模型7句全部输出字面 `[n]`，没有合法编号；首批中文表述可找到原文不等于已建立有效引用 |
| probe-009 | `[1]` CWE-682 明列 incorrect resource allocations；`[3]` 同 CWE 明列敏感资源访问，支持前三个相关陈述 | 最后一句引 `[2]` CWE-537 的 unhandled exception 来否认/无法确认权限获取，与前文已有计算证据冲突；5句均弱失败 |
| probe-010 | `[1]` CWE-805 原文明写 length 超过 destination size 可能 buffer overflow；`[5]` CWE-761 明写 crash/修改关键变量/execute code | 模型4句全用字面 `[n]`；最后一句“无法确认可用性”忽略已选 crash 原文；不可把该回答视为通过 |

中间 v3 运行虽然8题通过自动检查，仍不意味着语义正确。例如 probe-006 用 CWE-367 的 TOCTOU 缓解建议支持“非抵赖问题”，原文并未直接列出非抵赖后果；probe-004 还有无引用附加句。中英词面检查可能拒绝正确转述，也可能被共享术语/英文短语满足，必须保留独立人工抽查要求。

没有人工签名、人工结论或人工准确率；真实推理事实与人工验收事实分开记账。下一步先在独立开发语义下解决输出约束问题，再用未筛选的一批至少10题重新记录全部结果，并交由独立人员核对逐句支持。
