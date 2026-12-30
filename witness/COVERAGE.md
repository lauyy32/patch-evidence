# 历史仓库排重

以第 18 轮结束时的 patch-evidence（aac03f75d36f603748b1c9158237ec3289f0bb2e）为历史快照。`prior.txt` 包含 550 个去重小写 owner/repo 键，UTF-8、LF，SHA-256 为 `9728cda7bf6cf5a9bb6b9341af00c1ac3e643ca32ff01062282096140deeddbe`。可在新任务接入时先将明确的 GitHub owner/repo 转为小写再查集合。不要只比较项目短名。

`prior.csv` 列出键与来源标签。pre18 表示第 18 轮沿用的旧仓清单，覆盖多个旧轮次。`prior_counts.csv` 给出第 18 轮按任务清单、预测计划与可计分记录分别归并的仓库数。各行有重叠，不能求和。为避免项目复用，连历史上只筛选、没有预测或没有有效成绩的仓库也排除。

| 第 18 轮来源 | 任务 | 仓库 |
|---|---:|---:|
| 首批全部初筛 | 619 | 135 |
| 其中开发计划 | 139 | 37 |
| 其中留出计划 | 355 | 89 |
| 外部全部初筛 | 517 | 266 |
| 其中外部计划 | 483 | 246 |
| 其中可计分 | 480 | 244 |

重建命令可用 `python -B prior19.py --project D:/patch-evidence --out D:/round19-exclude`。将脚本置于项目根目录下一级可省略路径参数。标准库即可，无需运行候选或读取当轮新任务。复算只用仓库存档及脚本中保存的第 12–14 轮项目映射、第 16 轮分发清单映射。

在原本机加上 `--archives D:/` 可复核额外来源。第 1、7 轮 Faros 500 题 12 仓，第 6 轮开发 20 题 8 仓与留出 69 题 10 仓，第 8 轮 Full 1342 题 12 仓（含未计分记录），第 9 轮 Live 300 题 70 仓，第 10 轮冲突组涉及 96 题 33 仓，外部 BEACON 120 题 4 仓，均为 pre18 子集。第 16 轮本机包清单与 27 个 npm 和 6 个 PyPI 的 GitHub 项目逐一一致，Intl 内置入口未另计。第 17 轮按实际记录的 project 列核对。

两个历史非 GitHub 上游 fperrad/lua-schema 和 jsonschema/modernjsonschemavalidator 的键仍保守排除。另两个无法按 GitHub 双段名称表示的上游是 share.unison-lang.org/@frawa/typed-json 与 gitlab.linss.com/open-source/python/uri-template。HumanEval、QuixBugs、LiveCodeBench 等函数题不当作本轮全新真实仓库来源。范围从本项目第 1 轮一般软件修复任务开始，不涵盖此前独立的安全补丁研究或未记入项目的临时阅读。仅按仓名排重，未推断仓库改名、fork、镜像和代码同源关系。清单适合作为筛选条件，不能单独证明未知仓库或零训练污染。
