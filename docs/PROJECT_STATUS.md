# 项目状态

更新时间：2026-12-01

## 当前结论

- 前期首族原型阶段收束。已合入主线的 `set_screw_shaft_collar` 原型覆盖 v5 抽取、Schema、Typed CAD IR、确定性建模与 STEP 回读，并保留 RET-001 至 RET-006 的单族检索和受控参考池证据。
- 旧版轴环代码、前端演示与首族规则冻结，作为历史对照与兼容回归基线。新阶段转向独立逐项几何检查、参数变形验证和有界局部修复研究。见 [新阶段方向书](NEW_PHASE_DIRECTION.md) 与 ADR-0030。
- 科研阶段 0 已由负责人终验，状态为 `done`。工作区处置与文档归档已完成，RET-006 已由 `1a9580d` 合入 `main`，固定 CAD 环境回归 300 项通过、1 项既有跳过。负责人追认仅修改测试的隔离提交 `ed7b881`。
- 科研阶段 1 为 `done`，盘点基线为 `303709223d75cb3546ebd0dd7c109bb94aa10eb8`。 [首轮支持范围与实验基线冻结单](STAGE1_SCOPE_AND_BASELINE_FREEZE.md)
- 科研阶段 2 为 `done`。候选 `56ba586` 经中枢终验通过，由 `52afd44` 合入 `main`。合入后固定环境回归为旧轨 300 通过、1 项既有跳过，CAD v2 13/13。共享操作契约 v1、闸门 1 本地契约结论、五族池与许可边界见 [ADR-0031](DECISIONS.md#adr-0031冻结共享操作契约-v1-与五族实验基准池)。实跑证据见 [工作日志](WORKLOG.md)。
- 科研阶段 3 为 `done`。终验候选 `a331f3f` 由 `b3a702a` 合入 `main`。实验一三族双轨 6/6 名额、12/12 Oracle 通过，尾件接入后五族在 `cadv2` 就位。结果限于冻结用例，工时未完整采集。 [阶段 3 交接报告](../agent-work/reviews/PHASE-3/stage3-handoff-report.md)
- 科研阶段 4 为 `done`。闸门 3 签收候选 `0c44f0e`，代码合并锚点为 `841860f789d1c18e5e534ffc144611fa8dfa6c94`。五族实验二三轮各 80/80 名额有终态。每轮缺陷检出由 A 的 0/15 增至 A+B 的 10/15，再增至 A+B+C 的 15/15。正确件 10/10，B/C 零误拒、零意外不可测。跨轮 1,710 项数值最大偏差为 0，每轮原生与 STEP 判定一致 50/50。结果适用于本次冻结矩阵。 [闸门 3 独立复核回执](../agent-work/reviews/PHASE-4/gate3-independent-review-pass.md)
- 科研阶段 5 为 `planned`。统筹 Agent C 以阶段 4 代码合并锚点为基线，起草实验三第一轮的独立启动单。

## 已完成

- 完成 BenchCAD 2.0、CADBench 与 Seek-CAD 数据源的适配性和许可边界初评；BenchCAD 2.0 社区族作为主数据源，CADBench 用作评测参考，Seek-CAD 用作序列/检索方法参考。
- 已冻结首期零件族 `set_screw_shaft_collar`，固定 BenchCAD commit `035f467142888edfd0bd7cd73906f9b155c8f43c`；DATA-003 来源、快照和许可证补充审计已由 Codex 中枢复核完成，限制见审查记录。
- RET-001 单族 manifest 已完成中枢复核：覆盖 15 个冻结目录行，完整记录参数、IR、构造/几何/STEP 验证、来源、hash 和临时 split；split 仍为 `provisional_small_n`，生成 STEP 仍为 `license_scope_uncertain`。
- RET-002 单族确定性检索基线已完成主体实现、策略范围修正和中枢复核，状态为 `done`；split 仍为 `provisional_small_n`，不得当作正式 benchmark。

- 形成参数化 CAD 生成系统的轻量版技术路线。
- 完成 SKY-001、Seek-CAD、FutureCAD 以及相关 CAD/DSL 论文的初步对比。
- 形成三个首期候选零件族：工业铝型材框架角码/连接板、机器人末端工具安装转接板、电机安装板/支架。
- 形成交互汇报 HTML、汇报稿和打印版 PDF。
- 建立跨 Agent 协作协议、状态页、计划页、决策记录和工作日志。
- 建立中枢编排协议、复杂任务 checkpoint 规则和仓库体检脚本。

## 当前进行中

| ID | 工作 | 负责人 | 状态 | 输出 |
|---|---|---|---|---|
| INFRA-003 | 远程 Git 仓库与跨设备同步 | 用户 + Codex | review | 本机 `origin`、`main` 跟踪关系和首次 push；跨设备 clone/pull 待验证 |
| CAD-001 | 候选零件族比较 | Codex | done | 数据、规则、应用和生成难点对比 |
| DATA-001 | 评估开源 CAD 数据源与扩展路径 | Codex | review | 三数据源适配性评估；建议优先 BenchCAD 社区族 |
| DATA-002 | BenchCAD 数据优先接入计划与族级试审 | Codex + 用户/导师 | deferred | 首期范围已收缩为单族；后续扩族不属于首期交付 |
| DATA-003 | BenchCAD 首族来源、环境与许可证边界 | DATA-003 Agent + Codex | done | 固定 commit、快照可复现性、生成资产与第三方材料许可证审计；审查记录已完成 |
| CAD-002 | 冻结首期零件族 | 项目负责人 + Codex | done | ADR-0007；`set_screw_shaft_collar` 与固定 commit |
| CAD-003 | 参数 Schema 与规则校验 | CC + Codex | review | 单族 Schema/单位/目录与来源规则已实现并供下游使用，本轮固定环境 17 项复验通过；早期 checkpoint 保留 review，不把历史状态误作未实现，也不声称跨族完成 |
| IR-001 | Typed CAD IR v0 设计与复核 | Codex + 独立复核 Codex | review | 单族 IR v0.2.0 已有规范、语义验证和后端接入；本轮 5 项 IR 回归通过，可复用；缺正式 Schema→IR 集成 adapter，比较策略由 CAD-006.geometry-comparison.v1 独立版本化 |
| INFRA-005 | 中枢编排、阶段性同步和仓库体检 | Codex | done | prompt 模板、checkpoint 规则、体检脚本 |
| INFRA-006 | 中枢私有审查台账与独立复核约定 | Codex | done | 仓库外本地台账；关键结论可由第二对话框复核 |
| INFRA-007 | 轻量版 Agent 分工与依赖初步规划 | Codex | done | 分工、边界、阶段和接口依赖文档 |
| INFRA-008 | 迁移共享项目基座并建立 Agent 工作区 | Codex | done | 目标目录、职责子目录和路径规则 |
| CAD-005/006-R2 | 修复 CAD 编译交接边界并完成中枢复核 | Codex | done | 可导入包边界、仓库内交接 smoke test、R2 审查记录；当时尚未启动的正式实现由下方 CAD-005/006 任务承接 |
| CAD-005/006 | Typed CAD IR 编译器与几何/STEP 验证器 | 原 CAD-005/006 Agent + Codex | done | `df78f4f` 修复 canonical input 绑定和错误 `node_ids`；中枢独立重跑 CAD 13 项、Schema 17 项、IR 契约/轴向 5 项及 `py_compile`，全部通过；审查记录已同步到主线 |
| RET-001 | 单族检索样本 manifest | DSH + CC + Codex | done | 15/15 目录行通过 Schema、IR、CAD 构造、native 重复和 STEP 回读；manifest 825 项、tracked-only 660 项校验通过；split 为 provisional_small_n |
| RET-003 | 单族检索诊断与下游收益评测 | Codex + CC | deferred | C1 检索级诊断已验收；12-run 下游收益研究离线关口已通过，真实执行暂缓（ADR-0020），不阻塞 CAD 集成；收益仍 not_measured，不预设正收益 |
| RET-004-PAIRED-LIVE-20261116-01 | 两输入 C0/C1 真实端到端检索对照 | Codex + CC | done | exact batch 已完成 4/4 次真实 DeepSeek 请求。R01 C0/C1 均抽取 `bore_d=24`，负责人分别确认后各自完成 CAD/STEP 导出与回读；两份 STEP 哈希与 batch summary/index 一致。R02 C0/C1 均拒绝阳极氧化并保持 CAD-deny，无 pipeline/STEP。summary=`complete`，budget ledger 为 4/8 次 HTTP，4 个 raw 路径/hash 保留；未读取 raw 正文。独立只读复核结论 `pass`，已合入本地 `main`；检索效果仅作两输入描述性报告，不外推为统计结论。 |
| RET-005-SINGLE-FAMILY-REFERENCE-POOL | 单族受控参考池 Web 闭环 | Codex + CC | done | 修复候选已 fast-forward 合入本地 `main=c24a42b`，文档收束提交为 `733ff50`。固定 CAD venv RET-005 pool/runner/server 专项 159 项通过（1 个既有 skip）；中枢独立复验 `pass`。受控参考池、离线/FakeTransport Web 路径、六字段显式参数优先、歧义 fail-closed、top-k 安全展示和 run 隔离在限定范围内完成。用户已 push；2026-11-17 本轮开始时 `main=origin/main=d4cd61a`。未创建 batch、未调用真实模型，`FORMAL_EVALUATION_ALLOWED=False`。下一步为 RET-006 held-out C0/C1 scope 候选。 |
| RET-006-HELDOUT-PAIRED-C0C1-20261117-01 | 单族 paired C0/C1 检索对照 | Codex 中枢 | done | 唯一获批 batch 已完成 16/16 logical runs、16 次 HTTP（上限 32）；10 个 eligible runs 均获逐 run 确认并成功到 `step_readback`。负责人完成 FreeCAD 目视检查并报告无问题；Codex 独立只读收束复核 `pass`，10 份 STEP 与 summary/confirmation/pipeline index 哈希及大小一致。H04/H05/H07 六个 run 永久 scope-level CAD deny，未生成 CAD/STEP。batch summary=`complete`，labels/raw 正文未读，`FORMAL_EVALUATION_ALLOWED=False`。已由合并提交 `1a9580d` 纳入本地 `main`，合入后固定 CAD 环境的指定回归通过；结果只作逐例描述，不宣称普遍检索收益。 |
| ARCH-001-MULTI-FAMILY-CAD-ARCHITECTURE-LANDSCAPE | 多零件族 CAD/LLM 架构研究支线 | Codex | review | 已补查 2026-09 至 2026-11-19 的论文与 GitHub 实现，重点核对 GOPR-CAD、CRAFT、Scriber、Mechanical Engineering Skills、werk/OpenSkyfall 等的实际模块边界。结论进一步收敛为：通用生命周期/typed IR/编译/验证可以复用，但零件族仍需以版本化 plugin/domain-pack 提供 schema、规则、builder、检查器和检索投影；没有证据支持零配置扩族。报告已追加近期证据；尚未新增 ADR、修改生产代码或运行外部项目。 |
| ARCH-002-MULTI-FAMILY-VERIFIABLE-OPERATION-GRAPH | CCOG-CAD 架构创新与可判别验证 | Codex | proposed | 提出“证据携带的族可移植操作图”：LLM 只生成 allowlisted typed operations；每个节点绑定需求引用、来源和验证义务；独立验证器生成可定位反例，修复器只修改受影响子图；FamilyProfile 隔离族特有 schema/rule/builder/validator/retrieval projector。报告见 [`docs/research/ARCH-002-VERIFIABLE-FAMILY-PORTABLE-OPERATION-GRAPH.md`](../docs/research/ARCH-002-VERIFIABLE-FAMILY-PORTABLE-OPERATION-GRAPH.md)。尚未新增 ADR、修改生产代码或运行模型。 |
| APP-001-PREP | 模型基线、输入输出契约与小型验收集冻结 | LLM Agent + Codex + 用户 | done | 最终中枢验收通过，详见 `agent-work/reviews/APP-001-PREP-FINAL-ACCEPTANCE.md` |
| APP-001-ADAPTER | 双基线执行适配器与分阶段运行记录 | CC + Codex | done | R3-FIX 经中枢独立验收通过，详见 `agent-work/reviews/APP-001-ADAPTER-R3-FIX-codex-review.md` |
| APP-001-RUNNER | 第一阶段受控运行入口、预算和模型身份边界 | CC + Codex | done | R2-R6 修复已合入 `main`（`9d83219`，状态文档 `53f6c49`）；中枢独立复核在 Python 3.11.18 下确认 389 项 LLM 测试通过、8 项环境限制跳过，17 项 Schema 测试通过。详见 `agent-work/reviews/APP-001-RUNNER-R6-codex-review.md` |
| APP-001 | LLM 结构化抽取与决策基线 | Codex + CC | review | v5已作为集成基线（ADR-0020），整体待整链验收；不再开展无明确假设的版本对照。v3/v4 历史批次保持只读；v5 批次 `app001-phase1-v5-20261111-01` 已完成只读收束审查：36 条记录、32 个模型响应、4 个 C1 请求前阻塞、48 次账本尝试（预算内）；32/32 解析通过，20/32 通过 CAD-003 Schema，决策分布 answer=20/ask=2/refuse=10。未运行 C2/IR/CAD/geometry/STEP，详见 `agent-work/reviews/APP-001-V5-FORMAL-EFFECT-EVALUATION-codex-review.md` |
| APP-001-AUDIT-EVIDENCE-R1 | 失败响应证据留存与请求前阻塞审计补强 | CC + Codex | done | `0a49fb2`、`2581a10` 及中枢审查 `60f4fa2` 已在 main；Python 3.11.18 专项/全量和 A02/A04/A07 回归复核通过，8 个既有 FUSE 限制 skip；详见 `agent-work/reviews/APP-001-AUDIT-EVIDENCE-R1-codex-review.md` |
| APP-001-DECISION-QUALITY-ANALYSIS | 第四批次 8 条 Schema 拒绝行为诊断 | Codex | review | 只读逐条核对完成：8/8 显式字段值与冻结样例一致，拒绝均符合 CAD-003；7/8 `decision=answer` 与样例要求的澄清/拒绝不符，详见 `agent-work/reviews/APP-001-phase1-20261107-04-schema-decision-analysis.md` |
| APP-001-DECISION-POLICY-V3-DRAFT | 候选决策策略 v3 与版本化激活 | CC + Codex | done | ADR-0016 已接受；v3 激活与 v2 历史审计入口经 Codex 独立复核并合入 `main`（`7dc7a37`），LLM 576 项通过（8 个既有 FUSE skip）、Schema 17 项通过。真实模型效果未测，FORMAL_EVALUATION_ALLOWED 仍为 False |
| APP-001-V3-DECISION-FIX-DRAFT | v3 观测偏差对应的 v4 离线候选修正 | Codex | done | P1/P2 checker 修正和离线候选准备已在 Python 3.11.18 下复核并提交（`6d1f90a`、`9f424d0`）；ADR-0017 已被项目负责人批准策略方向，相关激活已在 `main` 完成。见 `agent-work/llm/APP-001-V3-DECISION-FIX-DRAFT/checkpoint.md` |
| APP-001-V4-ACTIVATION | extraction v4 版本化激活实现 | CC + Codex | done | 激活提交 `85f9e71`、closeout `f858be8` 和合入审查 `c18fd35` 已进入 `main`；Python 3.11.18 下 71 专项、685 LLM（8 个既有 FUSE skip）、17 Schema 通过，v4/v3/acceptance-set 哈希核对一致，正式 gate 仍关闭。真实 v4 模型效果尚未测量。 |
| APP-001-PREFLIGHT-TEST-ISOLATION-FIX | 修复正式评测前置测试的 batch_id 碰撞 | CC + Codex | done | `e47af64` 实现 UUID 测试隔离，`d422877` 完成中枢独立审查并已合入 `main`；Python 3.11.18 下 `test_r3_fixes` 51/51、LLM 全量 685 通过（8 个既有 FUSE skip）、Schema 17/17 通过。未改变生产代码、授权范围或正式批次。 |
| APP-001-V4-FORMAL-EFFECT-EVALUATION | v4 真实模型效果评测 | Codex + 项目负责人 + CC | review | 批次 `app001-phase1-v4-20261109-01` 已完成 36 条逻辑记录、32 条模型响应和 4 条 C1 请求前阻塞；48 次物理 HTTP 均在预算内。字段/证据/解析 32/32 通过，但有 3 条 Ollama 决策偏差和 2 条 DeepSeek A05 envelope 自洽性问题；详见 `agent-work/reviews/APP-001-phase1-v4-20261109-01-codex-review.md`。 |
| APP-001-V4-QUALITY-FIX-CANDIDATE | v4 决策质量离线候选修正 | CC + Codex | done | R1 提交 `d706639` 已经 Codex 离线复核：78 项专项、191 项定向回归通过，正式 `llm` 导入、P2-5 冲突和数值归一化边界通过；其后 v5 候选与激活已通过独立审查并合入 main；此行为已并入 v5 的前置候选，不再是当前未激活阻塞。 |
| APP-001-V5-PROMPT-CANDIDATE | 针对 v4 已确认决策偏差准备 v5 离线 prompt 候选 | Codex | done | 独立离线审查通过，候选提交 `582a123` 已随 v5 激活链合入 `main`；离线候选不构成模型效果证据。 |
| APP-001-V5-ACTIVATION-PREP | v5 版本化激活准备与 ADR-0018 提案 | Codex + 项目负责人 | done | 准备包及 v4 回滚锚点 `687495b` 已合入 `main`；ADR-0018 已接受。 |
| APP-001-V5-ACTIVATION | v5 生产版本化激活 | Codex + Codex 中枢 | done | `2c70225` 已合入并推送至 `main`；中枢审查通过，Python 3.11.18 激活/兼容专项 72 项通过。运行时默认 v5，v2/v3/v4 保留显式历史审计；formal evaluation gate 仍为 `False`。 |
| APP-001-V5-FORMAL-EFFECT-EVALUATION | v5 真实模型效果评测 | Codex + 项目负责人 | done | 唯一批次 `app001-phase1-v5-20261111-01` 已真实运行：32/36 模型响应、4 条 C1 请求前阻塞、48 次账本尝试；32/32 解析通过、20/32 Schema 通过。32 个 raw 文件存在且哈希匹配，但实际位于批次根目录，偏离授权指定的 `raw/` 子目录。runner 已窄修为后续正式运行写入 `batch/raw/`；历史批次未移动/重跑。分支已合入并推送，Codex 在 `main=95d1dcb` 上复验：LLM 842 通过/8 个既有 FUSE skip，Schema 17 通过，runner+v5 入口 101 通过/1 个既有 skip；详见审查记录。后续真实运行需新入口基线、新 batch ID 和单独授权。 |
| APP-001-NEXT-REAL-MODEL-EVALUATION | v5 held-out 检索对照 | Codex + 项目负责人 | deferred | R2 与 CLI 补测已验收；本轮在 993a5b1 完成 final offline preflight：12 组合、索引校验通过、预算可行 global=44/Ollama=26、目录不存在。无正式 batch ID/请求授权；研究恢复须重验当前基线并单独授权，不阻塞集成。详见集成基线 preflight 报告 |
| APP-002-INTEGRATION-A1 | 最小后端连接层与离线统一入口 | CC 实现 / Codex 中枢独立验收 | done | `d6faf70` 已合入并推送 `main`；固定环境集成 81、CAD 13、Schema 17 通过；bore24 合成 envelope 实际生成并回读 STEP，P1 fail-closed 成功门经独立复核通过 |
| APP-002-INTEGRATION-A2-SCOPE | 真实模型整链范围与受控入口 | Codex 中枢 | done | runtime guard 已合入 `main=0b02a26`；固定 CAD venv Python 3.11.18 下 A2 98 项、Integration 179 项通过。获批批次 `app002-a2-smoke-20261112-04` 已独立复核：3 次 HTTP/9 上限，24 mm 与 80 mm 各生成并回读 STEP，ask 正确停止构造，summary=`complete`、raw 3/3 留存。里程碑 B 六类定向验收完成；批次只读保留。是否增加 live 样本待负责人基于明确假设另行决定 |
| APP-003-C1 | 最小本地 Web 演示 | CC 实现 / Codex 中枢独立验收 | done | 已合入并推送至 `main=07a98d1`。固定 CAD venv 下 Demo 56、Integration 81、Schema 17、CAD 13 通过；真实 localhost 烟测验证 24/80 mm STEP、24.9 阻断、下载完整性/符号链接防护及 run 隔离。仅手动参数演示，不调用 LLM；详见 `agent-work/reviews/APP-003-C1-codex-review.md` |
| APP-003-C2-NL-PRODUCT-FLOW | 自然语言产品闭环离线接入 | 已有 C1 CC 对话框实现 / Codex 中枢验收 | done | `d839954` 已合入 `main`；固定 CAD venv 下 C2 58、C1 56、Integration 81、Schema 17、CAD 13 项通过；localhost create→严格类型拒绝→confirm→get→STEP 下载烟测通过，bore24/bore80/ask 补参均有真实 STEP 证据。仅使用 synthetic fixtures，不构成真实模型产品入口。 |
| APP-003-C3-PRODUCT-UI | C2 自然语言流程的离线确认界面 | CC 实现 / Codex 中枢独立验收 | done | `f105fc4` 已合入并推送 `main`；固定 CAD venv 264 项 demo/integration、Schema 17、CAD 13、localhost 及浏览器验收通过。XSS 纯文本、ask-extra 隐藏确认、ask-missing 补参后真实 STEP/hash、reset 清理均已核验。仅使用 synthetic fixtures，不构成真实模型产品入口。 |
| APP-003-LIVE-SCOPE | 产品真实抽取 smoke 范围与受控入口 | Codex 中枢 / CC / 项目负责人 | done | `db26fda` 已合入 `main`；产品 live 99 项专项、Demo/Integration 264、Schema 17、CAD 13 及 P1 本地 HTTP→STEP 独立复核通过。仅完成受控入口和离线验证；不代表真实 provider 效果，不授权新的 live preflight 或 batch。 |
| APP-003-LIVE-UI | 将产品 live 自然语言抽取接入确认 UI | CC + Codex 中枢 | done | `8dce35a` 已合入并推送 `main`；合入后固定 CAD venv 回归保持通过：Product Live/UI 135、C1/C2/C3 183、Integration 81、Schema 17、CAD 13；localhost 浏览器已验证 P1 STEP/hash、P2 阻断和 XSS 纯文本。仅离线注入 transport/本地 CAD，不代表真实 provider 效果。 |
| APP-003-LIVE-PREFLIGHT-20261113-01 | 产品 live smoke 执行准备与正式运行 | Codex 中枢 + 项目负责人 | done | APP-003-LIVE-UI、APP-003-LIVE-SCOPE | 旧 batch `app003-product-live-20261113-01` 按批准范围完成 4 次 HTTP，均在解析/Envelope 阶段失败、无 CAD/STEP，批次只读保留。后续证据映射/脱敏修复已在 `d80fd43` 合入本地 `main`，独立复核 `pass`；固定 CAD venv 回归通过。该结论不授权新 live 请求。 |
| APP-003-LIVE-PREFLIGHT-20261114-01 | 新产品 live smoke scope 与正式运行 | Codex 中枢 + 项目负责人 | review | APP-003-LIVE-PREFLIGHT-20261113-01 | batch `app003-product-live-20261114-01` 已执行 4/12 HTTP；P1–P4 均以 `TRANSPORT_ERROR/authentication_or_permission` 在模型响应前失败，summary=`failed`，无确认/CAD/STEP，raw/pipeline 文件均为 0。只读核查发现 `.env` key 非空但 formal runner 未加载 `.env`，transport 只读取进程环境；`5bf82ce`/`df3f7b4` fail-closed 加载修复已通过独立复核（固定 CAD venv 凭据专项 9/9、Product Live 107/107、diff check 通过）。不能据旧结果判 provider 权限问题；修复尚未验证 provider 是否接受账户/key；旧 batch 只读，任何重试均需全新 scope/batch/approval/preflight 与明确执行授权。 |
| APP-003-LIVE-PREFLIGHT-20261114-02 | 凭据修复后的新产品 provider diagnostic scope | Codex 中枢 + 项目负责人 | done | APP-003-LIVE-CREDENTIAL-ENTRY-FIX | 原 batch `app003-product-live-20261114-02` 完成 4/12 次真实 DeepSeek HTTP，独立复核 `pass`；P1 answer→needs_confirmation、P2 ask、P3/P4 refuse→blocked，原 batch raw 4/4 哈希匹配且无 CAD/STEP。负责人单独确认 P1 `bore_d=24`，隔离 run 生成并回读 STEP，后经 FreeCAD 目视检查通过；原 batch 继续只读。详见同目录 independent-review.md 与 checkpoint.md。 |

| APP-004 | 单族轻量版技术验收与交付记录 | Codex 中枢 | done | 固定 CAD venv Python 3.11.18 下 LLM 933 通过、8 skip（共 941 项），Integration 527、Demo 219、Schema 17、CAD 13；合计 1,709 通过、8 skip（共 1,717 项）。验收报告：`agent-work/reviews/APP-004-TECHNICAL-ACCEPTANCE.md`；结论限于单族演示和已批准范围，不代表生产就绪、广泛语言覆盖或制造认证。 |
| APP-004-LIVE-WEB-DEMO | 汇报用本机真实 LLM 抽取入口与窄 scope | Codex 中枢 | done | 已合入本地 `main`，HEAD=`b5f5d45`；独立复核通过。获批 batch `app004-live-web-demo-20261116-01` 完成 2 条真实 DeepSeek 抽取：D01 `bore_d=24` 经确认后 CAD/STEP 成功并在 FreeCAD 打开；D02 阳极氧化被拒绝且未进 CAD，账本 2/4 HTTP。未来运行的 D01 raw summary 元数据缺陷已修复，固定环境专项 27/27；历史 summary 保持原样，D01 raw path/hash 字段仍缺失，不回填。当前本地 `main` 比 `origin/main` 超前 14 个提交。证据仅覆盖冻结单族双样本，不代表生产就绪或跨族泛化。详见 APP-004 checkpoint。 |

## 当前缺口与限制

- A1 的语言层到后端连接已完成并合入 `main`；A2 `...-04` 已独立复核，取得两条真实模型→STEP 成功证据和一条 ask 阻断证据。`...-03` 的两条 answer 因调用解释器缺 `jsonschema` 在 IR 校验前 fail closed，旧批次只读保留。A2 formal preflight 现会在模型请求前检查所需依赖；固定 CAD venv 是目标运行环境，旧评测 runner 不自动获得 CAD 权限。
- 已有后端并非零进度。本轮固定 Python 3.11.18 / CadQuery 2.3.0 / OCP 7.9.3.0 环境下 CAD 13 项、Schema/IR 22 项通过，包含真实本地构造、STEP 导出与回读；这不是自然语言真实模型整链证据。
- v5 已有固定九案例真实双模型证据；A2 `...-04` 覆盖 24 mm 合法值、80 mm 第二螺钉边界及缺参 ask。里程碑 B 已补齐单位换算、显式目录冲突和 CAD/STEP 导出失败的本地定向链路验收。证据仍不证明广泛语言覆盖、长期稳定性或制造适用性。是否扩大 live 样本尚未决定；后续真实模型运行仍需新 scope、输入、预算、batch ID 与负责人授权，旧 Schema-only 和 held-out scope 不自动扩展。
- 15 行覆盖当前冻结单族全部合法目录配置，不是语言训练样本；九案例的条件/模型运行次数不是独立用户需求数。语言覆盖、运行稳定性、跨族扩展分别规划。
- C1 手动参数演示与 C2/C3 离线自然语言产品流程均已完成；C2/C3 仅使用明确标记的 synthetic v5 envelope，不构成真实模型理解或产品级 live extraction 证据。C3 已由 Codex 中枢在固定 CAD venv、localhost 和真实浏览器中独立复核，并合入推送 `main=f105fc4`。A2 授权已消耗；任何产品 live extraction 都需要新 scope、预算、gate、batch ID 和负责人批准。
- 历史 v3/v4 决策缺陷保留为版本证据，不冒充当前 v5 阻塞。v5 历史 32 个 raw 位于批次根目录的授权路径偏离仍如实保留；不移动、不改写、不重跑、不混合统计。
- 固定环境以外的可移植性、许可/发布范围、螺纹环形近似限制仍保留；几何/STEP 通过不构成制造认证。

## 当前工作单元边界

- `APP-002-INTEGRATION-A1`：已完成；输入需求文本与明确标为 synthetic 的冻结 v5 envelope，复用 parse/project/Schema，经严格构造门与正式 IR 映射，调用真实本地编译器/验证器生成 STEP。
- `APP-002-INTEGRATION-A2-SCOPE`：ADR-0021 的 A2 专用 gate 生效，全局 `FORMAL_EVALUATION_ALLOWED=False` 保持不变。Adapter run ID 绑定、all-error summary 状态、CAD runtime preflight 和缺依赖零调用断言均已合入 `main=0b02a26` 并在固定 venv 复验通过。获批 `...-04` 已完成并经 Codex 中枢独立只读复核，`...-01` 至 `...-04` 均只读保留。里程碑 B 六类定向验收完成；是否扩大 live 样本留待项目负责人决定。如需新的真实模型请求，必须另取新 batch 和授权。
- `APP-003-LIVE-PREFLIGHT-20261113-01`：旧批次失败事实保持只读；后续错误分类/脱敏与 raw path 隔离修复已合入本地 `main=d80fd43`，独立复核为 `pass`。新 batch `APP-003-LIVE-PREFLIGHT-20261114-01` 已按批准 scope 执行 4 次请求，均因 provider authentication/permission 在响应前失败；没有 CAD/STEP，batch 只读保留。若再次尝试必须新建 batch 和授权。
- ask/refuse、missing_fields、unsupported、解析/Schema/IR 失败不调用 CAD；构造/导出/回读失败不能报告成功或发布其他运行旧文件。用户显式值、目录派生值与规则派生值分别保存。
- `...-04` 的显式授权已用于本次三条真实模型整链请求；后续任何真实模型请求仍须新批次和单独授权。本次文档收束不新增网络/模型请求，不读取密钥、`.env`、raw 正文或 evaluator labels；不修改冻结 prompt、Schema/IR 语义、预算、A2 输入/模型/condition scope 或旧批次，`FORMAL_EVALUATION_ALLOWED=False` 不变。
- 错误几何、关键参数丢失、错误放行、假成功属于交付阻断；措辞、额外语言覆盖与新实验进入 backlog，不自动阻断主闭环。

## 下一步

- 科研阶段 5 由统筹 Agent C 在阶段 4 冻结的五族人工缺陷集与验证证据上规划整体重写和有界局部修复的离线对照。启动单经负责人确认和中枢开工快检后执行。

### 前期交付记录

- APP-004 技术验收与交付记录已完成：固定 CAD venv 下相关套件共 1,717 项，1,709 通过、8 项既有 skip；验收报告已整理。A/B/C 主链与单族轻量演示在限定范围内完成。
- RET-004 已完成 R01 C0/C1 确认后的 CAD/STEP 收束和独立复核；描述性结果记录见 [`agent-work/reviews/RET-004-PAIRED-LIVE-20261116-01-descriptive-results.md`](../agent-work/reviews/RET-004-PAIRED-LIVE-20261116-01-descriptive-results.md)。当前不启动新的真实请求；若扩大样本或实现持久化确认恢复，须另建版本化 scope、preflight、batch 和负责人授权。

## APP-003 语言样本 scope 当前状态

- 十条中文输入与 evaluator-only labels 已由 ADR-0024 独立版本化；新增 profile `app003-product-language.v1`，绑定输入 hash `8339431e…361801`、labels hash `a5055025…51bcf9`、DeepSeek `deepseek-flash`/C0、10 条输入和最多 20 次 HTTP。
- 授权与 offline preflight 实现、formal runner 及获批执行均已完成；labels 未进入模型输入。批次执行与只读复核细节见下条和对应 checkpoint。
- `run_product_language_formal_batch()` 已合入 `main`：包含七层授权门控、预算原子预留、canonical raw 路径、脱敏 summary、异常脱敏及 summary 写入失败收束；测试隔离窄修 `fbe1f58` 将默认 batch ID 改为测试专用值，并保留真实目录存在时 fail-closed 的反向测试。固定 CAD venv Python 3.11.18 下 scope + formal runner 99/99、Product Live 109/109、Schema 17/17 通过，`py_compile` 和 `git diff --check` 通过。
- live batch `app003-product-language-20261114-01` 已按单独授权执行，结果为 10 条输入、2/20 HTTP、summary=`partial`；无 CAD/STEP，批次证据独立复核通过且只读保留。formal runner 测试隔离修复已合入并完成固定 CAD venv 复验。transport 诊断工作单 `APP-003-LANGUAGE-TRANSPORT-DIAG-20261115-01` 已完成：`2fc9613` 修正 `max_chat_attempts_for()` 为 provider/batch 上限 20，每条 2 次仍由 `max_attempts_per_run` 限制；`1fa522f` 复核记录已随 `f728729` 合入。历史 batch 的 source revision 缺失仍保留为证据限制，不影响主线推进；不读取 raw 正文、不自动重跑。若要获得新的语言覆盖证据，须另立 scope、batch、preflight 和授权；`FORMAL_EVALUATION_ALLOWED=False` 不变。
- `APP-003-LANGUAGE-MATRIX-20261115-01` 已由负责人接受并完成离线实现。10 条输入 hash=`66b61a476b16d79030bced380f1afbc4d907c05ec2aae984e4e1777dda5d26ed`，evaluator-only labels hash=`9ca60bd3b91a260a8ad71bfd9c1433f8f0150260a0baf3935d51c8036726ee14`；N01/N02/N04/N10 的 v5 质量预期为 answer，N05–N07 的 unsupported 识别标为部分强制，N08/N09 的当前策略能力未定义但仍要求 CAD 前阻断，N04 排除被更正的 10 mm。对应离线 profile/runner 工作单元 `APP-003-LANGUAGE-SAMPLE-NEXT-PROFILE` 已完成并合入；不创建 batch、不读凭据、不触网、不运行 CAD，旧 profile/batch 只读，`FORMAL_EVALUATION_ALLOWED=False` 保持。
- `APP-003-LANGUAGE-SAMPLE-NEXT-PROFILE` 已完成并合入、推送至 `main`：功能合并提交=`334723b`；文档收束提交=`6b90c19`，均已推送至 `origin/main`。Gate 3 使用精确类型检查（`type(transport) is FakeTransport`），拒绝 `None`、非 `FakeTransport` 和其子类；真实执行分支已删除。固定 CAD venv（Python 3.11.18）复核通过：新 profile/runner 130/130、旧 language scope/runner 100/100、Product Live 109/109、Schema 17/17；`py_compile`、`git diff --check`、`git show --check` 通过。任务状态为 `done`。本工作单元只提供离线 profile/runner 与 mock 测试，不创建 batch、不读取凭据、不调用模型/网络/CAD；任何真实执行仍需新的独立 scope、preflight 和负责人授权，`FORMAL_EVALUATION_ALLOWED=False` 保持。
