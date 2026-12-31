# 复算和使用

Python 3.9.13、NumPy 1.26.4、SciPy 1.13.1。使用完整仓库，在根目录执行，保持断言开启。主回放和审计会重新写入相应表。无需 API、原始轨迹或执行任何补丁。

~~~bash
python -B open_vote/test_lock.py
python -B open_vote/replay.py
python -B open_vote/audit.py
python -B open_vote/compare.py
python -B open_vote/ceiling.py
python -B open_vote/order.py
~~~

- [replay.py](replay.py) 使用三份同题整数化集合、上一轮历史分和验收、费用表。每题按原来的源顺序排列 40 槽。null 为无效，空数组为有提交但编辑投影为空。每题内部重编号，绝对编号不作特征。按来源历史排序，平分取较早配置。前五或八源按同一序号对齐。同一来源重复使用，从序号 j 开始循环五槽。五次重复的 tie 顺序因此随 j 变化。组内先按五种序号平均，再按题等权。
- decisions.csv.gz 记录第一版逐次输出，slot 是 40 槽内的原始位置。summary.csv 和 effects.csv 只对应第一版。prior 使用历史项，plain 不使用。unit 是比较差最大为一、未见候选按全票估计的保守法。triangle 用不相交配对、三元组与负项抵消。atoms 再加按集合大小的上界。identity、plurality、beta 另用编辑集合身份票，分别为跑满、精确计数停止和 Beta 后验大于 0.95 停止。单位票平分时先出现者优先，失效槽不投票。first 只买第一槽。不同选举的赢家不要求相同。
- [audit.py](audit.py) 逐次增强强对照，再尝试按编辑项分组的上界。prefix.csv.gz 记录四个停止时刻和倒数第二个前缀的诊断。refined.csv 是终版比较。cover 是强三角界，atoms 在强三角界上加第一版大小上界，classes 再加分组搜索。两版都保留已经证明安全的停止点。compare.py 再用实际回调接口逐条检查 7,665 次，并导出 10 美元上限回放。cap.csv 中越界槽不用于选择且假设计到上限，上限不改变计划的历史分系数。
- [ceiling.py](ceiling.py) 在终版停止时刻前一个前缀，寻找两种结果不同的抽象后缀。一个后缀全为无效槽，另一个重复同一集合。observed 为重复其他已有集合，same 为重复现首选，disjoint 为全新单项，threshold 为按出现次数形成集合，empty 表示此前全无效。unknown 不算已证。只用已见集合与来源计划生成证据，不读取真实尾部。另按验收统计提前停止中的失败次数。
- [order.py](order.py) 改变购买顺序，保留原始提交优先级。如未见候选在平局时更优，把它的上界提高一个有理数小量作保守判断。order_effects 的差值以按历史强度降序的终版减去各方案。费用和标签都在停止后结算。
- [visibility.py](visibility.py) 只读 [RENE 公开 ZIP](https://github.com/lauyy32/icpc-rene-patch-judgments/tree/55363fcb6fc1cf7f0c47c9faec31c701202ae29e) 的记录，验证 Git 对象摘要，另运行 python -B open_vote/visibility.py 跟本地 ZIP 路径即可生成 rene.json。visibility.csv 来自普通软件修复题，与 RENE 的题没有拼接。
- 从原轨迹重建集合时，先按[第 21 轮重建](../arbitration/REPLAY.md)生成 spring.gz、multi.gz、reserve.gz，再将目录作为 replay.py 的唯一参数。该入口验证历史锁。本机为 D:/round21。仓内回放不要求本机路径。

## 实际接入

~~~bash
python -B open_vote/pick.py a.diff b.diff c.diff d.diff e.diff
~~~

默认采用纯 Jaccard 中心。需要历史项时在最后加 --rates 并依次给出每槽冻结的历史通过率。参数是 0 到 1 的数值。输入顺序就是平分时的优先级。位置从 0 开始，−1 表示没有任何有效提交。未读取的文件不会影响结果。

真正省调用需要在启动生成前判断。把 open_vote 放在 Python 模块路径后，调用 pick.select(providers, history)。providers 是 1 至 10 个无参回调组成的有序列表，每个按需返回一份 UTF-8 diff 字符串，失败返回 None。history 为同长度的事前通过率列表，省略时不使用先验。返回值中 patch 为选中原文，calls 为实际调用数，skipped 为跳过数。部署端需固定同一任务、基础版本、调用顺序与失败规则。不要先把所有调用并发发出。没有绑定付费服务。

若生产系统按行为测试、人工裁决、神经网络打分或其他规则决定放行，本工具只能作为一个独立的候选推荐阶段。保证针对这里定义的相似度投票与平局规则，不能替代后续检查。
