# 第 20 轮使用与复算

[实验报告](REPORT.md) · [冻结方案](PLAN.md) · [主预测](predictions.csv) · [历史复盘](RETROSPECTIVE.md)

## 用自己的补丁选一份

在项目根目录运行。每个文件均为同一任务、同一基础版本下的 UTF-8 Git diff。目标按原始尝试顺序给出。其他配置各给首份有效提交，放在 --peers 后面。没有可用的额外提交时，把所有竞争候选作为目标，使用 mix。程序只读补丁并输出 JSON，不应用或执行提交。

```bash
python -B selection/pick.py a.diff b.diff c.diff --peers u.diff v.diff
python -B selection/pick.py a.diff b.diff c.diff --peers u.diff v.diff --mode panel
python -B selection/pick.py a.diff b.diff c.diff d.diff e.diff --mode mix --seed 1901
```

默认 consensus 选与外部参照平均相似度最高的一份。panel 从封存的旧 Python 数据重新训练主排序器，需下述科学计算环境。mix 从竞争池选相似度中心，按种子随机打破平局，重组统计取所有并列选择的期望。默认和 mix 只需标准库。selected 是选中的文件，tied 给出并列，skipped 列出空白和超过 250,000 字节的文件。分值用于排序，不是验收通过概率。缺少可解析的生产改动时相似度可能为零。不要把相似度当作合并批准。

## 已发布数据复算

保持 Python 断言开启，工作目录为项目根。前两条只用标准库。主结果从预测和逐位置标签重连，核对三个阶段摘要和五张输出表。历史复盘只读第 19 轮封存材料。后两条需要 NumPy 和 scikit-learn，分别重算五次预算重组和运行 11 项回归测试。

```bash
python -B selection/grade.py
python -B selection/retrospective.py
python -B selection/budget.py
python -B -m unittest discover -s selection -p "test_*.py"
```

原机使用 Python 3.9.13、NumPy 1.26.4、scikit-learn 1.6.1、SciPy 1.13.1、joblib 1.4.2、threadpoolctl 3.5.0。重建原始特征另需 PyArrow 17.0.0。若使用本机缓存，PowerShell 里先设置 `$env:PYTHONPATH='D:/round17/deps;D:/round18/deps'`。用其他环境复现时留意浮点尾数、压缩器版本和模型库差异。

| 材料 | 核验范围 |
|---|---|
| [design.lock](design.lock) | 方案、特征、训练、计分、单测、旧标签、源摘要、历史筛选键和聚类代码 |
| [predictions.lock](predictions.lock) | 预测表与[选择不同的池、题、仓库数](support.json)。预测值是原始 run_index，不是过滤后的数组下标 |
| [results.lock](results.lock) | 主批标签、指标、聚类区间和各分组结果 |
| dev.csv.gz 和 test.csv.gz | 每行一个候选位置，前八列为轨迹 ID、题、仓库、语言、配置、运行序号、补丁 SHA-256 和外部参照数。其后为数值特征。in 和 out 分别表示池内和池外。其他系统可提供参照，即使自己的有效补丁不足以组成目标池 |
| dev_y.csv.gz 和 test_y.csv.gz | 按轨迹 ID 连接的二元上游验收。主批保留原分母。CSV 中各通过率和差均以 0 至 1 为率的单位，报告将差乘 100 换成百分点 |
| [budget.py](budget.py) 和 budget.json.gz | 揭盲后另存的 82 张相似度矩阵上三角与 80 槽验收。按系统名和运行序号排序，无效槽记 −1。与主批的 6,394 个标签逐个比对过 |
| [retrospective.py](retrospective.py) | 从选择顺序、补丁摘要、主批与补充观测、验收重算机会和早停。读取数与墙钟成本分开 |

## 从归档重建

数据来自 [Nebius SWE-rebench-leaderboard-trajectories](https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard-trajectories/tree/ed7fa382d5a6bbdd1524a0fde184f76fc88982e8/data)，版本 ed7fa382d5a6bbdd1524a0fde184f76fc88982e8，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 标注来源。这里对原记录做了筛选、特征化和统计汇总。分别核对 [37 份开发分片](dev_sources.json)和[9 份留出分片](test_sources.json)的 SHA-256。原机缓存位于 D:/round19/raw，工作中间件位于 D:/round20。不要覆盖旧锁。

在**独立工作副本**中运行以下 PowerShell 命令。仅重训可跳过 foreach。先复制保留原 predictions.csv 等文件，再将它们改名作字节比较。下例只在副本中工作。

```powershell
$raw = 'D:/round19/raw'
$tmp = Join-Path $env:TEMP 'patch-evidence-20-replay'
foreach ($split in @('dev','test')) {
    python -B selection/prepare.py $raw $split edits $tmp
    python -B selection/prepare.py $raw $split logs $tmp
    python -B selection/prepare.py $raw $split join $tmp
}
Rename-Item -LiteralPath selection/predictions.csv -NewName previous.csv
python -B selection/learn.py freeze
python -B selection/grade.py
```

learn.py freeze 会核对设计摘要。模型读取 dev_y，预测阶段不读 test_y。grade.py 检查预测摘要，因此即使实际通过数相同，单个位置变化也会被检出。开发四折表另可用 `python -B selection/learn.py dev` 在独立副本重建。要重建留出标签或预算矩阵，在副本中先把相应输出文件改名，依次运行 `python -B selection/outcomes.py D:/round19/raw test` 和 `python -B selection/budget.py build D:/round19/raw`。后者要求 budget.json.gz、budget_tasks.csv 和 budget_summary.json 尚不存在。

## 本次运行记录

先检查缓存结构和元数据，开发批四折加入额外同信息对照后重算，原有各臂成绩不变。正式分析在读取留出标签前锁定 16 种策略，先同步设计和预测两次 Git 提交。普通 Git 推送受本机凭据影响，改由 GitHub 插件按原文件树同步。揭盲一次，标签完整，无需补跑候选。单独从预测提交解包，以原缓存重建两批特征和重新训练后的预测，全部摘要一致。独立检查也从 CSV 重新连接主比较，并从矩阵重算五次重组。命令行工具初测时 mix 把整个特征字典送入集合求交，修复后用相同输入复测并加入单测。它与已封存计分程序分离。

第 19 轮的早停和第 20 轮的五次重组都属于事后工作。保留全部方法、所有分母和失败方向。公开材料足以复算选择、验收和离线预算对照，不能从数值表单独还原每条轨迹的实际命令内容。
