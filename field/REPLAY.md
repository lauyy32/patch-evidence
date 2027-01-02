# R30 复算与复验

## 离线检查

从根目录执行 `python -B field/replay.py`。只需标准库，不写入原始数据。脚本从锁定的候选编辑集合、旧测试和生成计量重算所有决定，再读独立验收，校验逐题账单、总表、同成本混合和 10,000 次按项目配对重抽。若只验证决策，用 `--lock`。本地 Python 3.9.13，Docker 中 Python 3.12.16 和 pytest 9.2.0。固定排序、随机种子 3017 与 CSV 六位小数。无模型、Docker 或原始补丁也能检查这些结果。

| 记录 | 单位与用途 |
|---|---|
| [冻结协议](PLAN.md)、[候选范围](screen.json)、[历史排除表](prior.json) | 按仓库全名及末段去重，历史表来自 dispatch.base.old()、R28 的库、长尾和迁移记录。项目新颖性指相对这份研究清单，不能鉴定模型训练集。 |
| [初始环境](initial.jsonl)、[最终环境](pre.jsonl) | 逐题列明排除阶段、返回码和测试时间。最初使用镜像自带包、未显式加载 pytest 插件和 --tb=no。补齐依赖后以统一设置重做全部预检。 |
| [运行环境](setup.jsonl)、[验收环境](evaluation.jsonl) | 模型摘要、服务版本、容器启动及验收绑定的锁摘要。 |
| [选择锁](lock.jsonl)、[附加对照](extras.json) | 下标从零开始，−1 表示没有提交。每个策略保存赢家、生成数和读取的槽位。Ollama 的 duration 字段为纳秒，客户端 seconds、online 和 total 为秒。缓存计数直接取服务端字段。 |
| [局部编辑](edits.json)、[验收结果](accept.jsonl) | 每题以完整源文件的 SHA-256 为键，保存实际替换片段和所有胜出版本的独立验收。重放把每个策略的第一次执行计入自己的账，不给其他策略免费复用。 |
| [逐题表](tasks.csv)、[合计](summary.csv) | pre_s 为模型和原回归，total_s 再加验收。pytest_s 是容器内子进程耗时，已包含在客户端时间内。reads 是槽位去重后逻辑查询，hits 是这些查询中的源码复用。 |
| [最优混合](mixtures.csv)、[配对敏感性](sensitivity.csv) | p_a 为选择 a 的概率，另一个策略为 b。以预期总耗时为约束，独立于题目内容。按项目重抽保留仓内所有题，每次重新计算时间预算和最优混合。 |

## 物理复验

使用单独的工作目录。取 [SWE-rebench 指定版本](https://huggingface.co/datasets/nebius/SWE-rebench/tree/89cdfbab4ab1bd8f5a658bb212d1b63624f4f881/data) 的 filtered-00000-of-00001.parquet，保存为 SWE-rebench-filtered-00000-of-00001.parquet。按 screen.json 的 repo 和 base_commit 从 GitHub codeload 取 tar.gz，存为 src/实例名.tgz。下载上限 30,000,000 字节。按 [清单](wheels.json) 将纯 Python wheels 放入 wheels/。安装 pyarrow 后在工作目录依次运行根目录下的 field/inputs.py 和 field/retest.py。前者检查文件哈希及 56 道题的项目隔离，恢复输入，后者校验每份有效补丁的源文件摘要、提示摘要和排序特征。原始语法错误和照抄槽保留输出摘要、状态与账单。

物理测试使用本机已有镜像 patch-evidence19:final，ID 为 `sha256:56ac326bcb8ee3c959332f933347b3351b9e4d20e73900e63ef3e31c29f9e225`，见[包版本](packages.json)。其他机器需准备兼容 Linux Python 环境并命名为同一标签，镜像未随仓库分发。工作目录内运行 `python -B <根目录>/field/retest.py --execute`。每次测试在无网络、非特权、根只读、单 CPU 和 1 GiB 内存的容器中重新解包至独立临时目录。仅挂载源包、依赖与 worker 为只读。测试文件内容随本次请求送入，不将整个验收目录挂载给旧测试。超时 20 秒。超时、负返回码、容器内执行异常仅重试一次。pytest 状态 1 和 2 记旧回归失败，其他非零状态记未知。最终验收仅接受 0。

若要重新采样，在全新目录重建输入，执行 prepare.py、按 pre.log 中 ok 的顺序核对 eligible.json 后复制该清单，启动同摘要的本地 Ollama，执行 live.py 和 controls.py。将新的 lock.jsonl、extras.json 在独立实验分支冻结到 HEAD 后再执行 accept.py。保持原始批次不动。相同种子不保证跨设备逐 token 一致，独立对账以保存的原始决策和实际编辑为准。
## 揭盲后归因

先执行 `python -B field/ceiling.py`，核对 [补充验收](remainder.jsonl) 与原验收不重合且覆盖全部 84 份源码。再用 `python -B field/opportunity.py` 复算历史和实机机会分解及历史首个通过对照。它们不参与决策。在重建输入后给 retest.py 加上 `--execute --all`，可一并重测其余 41 份。
