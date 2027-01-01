# 第 27 轮复算

在干净副本的仓库根目录运行。实测 Python 3.9.13、NumPy 1.25.0。正常离线复算不用 Docker、模型服务或下载原始候选。耗时主要来自集合比较、界验证和配对重抽。命令会在原目录重写结果，核对重算前后数据哈希，建议使用独立副本。

~~~sh
python -B corroboration/replay.py
~~~

[总入口](replay.py)逐项调用下列阶段，按非零退出码中止。计时与实跑观测作为输入保留。精确字节比较依赖相同 Python、NumPy、gzip 和换行设置。所有计数可直接读 CSV，分母见[主报告](REPORT.md)。

- [证书](certificate/REPORT.md)用标准库测试和重放固定候选、生成预算、四个预留对照。普通静态入口 `controller.select` 的平局按均分小数点后十二位处理。证书入口 `certificate.select_with_exact_reference_stop` 处理外部参照流，使用十位实数舍入。两者的可选候选与投票集合不同。
- [普通选优](ordinary.py)从 prospect、recheck、transfer 重建三批，choices 列按其后方法列的次序记录原始槽位，核对按需和全查赢家。[日志消融](pilots.py)用 [activity.gz](activity.gz) 补足后两批数值特征。要从已有的第 24 轮特征缓存重建，运行 `python -B corroboration/activity.py D:/round24`。测试来源复建另见[函数与作用域](provenance/REPORT.md)。
- [行为](behavior/REPORT.md)先重建原卡、补充卡和六张接口卡，再运行 [expanded.py](behavior/expanded.py)。[witnesses.py](witnesses.py) 先构造决策，后读验收。extra 为 0 时只给原卡，1 时另给两张补充卡。gate 与 priority 分支还读取触发任务的接口卡。模型名、候选顺序与第 19 轮一致。首个脚本重新生成 [候选位置](witness_positions.csv)，[独立实现](matched.py)核对主方法和三个对照的 643 池选择。[按需程序](demand.py)逐池核对每个执行计划与对应全查赢家。
- [安全复算](safety/REPORT.md)用四个 --check 检查冻结排序、基线、探索及题内归因。另运行 [cutoff.py](cutoff.py) 验证人工复核集合，输入仅需题号、稳定匿名键和编辑集。每次只处理一个项目，返回转审键、交集计算次数和全查对数。所有设置中 second=False 对应预先锁定方法，second=True 对应事后探索。
- 模型迁移先以 [archive.py](archive.py) 解开仓内压缩的题内编辑编号，接着 [family.py](family.py) 只读 x 文件，再由 [grade_family.py](grade_family.py) 接入 y 和第 20 轮对照。用同一题各配置或各轮次的平均作为题分。按仓有放回配对重抽 10,000 次，种子 2401。区间为逐比较的双侧百分位区间，探索选择不参与重抽。不同模块使用 Python 与 NumPy 的不同随机数发生器，端点可略有差异。

## 执行档案

[补充观测](behavior/supplement.json)与[扩展观测](behavior/expanded.json)的原仓如有不一致，按位回退未知。补测按第 19 轮的同一镜像摘要、工作区与隔离条件运行。若已有自己的原始普通修复任务缓存，可先按 [R19](../witness/REPLAY.md) 和 [R26](../transfer/REPLAY.md) 准备，只在独立隔离环境执行。在空目录用 `python -B corroboration/behavior/extend.py LOCAL CACHE` 复测扩展批。此轮记录了 NiceGUI 任务超时，重试时同一命令追加 `zauberzeug__nicegui-5858`，最后以 `extend.py collect CACHE zauberzeug__nicegui-5858` 汇总。未超时的整批直接生成 expanded.json。这里的 CACHE 是新目录，不能指向归档结果目录。

## 跨模型数据从原始快照重建

此步骤额外需要 PyArrow 17 和 [固定版本的 46 个本地分片](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories/tree/ed7fa382d5a6bbdd1524a0fde184f76fc88982e8)。在同一个 RAW 目录放置第 20 轮的 37 个与 9 个分片，WORK 为新建空目录。第一批原始 18,468 条，去空或超限 897 条。另一批 8,880 条，先去第 20 轮已排除项目 2,320 条，再去空或超限 133 条。保留同配置至少两份不同补丁的竞争池。其他配置贡献首份有效提交。

~~~sh
python -B corroboration/panel.py RAW WORK
python -B corroboration/family.py WORK
python -B corroboration/panel.py RAW WORK --grade
python -B corroboration/archive.py WORK
python -B corroboration/grade_family.py WORK
~~~

archive.py 在目标文件存在时检查本地原始投影与仓内解压内容相同。dev 和 test 沿用历史文件名，此轮均为历史迁移评估。模型归组按档案的 company 和 canonical_model，未为本轮向厂商发送代码。

## 评审材料

正常离线复算不要求私人附件。持有附件者可以将已运行的独立副本目录传给 [audit.py](audit.py)，校验压缩包摘要、原清单、39 个原始输入和九张重跑表。该脚本只读数据。第二行比对安全表。

~~~sh
python -B corroboration/audit.py ORIGINAL_ZIP COMPLETED_COPY
python -B corroboration/safety/audit.py --check --vendor COMPLETED_COPY/results
~~~

[原表指纹](original.csv)与[复验说明](AUDIT.md)记录了复跑范围、旧搜索失败以及更正项。
