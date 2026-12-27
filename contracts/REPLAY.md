# 如何复查第 15 轮

## 公开复算

在仓库根目录运行以下命令。建议 Python 3.10 或更高版本，原机使用 Python 3.9.13。只用标准库，开启断言。

```bash
python contracts/verify.py
python contracts/explain.py check
python contracts/explain.py 1440
```

第一项在临时目录从 [训练例投影](anchors.json) 重算输入、预测、解释、预算顺序，比对设计时的摘要。由 [双遍一致的布尔矩阵](matrix.json) 复原全部 56 个原始文件摘要，结合 [外部引擎](references.json) 重算版本成绩和全部配对表。外部面板公开版复查预测摘要、投票与计数，不从原始报告重建每一条官方标签。第二项通过枚举比给定集合少一例的可能集合独立复核最小性。第三项输出某个见证、所需例子和各版本输出，编号从 0 开始。

- [semantic.csv](semantic.csv) 中 new 表示原子去重后含上下文的主分析，all 为全库，atom 只取去重后的原子。total 包含失效版本，eligible 为目标稳定提供布尔值的数量。unknown 表示判据放弃。tp、fp 为正确与错误指控。groups 统计涉及的不同关键词，不能等同于不同缺陷。
- [budget.csv](budget.csv) 按版本、方法和预算统计命中的不同关键词。Random100 为 100 个次序的均值。[transitions.csv](transitions.csv) 的 version 为一对发布中的后者。paired.csv 与 ranked.csv 的差额向量使用 [install.py](install.py) 的七仓顺序。
- [external.csv](external.csv) 的 seq 从 1 开始，j 从 0 开始，outputs 每一位对应 [sources.csv](sources.csv) 同序的一行。1、0 为通过、拒绝，问号为未知。seen 标志与训练锚点的内容相同。额外草案的原始预测列与标签见 follow.csv.gz.b64。使用 Base64 解码后再解 gzip 即可取得 CSV。new 标志与主表的去重范围不同，详见 [FOLLOW.md](FOLLOW.md)。
- 公开锚点来自 [JSON Schema Test Suite](https://github.com/json-schema-org/JSON-Schema-Test-Suite)，保留[原许可](TEST-SUITE-LICENSE)。[Bowtie](https://bowtie.report/) 报告会滚动更新，设计与补充锁中记录所用快照的精确摘要。训练与 2020-12 快照分别为 draft7.json 和 sealed.json。另四份采用官网文件名。

## 从原始数据复算

原机 round15-replay.zip 含三份锁内文件、六份 Bowtie 快照、依赖锁、原始输出、错误日志、外部引擎的 Python wheels 与实验程序。SHA-256 为 `3ee6d8e78b2c7d171f9be9217c03c2b03d4366484b9af8b277aa227afdf04e0b`。在独立副本内依次执行 infer.py、produce.py、choose.py、certify.py、grade.py、scope.py reveal、panels.py、verify.py、explain.py check。已经从压缩包独立重放，根目录 33 个 JSON、CSV 和锁文件的摘要无变化。这项检查重算保存的轨迹，没有再次调用候选。

## 重新执行发布版本

正式执行使用 Docker，断网、非特权、只读根文件系统。Node 与 Python 镜像摘要在 [execute.py](execute.py)。使用干净副本。原机重放包的 modules 目录已含逐版本 package-lock.json。公开版的 dependencies.json.gz.b64 解压得到 JSON，键为 modules 子目录名，值为依赖锁原文。将各锁恢复到相应子目录后运行 install.py，以 npm ci 安装并关闭安装脚本。原机压缩包不包含 node_modules。目标行为来自 npm 发布产物，元数据中没有提交号的版本保留空值。

首次执行顺序为 execute.py smoke、infer.py、produce.py、choose.py、certify.py、freeze.py design、execute.py blind、library_mount.py、grade.py。已有缓存会跳过，重复冻结会报错。重执行须使用无旧 blind、smoke、design.lock 和 outputs.lock 的独立工作副本。正式确认时应先逐项核对新锁与旧锁。发布版本与测试已经揭晓，此操作仅用于复现。

schemasafe 1.2.0 在编译阶段调用 WeakMap.clear，原始失败保留。最初的 freeze.py outputs 因容器临时目录不能映射原生动态库而中断。library_mount.py 仅为固定的 Python 依赖增加独立库目录，再执行同一冻结逻辑。已经产生的目标输出没有覆盖。两套外部引擎分别为 Python jsonschema 4.26.0 与 jsonschema-rs 0.45.0。作用域补充验证首次投影遇到旧版列表形式的 items，作答前已把这种调用失败记为未知，未改主预测。
