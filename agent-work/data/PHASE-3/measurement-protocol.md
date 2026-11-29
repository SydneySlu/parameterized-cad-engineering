# PHASE-3 实验一冻结统计协议

状态：阶段 3A 执行前冻结。基线 `ddfa0937a73a8637f5aa1afe0e5d898a0ca38910`。需求定义见 `requirements-v1.json`。

## 分母和终态

六个逻辑名额由三族 × `legacy`/`cadv2` 组成。每个名额唯一标识族、轨道和输入条件。重试不新增名额，不覆盖原始终态。失败、超时、拒绝、预算耗尽、未交付、STEP 失败、需求不可测和无法验证均保留在六个计划名额及各自冻结需求分母中，逐项记原因。覆盖率分子仅计有实测且通过的需求。

## 工作量和代码行

适配工作时长按每次适配的开始/停止记录累计，精确到分钟。首次共享核心原语的设计、实现、验证工时独立记录，不计入单族适配工时。后续复用/修正工时标注触发族。

基线差异由固定脚本统计。源实现纳入 `src/cadv2/registry.py`、`src/cadv2/backend.py`、`src/cadv2/validate.py`、知识包源文件和旧轨 `.py` 实现。排除空白行、仅含 Python 注释的行、测试、文档、JSON/schema、目录常量数据和生成产物。共享核心、各族实现、各族规则和旧轨分别输出 added/deleted/changed LOC。测试 LOC 独立列示。统计脚本、路径白名单和版本随报告留存。

## 原语触发归属

阶段 2 操作 ID 固定为 `profile.polygon.v1`、`profile.circle.v1`、`solid.extrude.v1`、`solid.revolve.v1`、`shape.transform.v1`、`boolean.cut.v1`。新增原语逐个记录 ID、首次触发族、全部触发族、首次实现工时、后续适配工时、共享文件和实现 LOC。三族触发的原语扩展列入实验一共享成本。只有 `stop_bar_tailpiece` 触发的原语扩展独立列为第四族成本，不计入三族实验一汇总。实际没有进入知识包操作图的候选原语不计作新增原语或实验一成本。

## 操作复用率

按各族成功构建图统计操作节点。`phase2_reuse_rate = count(node.operation in phase2_ids) / count(all operation nodes)`。`cross_family_shared_reuse_rate = count(node.operation in phase2_ids union phase3_general_ids) / count(all operation nodes)`。两项均逐族披露。失败构图名额的复用率记为 `not_available`，并保留名额，不以零伪装已测量。

## 公平性

旧轨和新轨读取完全相同的冻结 JSON、运行相同验收器和容差。旧轨保持精简的垂直硬编码实现。名额、需求和判定程序在任一轨实现前冻结。变更须保留审计记录并对两轨同步适用，不得根据观测结果改变真值、分母或通过条件。
