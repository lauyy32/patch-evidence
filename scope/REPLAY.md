# 第 18 轮复算

## 只用公开仓库

在仓库根目录运行 `python -B scope/verify.py`。本机使用 CPython 3.9.13，保留断言，无需联网、科学计算包或运行第三方候选。程序把公开数据复制到临时目录，逐级核验 [pred.lock](pred.lock)、[multi.lock](multi.lock) 和 [release.lock](release.lock)，重新计算两个盲测的汇总、配对、区间、分组、缩减诊断，核对调用冲突清单及互斥仓库。最后一行以 OK 开始。逐候选原始差异文件可通过在 scope 副本中运行 `python -B grade.py` 生成。该命令会重写副本中的主表，同时生成 per_task.csv 和 changes.csv。

- predictions.csv.gz 解压后为首批预测。answers.txt 与之同序，每行首字符为 0、1 或 ?，余下部分为同内容出现次数。other_pred.csv 与 other_answers.csv 按 key 和 uid 联合关联。key 是任务编号 SHA-256 前 16 位，uid 是原始提交文本的完整 SHA-256。用 cohort.csv 和 multi_cohort.csv 回到具体项目。
- applicable 为该补丁在严格路径上适用的规则数。missing 是其中没有观察到的数目。clone 是与旁证有相同代码文件集及编辑行集的标记。**冻结预测中的 sites 字段实际存放解析是否完整的 0/1 标志**，由输出代码的负索引造成。训练用的特征向量包括正确的位置数。这个元数据列不参与计分，保留原始列和哈希。绑定及附录计数在外部没有使用。
- grade.py 按每题等权计算准确率。区间按仓库连带抽取全部题，种子 1801。raw 净数为纠正数减误改数。单选同分取摘要最小者，quarter 是取前四分之一的题均通过比例。auc 只计两类标签兼有的任务。
- thin.b64 按首批预测顺序每份一字节，低四位依次是 peer、select、gold、joint 在缩小旁证后的二元决定，第五位表示是否有适用规则。compact.py 在临时目录重建精简决策后调用 thin.py 复算。它不能用来回推概率或旁证数。公开复算验证已存判决，不能替代原始特征提取和模型训练。

## 本机快照

round18 同级 round18-replay.zip，689,544,894 字节，SHA-256 为 `c04206356469d6763efccdcd02d5eb4399eb98e73daa050b0256a1a2ed9c370c`。这是独立实验快照，收录首批实际使用的分组后数据、第二批原始文件、计划、特征、判决、审计脚本及获取记录。没有打包依赖、首次原始 5 GB 混合文件或后来整理的报告。解压后在快照根目录运行以下命令。

```text
python -B verify.py
python -B label_audit.py
python -B witness.py
python -B authorized.py
```

后三条分别重建 26 对公开补丁和成绩文件的标签、逐调用记录、事后授权检查。查看某份候选可在本机快照内执行 `python -B witness.py 任务key 补丁uid`。逐调用明细 calls.csv 的失败行另见 [failures.csv](failures.csv)。

## 从源数据重建

在单独工作副本中执行。训练环境 numpy 1.26.4、scipy 1.13.1、scikit-learn 1.6.1、joblib 1.4.2、threadpoolctl 3.5.0。外部 Parquet 读取用 pyarrow 17.0.0。原机使用 Windows，冻结文件按原始字节校验，不要转换换行。重新生成锁会覆盖副本里的记录，请用未改动仓库核对。

1. [首批源文件](https://huggingface.co/datasets/anonymous-swepatchtest/SWEPatchTest/tree/9f9d2d8452067ef17b51506a3492072bb92ed8d2)由 `python -B download.py` 分块读取并和发布方 LFS SHA-256 核对。执行 `python -B partition.py`。快照从此步之后开始。初次分流发现重复内容，去掉唯一性假设，保存同一摘要的全部原标签，重跑后才划入训练和留出实验。
2. 依次运行 `python -B observe.py dev plan`、`python -B observe.py dev observe`、`python -B observe.py test plan`、`python -B observe.py test observe`、`python -B learn.py test`。先比对 test_pred.csv 与 pred.lock 中未压缩摘要，再在副本内运行 `python -B grade.py freeze`、`python -B grade.py reveal`。重新压缩的字节可能随环境改变，原始 CSV 单独校验。开发诊断可运行 `python -B learn.py dev`，开发训练中间打印值在回退前，正式计分使用回退后文件。
3. 第二批 [任务源](https://huggingface.co/datasets/SWE-bench-Live/MultiLang/tree/dd79647e74fd1db6297b636edbed3a528bf0ef05)与[提交源](https://github.com/SWE-bench-Live/submission/tree/3713713e3311d2de0f56337f54a37aa70d398b98/submissions/multilang)已固定。顺序为 `python -B multi_get.py preds`、`python -B multi.py build`、`python -B multi.py plan`、`python -B multi.py observe`。随后 `python -B multi_get.py results`、`python -B multi_grade.py reveal`。原始下载中遇到限流及不完整传输，由下载器重试。GitHub 源按对象摘要验证。
4. 第二批初次训练错误地读取首批测试目录，行数检查拒绝了 35,963 行输出。first_attempt.csv 逐项等于首批相同列。修复仅重定向输入并检查全部任务与补丁组合。额度中断前重跑得到 2,542 行和预测锁，续跑核对所有键和摘要、公开预测后才获取成绩。错误尝试不计入分析。
5. 揭盲后的诊断用 `python -B reason.py`、`python -B follow.py`、`python -B thin.py run` 和 `python -B compact.py`。旁证缩减初次因未使用的接口特征占位宽度不足停止，改为三列占位后重跑。没有使用第二批标签重训。

本轮运行的是源码测量、候选判决复算和签名绑定。候选仓库的完整构建和运行由上游基准完成。
