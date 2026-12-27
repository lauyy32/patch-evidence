# 第 14 轮复算入口

## 公开表

在仓库根目录执行 `python relations/verify_public.py`，使用 Python 3.10 以上版本并保留断言。复核 255 × 54 项判决、216 行汇总、48 组配对比较、见证映射和事后诊断。公开复算不执行 JVM，也不重建未发布的原始轨迹。

- [decisions.csv](results/decisions.csv) 每行一个候选，correct 为归档标签。13 种方法的四位串从左至右为追加 0、4、12、24 条，1 表示拒绝。两列全库结果各一位。proof_ids 按相同列序和预算展开，点号分隔，空位为未拒绝，其余指向 [witnesses.csv](results/witnesses.csv)。**FullDiff 是冻结实现的错误列，正确的补充计算在 [coverage.csv](results/coverage.csv) 的 full_direct。**
- [design.csv](results/design.csv) 以缺陷为单位，bank 含原测试。signals.csv 的 stable 是可参与投票的双遍一致记录。divert 计顺序变化，decisions 的 changed12 计集合变化。coverage 的 law_pairs 是候选、变换与标量位置的组合，raw 表示全库未变换输入能否通过性质判据拒绝。examples.csv 枚举全库检出的输入，允许同一输入由不同判据命中。
- 控制端记录 68,648 行，双遍不一致 1,003 对。匿名候选有 78,022 个应查询位置，输出 156,030 行，JacksonDatabind-59 有 7 个位置两遍均缺记录，另有 2,425 对不稳定、55 个稳定类加载错误，剩余 75,535 个可计。所有候选都留在分母。两遍在独立 JVM 中反转测试方法与变换顺序，类加载器按测试类复用。合并各固定策略首个见证，10 份候选共 12 个输入在新 JVM 各跑两遍，20 种候选、输入与理由组合全部复现。额外 30 次随机排序不在该复跑内。
- [protocol.lock](protocol.lock)、[prediction.lock](prediction.lock)、[confirmation.lock](confirmation.lock) 是相对原机目录的 SHA-256 清单。依次对应冻结实验、预测和缩库复跑。公开脚本只校验实际提供的锁内文件。后加的 transport、coverage、pack、verify_public 和 XPath 核验不属于最初算法锁。

## 原机重放

原机工作目录为 relation14，与 behavior-amplification 和 directional 同级。relation14-replay.zip 保留三份锁引用的文件、编译包、原始轨迹和结果，SHA-256 为 `0af85f60b807f6dd0f71dfbf6b9a1307974f4190aa9e4ae9dce4ef071fc4e49a`。其中包含第三方编译产物，仅在原机保存。解压至上述两目录旁的新目录后进入该目录，使用归档的固定 Git 版本，依次执行以下命令。勿在原始目录覆盖锁和轨迹。

```bash
python predict.py
python score.py
python pack.py
python coverage.py
python verify_public.py
```

实际已在独立副本完成以上重放，执行前后 results 的 19 个文件摘要一致。其中 standard.csv 沿用已生成结果。单独复跑 XPath 检查使用 `python standard.py`，需要归档测试、Docker 以及 common.py 固定的 Java 17 镜像。

## 从源码重建

使用 [Defects4J 指定版本](https://github.com/rjust/defects4j/tree/a83e47921152721569cb95d6d7b91c4be277d940) 的项目定义与依赖，及 [PraPR 归档](https://github.com/claudeyj/patch_correctness/tree/7edb0083a4e54d769c789300aa0a28def694c057)。本机 JxPath 定义位于 directional/d4/framework/projects，两个 Jackson 定义位于 relation14/framework/projects。三个项目的历史 Git 库放在 relation14 内同名目录。JUnit 4.12 和 Hamcrest 1.3 位于 directional/drr/lib，EvoSuite 运行库为 behavior-amplification/evo.jar。所需历史依赖、Git 对象与镜像没有打包在公开仓库内。

在独立干净目录依次使用 build.py、extend.py、execute.py control、corpus.py。构建中曾为 JxPath 恢复 XML 资源、旧构造器和接口，JxPath-13 有一条控制测试反复超时，冻结前已列入 data/blocked.json。保留首次失败与适配后的原机文件，最终使用哪些包和对照轨迹由 protocol.lock 决定。Windows 下 JacksonDatabind-59 的 36 份候选使命令行超长，改用 [transport.py](transport.py) 把相同指令作为 tar 成员传入，仅续跑未生成压缩轨迹的任务。

新目录的执行顺序为 freeze.py protocol、transport.py blind、predict.py、freeze.py prediction、transport.py confirm、freeze.py confirmation、coverage.py、score.py、pack.py。已有锁不可覆写。重建环境可能造成不同轨迹，当前批次已揭晓，只能做复现或开发分析。
