# 第 25 轮复算

在仓库根目录用 Python 3.9.13、NumPy 1.26.4、scikit-learn 1.6.1 运行。保留断言。

~~~text
python -B recheck/replay.py
~~~

程序只向临时目录写入，独立重建全部 22 份 CSV 并逐字节比较。无需网络、模型、补丁执行环境或原始交接包。跨软件版本请先检查锁定预测 SHA-256，树模型与浮点输出可能有版本差异。Windows 参考环境用单线程 BLAS。预测摘要为 2bf41fdce40a71d84fd246dc4c49dc7ee8f7696496683d064c1f730a1d9f7a0e。

## 输入

- [第 24 轮原始档案说明](../prospect/REPLAY.md)给出迭代训练档案和固定版本链接。用其中 ingest、timing 生成缓存。prepare.py DIR scan 从缓存确定新仓、读取轨迹回查长度与测试清单，再从既有执行记录投影回归结果。select25.py 产生锁定预测。prepare.py DIR grade 校验锁后单独投影最终验收。若从上游重建，请使用独立工作副本，保留已发布锁。新题标签先前已在公开数据中存在。
- fresh.gz 每行是仓、题、候选数组。候选依次为强配置标志、可用标志、编辑原子编号、轨迹长度、old、clean、训练掩码和、原回归项数、过滤后项数。检查值 +1、0、−1 表示全过、未知、明确失败。labels.gz 为题及同序候选的 resolved、全部可定位修复断言状态、全次评测秒。prior.gz 以第 24 轮候选键连接旧题，保存上述候选的最后五列。旧题 held 沿用当时保留部分，新题 held 取全部修复项，缺失不计成功。
- support.json 从 [PVBench](https://github.com/cla7aye15I4nd/PVBench/tree/e5982b988ff41c5d69537ef480425d0cdc3e384e) 已发布自动修复投影为匿名模型、非空唯一文本种数和题内编辑编号。仅聚合重合，未执行任何归档代码。可选来源重建用 project_security.py DIR 和第 24 轮 pv_index.json，需联网。计算使用的是存档发布的修复文本，未独立执行以验证每份文本与历史评测使用版本完全一致。post 沿用 prospect/security.csv。
- r2e.gz 为 [R2E-Gym 32B 预测](https://huggingface.co/datasets/R2E-Gym/32B_predictions) 排序所需数值投影。可选重建用 external.py FILE，需 pyarrow 和交接版原始 Parquet，文件哈希在脚本中。R19 用 witness 中的归档，按每题的目标系统平均再按题平均。

## 决策与统计

select25.scores 接收 [来源, 有效标志, 编辑集合] 行列表，按分数从高到低排列有效位置，舍入到 12 位，先到优先。choose(order, check) 逐个调用单参数核验器，返回赢家和查询序列。无候选返回 −1。全失败仍会给出相对首选，不能当成安全审批。predictions.csv 的每格为原槽号 / 查询槽号序列，槽从 0 起。mix 是主池，strong 为较强配置全部上限八份，balanced 为各四份，four 为强配置前四份。old 与 clean 均只用回归。预算表的 supported 和 pass 为揭盲后补充的自适应采样，允许改变赢家。

evaluate 只在校验冻结预测后统计新题，summary 给出每题平均资源及通过总数，effects 为百分点差和按仓区间，audit 给出关键位置。explore 的 secondary 仅作二级比较。budget 重算预算和精确证书。external 复核另两套历史数据。approval 是每题限额，triage 是项目内转审，二者不共用分母。triage 表 rejected_good 在转审场景指正确补丁待复核，不能解读为最终拒绝。triage_effects 取并列期望、项目等权，workload 按固定匿名键破平局，项目重采样后合并放行分母。审核效果的正差表示减少错误。所有区间均为逐比较区间，未做同时覆盖调整。
