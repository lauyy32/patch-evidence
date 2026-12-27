# 第 16 轮 · 哪些工作已经解决了判据问题的哪一部分

研究问题是当三个高准确率实现给出完全相同的错误结果时，独立行为规范有没有足够多的机会纠正它们。以下是围绕这个问题的定向调研，分别看证据来源、适用条件、评测对象和未解决的问题。

## 规范本身能否提供独立答案

[JEST，ICSE 2021](https://plrg.korea.ac.kr/assets/data/publication/icse21-park-jest.pdf)把机械化规格与多个实现并列比较，连规格也当成待检查对象。[Feature-Sensitive Coverage，PLDI 2023](https://plrg.korea.ac.kr/assets/data/publication/pldi23-park-jestfs.pdf)按规格执行中的特征细化覆盖，为一致性测试提供比输入形状更强的搜索目标。两者的关键资源是可执行规格。我们若把手工实现的语义直接当作自动学习产物，会高估方法能力。

[ISSTA 2025 的可追踪 RFC 解读](https://conf.researchr.org/details/issta-2025/issta-2025-papers/77/Validating-Network-Protocol-Parsers-with-Traceable-RFC-Document-Interpretation)从规范文本产生可以追溯到条文的近似判据。它提示我们保留外部依据与失败位置。第 15 轮的自定义元模式说明，即使公式正确，条文是否适用仍需另证。

## 从分歧到行动

[Oracle-Guided Program Selection，ISSTA 2024](https://mechtaev.com/files/issta24.pdf)把判据用于选择候选程序。[TerzoN，FSE 2025](https://conf.researchr.org/details/fse-2025/fse-2025-research-papers/30/TerzoN-Human-in-the-Loop-Software-Testing-with-a-Composite-Oracle)整合隐式规则、性质与示例，帮助使用者识别断言不一致。由此可以区分两个上限。外部规范可能证明三个候选都错，仍未必有另一个正确候选可替换。若候选相同，继续优化排名无从改变答案。

[GenMorph，IEEE TSE，ICSE 2025 期刊报告](https://conf.researchr.org/details/icse-2025/icse-2025-journal-first-papers/55/GenMorph-Automatically-Generating-Metamorphic-Relations-via-Genetic-Programming)利用搜索生成蜕变关系。[LWDIFF，ICSE 2025](https://conf.researchr.org/details/icse-2025/icse-2025-research-track/225/LWDIFF-An-LLM-Assisted-Differential-Testing-Framework-for-WebAssembly-Runtimes)利用语言知识拓展差分测试。两类工作都能帮助找到输入。要推翻一致结论，关系还必须给错误定向，或提供可确定方向的锚点。只知道两个结果不相容仍不充分。

## 怎样区分准确率、有效性和泛化

[ASE 2025 的独立时间样本研究](https://conf.researchr.org/details/ase-2025/ase-2025-papers/10/Do-LLMs-Generate-Useful-Test-Oracles-An-Empirical-Study-with-an-Unbiased-Dataset)从 135 个 Java 项目收集 13,866 条晚于模型训练截止时间的判据。[DCAware，ASE 2026](https://conf.researchr.org/details/ase-2026/ase-2026-research-track/91/Escaping-the-Self-Repair-Trap-Improving-Test-Oracle-Generation-via-Dual-Context-Awar)研究不断根据执行反馈修改断言可能损害判错能力的现象。这支持分开记录发现样本、协议冻结、留出验证与事后分析。公开一致性套件也可能已被维护者用来开发实现，能衡量当前公开义务上的剩余空间，无法代表未见输入分布。

## 有价值的增量

单独的规范解释、多实现投票、关系生成、选择程序或计算最小解释都已有先例。值得检验的增量是针对共错建立可检验的推翻条件，能在不同语义上降低错误裁决，同时保留不应推翻的正确结果。必须比较同一预算下的强参考，落实到每条输入最终纠正和误改的计数。如果连完美裁决能改对的次数都很少，当前实验框架不具备检验稳定正收益的条件。本轮先量这个数，避免用重复的变换或版本人为增加样本量。
