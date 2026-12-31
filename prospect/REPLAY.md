# 第 24 轮复算

在仓库根目录运行。参考环境 Windows、Python 3.9.13、NumPy 1.26.4、scikit-learn 1.6.1。不要关闭断言。统计和选择均可离线完成。数值输入已包含在 inputs 中，不需要访问原始代码、付费模型或外部测试环境。

~~~powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
python -B prospect/replicate.py
python -B prospect/test_service.py
python -B prospect/grade24.py
python -B prospect/audit24.py
python -B prospect/canonical.py
python -B prospect/security.py
~~~

replicate 将分片拼入临时目录，从开发输入重新拟合直接学习对照，逐项重做外部决策，核对 [d2d735a](https://github.com/lauyy32/patch-evidence/commit/d2d735a1fff2c2a09457d23542cad5543d2a22a7) 中 predictions.csv 的 SHA-256。预测文件应为 11ddde5075f2affd07273f806a4f3fadceb28d0675ab96535f97c5ef33dce24a。test_service 检查独立接口的赢家、先后调用、停止位置及事后可用性上限。后面四个命令从封存的结果重建汇总。canonical.py 先核对原始预测哈希，按仓名和问题号投影到临时目录，再生成 identity.csv 和 strict 下的校正表。该步读取 witness/prior.txt、witness/cohort.json 和 arbitration 的四份 pred.gz，不改变原始表。若使用其他版本，模型拟合或压缩字节可能变化，应先核对决策，勿覆盖冻结预测。

## 数据字典

- inputs 每行是划分、仓、任务和 16 个位置，前八个 iter2，后八个 combo2。每个位置为样本键、可提交性、题内匿名编辑原子、数值特征、首末消息时间跨度、核验结果。生成特征顺序见 ingest.featurize，索引 18 是原始 all_tokens_length。开发输入附有训练目标。外部输入核验列只有可查询的修复与回归状态，均以 1、0、−1 表示明确通过、未观察完整、明确失败。评测代码模拟按请求读取，复算各对照时共享存储，不把预计算当作实际已节省的 API 费用。
- predictions.csv 每个方法列为原始提交位置 / 消耗生成槽 / 查询位置序列。−1 表示无有效提交。固定候选用后八位前四份，参照依序取前八位。完整字段映射见 grade24.bought。best、other、mix 分别是强重复、另一配置、两者对半。shared 统一使用直接学习指定的查询集，四份候选时所有有效位置都查。tier 按需查，all 查齐。strong4、mixed4 分别用强四份和两组各两份。best8、mix8 允许额外八次核验，是预算放宽的压力对照。
- outcomes.jsonl.gz 每行是题、仓和 16 个槽，每槽为有效标记、token、生成秒、查询的两项状态、上游 resolved、保留修复状态、保留断言数、评测秒、评分记录存在标记。缺评分时结果记零。ceilings.csv 仅供事后核对，表示各位置按测试清单最高能取得哪一层。
- summary.csv 保存所有方案的原始成功数和平均资源。effects.csv 的正值表示方法更好，cost.csv 正值表示方法更省。sensitivity.csv 与 attribution.csv 分离保留断言的可见性。统计输出单位为题均百分点或对应物理量，loo 为逐仓删除后的最小差。时间敏感性对每条未计时的核验另加 300 秒。
- security.csv 为 PVBench 匿名项目、匿名问题、匿名记录、系统、运行序号、三项布尔检查及最终布尔判定。security_summary.csv 的 far 为失败中被批准比例，false_share 为批准中失败比例，good_reject 为通过中拒绝比例。security_effects.csv 按题求各类记录占所有候选的比例，再按项目聚类。固定选择顺序为系统名、序号、匿名键。聚类单位为发布项目的统一前缀。
- [第 23 轮证明](../asymmetric/PROOF.md)给出平方支持的首选锁定条件。回投后若首选失败，替代者按已购前缀排序，不能继承全量赢家保证。分层核验的二次停止不需要预测未来结果。按固定遗漏次序查询，某份到达已知最高证据层后，后来者即使同层也不能优先。只剩一个可提交位置时直接返回。未提前声明可用性时保守地用双组都通过作上限。

## 接入

在 prospect 目录导入 serve。pool 是同题同基础版本的编辑集合序列，无效位置用 None。verify(pool, provider) 按需查询，provider(i) 返回两个裁决状态。已知所有位置有相同测试清单时可传 available=(有可查修复项, 有回归项)。reinvest(pool, ballots, provider) 的 ballots 是零参数回调列表，每次返回一份参照编辑集或 None。参考 test_service.py。接口不会自动购买服务或执行补丁。实际使用应接入自己已有的可信核验器，并将未开放的评测与查询通道隔离。

## 从原始归档重新派生

从 [iter2 的固定版](https://huggingface.co/datasets/sweagent/iter2-rl-rollouts/tree/ec07602618bc22d56e71112fc8e81943fcbd28be) 与 [combo2 的固定版](https://huggingface.co/datasets/sweagent/combo2-rl-rollouts/tree/eaff5487b8983db9aaed9e93c16e670695389827) 各取 trajectories_00 至 05 和 rewards.tar.gz。两个数据卡标注 MIT。iter2 轨迹放在工作目录 DIR，combo2 轨迹放 DIR/combo2，两份奖励文件各放入 DIR/iter2 与 DIR/combo2。将两个固定版的 Hugging Face API 含文件大小元数据保存为 DIR/iter2-rl-rollouts.json 及 DIR/combo2-rl-rollouts.json。预处理仅解码 JSON，不执行轨迹中的内容。在独立工作副本依次运行以下步骤。

~~~text
python prospect/ingest.py DIR
python prospect/timing.py DIR
python prospect/broker.py DIR dev
python prospect/policy.py DIR cv
python prospect/broker.py DIR external
python prospect/policy.py DIR predict
python prospect/broker.py DIR final
python prospect/grade24.py DIR
python prospect/audit24.py DIR
python prospect/replicate.py DIR
~~~

broker 是本地数据隔离层，需解析含评分的公开文件以投影可查询列。外部预测完成前不导出最终列。不是第三方保密盲测。确定性哈希、数值特征及分组用于复核，有效性按原归档的完整提交判定。

安全侧使用 [PVBench](https://github.com/cla7aye15I4nd/PVBench/tree/e5982b988ff41c5d69537ef480425d0cdc3e384e) 的已发表判定，普通复算只用匿名表。pv_counts.py 的 checks、grade 两个阶段按档案同一候选键分别投影已有布尔值，security.py DIR 执行连接。不运行外部测试，不发布补丁、日志正文或漏洞复现材料。
