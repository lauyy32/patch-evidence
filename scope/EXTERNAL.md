# 独立复验 · SWE-bench-Live MultiLang

第一个盲测的两项主要判断失败。它同时留下两个预设次要对照，select 相对 peer、joint 相对 gold 均有收益。本次在未使用的新仓库中检验这两项增量，原始失败保留。该实验是第一次揭盲后提出的新检验。方法、训练样本、超参数与 0.5 阈值不变。不用第一次盲测的标签训练。

数据来自 [MultiLang](https://huggingface.co/datasets/SWE-bench-Live/MultiLang/tree/dd79647e74fd1db6297b636edbed3a528bf0ef05) 和 [公开提交](https://github.com/SWE-bench-Live/submission/tree/3713713e3311d2de0f56337f54a37aa70d398b98/submissions/multilang)。取至少有八个按语言或语言组登记的提交目录的 Go、Java、JavaScript/TypeScript 组，另取两个 all_languages 旁证源。各题实际提交可少于六个。没有成绩文件的系统仅可作为旁证。构造清单时已知各题无标签补丁数量、文件格式、仓名及旁证覆盖。此前未下载这组验收文件。排除既往仓库、本轮第一批所有仓库、另列的安全相关仓库和议题，按 multi.py 为准。每题按原始补丁内容去重，每次完全拿走一份及其相同副本，以剩余实现恢复规范，保存逐份方案摘要。来源数量少时允许完全放弃。相同候选可作为其他候选的旁证。按题与仓库聚类。

主比较为 select 对 peer，joint 对 gold。两者须按题等权准确率上升，按仓库成组重抽样 5000 次的 95% 百分位区间下限大于零且去掉任意一仓仍为正，才能说两种设置都独立复现。另报与 loose、freq 的差异和原主模型，不能凭赢过单个基线宣称领先。按需复用首次的等权分数和题内排序。若几乎不改判，原样报告。

预测锁发布后才获取成绩。按 resolved_ids 或 success_ids、unresolved_ids 或 failure_ids 建正负标签。冲突、运行错误及无明确标签均单列。若有新字段，记录兼容映射。以基准给出的历史判决为准，不复跑整个项目。
