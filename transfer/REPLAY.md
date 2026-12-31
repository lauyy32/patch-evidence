# 第 26 轮　复算、接口与数据

## 离线复算

在仓库根目录运行。参考环境为 Windows、Python 3.9.13、NumPy 1.26.4。保留断言。

~~~text
python -B transfer/replay.py
~~~

脚本在临时副本重建排序及统计表，和已提交文件逐字节核对。post.csv 与 extra_lock.csv 是两份输入表，后者另从特征独立重建后逐行断言。普通行为的离线复算读取两次实际运行记录，不会再次启动容器或产生模型费用。重跑时切勿将新运行时间覆盖成本轮原始测量。

## 可调用接口

[controller.py](controller.py) 仅依赖标准库。pool 是同题同版本的编辑原子集合列表，无效提交用 None，空集仍是有效候选。与第 24 轮相同的 Python 编辑提取见 [edits.py](../selection/edits.py)。成对 Tversky 在平局时保留原槽。核验回调只接收位置，返回 1（完整通过）、0（未知）或 −1（有反证）。接口只返回相对排名，不能仅凭排名自动批准补丁。

~~~python
from transfer.controller import select, adaptive, triage
# 小型功能例
pool = [{'a','b'}, {'a'}, {'a','b','c'}, {'z'}]
cache = {}
winner = select(pool, lambda i: [1,-1,0,-1][i], cache)
choice, generated, results = adaptive(pool.__getitem__, lambda i: [1,-1,0,-1][i], 4)
~~~

select 在同层按固定排序，第一次完整通过即停。只要每份核验结果固定，可保持全查赢家。adaptive 在第四份检查通过且至少一半编辑有其他候选支持时停止，否则扩池并复用核验；不保证保持赢家。回调提供者负责版本隔离、成本记录与结果缓存的一致性。

triage(rows, pct=20, extra_screen=False) 对单项目队列返回待复核 ID。每行是 (问题键, 唯一匿名键, 系统键, 原子集合, 有资格放行)。基本队列全员有资格，按成对支持低者优先。已有额外检查时，可启用上轮规则，仍传入所有基本队列成员，让未通过额外检查者只提供参照。分流只分配复核工作。两种规则按入口切换属于事后研究方案。

## 来源与重建层次

- 安全侧使用 [PVBench 固定版本](https://github.com/cla7aye15I4nd/PVBench/tree/e5982b988ff41c5d69537ef480425d0cdc3e384e)。[第 24 轮索引](../prospect/pv_counts.py)给出文件清单来源。source.py INDEX DIR inputs 仅提取新项目自动修复的题内增删一元及相邻二元编辑编号，inputs.json 顺序为项目、题、记录、系统、模型、文本种数、编辑编号。rank26.py 不读终点。发布 [queue.csv](queue.csv) 后才执行 source.py INDEX DIR grade，仅导出已发表的 post 布尔值。匿名键采用同格式的候选身份，不使用结果派生排序键。无安全代码执行。无需联网即可重算。
- 普通修复使用 [iter2](https://huggingface.co/datasets/sweagent/iter2-rl-rollouts/tree/ec07602618bc22d56e71112fc8e81943fcbd28be) 和 [combo2](https://huggingface.co/datasets/sweagent/combo2-rl-rollouts/tree/eaff5487b8983db9aaed9e93c16e670695389827)，缓存由[第 24 轮](../prospect/REPLAY.md)与[第 25 轮](../recheck/REPLAY.md)的 scan 步骤产生。functions.py DIR 只投影函数级敏感性分析。function.gz 每行题号及同序候选的保留测试数、状态。extension.py DIR inputs 从独立的剩余项目生成 extra.gz（强配置标志、可提交性、编辑编号、回归状态）及 extra_lock.csv。grade 在核对预测后导出 extra_y.gz（最终结果）。positions.csv 中 0/1 表示该方法选择的候选是否通过。held 在原 945 题采用原保留部分，其余使用可定位的修复测试。缺评分按未通过处理。
- 实跑需要[第 19 轮重建说明](../witness/REPLAY.md)中的修复前源码 src、diffs 和本机镜像 patch-evidence19:final。两次运行均指定独立空缓存。live.py LOCAL CACHE1 从各题选取至多八个系统，按题及系统名的 SHA-256 顺序取各自首份，使用原有独立问题探针并扩充输入。online.py LOCAL CACHE2 使用相同镜像、单容器 1.25 CPU、1152 MiB、四路并发、只读、禁网，实时按成对 Tversky 顺序执行。只挂载修复前源码和工作器，只应用非测试 Python 改动，无基准测试补丁。每个控制及候选正反两序各运行一次，要求实际执行仓库代码且观测相同。P/F/? 表示满足、违反、未知，异常为未知。live.json 与 online.json 均只保存状态、任务、摘要及时间。前者总墙钟来自主机命令输出，后者内含墙钟。runtime.csv 的次数按去重候选，不含基础控制，容器秒含基础控制。
- 主统计复用 [stats24](../prospect/stats24.py) 的题等权、仓聚类配对重采样，10,000 次，随机种子 2401。安全效果正号表示错批占自动放行比例下降，固定放行数下与减少错批同向。安全侧另报平局均值、按项目等权。次级比较不做多重调整。joint 的旧项目比较只让额外筛选通过者投票，不能代替上轮全池 peer。combined_safety 使用上轮正式全池结果，明确区分两种入口。
