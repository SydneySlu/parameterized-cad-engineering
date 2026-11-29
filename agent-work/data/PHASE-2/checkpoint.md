# PHASE-2-BENCHCAD 候选核查交接

- 日期 2026-11-29，执行角色 调研与数据 Agent，状态 `review`。
- 基线 `eaf077a`，分支 `codex/phase-2-shared-contract-and-probe`。统筹 Agent A 汇总候选提交，独立复核由负责人派发。
- 改动范围 仅本目录的核查入口、逐例结果、许可矩阵、决策表和本记录。原始 STEP、CLI 日志、测量日志及复跑记录位于 `work/stage2/benchcad/`。
- 前序证据复用 DATA-003 固定快照、来源审计、许可证矩阵和阶段 1 冻结单。复跑上游 CLI 与独立的定点 native/STEP 测量，覆盖合法导轨和错误槽数等拒绝例。导轨 `model_index` 和 Minifix `variant` 属于规格选择器，定点入口在 `check()` 后向冻结构造器投影其签名参数。

## 实跑记录

```sh
PYTHONDONTWRITEBYTECODE=1 work/benchcad-output/venv/bin/python \
  agent-work/data/PHASE-2/audit_benchcad.py --out work/stage2/benchcad/audit-02
```

退出码 0，表示 8/8 审计已产生终态。上游 CLI 8/8 通过，定点 8/8 冲突前置拒绝，16/16 原生和自产 STEP 回读有效单实体，电缆接头两个条件的目录 C 指标失败。首次核查 `work/stage2/benchcad/audit-01/` 保留相同样本的全部终态。复跑修正定点入口对上游构造签名的参数投影、候选尾件六孔跨 Z 高度的分组和电缆接头六角面的选择方式，样本与预期值沿用首次核查。

建议负责人拍板四个整件和是否增列命名 `shaft` 切片。独立复核抽查至少涵盖导轨长件回读、销轴或轴承命名切片、冲突阻断、电缆接头 C 偏差，以及 Minifix 第三方来源限制。
