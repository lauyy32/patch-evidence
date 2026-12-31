# Patch Evidence · 补丁之间的差异，什么时候足以改变选择？

同一张评审表给两份修改打了相同的分，一份通过验收，另一份失败。我们从这个现象出发，研究怎样自动找到能区分两份实现的输入，怎样判断哪个结果符合要求，以及把有限的测试机会花在哪里才更容易纠正错误。

**第一次阅读请从[逐轮研究路线](ROADMAP.md)开始。** 接续实验请读[交接说明](HANDOFF.md)。本轮见[第 24 轮报告](prospect/REPORT.md)、[预注册](prospect/PLAN.md)、[预测锁](prospect/LOCK.md)、[决策接口](prospect/serve.py)和[复算说明](prospect/REPLAY.md)。

**第 24 轮**　归一仓库名称并剔除重叠后，在 568 仓 945 题上，精确早停比两两交集界少买 115 份参照。两边都将空出的名额用于核验，精确界再多修好 6 题。强配置生成四次再核验通过 614 题，同配置生成八次只选优最高通过 517 题。前者需要可查询的现成测试。另在 9 个真实安全项目中，三项检查全过才批准比多数票少错批 110 份、多误拒 6 份，增量集中在两个项目。[第 23 轮报告](asymmetric/REPORT.md)与[停止证明](asymmetric/PROOF.md)给出前序方法。

**第 23 轮**　固定可提交的候选，按跨系统支持选择遗漏较少的补丁。H‑Tversky 相对平均 Jaccard 在三批提高 1.43、1.98、3.89 个百分点，已有的平方支持也得到相近结果。对平方支持，只需计数对手独有编辑获得的支持，就能精确判定后续参照是否仍会改变赢家。费用批每次选择比利用两两交集的早停再省 0.762 美元，79 仓均受益。在第 20 轮完整的 1,295 池上再省 982 个参照槽。均为历史回放。[第 22 轮报告](open_vote/REPORT.md)另讨论开放参选的情形。

**第 22 轮**　新增补丁可以投票也可以胜出。先限制它能替旧对手追回多少分，再限制它自己最多能从所有旧补丁获得多少支持。7,665 次历史回放均保留跑满的提交位置。八配置加入历史成绩时，费用批平均节省 6.25%，相对强三角界再省 0.56%。强生成器五次的总节省为 1.49%。在两种主计划的 2,190 次回放中，停止前一格均能构造两种赢家不同的后缀，给出了固定顺序、任意编辑集合模型下的最早性证据。选择不变也保留错误。详见[成本与覆盖](open_vote/refined.csv)、[前缀核查](open_vote/ceiling.csv)和[上轮报告](arbitration/REPORT.md)。

**第 21 轮**　历史最强配置重复五次，在 50 仓 82 题上通过 69.51%，跨系统补丁仲裁 CSPA 通过 67.56%。同候选下，分开学习投票和提交也未胜过直接学习。后续探索发现，候选间距离能给出每一张未来选票可追回的最大差距。在固定可交付候选、按需生成参照的费用回放中，保持 4,400 次选择逐一相同，平均比买齐参照节省 1.059 美元，比同样允许提前停止的普通票差规则再省 0.449 美元。详见[费用实验](arbitration/economy_effects.csv)。[第 20 轮报告](selection/REPORT.md)和[原选择器](selection/pick.py)继续保留。

**第 20 轮**　固定可提交的候选，让同一排序器再参考其他系统的补丁，在 50 仓 82 题、1,295 个候选池上纠正 86 次、误换 48 次。题均通过率从 51.90% 提高到 54.81%，净增 2.91 个百分点，按仓聚类的 95% 区间为 [0.86, 5.04]。同样的额外材料只用平均相似度就能达到 54.64%。跨系统参照的收益稳定，复杂排序的独立收益未获支持。另将原始尝试按每组五次重新分配，混合配置优于随机选择一种配置连跑五次。这项事后发现需要在可事先识别强配置的条件下检验。

**第 19 轮**　40 个新仓库的 55 道真实修复题、643 个同系统候选池中，独立规范驱动的双边裁决相对静态首选救回 16 组、误换 4 组。题均净增 1.890 个百分点，95% 区间为 [−0.252, 4.383]，与同预算先导分歧选测打平。另在 54 题上实际生成两例，让模型看到补丁差异后，能区分首选和其他候选的题数从 14 增到 27，双方都选对 23 题。差异生成提高了见证覆盖，仍缺少选优上的独立增量。

**第 18 轮**　同题实现能帮助预测验收，却可能共同添加用户没有要求的条件。首批 89 仓、35,962 份可计分补丁，两项主比较净增 135、净减 85。简化规则相对两种相似度基线净增 146 和 105，在另外 244 仓的 2,504 份可计分补丁上变为 +11 和 −1。48 个 Python 绑定冲突逐条核对后，只有一个得到题面和实际接口的共同支持，未额外改变判决。

**第 17 轮**　在 723 份有差分记录的真实补丁中，沿参考失败的线索追查到两个项目各一个任务。按项目契约复核六份候选，保留其他功能否决后撤销两次误拒，新增一次拒绝。把风格也作为硬条件则只改变两项。两种受限恢复器在同题扩展中均追平各自最强对照。现有数据无法估计参考与候选共同出错的频率。

**第 16 轮**　在六域 7,530 条合格原题中，按其他折准确率选出的前三个参考同错 0 次。其他合格组合有 12 条同错，单个最强参考全部答对。一次调用的规范化在 7,301 条压力输入上多答对 14 条，改用另一位并列第一的 Markdown 实现后只剩 9 条，全部来自 SemVer。七个新 Python 项目的净增益为零。

**第 15 轮**　七个仓库的 28 个发布版本上，独立恢复的规则在合成库中追平了 Rust 和同行投票。1,854 个错误输出中有 1,764 个来自同一种十进制整除规则。在独立维护的官方留出套件中，去重后答对 213/214，却因一次规则适用范围判断错误，误指 26 个实现。评估判据需要把每一次错答会造成多少错误决定算进去。

**第 14 轮**　在三个新项目的 255 份候选上，差异引导改变了 77 份候选的测试集合，主预算下没有改变任何判决。开启和关闭引导都检出 4 份，去重差分检出 9 份。揭盲后独立检查发现，两份归档错误候选在一条拒绝它们的输入上反而符合 XPath 1.0。补丁标签与具体理由要分别验证。

## 目前知道了什么

一条证据要真正改善决定，至少要满足三个条件。它得触发行为差异，有独立理由说明谁错了，还要覆盖原选择会犯错的地方。三次实验分别说明了这些条件缺一不可。

- [调用情境实验](history/06-context.md)在 112 对一过一败的候选里判对了 33 对。原排序早已选对这 33 对，局部准确没有多救回一题。
- [多候选复核](history/08-selection.md)在 1,309 个留出任务上从 448 题提高到 452 题。另有 43 题已经找到通过者，却缺少足以改变首选的依据。后来又发现[同一补丁会因为评分规则不同而得到相反结果](history/10-replay.md)。
- [第 13 轮的反例合成](amplification/REPORT.md)在 Math-2 自动把浮点末位差放大成明显错误。迁移到 7 个新项目的 422 份候选后，成对复核检出 49 份错误，直接差分检出 59 份，输出去重的差分检出 58 份，三者均误拒 2 份。相对直接差分漏掉的 10 份中，9 份来自同一缺陷的同一条输入。

[揭盲后审计](amplification/audit13/AUDIT.md)复核了两套输入库。每套 15,192 项判决全部复现。真正改变后续研究方向的是另一项计数。七个项目的 39,148 个原始种子与候选组合中，只有 4 对标量浮点返回值可比较，且全部相同。**成对复核在等预算下落后，数值微差引导搜索的假说仍待跨项目检验。**

## 如何阅读和复算

| 入口 | 内容 |
|---|---|
| [研究路线](ROADMAP.md) | 从安全补丁评审到通用程序修复的 20 轮问题、证据和转向 |
| [历史报告](history/)和[计分表](history/tables/) | 旧报告保留当时的结论，部分原始文件只在各轮本地工作目录中 |
| [第 05 轮原首页](history/05-README.md)与[报告](REPORT.md) | 根目录原有 Python 代码、evidence 和 results 对应的 191 题实验 |
| [第 13 轮](amplification/) | Java 观测器、测试库构建、排序、协议锁、预测锁、盲测计分及差异样本 |
| [第 13 轮审计](amplification/audit13/AUDIT.md) | [逐缺陷观测](amplification/audit13/observability.csv)、[两套输入库的逐候选判决](amplification/audit13/regrades.csv)和复算代码 |
| [第 14 轮](relations/REPORT.md) | [论文精读](relations/READING.md)、[冻结协议](relations/PLAN.md)、[结果复算](relations/REPLAY.md)和[独立语义核验](relations/results/standard.csv) |
| [第 15 轮](contracts/REPORT.md) | [相关研究](contracts/RELATED.md)、[冻结方案](contracts/PLAN.md)、[外部面板](contracts/external.csv)与[程序复算](contracts/REPLAY.md) |
| [第 16 轮](consensus/REPORT.md) | [调研](consensus/RELATED.md)、[共错调查](consensus/PLAN.md)、[配对冻结](consensus/CHALLENGE.md)、[逐实现对照](consensus/effects.csv)及[复算](consensus/REPLAY.md) |
| [第 17 轮](acceptance/REPORT.md) | [调研](acceptance/RELATED.md)、[机会调查](acceptance/PLAN.md)、[结构扩展](acceptance/EXTENSION.md)、[网格扩展](acceptance/GRID.md)和[复算](acceptance/REPLAY.md) |
| [第 18 轮](scope/REPORT.md) | [照片对应论文](scope/READING.md)、[调研](scope/RELATED.md)、[首批](scope/PLAN.md)、[独立复验](scope/EXTERNAL.md)、[旁证缩减](scope/thinning.csv)和[复算](scope/REPLAY.md) |
| [第 19 轮](witness/REPORT.md) | [调研](witness/RELATED.md)、[冻结](witness/PLAN.md)、[生成对照](witness/EXTENSION.md)、[选优](witness/effects.csv)、[分歧](witness/generation_effects.csv)和[复算](witness/REPLAY.md) |
| [第 20 轮](selection/REPORT.md) | [旧实验复盘](selection/RETROSPECTIVE.md)、[冻结方案](selection/PLAN.md)、[主比较](selection/effects.csv)、[五次重组](selection/budget_summary.json)和[工具用法](selection/REPLAY.md) |
| [交接说明](HANDOFF.md) | 续跑位置、必须保持的比较条件、尚未解决的问题和下轮记录格式 |

在仓库根目录使用 Python 3.10 或更高版本执行以下命令。下列复核只依赖标准库，需保留 Python 断言。

```bash
python check_public.py
python amplification/verify_public.py
python amplification/audit13/verify_audit.py
python relations/verify_public.py
python contracts/verify.py
python contracts/explain.py check
python consensus/verify.py
python -B acceptance/verify.py
python -B scope/verify.py
python -B witness/verify.py
python -B selection/grade.py
python -B selection/retrospective.py
```

最后两条复核第 20 轮的预先封存选择、主结果，以及对第 19 轮的事后复盘。重训和五次预算重组需要额外依赖，详见[复算说明](selection/REPLAY.md)。

第一项核对第 05 轮的候选、配对及汇总。第二项复算第 13 轮的预算、检出、误拒和方法对比。第三项比较原判决和审计中的两次重算，核对可观测性分母。第四项复算第 14 轮全部预算的配对比较、见证映射和检出上限。原机重放见[第 13 轮审计](amplification/audit13/AUDIT.md)与[第 14 轮复算](relations/REPLAY.md)。第五和第六项复核第 15 轮的输出、统计与证据最小性。第七项复算第 16 轮的参考选择、共同错误和规范化收益。第八项复算第 17 轮的判决、两组同题扩展和历史对照。第九项从两个已锁定的预测表复算第 18 轮的验收与事后诊断。第十项从先导状态与特征集合重建第 19 轮选测，核对两批选择和聚类区间。
