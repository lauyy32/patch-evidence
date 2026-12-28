# 相关工作与可检验的创新空间

本轮查找同时满足真实候选、具体分歧、独立判据与最终验收记录的材料。按研究问题组织证据，避免把多篇论文的不同分母相加。这里是定向检索，未做系统综述。

## 差异究竟证明了什么

- [DiffTGen，ISSTA 2017](https://cs.brown.edu/people/qxin/papers/testgen_issta17.pdf)从原程序和补丁的执行差异出发生成输入。[RGT 大规模评估，EMSE](https://link.springer.com/article/10.1007/s10664-020-09920-w)用开发者修复作生成测试的真值来源。前者提示分开保存输入和语义方向，后者构成必须比较的有参考判据。
- [FSE 2023 补丁正确性大规模复核](https://lingming.cs.illinois.edu/publications/fse2023b.pdf)使用 PraPR 产生的补丁池检查判定方法。很多候选可能集中在同一缺陷。第 13、14 轮沿用其材料，本轮把缺陷、补丁和见证分开。
- [PatchDiff，ICSE 2026](https://software-lab.org/publications/icse2026_SWE-bench-correctness.pdf)分别研究未执行的回归测试和与开发者补丁行为不同的情况。表 8 的 77 份可疑补丁中，22 份判错，4 份判对，51 份不确定。本轮获得[原始结果](https://doi.org/10.5281/zenodo.17074796)，把每个差分测试重新关联到发生回归的补丁。原作者将差异视为可疑线索。本轮模拟将差异直接用于拒绝的后果，明确保留原人工标签。

## 增加测试能解决多少

- [BLAST，ASE 2025](https://conf.researchr.org/details/ase-2025/ase-2025-papers/76/Automated-Generation-of-Issue-Reproducing-Tests-by-Combining-LLMs-and-Search-Based-Te)结合语言模型与搜索，从问题和补丁出发生成复现测试。它解决触发问题，复现原问题的测试还可能覆盖不到修复带来的新错误。
- [UTBoost，ACL 2025](https://aclanthology.org/2025.acl-long.189/)报告扩充测试后在 36 个任务中识别 345 个被误判通过的补丁。这里最需要防范的混淆是把漏测直接归因于参考出错。若开发者正确、候选错误，额外的差分输入就可能足够。
- [TestLoc，FSE 2026](https://conf.researchr.org/details/fse-2026/fse-2026-research-papers/83/Can-Old-Tests-do-New-Tricks-for-Resolving-SWE-Issues-)将既有回归测试同时用于问题复现和修复验证。本轮也使用旧测试，进一步追问已有断言在改变输入长度与嵌套后能否继续充当独立证据。
- [OpenAI 对 SWE-bench Verified 的审查](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/)集中审查模型经常失败的一部分任务。本轮问题与之互补，入口是已通过基准的提交，分析增加复核后有什么误收与误拒。不能把两个选择分布的比率直接比较。

## 规范从哪里来

[ISSTA 2018 的注释到规格转换](https://homes.cs.washington.edu/~mernst/pubs/comments-specs-issta2018.pdf)与[DocTer，ISSTA 2022](https://mijungk.github.io/files/issta-2022.pdf)说明从文档提取规格或参数限制已有先例。[GenMorph，TSE 2024](https://doi.org/10.1109/TSE.2024.3407840)自动搜索蜕变关系。[TerzoN，FSE 2025](https://conf.researchr.org/details/fse-2025/fse-2025-research-papers/30/TerzoN-Human-in-the-Loop-Software-Testing-with-a-Composite-Oracle)组合规则、性质和示例。仅仅把这些技术串起来无法证明新贡献。

值得检验的问题是，在参考和候选一起出错时能否主动拒绝，在参考单独出错时能否证明另一种结果合理，同时不撤销其他有效否决。本轮试作两个受限恢复器，用独立于当前差分结果的旧断言、旧版文档作为输入，再用后来纳入项目的测试或另一种可执行输入表示复核。简单的异常过滤、已有通过者投票和输入表示转换都可能消除净增益，因而直接纳入对照。当前证据不足以宣称首次提出了通用恢复算法。
