# 第 22 轮检索判断与实验约定

检索范围包括程序修复、LLM 提前停止、投票、最小贝叶斯风险解码、集合中位数与精确中心搜索。沿 exact decision locking、unseen candidates、adaptive self-consistency、metric medoid、Jaccard median、SWE test-time scaling 等关键词核对论文原文和会议页面。以下是决定本轮对照与主张范围的工作。

| 工作 | 已有内容 | 本轮须分开的区别 |
|---|---|---|
| [Lu 与 Boutilier，IJCAI 2011](https://ijcai.org/proceedings/2011/58) | 逐步询问选票、控制最坏情形的后悔值 | 开放参选时，一份新实现同时改变选票和可交付集合 |
| [Li 与 Li，2026 预印本，§5](https://arxiv.org/abs/2610.01014) | 有限预算、单位票、固定破平的精确锁定，与从发现到决策的落差 | 不能声称首创锁定。复用单位票精确规则作为另一种选举。一次编辑相似度投票可以同时改变多个分数 |
| [Adaptive-Consistency，EMNLP 2023](https://aclanthology.org/2023.emnlp-main.761/) | 基于最常见两个答案计数的 Beta 停止策略 | 比较同预算下的编辑集合身份版。高概率判断与任意后缀保证分开 |
| [Confidence-based Pruning，EMNLP 2023](https://aclanthology.org/2023.emnlp-main.767/) 与 [AMBR，Findings ACL 2024](https://aclanthology.org/2024.findings-acl.505/) | 逐步剪去假设或分配效用评估预算 | 本轮要少生成完整补丁，不能只节约两个已生成样本间的距离计算 |
| [Model-based MBR，ICML 2024](https://proceedings.mlr.press/v235/jinnai24a.html) 与 [真实分布近似，NAACL 2024](https://aclanthology.org/2024.naacl-short.38/) | 候选、参照、概率权重可以分开 | 两种角色本身已有先例 |
| [trimed，AISTATS 2017](https://proceedings.mlr.press/v54/newling17a.html) | 用三角不等式求已知数据集的精确 medoid | 未来位置的集合完全未知，不能提前调用距离函数 |
| [Finding the Jaccard Median，SODA 2010](https://theory.stanford.edu/~sergei/papers/soda10-jaccard.pdf) | 优化任意集合到多个已知集合的 Jaccard 距离之和 | 最后一名新对手能否超过首选直接涉及这一目标。这里需要严格上界、负权项和确定性破平，直接取近似最优解不能证明安全 |
| [SWE-Replay，预印本](https://arxiv.org/abs/2601.22129)、[Kozuchi，ASE 2026 Industry](https://conf.researchr.org/details/ase-2026/ase-2026-industry-showcase/69/Kozuchi-Agent-A-Language-Agnostic-Open-Weight-Agent-for-Software-Repair) | 软件修复采样开销与多候选判别 | 复用已有工作和验证补丁是两条不同路径。本轮没有运行新测试 |
| [SSDF 1.1，NIST PW.7 与 PW.8](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-218.pdf) | 代码审查与运行测试承担不同验证工作 | 选中的身份不变，不能替代安全审查或测试 |

可检验的区别是对相似度投票中尚未出现的参选者，消去其与首选的双向票，再用编辑集合结构限制它能同时获得的支持。尚未在上述工作中找到完全等价的补丁方法。检索不能证明首创性。特别要与三角不等式本身带来的节省分开。

## 运行前约定

本轮全部是已公开成绩的历史回放。沿用第 21 轮八配置历史强度、按仓外折、费用和独立题权重。主问题在八配置各一次、按已知历史强度降序的计划上检验。每题五种序号等权。所有有效提交均可胜出。满预算分数等于其他有效提交的 Jaccard 和，加 (总槽数−1) 倍历史单次通过率。两项按满预算同尺度等权，不根据结果调系数。同分取最早。并报完全去掉历史项的原始中心。另测最强五次、最强三次加次强和第三名、前五各一次。八次计划与五次计划分开比较，按单次请求计费。

每个精确方法必须逐次复得同计划同评分的完整赢家位置，含空槽。比较不停止、逐票上限、强三角界、编辑集合大小上界。独立价值看最后一种相对强三角界的增量，美元以春季批为主，其他批只计调用。历史先验、当前票、未用槽来源、费用记录和提交资格对同策略组完全相同。所有提前停止先做决定再查账。并列出单位票精确停止、Beta 判断和不追加生成。核查可见特征一致时验收冲突。数据量、集合投影与实际使用的非空槽都要留下。
