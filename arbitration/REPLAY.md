# 第 21 轮复算与使用

[实验报告](REPORT.md) · [预先发布的方案](PLAN.md) · [主比较](effects.csv) · [费用比较](economy_effects.csv)

## 使用

在项目根目录运行，Python 3.9.13、NumPy 1.26.4。普通 Git diff 文件按运行顺序排列。下例按需读取额外的候选，不执行任何文件。位置从零开始，−1 表示无法提交。

~~~bash
python -B arbitration/operate.py a.diff b.diff c.diff --voters u.diff v.diff w.diff
~~~

在 Python 中将 arbitration 放入模块搜索路径后导入 operate。certified(targets, providers) 接受候选 diff 文本列表，以及无参数的生成回调列表，每个回调只在实际购买时调用，返回一份 diff 文本。空白或过大返回仍占一次机会。只允许提交 targets。使用精确有理数累计外部相似度，平局按内部中心度和输入顺序。返回 position 和 additional_calls。给出已生成的文件只能节省读取，实际节省调用需要延迟生成。

decide_next(prefix, source, generate, remaining=1) 对应冻结学习版。prefix 是四个 (diff文本, 轨迹JSON文本) 对，日志缺失可传 '{}'，这会改变特征。source 使用 [model.json](model.json) 中的配置名。generate(name) 返回同样的二元组，由调用者保留新提交。返回位置 4 代表提交新增候选。此接口以调用次数计价，不会自动连接模型服务。研究报告不建议以学习版取代现有强生成器。

## 仓内直接复算

~~~bash
python -B arbitration/test_round21.py
python -B arbitration/grade.py
python -B arbitration/economy.py
~~~

grade 从四批 *_pred.gz 的逐次决策和 *_slots.gz 的有效位、可交付验收、用量及费用批相似度重建四张表。原始验收乘可用性，失效槽一律零。economy 从 intersections.gz 的候选项数和两两交集重建精确票差，核对每一对相似度，重新运行廉价优先的按需投票。两者会在原目录写入同名表，建议在干净副本中复算。训练集数值输入和旧版参照回放所需的其他模型可以从原始分片重建。

**逐行解释**　每个任务按 run.py 中的八个源顺序，每源五个槽。预测表值为 [设计行号数组, 局部提交位置数组]。设计行按前缀源、留出序号、最后来源顺序遍历。负行号 −i−1 只用第 i 行的前四槽。mix 行独立按序号取历史前五。all_ 文件中保留同源行供核查，汇总时只用每题 280 个异源组合。all_incumbent 和 all_accepted_vote 是已买五槽的中间判断，stop 才是不购买第五份。scores 的 available 指原始池内有通过者，cap10 只模拟按 10 美元截断后的选择，不改变存档原账单。effects 的配对次数是重复重组，delta、lo、hi、loo_min 为比例。tasks 收录主要方法，by_repo 仅含两个主比较。双主比较均要成立，未做多重探索显著性筛选。

## 从固定原始来源重建

从 [Nebius 数据卡与版本](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories/tree/ed7fa382d5a6bbdd1524a0fde184f76fc88982e8) 取得 python_spring2026 与 multilingual_2026_07 的 37 和 9 份 parquet，按原文件名放在同一目录。沿用 [历史分片摘要](../selection/dev_sources.json)与[多语言分片摘要](../selection/test_sources.json)。以下 PowerShell 示例另用 PyArrow 17.0.0，需开启 Python 断言。分片哈希和预测锁按本机 Python 3.9.13 Windows 与 gzip 字节计算，跨平台压缩标头或浮点尾数差异请先对解压内容定位，不要覆盖历史锁。

~~~powershell
$raw = 'D:/round19/raw'
$out = 'D:/round21/rebuild'
New-Item -ItemType Directory -Path $out
python -B arbitration/archive.py $raw $out prepare
python -B arbitration/archive.py $raw $out spring
python -B arbitration/run.py $out multi reserve overlap paid
python -B arbitration/archive.py $raw $out multi
python -B arbitration/archive.py $raw $out reserve
python -B arbitration/archive.py $raw $out overlap
python -B arbitration/grade.py $out
python -B arbitration/economy.py $out
python -B arbitration/explore.py $out
python -B arbitration/operate.py --export $out
python -B arbitration/test_round21.py $out
~~~

准备阶段按任务构造整数化集合，只提取工具事件和 usage，验收单独按列读取。四个预测文件和输入的 SHA-256 在 [predictions.lock](predictions.lock)，连接保留题标签前本机写入，随终稿公开。这里只是软件隔离，源数据本身公开。test_round21.py 带路径时还逐个检查 111 题 × 5 个起点与实际回调接口的选择。explore 复算额外三种使用情形和第 20 轮历史结果，certificate_tasks 的 metric 和 unit 是不同停止条件省下的次数，calls_delta 是额外节省。费用和调用分别使用存档的美元和计数，未把不同提供者的 token 折算为美元。
