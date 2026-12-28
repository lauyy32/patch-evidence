# 第 16 轮复算

## 公开复算

在仓库根目录运行 `python -B consensus/verify.py`，使用标准库并启用断言。预期末行为 `OK 7787 22749`。脚本在临时目录解压 [原题逐项矩阵](matrix.csv.gz.b64) 和 [逐项对照](judgments.csv.gz.b64)，核对哈希，重算每折参考、不同门槛、所有合格三元组、按主题留出和逐实现净增减，逐字节核对结果表。公开材料只包含等价类和计分，无需执行外部包。这一层无法凭符号检查原始 HTML、异常原因或规范条文。

- 以 domain、ix 关联原题，ix 从 0 开始，id 指向原始来源。phase 为 O 原题、A 常规、B 压力。judges 为 [lib.py](lib.py) 中各域参考的零起始编号，按训练正确率排序。原题 matrix 中 raw 是三个入选者，answers 是所有实现。
- judgments 的 raw、rep 分别为原输入、等价代表的全部 JS 答案，Py 后缀按 [challenge.py](challenge.py) 的项目顺序。T 为正确，? 为未知，数字仅在同一输入同一处理下标识相同错答，编号不跨列组比较。投票在合并合法值前完成。Vote 的 F 表示答错，Same 为三者严格同错。
- [effects.csv](effects.csv) 中 corrected 为错转对，filled 为未知转对，lost 为对转错或未知，net 为前两者之和减 lost。min_train=0 与 0.9 是重叠总体。py/ 开头的两种版本实现各占一行。核对摘要时不要把这两个项目当作同一个分母。
- [changed.csv](changed.csv) 和 [lineend.csv](lineend.csv) 是揭盲后分析，未写入冻结锁。要核对行尾，需将 [diagnose.py](diagnose.py) 放到下述原始快照中运行，输出这两张表。其余主表可直接公开复算。

## 从原始输出恢复

本机工作区为 round16，同级有独立归档 round16-replay.zip，SHA-256 为 `ff0939b265abe8bfb6e69db0cf85d5b1f42fae8f58fdf9a1ad2ec93e64685122`。解压到空目录后运行 `python -B replay16.py`。它使用留存的双序原始输出、公开套件和规范数据重建原题、配对、代表及全部主表，先后检查三把锁。已在空临时目录使用 Python 3.9.13 执行成功。归档包括执行日志、模块快照和 wheels，公开库不转存这些第三方分发物。该复算不重新执行被测项目。

## 从来源独立准备

在 consensus 的副本中准备下列相对路径，保留原始字节及换行。使用 Linux x86-64 容器，Python 驱动在 Windows 上运行。执行前可对照 [pilot.lock](pilot.lock)、[stress.lock](stress.lock) 和 [outcomes.lock](outcomes.lock)。前两份分别在两批正式输出前公开，第三份随结果发布。

| 路径 | 来源 |
|---|---|
| commonmark.json，cmspec/test/normalize.py | [CommonMark 0.31.2 测试](https://spec.commonmark.org/0.31.2/spec.json)和[该版比较器](https://github.com/commonmark/commonmark-spec/blob/9103e341a973013013bb1a80e13567007c5cef6f/test/normalize.py) |
| breaks.txt | [Unicode 17 GraphemeBreakTest](https://www.unicode.org/Public/17.0.0/ucd/auxiliary/GraphemeBreakTest.txt) |
| ucd/ | [GraphemeBreakProperty](https://www.unicode.org/Public/17.0.0/ucd/auxiliary/GraphemeBreakProperty.txt)、[DerivedAge](https://www.unicode.org/Public/17.0.0/ucd/DerivedAge.txt)、[DerivedCoreProperties](https://www.unicode.org/Public/17.0.0/ucd/DerivedCoreProperties.txt)、[emoji-data](https://www.unicode.org/Public/17.0.0/ucd/emoji/emoji-data.txt)，保留文件名与 .txt 后缀 |
| toml-test/tests | [toml-test 96fd088](https://github.com/toml-lang/toml-test/tree/96fd088448ec0f4d9f061c730ed7854399c46faf/tests) 的 1.0.0 与 1.1.0 清单交集 |
| uri-tests/ | [uritemplate-test 4171dac](https://github.com/uri-templates/uritemplate-test/tree/4171dac22aa67fc710b3f6df308a50bd08552986) 的 spec-examples.json 与 extended-tests.json |
| node_modules/ | 保留 [package-lock.json](package-lock.json) 并运行 `python install.py`，npm ci 禁用安装脚本 |
| wheels/ | Python 3.12 Linux wheel，按下表从 PyPI 获取，文件名和哈希见 stress.lock |

| 领域 | Python 发布项目 |
|---|---|
| Markdown | [mistune 3.4.0](https://github.com/lepture/mistune) |
| 字素 | [regex 2026.12.28](https://github.com/mrabarnett/mrab-regex) |
| TOML | [tomli 2.5.0](https://github.com/hukkin/tomli) |
| URI | [uri-template 1.3.0](https://gitlab.linss.com/open-source/python/uri-template) |
| 周历 | [isoweek 1.3.3](https://github.com/gisle/isoweek) |
| SemVer | [semver 3.2.2](https://github.com/python-semver/python-semver) 和 [semantic-version 2.10.0](https://github.com/rbarrois/python-semanticversion) |

具备 Docker、tar 和项目依赖后，按以下顺序运行。Node 与 Python 镜像摘要分别在 lib.py 和 challenge.py 中。执行被测项目时容器只读、无网络、非特权，输入只含调用数据和实现名。重新执行须在工作副本中进行，原始输出文件会被覆盖。若哈希不符先比较字节、运行环境和项目版本，保留差异，勿重写原锁。

```text
python -B cases.py
python -B launch.py survey
python -B survey.py
python -B twins.py
python -B reduce_input.py
python -B challenge.py run
python -B grade.py
python -B tables.py
python -B audit16.py
python -B diagnose.py
python -B replay16.py
```

第一阶段每序 37,653 次。第二阶段每序 JS 182,829 次、Python 48,594 次。第二阶段复用第一阶段 JS 原输出，额外运行两组新输入及三组代表。Python 三组均运行直接与代表。重复执行用于核对稳定性，不能增加题数。
