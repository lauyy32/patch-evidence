# 为什么把补丁判断追到单条反例

## 先判断是不是一个真问题

第 14 轮 JxPath-10 的一个表达式已经说明，测试断言、缺陷版和参考版可能共同犯错。类似威胁在其他问题上也有实证。ICSE 2019 的 [On Reliability of Patch Correctness Assessment](https://baolingfeng.github.io/papers/ICSE2019.pdf)比较人评与独立测试标签，ASE 2020 的 [Automated Patch Correctness Assessment: How Far Are We?](https://shangwenwang.github.io/files/ASE-20.pdf)分析基于参考补丁的判错局限。二者说明补丁判断需要验证，不能从补丁层误差率推算错误理由的比例。

ICSE 2021 的 [JEST](https://plrg.korea.ac.kr/assets/data/publication/icse21-park-jest.pdf)把可执行的语言规范与多个 JavaScript 引擎共同纳入差分，分别报告引擎与规范问题。这项工作直接挑战“引入规范就足够”的主张。对于已有多个成熟实现的功能，同行投票也是必须正面对待的竞争方法。

我们先用 [Bowtie](https://json-schema.org/blog/posts/bowtie-intro) 的 Draft 7 开发快照检查基线。Python jsonschema、fastjsonschema、cpp-jsoncons、go-gojsonschema、lua-jsonschema 五个实现中，后两个分别出现 39 和 28 个与官方不一致的布尔值，前面三个在有布尔输出的位置无错。1,019 项的可用票多数全对。外部套件上先量化多少分歧、多少共同错误。没有共同错误时，研究问题只能是减少参考依赖，或识别官方例子覆盖不到的语义边界。

## 哪些贡献已被做过

| 相邻工作 | 已经做到的事 | 本轮必须额外回答的问题 |
|---|---|---|
| [Swami，ICSE 2019](https://mmotwani.com/publications/publication_sources/Motwani19icse.pdf) 与 [TOGLL，ICSE 2025](https://conf.researchr.org/details/icse-2025/icse-2025-research-track/60/TOGLL-Correct-and-Strong-Test-Oracle-Generation-with-LLMs) | 从结构化规范或模型生成测试预期，检验准确性和检测能力 | 能否为某一次否决给出可逐项核查的少量外部依据 |
| [Oracle-Guided Component-Based Program Synthesis，ICSE 2010](https://www.csl.sri.com/users/tiwari/papers/icse2010.pdf) 与 [Synantic](https://www.charlie-murphy.dev/docs/semantics_synth.pdf) | 用区分输入消解程序歧义，从解释器合成语义 | 没有可信目标解释器时，哪些候选解释仍能推翻当前判决 |
| [主动学习中的变异测试](https://link.springer.com/article/10.1007/s10817-018-9486-0) 与 [FAST，ICSE 2018](https://robertoverdecchia.github.io/papers/ICSE_2018.pdf) | 依据可区分变体或输入差异安排有限测试 | 近似正确的错误解释能否比普通变异覆盖更有效地分配调用 |
| [Oracle-guided Program Selection，ISSTA 2024](https://mechtaev.com/files/issta24.pdf) | 利用判据帮助选择程序 | 正确理由与最终选优要逐层验证，本轮只做到具体行为与发布间变化 |
| [现代 JSON Schema 的注解依赖消除](https://www.sciencedirect.com/science/article/pii/S0304397525005821) 与 [JSON Schema Test Suite](https://github.com/json-schema-org/JSON-Schema-Test-Suite) | 已经有跨实现实验、专门构造的语义用例和独立一致性套件 | 不能把运行多个验证器本身作为创新，必须报告盲测增量及其来源 |

## 本轮方法与反证条件

给定一个关键词的候选解释集合 H 和已知例子 E，对待判输入 x，只在全部吻合 E 的解释都给出相同答案 y 时作答。对每个会给出相反答案的解释 h，找到它在 E 上出错的例子集合。求与每个集合都相交的最小子集 C。只保留 C，仍足以排除当前判断的所有反面解释。与唯一识别整个函数相比，证明这一条见证可以使用更少的例子。若真实规则不在 H 内，这份证据可能共同指错方向。

同一批被淘汰的解释还指导测试选择。对会在 x 上给出另一判断的解释，训练错误越少，初始权重越高。重复覆盖同一解释后权重衰减。这个联结是本轮要检验的设计。版本空间、最小击中集、变异覆盖和布尔组合各自都有先例。领域语法、变换模板、两条补例仍需人工提供。应把能识别共享错误的价值、压缩解释的价值和自动排序的价值分别验证。若人工直接实现同一规范就能给出相同结果，解释压缩的实际效用仍须另证。

规范依据见 [Draft 7 核心数据模型](https://json-schema.org/draft-07/draft-handrews-json-schema-01)、[Draft 7 校验关键词](https://json-schema.org/draft-07/draft-handrews-json-schema-validation-01)和 [2020-12 校验规范](https://json-schema.org/draft/2020-12/json-schema-validation)。涉及可选格式、外部引用、动态作用域等未实现语义时放弃回答。本文是围绕具体决策的定向文献核对，不构成创新优先权证明。
