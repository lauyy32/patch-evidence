# 实验交接 · 第 13 轮已揭盲

先看[研究路线](ROADMAP.md)，再读[第 13 轮报告](amplification/REPORT.md)和[冻结协议](amplification/PLAN.md)。根目录的 REPORT.md、protocol.md、代码和 results 属于第 05 轮。其[历史交接](history/05-HANDOFF.md)提出的调用者实验已在第 06 轮完成。

## 从一条漏检开始接手

打开[十份不同判决](amplification/results/discordant.csv)。在[查询顺序](amplification/trace-sample.json)里按 arm 找到对应项。每个二元组依次是测试编号和变换编号，0 为原始输入。九份 JacksonCore-25 补丁中，Diff 的第 11 个位置是 gen1_0.test199 的 20 号变换，删除字符串末尾字符。它触发了数组越界。Pair 在同一预算下反复使用已有的六个种子，始终没有访问这条测试。剩余一份 Compress-19 的分歧来自 test21 的 14 号变换，将整数设为一。

从 [selectbank.py](amplification/selectbank.py) 的 rank 查看候选前六个观测怎样参与排序，再看 [predict.py](amplification/predict.py) 的 pair_order 如何为每个新变换先支付种子成本。取消成对执行只把检出从 49 提到 50。若要解释全部差额，需要区分排序偏好、额外种子费用以及测试库根本没有足够反例这三个问题。

## 当前状态和可重用材料

- 已完成开发复现、外部执行、匿名预测冻结和标签连接。422 份候选及 Math-2 均已揭晓，后续复用属于开发分析。两份锁是本地文件摘要，不能独立证明生成时间。
- [逐候选表](amplification/results/decisions.csv)包含项目、缺陷、原始 mutant 编号、匿名编号和标签。每个方法的四位串依次是追加 0、4、12、24 条时是否剔除。全库差分最多检出 83/400 个归档错误，不能把余下 317 份称为正确。判定依赖开发者修复版，尚未证明无参考选优。
- [误差与覆盖](amplification/results/summary.csv)、[分项目指标](amplification/results/by-project.csv)、[配对区间](amplification/results/comparisons.csv)保留所有分母。Csv-15 mutant-5 和 Jsoup-77 mutant-1 是对照归档标签的误拒，需独立审查契约，不应直接改标签。
- Java 观测器与 Python 代码在 amplification。原机以 behavior-amplification 为独立根目录运行，旁边是 directional。前者的 archive 存放编译包、dev、control、blind 原始轨迹和失败重试，data 存放任务索引、匿名映射与输入库，results 存放完整选择顺序和预测。后者提供 Math-2 及 Defects4J 依赖。不要把本仓库根目录的 results 当成本轮数据。

## 验证与重放

在克隆的仓库中运行 `python check_public.py` 和 `python amplification/verify_public.py`。在原机完整实验目录中，可用 `python -c "from lock import check; check('protocol.lock'); check('prediction.lock')"` 核实封存数据。若要从原始轨迹重算，请复制到独立目录再运行 evidence.py、selectbank.py、predict.py、score.py，最后复核锁。直接重跑 run.py 会跳过已有缓存。完整构建的输入来源与加载顺序见 [build.py](amplification/build.py) 和 [run.py](amplification/run.py)。本仓库只提供统计层的一键复核。

## 下一轮建议，尚未执行

在已揭晓的候选上，固定参考库、预算和判决，交叉比较两种排序与两种收费方式。先验证让新种子优先能否找回那十份漏检，再按缺陷留一检查收益是否依赖 JacksonCore-25。把 Diff 和 Diverse 同时保留为基线。若提升只存在于已知个案，就停止扩展这条排序规则，优先研究怎样生成库中没有的有效输入。若要声称迁移增益，另取未看结果的仓库和候选，在执行前锁定协议。不要用本次 422 份候选再次充当盲测。

## 每次新任务结束时

在 ROADMAP.md 追加一轮，记录本轮要改变的决定、输入来源和单位、预期、实测结果、失败与重试、哪些证据使方向改变。把运行入口、冻结摘要、最小计分表和一个能解释结论的案例放在新目录。更新本页的当前状态和下一步。中途续跑沿用原轮次，记录已完成的批次和缺失项。公开前核对链接、摘要及敏感信息，保留旧预测和不利结果。
