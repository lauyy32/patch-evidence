# 在看到补丁输出之前，哪些行为有充分根据

下列工作分别研究规范恢复、测试选择、弃权和补丁判定。它们已经覆盖了从文档生成断言、从旧测试提取性质、根据问题筛选测试、同时衡量误收和误拒等做法。本轮真正要检验的是，当几条解释都符合旧材料时，能否在看到候选结果前找出有充分根据的那一部分行为，并据此改善整份补丁的判决。以下是面向该问题的定向检索。对照建议与实际执行的实验分开记录。

## 怎样限制一条断言的外推

1. [Endres 等，FSE 2024](https://people.cs.umass.edu/~mendres/papers/CanPostconditions.pdf) 将自然语言意图转为后置条件，分别测量条件与正确执行是否相容、能否排除错误程序。允许所有输出也可以通过第一项。因此需要同时观察成立和违反性质的样本。如果参考自身存在错误，用与参考一致作为筛选条件会删掉能揭露该错误的规范。
2. [MR-Scout，TOSEM](https://valerio-terragni.github.io/assets/pdf/xu-tosem-2024.pdf) 从旧测试中识别有联系的多次调用及关系断言，再参数化并过滤。它给出可操作的起点。若多个旧例都只覆盖相同取值或相同开关状态，仅凭它们数量多就扩大适用范围会有风险。可用旧例中能区分两种解释的输入来决定外推边界。
3. [SpecGen，ICSE 2025](https://conf.researchr.org/details/icse-2025/icse-2025-research-track/173/SpecGen-Automated-Generation-of-Formal-Program-Specifications-via-Large-Language-Mod) 借验证反馈和规范变异搜索可验证的规格。[STARS，ISSTA 2026](https://www.software-lab.org/publications/issta2026_STARS.pdf) 先静态收集可用于断言的程序成分，再让模型组合和筛选。对修复前程序，静态信息适合查找能观测的字段、调用路径和类型。会随目标修复而变化的旧返回值应单独处理。
4. [Tufano 等，SpecOps 2026 工作坊](https://arxiv.org/pdf/2608.17177) 先让智能体写出前置条件、后置条件与未定义行为，再生成测试。在其生产缺陷实验中，论文报告相对直接生成测试提高 9.8 个百分点的缺陷检测率。仅在提示中增加一次规范推理，已不足以区分新工作。更强的要求是记录条件的来源和能推翻它的证据，移除条件后检验误拒是否上升。

## 测试如何选入，何处可能看到答案

- [TestLoc，FSE 2026 会议页](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/83/Can-Old-Tests-do-New-Tricks-for-Resolving-SWE-Issues-) 使用问题报告与旧测试做复现和验证。[作者预印本](https://arxiv.org/pdf/2510.18270) 使用 TestPrune 名称，说明如何定位关联方法并在保留覆盖的条件下缩小测试集。最直接的替代解释是仅仅把更相关的旧测试排在前面就足够。保持同一候选测试池和预算，比较相关性排序、覆盖去重与规范选择，能区分两者。
- [e-Otter++，ICSE 2026，§3.3](https://hirzels.com/martin/papers/icse26-eotter.pdf) 将十项候选测试用于旧版本和五份代理补丁。若存在从失败转为通过的测试，优先选旧版断言失败者，再用补丁改动行的平均覆盖打破并列。这里有一项额外资源，即代理实现的执行。若比较类似策略，应单列同行调用成本，保证被判候选的输出不进入其自身的规则选择阶段。
- [Fan 等，ISSTA 2024](https://mechtaev.com/files/issta24.pdf) 先找区分实现的输入，再由模型从候选输出中选择符合文字描述的结果。所有实现恰好给出同一错误时，正确答案不会出现在选项中。对此可把无差异和有差异的提交分别报告，检查是否能用独立依据拒绝一份与参考一致的补丁。

## 弃权与补丁级评估

- [Abstain and Validate，ICSE 2026 SEIP](https://conf.researchr.org/details/icse-2026/icse-2026-software-engineering-in-practice/9/Abstain-and-Validate-A-Dual-LLM-Policy-for-Reducing-Noise-in-Agentic-Program-Repair) 在启动修复前判断问题是否适合交给智能体，生成后再筛选补丁。这里要决定的是每条输入与性质是否匹配。只有一条性质证据不足时，允许其他有根据的否决继续生效。
- [TOGA 大规模复核，ESEC/FSE 2023](https://2023.esec-fse.org/details/fse-2023-research-papers/24/Neural-Based-Test-Oracle-Generation-A-Large-scale-Evaluation-and-Lessons-Learned) 发现类型选错、缺少断言和错误断言会逐层损失收益。保留所有任务的原决策作为弃权时的回退，再比较同等裁决数量的简单筛选，才能区分挑选容易样本与证据质量提升。
- [PAIChecker，ASE 2026](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/261/PAIChecker-Uncovering-and-Checking-PR-Issue-Misalignment-in-SWE-Bench-Like-Benchmark) 在 SWE-bench Verified 中发现问题与关联 PR 存在不一致。若验收标签来自基准测试，应将其与项目行为条款的支持程度分列，保留冲突个案。
- [SWEPatchTest，2026 年 10 月预印本，§§2–3、§5](https://arxiv.org/pdf/2610.18004) 在 619 道题和 82,579 份候选上同时要求复现问题、接受所有通过官方测试的补丁、拒绝所有未通过者。联合验证率最好的配置达到 9.21%，该配置的单参考复现率为 59.29%。任务经过难度筛选，正确性取自官方测试。其数字不能用来推算其他样本的收益上限。对多候选验收，应保留逐份纠正与误改，并按任务平均，防止候选数多的单题支配结果。

最有解释力的对照使用同一批见证，只替换判据。第一组取消适用条件，第二组保持裁决数量但按旧例支持数筛选，第三组允许规范冲突时采用多数意见。三组分别检查适用条件的贡献、弃权的选择质量以及处理歧义的必要性。若简单策略足以追平，结论应落在可验证的具体机制上。
