# 第 17 轮复算与资料来源

## 从公开仓库复算

在根目录运行 `python -B acceptance/verify.py`，标准库即可，保留断言。预期出现 `877 876 4921 7803` 和 `Grid arms 18 OK`。脚本检查三次方案与结果文件的哈希，重算多种验收策略、第 13、14 轮覆盖、两组正反序结果和逐候选改判。它不联网，不执行被测包。ext 与 grid 的 raw 输出是结构、异常、参数与分数，不能用来推断未记录的行为。

- [slots](slots.csv.gz.b64) 是每个 resolved 位置的任务、补丁哈希、功能否决、生成文件数量、差分数量及原始 RQ34 标签。负一表示该套生成结果缺失。空 patch 字段为没有提交文本。文件用 base64 编码 gzip，解压方法见 verify.py。
- [trace](trace.csv.gz.b64) 与 [directions](directions.csv.gz.b64) 用系统、任务、文件序号关联。PF 为开发者通过而候选失败，FP 反向，other 不作方向推断。日志可能合并多行或使用不一致的测试名，正式差异有无以复现包列表为准。
- [pivots](pivots.csv) 保留原始功能性否决。只撤销经后续项目测试核对的 SymPy 语法错误差异。新否决来自结构复核或聚合规则。行为通过标签分别来自三个项目例或四个新数据种子。与档案里整份补丁的人审标签分列。

## 本机重放

本机 round17 同级有 round17-replay.zip，SHA-256 为 `8d4aded336e2d1ad3076075cf2bc94482bf19a582c80a3606690f12014ec7b68`。解压后可直接在归档根目录执行上述公开复算。保留 PatchDiff 原始压缩包、实际用到的 GitHub 数据、另两题的 Lite 提交和历史成绩、两种运行环境的第三方模块及代码。未打包 Docker 镜像和数据读取库。实际使用 Python 3.9.13，读取 Arrow 用 pyarrow 17.0.0、numpy 1.26.4。已从临时目录解压归档并重建逐项源数据与差异方向。

在归档临时副本的 acceptance 目录中进行下一层复算。先按 [来源摘要](sources.csv) 检查 [GitHub 快照](https://github.com/ZJU-CTAG/PatchDiff/tree/0a8ed608f9f19396e1bb3f6f3dd88b0fb88b49d6) 的 data，并将 [Zenodo](https://doi.org/10.5281/zenodo.17074796) 压缩包中的 PatchDiff/results 解到 release 下。运行 `python -B join.py`、`python -B polarity.py`、`python -B screen.py`。脚本读取存档数据，不运行其中的候选。measure.py 的命令行入口在原工作目录使用相邻的 patch-evidence 仓库，归档根目录可直接用 verify.py 重算相关统计。

新的双序执行需要 Docker Linux x86-64 和 git，已固定镜像摘要，断网、只读根文件系统、非特权用户，工作文件仅在临时区。只将候选的库代码应用到对应基线，未执行候选提供的脚本，也未重跑完整 SWE-bench。Lite 的来源规则见 [collect.py](../collect.py)，使用 SWE-bench 的 lite 提交和 [40f164d5 历史结果](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/lite)，按 cohort.csv、grid_cohort.csv 对照原始补丁摘要。下列命令会写入当前目录，应在工作副本中使用。

1. SymPy [基线](https://github.com/sympy/sympy/tree/fdc707f73a65a429935c01532cd3970d3355eab6) 配 mpmath 1.3.0。运行 `python -B replay.py`、`python -B extension.py run`、`python -B extension.py reveal`、`python -B retry.py`、`python -B decide.py`。原版 rules.json 与 extension.lock 的换行是 Windows CRLF，保留哈希时使用 Windows 主机驱动。第一次原样应用 infant 少了末尾换行、IBM 的两个 diff 头连在一起。重试只插入换行，对照删除换行后的字节内容。
2. [scikit-learn 模块](https://github.com/scikit-learn/scikit-learn/blob/a5743ed36fbd3fbc8e351bdab16561fbfca7dfa1/sklearn/linear_model/logistic.py) 的 Git blob 为 `1999f1dae7ba35e1e4fbde6d1175647b3aacb4b9`。工作目录存为 logistic.py，legacy 中用 CPython 3.7 的 scikit-learn 0.21.2、numpy 1.17.5、scipy 1.3.3、joblib 0.13.2。运行 `python -B fold.py run`。从头运行扩展请用本节末尾的完整 Python 代码。`python -B resume.py` 只用于保留了五个开发版本输出的目录。首次 `grids.py run` 使用双行解析，在 Honeycomb 和 infant 分别多打印 66 行调试信息后停止，已留存九个结果。当次使用 resume.py 补跑剩余九份。对原版的失败和补跑不重复计数。
3. 最后运行 `python -B counterfactual.py`。对比公开表和哈希，保留差异。勿使用 lock 或 prepare 子命令覆盖旧锁。

在全新副本中第 2 步可使用以下 Python 代码直接跑齐冻结的 18 个版本，然后使用同一个计分入口。新副本没有旧结果可沿用。

```python
from grids import *
import framed
files, meta = prep()
assert all(h(b) == load(Path("grid.lock"))["hashes"][p] for p,b in files.items())
Path("gridrun").mkdir(exist_ok=True)
for k in ["base", "developer", *systems, *(r["arm"] for r in meta)]:
    if k + ".py" in files:
        out = framed.drive(k, files)
        Path("gridrun", k + ".json").write_text(json.dumps(out), encoding="utf8")
sys.argv = ["grids.py", "score"]
main()
```
