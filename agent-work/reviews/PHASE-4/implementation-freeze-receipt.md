# 阶段 4 实现冻结回执（阻断记录）

2026-12-01 · `RESEARCH-PHASE-4` · 统筹 Agent B · 状态 `blocked`，尚未达到实现冻结暂停点。

## 签收与续任核验

- 在 `codex/phase-4-benchmark-exp2` 核对数据冻结锚点 `eb81bc821ad1720ffc222e884469fdc43a00335f` 及干净工作区。本地 `main` 和标签 `phase-3-done` 解引用到 `a30087ab48e485adc8a93e7f8f8dbed4a8d287d3`。已归档[独立只读复核 PASS](data-freeze-independent-review-pass.md)。
- 在固定解释器 `work/benchcad-output/venv/bin/python` 下以 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.` 运行 `-m tests.cad_compilation.test_handoff`，退出码 0。合法轴环构造得到 1 个实体，非法第二螺钉通过前置规则拒绝。相同解释器下以 `jsonschema.Draft202012Validator` 实跑以下定向契约反例。

## 阻断项与最小解法

开工指令要求前置失败、运行异常及父进程捕获的超时在 `events.jsonl` 终态记录中包含 `status`、`stage`、`error_type`、`message`，并严格通过冻结事件 schema。冻结的 `$defs.event` 与 `$defs.summary` 独立定义。事件对象允许 `status`、`stage`、`reason` 以及结构化文件引用 `outputs`，`additionalProperties: false` 拒绝 `error_type` 和 `message` 两个字段。[冻结事件定义](../../data/PHASE-4/telemetry-schema-v1.json#L105)

复现以原 schema 的 `$defs.event` 为根，构造符合冻结字段清单的 `stage=terminal`、`status=timeout`、`reason=Worker exceeded timeout` 事件，校验通过。在同一事件顶层加入 `error_type=TimeoutExpired` 和 `message=Worker exceeded timeout` 后，固定解释器实际返回：

```text
Additional properties are not allowed ('error_type', 'message' were unexpected)
```

请求负责人和独立复核裁定写入契约。若四字段必须位于终态事件中，建议仅重冻事件失败字段及其资产哈希，失败事件要求 `error_type` 和 `message`，正常事件沿用现有字段。若允许通过哈希引用传递详细错误，经明确签批可保留现有 schema。此时 `.jsonl` 终态记录保留 schema 规定的 `status`、`stage`、`reason`，由 `outputs` 绑定包含四个字段的独立失败 JSON，评分端必须验证引用并拒绝缺失记录。

本提交仅归档 PASS 回执与本阻断记录。冻结数据、实现、知识包、测试、历史归档及环境保持原状。正式三轮实验、实现专项、受控烟测和全量回归尚未执行。解除条件是签批其中一项失败事件契约，涉及冻结文件变更时须复核签收相应精确哈希后再实现。正式批次运行授权仍在实现冻结后单独申请。
