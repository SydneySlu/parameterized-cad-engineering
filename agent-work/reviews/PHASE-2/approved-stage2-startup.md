# 阶段 2 规划与启动单（正式修订版）

本归档复制已批准的阶段 2 启动单。阶段 2 对应 `docs/NEW_PHASE_DIRECTION.md` 阶段 2 与 `ADR-0030`，以 `eaf077a` 为基线，候选分支为 `codex/phase-2-shared-contract-and-probe`。永久新架构包名为 `cadv2`，源码和测试路径分别为 `src/cadv2/` 与 `tests/cadv2/`。

## 范围与边界

工作包包含 BenchCAD 2.0 固定提交 `035f467` 八族核查、GOPR-CAD 规格最小兼容性探针、含 Requirement Binding 双向索引的共享操作契约 v1、轻量领域知识包，以及轴环双轨等价性探针。最终基准池由负责人拍板为新架构轴环加四个新单实体整件。阶段 2 不进入阶段 3 新族对照编码，不修改旧轴环、前端、旧 Schema/IR 或冻结文档，不运行真实模型，不开发外部静态 STEP 特征提取器。

## 环境和闸门

冻结环境 `work/benchcad-output/venv/` 严禁安装或改变依赖。GOPR 探针只读取 `work/stage2/gopr-source/efa8f167f00e95aa555ccd1f549d1a2acf757126/` 的固定离线规格快照，不联网拉取或污染跟踪目录。上游依赖与冻结环境冲突时切换本地最小契约，保留 3 正例和 3 反例实跑证据。

轴环知识包 `src/cadv2/packs/shaft_collar/` 可只读调用旧 Schema。旧 Schema 的数据结构、字段名和专属规则不得进入 `src/cadv2/` 共享核心接口。共享注册表和执行器同时服务 GOPR 块体盲孔／通孔探针、跨拓扑合成图和轴环。

## 分工和验收

调研与数据、架构与实现、CAD 与验证、只读独立复核四类职责分别写入 `agent-work/data/PHASE-2/`、`src/cadv2/`、`tests/cadv2/` 与 `agent-work/reviews/PHASE-2/`。原始运行产物进入已忽略的 `work/stage2/`。验收包含旧轨 11 模块 301 项回归、handoff smoke、RET-001 隔离校验、GOPR 3 正 3 反、共享契约反例、跨拓扑、轴环 15/15、8/8 拒绝、2/2 变形、偏移定位和 B 层逐项检查。
