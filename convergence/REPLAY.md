# 第 29 轮复算入口

仓库根目录运行 `python -B convergence/replay.py`。测试环境 Windows、Python 3.9.13、NumPy 1.25.0，无需联网、容器或付费模型。生成表若已存在则核对字节，压缩字节可能随 Python 和 zlib 版本变化。

| 输入或程序 | 作用 |
|---|---|
| policy.py | 部署入口 decide(generate, check, cut)。generate(i) 按槽返回编辑集合，非法槽为 None。check(i) 返回通过 1、未知 0、失败 −1。默认 PTV、新置信度和 2、4、8 调度。返回候选、生成槽数、已查槽。短池截断且去重调度。prepared 只用于回放加速。 |
| evaluate.py | 读取已入库的 R24、R25 和开发仓，生成 [完整主表](cost.csv)、[配对统计](paired.csv) 和 rows.csv.gz。每个方法的六项由斜线分隔，依次为赢家、批次末槽、成功、token、剪枝查询数和无剪枝查询数。实际批次末槽是已生成的份数，赢家索引从 0 起，−1 表示无效池。 |
| test_policy.py | 验证穷举下界、缓存、未知值与阈值等号。 |
| frontier.py | 重放固定一至八槽，求等期望预算下不依赖任务的随机混合上界。每次仓级重抽重算最优混合，未重新拟合开发集阈值。区间均为 10,000 次重抽的双侧百分位数，种子 2801。 |
| shift.py | 用 [ASSERT-KTH 发布材料](https://github.com/ASSERT-KTH/agentic-evals-artifacts)的第一评审包数值投影 shift.gz 重算 Devstral。开发仓按仓尾名排重。包含仓、题散列、局部编辑整数、三级自测、验收和 token。 |
| external.py | 从 cells.gz 的 [R2E 32B](https://huggingface.co/datasets/R2E-Gym/32B_predictions)投影按入选顺序重算回归优先后的测试账单和完整赢家。输入已保存 ORM 截取后的顺序、回归值、复现矩阵与判决。 |
| receipts.csv | 外部原包结果指纹，供持有同包者核对。重放独立实现不会执行外部脚本。 |

主部署阈值由 dispatch/calibrate.py 的 threshold 按开发仓和有序置信轨迹求出。主档历史阈值为 0.42287372078754054。改变配置、测试分层、调度、参选规则或者模型后，先重新确认可交换性并校准。程序不会将历史阈值设成通用默认值。

原始第一包 SHA-256 为 613341b9bd303b4f7951305867daca05ff794ed0130771e7b752adb07ccaa79d，第二包为 1fe34596a5ac20b7f058ba7d74febb31d53db0757d16b364cbb467c0f4e7ad88。若持有第一包，可分别给 shift.py 和 external.py 追加原数据路径 devstral2512_verified_8runs.json.gz 与 r2e_32b_500.json，重新投影并核对数值输入。本轮验证了交付内容和算法回放，没有重新采集这些上游轨迹。
