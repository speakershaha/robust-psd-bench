# AutoResearchClaw × Codex 接入核验

**已验证版本**　官方 main 在本轮检出的提交为 `be4ba4755bf1b52220f25e13b2293b5956590070`（2026-08-19），包元数据 researchclaw 0.5.0，许可证 MIT，版权方 Aiming Lab。上游源树的改动检查通过。机器为 Windows 11 build 26300、Core Ultra 9 275HX（24 核 / 24 逻辑处理器）、31.5 GiB RAM。显卡为 RTX 5070 Ti Laptop GPU，12,227 MiB，驱动 572.84，CUDA Driver API 成功写入并读回 256 字节。[固定源码](https://github.com/aiming-lab/AutoResearchClaw/tree/be4ba4755bf1b52220f25e13b2293b5956590070) · [上游许可证](https://github.com/aiming-lab/AutoResearchClaw/blob/be4ba4755bf1b52220f25e13b2293b5956590070/LICENSE) · [GPU 实测](../evidence/cuda-probe.json)

## 官方说明与实际边界

README 描述 23 阶段流程、多源文献检索、可经 acpx 使用 Codex 的 ACP 后端，以及编码阶段的 CLI agent 支持。代理说明介绍模型生成与实际执行模式、关口与产物。配置范例包含 API、SSH、Docker、OpenCode 等多种选择。本轮按源代码和安装后的帮助核验：`researchclaw run --help` 确实列出 `--from-stage` 和包含终点的 `--to-stage`，runner 在终点退出。本项目调用单个阶段或具体组件，直接控制边界。[README](https://github.com/aiming-lab/AutoResearchClaw/blob/be4ba4755bf1b52220f25e13b2293b5956590070/README.md) · [代理说明](https://github.com/aiming-lab/AutoResearchClaw/blob/be4ba4755bf1b52220f25e13b2293b5956590070/RESEARCHCLAW_AGENTS.md) · [集成指南](https://github.com/aiming-lab/AutoResearchClaw/blob/be4ba4755bf1b52220f25e13b2293b5956590070/docs/integration-guide.md) · [本机帮助原件](../evidence/researchclaw-run-help.txt)

|环节|上游负责|本项目负责|本轮观测|
|---|---|---|---|
|配置与依赖|RCConfig、validate、真实 ACP 配置项|独立 venv、版本锁、源码提交锁、Windows 启动脚本|**已验证**，实际 CLI validate 通过，pip check 无破损依赖。|
|文献|OpenAlex/arXiv 客户端、verify_by_doi|有限批查询、每条保存元数据、Crossref 题名检索回退、Codex 获取并核对原文|**已运行**，arXiv 3 式依次返回 1、1、2 条；Crossref 3 式各 5 条。候选不是按原始命中数生成。OpenAlex 受限。[arXiv](../evidence/arxiv-01) · [Crossref](../evidence/crossref-01)|
|原生 ACP|ACPClient、acpx、Codex ACP adapter|本地锁定 Node 工具，以 CODEX_PATH 复用本机 Codex，剔除 API Key 环境变量，专用会话并负责关闭|**已验证**，preflight 成功，独立的实际问答原样返回 RECORD；包括连接、热身、提问与关闭共 33.703 秒。[回包摘要](../evidence/native-acp-01/probe.json)|
|上游单阶段研究|execute_stage(SYNTHESIS)、阶段输入/输出契约、原生 ACP LLM|从已读原文给出证据卡，声明第 6 阶段输入由本项目提供，只选择第 7 阶段，验收指定回复标记|**已运行**，57.38 秒，上游记录 done，输出引用 C 的式 (4.12) 与 B 的式 (26)。这是单阶段综合的真实运行，属于 AI 草稿。日志的 next_stage=8 是下一阶段建议。[原始综合](../evidence/synthesis-01/stage-07/synthesis.md) · [阶段日志](../evidence/synthesis-01/stage-07/stage_health.json)|
|候选生成|IdeaWorkshop.brainstorm、解析与持久化|SubscriptionChat 用 `codex exec`、stdin、只读临时目录、已有 ChatGPT 登录，校验 JSON、拒绝占位；直接向该工作坊返回字符串|**已运行**，一次调用 33.391 秒，两个真实提案，无人类审批。工作坊没有运行 evaluate 或 select。序列化结构里默认的 score=0.0 是上游字段默认值，未用于排序。[输入与回复](../evidence/workshop-01)|
|研究执行与跟踪|Stage.EXPERIMENT_RUN 的状态机 advance|自编配对生成器、训练/验证/测试控制、SciPy 实算、保存全量记录、重放核验|**已运行**，单项数值实验。没有调用上游第 12 阶段的代码执行器；状态文件标识了任务类型。数据与图由程序直接生成。[数值运行](../results/pilot-01/run.json)|
|写作与发布|项目另有写作、审阅、导出等阶段|本轮不进入这些阶段|**未验证**，整条 23 阶段、SSH、外部模型 API、自动编码阶段及论文发布均未验证。|

运行时间线上，先由本次 Codex 会话依据原文选定 Q1/Q2、提交 Q1 协议，再启动工作坊与试验；最后用原生 ACP 第 7 阶段验证同一组阅读笔记可重复进入上游流程。工作坊的“受污染窗比例相同”是下一轮对照提议，不属于已运行的 Q1。第 7 阶段产物也没有倒写成实验预注册依据。

## 发现的故障和处置

1. 机器没有 gh，GitHub 连接器可读取当前身份，工具目录没有新建仓库动作。Git Credential Manager 已有同一账号，GitHub /user 的账号标识与连接器一致。使用官方 REST 接口检查目标名、创建个人私库，返回 HTTP 201 和 private=true，随后通过 HTTPS Git 正常推送。凭据只在进程内交给 GitHub，从未打印或提交。无需重新登录。
2. 原生 ACP 首次预检找不到 acpx。[失败原件](../evidence/acp-preflight.txt) 本项目核查并锁定 acpx 0.23.0 与 codex-acp 1.1.5。首次本地安装在适配器间接依赖的可选 Codex 二进制下载时超时。检查适配器 README 后，用一次有依据的重试跳过可选依赖，指定已有登录态的 CODEX_PATH，安装与真实连接均成功。上游调用固定使用 `--ttl 0`，本版 acpx 把它解释为无限空闲期，因此脚本显式关闭本次会话。常规工作坊的临时 exec 也在返回后结束。安装日志保存在忽略目录 `.local/acp-install*.log`。
3. **受阻**　OpenAlex 匿名请求 HTTP 429；Retry-After 为 42,694 秒。立即停止这个源，保留原始故障，用 arXiv、Crossref 继续。恢复可在服务给出的时间后用新的输出目录再试这一源。[限流日志](../evidence/openalex-01/provider.log)
4. 直接 DOI 核验 4 条中 3 条得到 verified；会议文献 B 的直接查找返回空，原因未细分。Crossref 按完整题名重新检索后，在第一条得到同一 DOI、作者和年份，与 arXiv v2 的发表信息吻合。两次记录均保留。[直接核验](../evidence/doi-01/crossref.jsonl) · [题名核验](../evidence/crossref-01/crossref-1.json)
5. 数值实验首次运行与复现均成功。没有失败种子、丢弃行或测试集调参。系统工具探测时的 Windows Store Python 占位符不适于建环境，改用了随桌面应用安装的 CPython 3.12.14。首次项目源码 Git pack 42,909,056 字节，pip 日志显示主要新下载运行时 wheel 的标示大小合计约 73.23 MB；构建依赖、元数据和 ACP 传输未独立计量。依赖装在项目目录，系统包管理器可以复用下载缓存。

## 技能与复核

本次会话技能目录及本机用户技能路径没有名为 literature-review 的已安装技能。上游有 literature-search 与 scientific-writing。阅读其适用阶段后，采用前者的检索式记录、原文筛选和论断定位方法；本轮未走系统综述或 IMRAD 写稿流程。未启用以打分、自动审批或生成论文为目标的步骤。全部阅读核查与工程判断均标作 AI 工作；人工复核、署名与投稿授权状态为空。
