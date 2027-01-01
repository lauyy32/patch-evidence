# 第 28 轮复算

在仓库根目录运行 `python -B dispatch/replay.py`。本轮测试环境为 Windows、CPython 3.9.13、NumPy 1.25.0。离线回放只读仓库中的匿名矩阵、已发表判决和历史投影，无需 Docker、模型密钥或网络。输出已存在时会比较生成字节，失败立即退出。不同 Python 和 zlib 版本可能改变 gzip 文件头，位级对照请沿用测试环境。

- [核对](audit.py)从三个数值分片恢复 591 × 28 个冻结选择，核验模型资格、项目排重与断言平局。
- [主表](report.py)用匿名键接入已锁定选择，未知按未成功处理。ordinary 和 behavior 的 passed 是 method 的成功数，delta、gain、harm 均以 target 对 method 为方向。safety 的 wrong 是 method 的错批数，saved 为相对该 method 用 AO 第二票减少的错批。withdraw 以 twice 为目标。lo、hi、loo 是项目重抽区间和逐仓剔除最小差，单位为百分点。并列顺序由匿名散列固定，另列均匀并列期望。
- [跨模型](family.py)与[直接比较](transfer_eval.py)从已选匿名键重新计分。[整仓留出](contrast.py)从便携特征矩阵重新训练。matrix0–2 每三池交错保存，行含候选键、配置、数值特征和同伴相似度。分组键按 longtail_lock 中 all 行顺序复原。
- [精确早停](calibrate.py)、[同预算回放](duel.py)、[回归剪枝](prune.py)、[断言短路](lazy.py)与[穷举测试](test_dispatch.py)可分别运行。自适应接口为 prune.guarded(generate, check, cut)，返回候选索引、已生成数和唯一回归查询数。generate(i) 给编辑集合，非法槽给 None。check(i) 按通过、未知、失败返回 1、0、−1。cut 由 calibrate.threshold(records, alpha) 从校准仓给出。records 为 (仓名, 全预算是否成功, [(置信度, 是否成功), ...])，最后一项列表不含最终批。默认 2、4、8，短池传截断且严格递增的 schedule。
- [历史面板](helpers.py)在离线模式读取 helper_rows 和 first。若持有 R27 的 x_test.gz、y_test.gz，在脚本后追加其所在目录可再生成历史参照选择与长度表。

## 从公开来源重建普通输入

原始数据版本见[方案](PLAN.md)。需要 PyArrow 17。将 Longtail-SWE 的 data/hard.parquet 放在 DATA 根目录，将 Longtail-SWE-trajectories 的 data 下 11 份 parquet 放在 DATA/Longtail-SWE-trajectories，保留文件名。完整来源含其他字段，预测进程按列投影。依次运行以下命令，其中 DATA 换成实际目录。

```text
python -B dispatch/longtail.py DATA
python -B dispatch/contrast.py --project
python -B dispatch/family.py DATA
python -B dispatch/transfer_eval.py
```

longtail.gz 是 11 MB 的本地中间件，哈希见[排序锁](LOCK.md)，仓库提供可直接复算的数值分片。若只需普通任务判分的原始连接，在 dispatch 目录运行 `python -B -c "from reveal import real,Path; real(Path('DATA'))"`。安全实验离线运行 ranking.py 即可从匿名集合恢复全部分数。admission.csv.gz 保存按索引匹配的公开集合成员资格，无需获取或运行样本。

## 从源文件重新执行受控实验

libraries.gz 为 gzip JSON 数组，每项为仓名、wheel 文件名、公开地址和 SHA-256。使用固定版本制品放到 WHEELS 目录，无须安装。wheels.py 是原始发现脚本，会随上游版本变化，复算请按锁定清单。准备本机标签 patch-evidence19:final，入口 python 为 Linux CPython 3.12.16，仅需标准库。容器只读挂载 worker.py，禁网、无特权、限制 CPU、内存和进程数。

```text
python -B dispatch/execute.py WHEELS predict
python -B dispatch/execute.py WHEELS grade
python -B dispatch/report.py
```

两次独立容器重放得到相同 public.gz 和 hidden.gz。回放现有任务已知答案。若做新盲测，须重新划分未见项目并在独立目录生成新锁。原评审包、对话、第三方源码和完整轨迹均留在本机。
