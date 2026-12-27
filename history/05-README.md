# Patch Evidence · 从补丁分歧到行为裁决

当两个补丁修改同一个函数时，怎样知道哪条证据足以决定选谁？

我们让程序从问题描述、修复前的调用者、历史测试和接口声明中恢复要求，再查看候选在同一要求下是否表现不同。每条判断都要能追到原始位置。证据不足或方向冲突时，保留原先的选择。

**这次跨任务实验没有得到稳定增益。** 在 191 道题上，系统先验选对 85 题，加入自动合成的证据后选对 84 题。更有解释力的结果来自逐对核验。程序找到 256 对局部表现不同的补丁，给出了 65 对有方向的选择，两组没有交集。原版裁决来自参数依赖的静态近似。连接触发输入、实际调用者和独立要求，仍是方法的核心难题。

[研究报告](../REPORT.md) · [对照结果](../results/scores.csv) · [候选清单](../results/candidates.csv) · [证据索引](../evidence/observations.csv) · [继续研究](../HANDOFF.md)

## 先看一个能把结论颠倒的例子

Django 15061 希望移除组合控件标签里的 `for` 属性。修复前的 [Widget.id_for_label](https://github.com/django/django/blob/2c01ebb4be5d53cbf6450f356c10e436025d6d07/django/forms/widgets.py#L268-L277) 说明没有 ID 时应返回 None。程序从父类提取了这条要求，用它检验子类补丁，偏偏把六对都选错了。

顺着 [BoundField.label_tag](https://github.com/django/django/blob/2c01ebb4be5d53cbf6450f356c10e436025d6d07/django/forms/boundfield.py#L169-L172) 再走一步，问题就清楚了。没有 ID 时，这条路径根本不会调用上述方法。有 ID 时，只有返回值为真才会写入属性。应当观察的是最后有没有写入 `for`。

在这个事后案例中，指定旧调用文件之后，程序从标题识别要移除的键，从调用端提取两层条件，尝试空值、空串和两个非空 ID。它选对了 5 对，剩余 1 对需要额外实例状态。5 对共享一个胜者，原先验也选中了它。这个案例说明如何检查证据的适用性，不能算作五次独立改进。

| 从哪里开始 | 可以核查什么 |
|---|---|
| [inherited.py](../inherited.py) 和 [继承契约结果](../results/inherited.json) | 缺省输入的旧文档如何诱发错误选择 |
| [observe_client.py](../observe_client.py) 和 [调用端结果](../results/client.json) | 哪些输入能到达调用，返回值怎样控制属性写入 |
| [test_engine.py](../test_engine.py) | 矛盾证据、未知分支、调用者变化和输入扰动的最小样例 |

## 两分钟核验

下载仓库后在根目录运行。第一条命令仅使用 Python 标准库，直接按候选编号、公开成绩和策略选择重新计算 32 行汇总。它不访问网络，不需要 GitHub 令牌。第二条运行 9 个回归测试。

```console
python check_public.py
python -m unittest -v test_engine
```

完整复算使用 CPython 3.9.13、NumPy 1.25.0 和 DuckDB 1.3.2。原始冻结环境为 Windows。语法树序列化和文本换行会影响字节摘要。建议用相同环境复算。仓库目录与实验缓存目录并列。

```text
workspace/
  patch-evidence/     代码、分析约定、汇总与可复算表
  patch-lab/          原始输入、匿名候选、系统映射与成绩，仅保留在本机
```

**已经有完整缓存**时，在仓库目录运行 `python replay.py`。复算程序在临时目录重建预测，确认摘要后才复制成绩，逐字节比对 13 份结果。不会覆盖原始记录。

**从公开上游恢复**时，请在没有相邻 patch-lab 的新目录操作。先运行以下命令。恢复器从固定版本读取任务和基线源码，按冻结清单取回历史测试，检查每份资产的摘要，再执行预测、评分和重放。公开提交所在的 S3 路径可能失效或更新。输入不一致时停止，保留差异供核查。完整联网恢复依赖外部服务。

```console
python -m pip install -r requirements.txt
python restore.py
```

## 程序怎样工作

1. **划分任务。** [collect.py](../collect.py) 以 Lite 测试集的 300 题为起点。与 Verified 重合的 93 题只用于计算生成系统的历史通过率。其余 207 题留作跨任务评估。预测程序读取匿名题目与候选，不读取系统映射和评测结果。
2. **还原补丁。** [patches.py](../patches.py) 要求提交仅涉及一个可识别的生产 Python 模块，按上下文严格应用，去掉与基线或同题其他候选语法树相同的实现。选取不同实现最多的模块。候选至少两个才进入比较。
3. **恢复要求。** [contracts.py](../contracts.py) 在旧提交中按包结构寻找测试。[induce.py](../induce.py) 提取参数绑定、解包、下标、返回类型和受限的输入输出例子。[routes.py](../routes.py) 另行提取问题里点名的参数，追踪它是否影响分支、返回、写入或调用实参。参数依赖是一项较弱的近似。
4. **寻找差异。** [finite.py](../finite.py) 从边界值、默认值和空值构造有限输入，解释允许的语法子集。[synthesis.py](../synthesis.py) 还会扰动局部条件，记录哪项写入、返回或调用受影响。遇到无法解释的外部调用时保留未知。全程不导入或运行第三方补丁。
5. **保留证据。** 同一要求下，一侧满足而另一侧违反才产生方向。有相反方向则未决。整池选择先移除被击败者，再按先验选取余下候选。若全部被移除则回退。两两比较和整池首选分开计分。
6. **锁定后评分。** [freeze.py](../freeze.py) 记录分析计划、代码、输入和预测摘要。[score.py](../score.py) 关联公开结果。[audit.py](../audit.py) 用浮点差值重算汇总并校对逐题选择。引用 [results/scores.csv](../results/scores.csv) 中的修正值。原始脚本的整数截断问题及更正见报告。

## 从一个数字查回证据

打开 [tasks.csv](../results/tasks.csv)，按 task、scope 和 policy 过滤。pool 行的 selected 是从 0 开始的题内编号。再用 task 和 index 查询 [candidates.csv](../results/candidates.csv) 得到系统、补丁摘要和成绩。[pairs.csv](../results/pairs.csv) 中 1 指左边，−1 指右边，0 表示无方向。均匀选择直接取均值，其他方法无方向时回退先验。

[modules.csv](../evidence/modules.csv) 给出仓库、提交和源码路径。[observations.csv](../evidence/observations.csv) 的 verdicts 按同一候选顺序排列，T 表示满足，F 表示冲突，问号表示未知。重复记录可以来自不同调用点或不同策略，不能视作独立样本。[divergences.csv](../evidence/divergences.csv) 中相同字母代表同一行内相同局部结果，问号仍表示未知。原始输入与路径保留在本地 predictions.json。

## 研究范围

评测使用 [SWE-bench Lite](https://huggingface.co/datasets/SWE-bench/SWE-bench_Lite/tree/b0dde1093fe417d83b7184254edf8199c1f0dff5)、[SWE-bench Verified](https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified/tree/78f471bf655a3137b2e8a75af1501690ec009ec3) 和 [公开评测归档](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/lite)。使用归档中的执行标签，没有重新运行各项目的测试套件。这里研究的是 Python 功能补丁的选择，尚未验证安全补丁场景。原项目源码、完整问题正文、提交补丁和本地缓存不随仓库分发。
