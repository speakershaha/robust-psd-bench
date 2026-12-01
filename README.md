# AI 科研探索工作台

用公开文献、低成本仿真和可推翻的假设，判断电子信息工程问题是否值得继续投入。AutoResearchClaw 负责文献客户端、证据综合、候选工作坊与阶段状态；Codex 接入模型、实现实验、调试并整理证据。项目按轮运行。长期 SCI 二区及以上定位只用于规划，本轮交付是研究判断与可复现记录。

**相同干扰占空比和总能量下，时间分布明显影响中位数 Welch 背景谱估计。** 在 128 条独立测试记录上，单点分散条件比连续块条件多出 3.882 dB 的平均绝对谱误差。已知受污染窗比例的解释已有文献基础，下一轮优先对照已有修正，并检验混合信号中能否观测到这一指标。[结论与结果图](docs/round-01.md)

|状态|可检查的交付|
|---|---|
|已运行|上游 arXiv 检索、Crossref 检索与 DOI 核验、上游候选工作坊的真实 Codex 调用、上游原生 ACP 客户端和第 7 阶段证据综合、一个独立 CPU 仿真。[集成记录](docs/integration.md)|
|已验证|GitHub 个人私库；隔离环境、GPU 小型读回、冻结协议、记录级拆分、全种子重放和指标复算。[协议](docs/protocol.md) · [原始记录表](results/pilot-01/records.csv) · [重放校验](evidence/reproduction.json)|
|仅计划|第二候选为高重叠短有色记录上谱置信区间的覆盖率；尚无实验结果。[两个候选的对照表](docs/candidates.md)|
|受阻|OpenAlex 返回 429，单次会议论文 DOI 直接核验未返回结果；arXiv 检索和 Crossref 题名检索已有实际结果。[文献与检索轨迹](docs/literature.md)|

## 在当前机器复现

以下命令从本库根目录在 PowerShell 执行。本机已有 `.venv`；数值复现无需联网、模型授权或 GPU。选一个尚不存在的输出目录，避免把上次结果覆盖。

```powershell
$pythonExe = ".\.venv\Scripts\python.exe"
& $pythonExe scripts/analyze.py results/pilot-01
& $pythonExe scripts/verify_spectrum.py results/pilot-01
& $pythonExe scripts/pilot.py runs/replay-01
& $pythonExe scripts/analyze.py runs/replay-01 --plot runs/replay-01/geometry.png
Get-FileHash results/pilot-01/records.csv, runs/replay-01/records.csv
```

分析命令从原始表重新拟合并对账，verify_spectrum 用显式 FFT 和秩统计量独立重算示例谱。后两条 Python 命令从种子重新生成全套实验并绘图。用新目录保存每次运行。实验入口有 180 秒计算预算并记录终止状态。按 Ctrl+C 停止前台运行，已生成的部分输出随原目录保留；只采信 `run.json` 中的完成状态与可复算汇总。[干净克隆复现记录](evidence/clean-checkout.json)

## 重建环境

已验证组合为 Windows 11、64 位 CPython 3.12.14、Git、NumPy 2.5.5、SciPy 1.18.1、researchclaw 0.5.0。依赖固定在 [Python 锁文件](requirements.lock.txt)；上游代码在独立的 `.local/upstream`。使用其他机器上已有的 3.12 解释器时，将下面路径换成它的实际位置。当前机器的 `python` 命令是商店占位符，现有虚拟环境可直接使用。首次环境由桌面应用随附的 Python 建立。

```powershell
.\scripts\setup.ps1 -Python "C:\path\to\Python312\python.exe"
```

启用原生 ACP 还需已使用 ChatGPT 登录的 Codex CLI，以及 Node.js、pnpm。本轮实测 Node 24.22.3、pnpm 11.25.0、acpx 0.23.0、codex-acp 1.1.5。用相同的 `setup.ps1` 加 `-WithAcp` 装在项目目录，复用机器上现有 Codex 可执行文件。[ACP 依赖锁](config/acp/pnpm-lock.yaml)

## 分阶段探索

```powershell
$pythonExe = ".\.venv\Scripts\python.exe"
& .\.venv\Scripts\researchclaw.exe validate --config config.researchclaw.yaml
& $pythonExe scripts/search.py runs/search-02 --queries config/queries.json --sources arxiv crossref
& $pythonExe scripts/check_dois.py runs/doi-02
```

配置文件中每个查询组给出各数据库自己的语法。检索记录列出日期、数据库、排名、题名、作者与标识符，最多 10 组、每源每式至多 5 项。先核验实质影响判断的正文，写成短证据卡，再运行需要模型的步骤。下一轮可更换检索式和证据卡，以同样方式批量生成有依据的提案。

```powershell
& $pythonExe scripts/native_synthesis.py runs/synthesis-02 --cards docs/literature.md
& $pythonExe scripts/workshop.py runs/ideas-02 --brief docs/evidence-brief.md --count 2
```

第一条只运行上游第 7 阶段；第二条调用上游 IdeaWorkshop 和登录态 Codex CLI。可将前一步经核对的综合结果传给 `--brief`。这些命令会使用既有 ChatGPT 额度；脚本检查登录方式。每轮至多提出 10 项、入围 2–3 项、实际试验至多 1 项。Q1 的数值实验是明确选定的任务，任何新题先冻结自己的协议。文献搜索、模型提案与研究者人工审阅各有独立记录。

上述入口均在前台运行。原生 ACP 脚本在退出时关闭专用命名会话。如果终端被强制结束，可从库根目录关闭该次会话；将下面的 `synthesis-02` 换成输出目录的末级名称。

```powershell
& .\.local\acp-tools\node_modules\.bin\acpx.cmd --cwd (Resolve-Path .local/acp-sessions/synthesis-02) codex sessions close spectrum-synthesis-02
```

本轮新增付费为 0，外部实验数据和权重下载为 0。仿真覆盖一种白噪声背景、一档能量和占空比；真实设备迁移仍待验证。原始表、示例频谱及程序生成的图可以提交；凭据、全文、环境、大型数据与临时运行目录排除在版本控制之外。[操作规则](AGENTS.md) · [环境实测](evidence/environment.json) · [运行与失败记录](docs/integration.md)
