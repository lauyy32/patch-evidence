# 第 19 轮复算与重新执行

## 从封存记录复算

在项目根目录运行下列命令。复算只依赖 Python 标准库，不导入第三方项目或候选代码。主机实测 Python 3.9.13，需保留断言。

```text
python -B witness/test19.py
python -B witness/verify.py
```

第一条用合成输入检查方向、缺失、弃权、选测、分组权重和重复抽样。第二条逐层校验锁，重建所有选测计划、主实验和补充实验的选择、三个敏感性分析、全体统计表和摘要，逐字节比对。Git 仓库保留可复算的紧凑记录，不需要下载整份轨迹。验收标签已经公开，在这批数据上重算不构成新盲测。

| 文件 | 内容与口径 |
|---|---|
| [design.lock](design.lock) | [主方案](PLAN.md)、[生成要求](CARD.md)、55 道留出题与两张开发卡、题面与源码归档摘要、候选位置、直接盲选、基础执行结果与算法。锁内的 base19.json 是每道留出题按用例顺序的稳定状态。|
| [plan.lock](plan.lock) | 先导逐例状态、按题匿名化的特征集合、全部选择顺序和用例索引。特征整数仅在同题有意义，保留交并集。|
| [pred.lock](pred.lock) | 主实验观测与所有选择。picks.json 中的位置从 0 开始，映射到 pools.json 同题同系统的数组。各位置含系统、上游轨迹 ID、原始运行序号、补丁全文摘要和有效标志。|
| [extension.lock](extension.lock) | [补充方案](EXTENSION.md)、[提示要求](PROBE.md)、两组共 84 个独立程序、生产文件后像及统计代码。|
| [extra.lock](extra.lock) | 补充观测和选择。每个条件每题给出基础状态和有资格执行的候选观测。|
| [audit.lock](audit.lock) | 数值等价异常、执行汇总、移除同后像先导、未知不投票等补充选择。|
| [results.lock](results.lock) | 标签、评分代码与输出。主结果在 [effects.csv](effects.csv)，分解在 [pools.csv](pools.csv)、[witnesses.csv](witnesses.csv)、[by_repo.csv](by_repo.csv) 和 [by_system.csv](by_system.csv)。|

每项紧凑观测为 `[状态,实际值摘要,两次均触达改动行的指示]`。P、F、? 分别为精确满足、明确不符和未知。摘要取 JSON 实际值 SHA-256 的前 20 个十六进制字符。预期由程序逐例计算，可能是关系断言。判定签名比较的是规范卡返回的观测值，有些卡已将多种原始输出归一成布尔量。未知都用同一占位符，所以原始票决可能把多个未知合并，另报仅完整观测投票。命中指标包含导入期间命中新增或替换行，不能据此断言具体行造成了结果。witnesses.csv 对每次改变选择列出两行，同一组内的验收变化只可计算一次。CSV 中率和差值的单位均为 0 到 1。by_system 的 delta 在本系统内重新平均，contribution 按全体题权计算。

## 从原始资料重放

原机在 `D:/round19`，源文件、未截断的两次观测、分批结果和下载缓存均保留在本地。重放请在**另一个空目录**使用本目录的 Python 脚本、四个 Dockerfile、prior.txt、PLAN.md、CARD.md、PROBE.md、EXTENSION.md、三个程序目录 cards、directed、blind 以及 direct0.json 至 direct2.json。不要把已发布的锁、缓存、评测标签或生成表带入新目录。新运行先安装 PyArrow 17.0.0，保留原冻结目录做比对。

```text
python -B fetch.py
python -B sources.py fetch
python -B assemble.py
python -B direct.py
```

下载脚本使用固定版本的 [SWE-rebench 任务](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard/tree/34d5a58864acf91613740a09ec5d205228dcfa39)和[候选轨迹](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories/tree/ed7fa382d5a6bbdd1524a0fde184f76fc88982e8)。实际消费 2026_03 的题面表和 37 个轨迹分片，下载缓存中其他分片不进评分。下载后比对 input_hashes.json、cohort.json、pools.json、panels.json。原始控制台代理阅读题面与基线代码，在各自独立上下文中生成规范卡。直接选优代理只收到截断题面和匿名代码，按乱序下标作答。已保存这些模型输出，命令不会重新调用模型。新生成属于另一次实验。

构建需创建一个空的 empty 目录。原机最终镜像是 `sha256:56ac326bcb8ee3c959332f933347b3351b9e4d20e73900e63ef3e31c29f9e225`。Dockerfile 基础镜像标签和安装命令未完全固定版本，重建后应对照 [packages.txt](packages.txt)。缺少 picos 二进制分发包等问题保留为环境限制。

```text
docker build -f Dockerfile -t patch-evidence19:base empty
docker build -f Dockerfile.extra -t patch-evidence19:extra empty
docker build -f Dockerfile.science -t patch-evidence19:science empty
docker build -f Dockerfile.final -t patch-evidence19:final empty
docker run --rm --network none patch-evidence19:final python -m pip freeze > packages.txt
python -B execute.py base patch-evidence19:final
python -B freeze.py
python -B -S production19.py
python -B execute.py shadow patch-evidence19:final
python -B pipeline.py plan
python -B execute.py target patch-evidence19:final
python -B pipeline.py predict
python -B extension.py freeze
python -B extension.py run patch-evidence19:final
python -B extension.py predict
python -B audit19.py
python -B grade.py import-labels
python -B grade.py score
python -B mechanism.py write
python -B verify.py
```

使用隔离的 Linux 容器执行不受信任的补丁。禁网、非特权用户、只读根目录、临时文件系统、单次解释器超时 15 秒。仅把对应源码归档和 worker 只读挂载给容器。每份候选启动两个独立解释器，一个正序一个逆序。任务分批复用容器，执行器恢复被补丁改过的文件，其他文件系统副作用不能由此完全排除。主实验整库执行后按锁定的用例做等观测预算比较。补充实验实际只提供两例。完整程序运行时间和模型 token 未做等价计费。

主实验只应用能够严格匹配的生产 Python 文件改动。跳过测试、其他语言、依赖和非源码变更。补丁无法应用、进程失败、未预期异常、两次结果不同都保留未知。一次顺序中至少一次进入本项目非模块 Python 代码是整组有效条件。两序都没有独立逐例的来源保证。归档不含符号链接、大型二进制文件和超过 3.5 MB 的单个文件。上游验收针对整份提交，含完整环境与测试，两种执行环境有差异。

## 中断与继续

中断前的基础阶段已有开发调试和依赖补齐，旧目录 early-base、stage、dev 均不混入正式计分。先导与目标各自有独立目录，主目标按题每 15 份分块，合并前检查补丁键。缓存仅校验键，必须在同一镜像、卡片、工作器、源码摘要不变时沿用。一次中断后核对齐全的 43 个合并结果再封存主预测。补充的看差异组已写齐，盲组完成 26 张，恢复时由两个新的隔离上下文补写其余 16 张，同一指令、同一分组边界，无原卡覆盖。原拟每组 3 个上下文，实际无差异组因中断用了 5 个，各题仍仅提交一张卡。Docker 服务重启后核对镜像摘要再运行。只在容器启动失败且没有结果文件时续跑，程序错误和超时不重试。三阶段分列访问配合哈希和 Git 记录提供本地次序证据，未使用外部托管盲评。

## 从评分到发布

首次导出 directed.csv 和 blind.csv 时，通用统计接口中的 guide 与当前组名指向同一选择，各重复输出一行完全相同的对静态首选比较。发布时修复导出器，逐字节核对其余记录及其他表均不变。本机 export-v1 保留原始导出与摘要。原选择、标签和数值没有变化。mechanism.py 根据已有选择及已存观测计算生成阶段的区分覆盖、补充检查和机会分解，verify.py 另外重建并比对这三张表。support.py 无需读取验收标签，能直接核对选例和决策差异的支持仓数。原始观测在本地，可通过 audit19.py 的 local 函数重新计算 execution.json。
