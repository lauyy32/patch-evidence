# 运行与数据

在仓库根目录运行，使用 Python 3.9.13、NumPy 1.26.4。依赖只有统计部分的 NumPy。无需模型服务、Docker、原始补丁或其他外部数据。小型枚举与接口只用标准库。建议将 OPENBLAS_NUM_THREADS 与 OMP_NUM_THREADS 设为 1。

~~~sh
python asymmetric/test_pick.py
python asymmetric/replay.py
python asymmetric/grade.py
python asymmetric/evidence.py
python asymmetric/extend.py
python asymmetric/bank.py
python asymmetric/cheap.py
~~~

- replay 读取 arbitration 下三批 slots、pred 和 open_vote 下同名编辑集合，生成 decisions.jsonl.gz。每行依次为批、题、仓、计划、候选槽、参照槽、各选择器提交位置、验收、调用数、费用。位置从 0 开始，−1 表示无候选。固定池调用数只含外部参照，费用包括五个目标，开放池为全部调用。无效目标池不再采购参照。费用批的参照顺序按折外配置均价升序，另两批按配置位置。开放池的强度排序沿用第 21 轮。固定池的成对 J、成对 Tversky 和微平均版本用有理数比较，开放计划和分数幂消融沿用材料的十位小数。
- grade 生成 effects.csv。value 减 base 等于 delta，pp 表示百分点，calls 为次数，usd 为历史美元。对照名称遵循代码。j 是跨系统平均 J，internal 是池内 J，tv 是成对非对称，ht 是微平均 β=0.3，h15 为 p=1.5、β=0.2，sym 是微平均 β=1，cover 是纯覆盖，omit 是平方支持，wj 给 J 同样的参照权重。fixed 以外均开放参选，带 prior 的 HT 同时使用历史权重与历史加分，unweighted 去掉前者。transfer 汇总 multi 和 reserve。按仓抽样 10,000 次，NumPy 种子 2301，所有计划共用同一批仓的抽样权重。仓内先累加配对差并清除小数残差。报告题均、等仓均值、逐仓方向、最差留一仓与双侧百分位区间。不同计划的轮换不逐槽配对。
- evidence 复算 witness 与 selection 旧池，写入 archives.csv 和 diagnosis.json。可选运行 python asymmetric/evidence.py Patch-Judgments-Artifact.zip，额外打印 [RENE 发布包](https://github.com/lauyy32/icpc-rene-patch-judgments/tree/55363fcb6fc1cf7f0c47c9faec31c701202ae29e) 的 23 对投影均值。日志与特征 AUC 存原方向，遗漏取 1 减原值。
- extend 复用已封存的参照顺序，在四个界下逐位置检查平方支持。power.jsonl.gz 每行给出批、题、仓、目标首槽、参照首槽、完整赢家、各规则调用数及含目标费用。power.csv 与 bank_cost.csv 的 value 是对照开销，base 是精确界开销，正差表示节省。跨评分的费用比较不声称赢家相同。
- bank 使用 bank.jsonl.gz 中第 20 轮 82 题、每题 16 配置的局部数字投影。每行是题、配置、五个槽的编辑集合或无效标记。用 selection/test_y.csv.gz 找回验收。按配置名顺序，每个外源取首个有效提交并计入重试，未成功时计五次。逐位置复算 bank_picks.csv，汇总 bank_quality.csv 和 bank_cost.csv。若需从上游重新提取该输入，按[第 21 轮说明](../arbitration/REPLAY.md)取得 multi.gz 后，将其所在目录作为 bank.py 的唯一参数。这里与 8 配置多语言批共用题目，不能另加样本量。
- cheap 复算两种廉价混投的替代解释，输出 cheap.csv。数值由历史记录离线重组，没有向外发送代码。

## 使用

~~~sh
python asymmetric/choose.py a.diff b.diff --peers r1.diff r2.diff r3.diff --rule omit
~~~

线上可在 asymmetric 目录导入 choose。下例 provider 是调用方提供的零参数函数，按需返回 diff 字符串或 None，函数序列须预先定长。只调用实际读取的前缀。choose 返回原始目标位置和已调用次数。所有输入应针对同一任务与基础版本。

~~~python
from choose import choose
position, purchased = choose(target_diffs, providers, rule="omit")
~~~

默认 omit 为平方支持。ht、tv、j、cover 分别使用微平均、成对、原 J 与纯覆盖。复用第 20 轮解析器，空白或超过 250,000 字节的提交无效。非空提交可能投影为空集。没有候选时位置为 −1，调用方须显式处理，不能直接用于列表索引。离线文件已存在时不会节省已经支付的推理费。
