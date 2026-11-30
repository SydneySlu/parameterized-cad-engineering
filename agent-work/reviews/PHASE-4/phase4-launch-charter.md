# 科研阶段 4 启动单

任务 `RESEARCH-PHASE-4` · 统筹 Agent B · 2026-11-30

负责人已审定整体架构、四个暂停点和 D1–D4。本定稿提交供 Codex 中枢做开工快检。阶段状态为 `planned`，当前停在暂停点 1。正式实验的 scope、批次和留存授权在暂停点 3 签批。

## 1. 基线锚点与五族接口

- 文档与分支基线为 `a30087ab48e485adc8a93e7f8f8dbed4a8d287d3`，阶段 3 代码基线为 `b3a702af184835cb8d243e90aa5310f8240d6a2f`。工作分支为 `codex/phase-4-benchmark-exp2`。阶段 3 的 LOC 账目永久锚定代码基线 `b3a702af`。
- 范围依据是[科研阶段计划](../../../docs/PROJECT_PLAN.md)、[项目状态](../../../docs/PROJECT_STATUS.md)、[终验日志](../../../docs/WORKLOG.md)、[ADR-0030／0031](../../../docs/DECISIONS.md)、[方向书工作三及闸门 3](../../../docs/NEW_PHASE_DIRECTION.md)、[阶段 1 分母冻结单](../../../docs/STAGE1_SCOPE_AND_BASELINE_FREEZE.md)和[阶段 3 交接报告](../PHASE-3/stage3-handoff-report.md)。计划中的「阶段 4：轻量版交付」属于首族原型历史记录。
- 五族均提供 `build_graph(payload, requirements=...)`。共享层提供白名单构造、序列化和哈希、需求／节点索引、依赖关系、原生复建和 STEP 导出回读。每次 `execute()` 包含两次原生构建，预算按实际次数记账。保持 `cadv2.operation-graph.v1` 及 ADR-0031 三项不变量：全部绑定角色须可达结果节点、跨需求同字段 `locked` 优先、不可变截面可独立共享消费。实验入口须验证需求 ID 与测量器映射，禁止将 `_simple.py` 对未知 ID 的最终端口兜底计为特征绑定覆盖。[执行器](../../../src/cadv2/executor.py) · [绑定校验](../../../src/cadv2/validate.py) · [知识包助手](../../../src/cadv2/packs/_simple.py)

| 知识包 | 既有绑定、规则、测量和变形 | 阶段 4 最小接口缺口 |
|---|---|---|
| `set_screw_shaft_collar` | `validated_catalog()` 复用冻结 Schema，校验目录、壁厚及 70/80 mm 第二螺钉边界。主体、孔刀和放置有绑定，孔角可编辑。已有内外径、宽度、孔数、角位、轴向位置、贯通及近似牙径测量，验证 `24→30`、`70→80` 目录联动和 `+20°` 偏孔。 | 接入独立验证接口，保留圆周角差与新增孔判据。螺钉长度单列为目录一致性，几何覆盖仅计几何测量。[知识包](../../../src/cadv2/packs/shaft_collar/__init__.py) · [测量](../../../tests/cadv2/shaft_collar_checks.py) · [变形](../../../tests/cadv2/shaft_collar_cases.py) |
| `slotted_din_rail` | 实际族 ID 为 `slotted_din_rail_th35_7_5`。规则锁定长度／槽数目录行，拒绝侧卸荷和槽宽／槽距冲突。8 项绑定指向主体及各槽工具。已测长宽高、板厚、槽宽长数距和贯通，合法行 `100→50 mm` 时槽数 `4→2`。 | 依据实测槽端半径与槽壁配对，验证错宽、异宽和漏槽，避免以标准半径替代实测。[知识包](../../../src/cadv2/packs/slotted_din_rail/__init__.py) · [测量](../../data/PHASE-3/run_exp1.py) |
| `clevis_fork_head` | 严格校验短／长目录行。5 项锁定绑定覆盖销孔轮廓与放置、叉槽、包络和球冠。已测销孔径、轴高与双侧贯通、叉距、头宽、总长。短行切换长行，轴高 `+12 mm`、总长实测差 `+12.1347034251 mm`。 | 用左右耳孔实际轴线核验孔位与贯通，区分漏孔、偏位和不可测。总长沿用冻结 B-Rep 口径，保留名义 `l3` 来源。[知识包](../../../src/cadv2/packs/clevis_fork_head/__init__.py) · [测量协议](../../data/PHASE-3/measurement-protocol.md) |
| `speaker_pole_mount_socket` | 校验 6.6 mm 目录孔径和杯壁／杯深／法兰关系。7 项绑定覆盖空腔、法兰、四孔和封底。已测杯深、法兰外径和厚度、孔径／数／BCD，封底用全底壁参考差体积核验。杯深 `76→95 mm`，其余 6 项保持。 | 独立测量四孔位置和孔径，冻结参考体并增补底圆角检查。优先在验证层引用现有 `cup-profile` 等节点出具证据，原生绑定按本节附条件批复执行。[知识包](../../../src/cadv2/packs/speaker_pole_mount_socket/__init__.py) · [测量](../../data/PHASE-3/run_exp1.py) |
| `stop_bar_tailpiece` | 17 项锁定绑定覆盖放样截面与站位、两槽及六组双侧阶梯孔，名义与变形各 404 条绑定。规则限制截面与净距，`web_d=4` 返回 `COUNTERBORE_STEP`。已测七截面、肩部、槽宽距、孔位及台阶、贯通。弦孔距 `10.3→10.4 mm` 时 16 项保持，堵孔、盲槽及肩部缺口已有检出证据。 | 将截面参考、探针和孔轴关系接入独立验证接口，区分实测孔数、确认不贯通和测量不可用。既有参考仅覆盖名义及一组变形。[知识包](../../../src/cadv2/packs/stop_bar_tailpiece/__init__.py) · [测量](../../data/PHASE-3/run_stop_bar.py) |

**插座底圆角原生绑定附条件批准。** 若数据冻结时确认确需原生绑定，须等数据冻结签收后进入实现。仅在 `src/cadv2/packs/speaker_pole_mount_socket/__init__.py` 增加圆角需求 ID 到已有可达底部圆弧参数或必要输出端口的映射。沿用 `locked`，保持原 7 项需求、构造拓扑与规则，`tests/cadv2` 须零退化。圆角是否合格仍由独立 B-Rep 几何实测判定，`_simple.py` 的成品端口兜底不得计入特征覆盖。[中枢快检回执](startup-quickcheck-revise-r1.md)

## 2. 目标、交付与冻结边界

完成 ADR-0031 五族统一基准池，冻结经独立复核的正确模型和人工缺陷集，运行实验二 A/B/C 配对对照，提交逐例证据、多维评估、闸门 3 回执和阶段 5 可读交接。前序实验一与尾件验收沿各自分母保留。

| 落点 | 交付与职责 |
|---|---|
| `agent-work/data/PHASE-4/` | 数据执行者整理来源、需求、样本、标签和哈希清单。 |
| `src/cadv2/verification/` | 验证实现者独立承接五族测量、变形和证据接口，尽量零改动五族知识包。共享接口由一人写入。 |
| `experiments/exp2_validation/`、`tests/phase4/` | 实验与验证执行者分别交付离线执行、独立评分、公共严格 JSON 与落盘接口、自动化账本和专项测试。 |
| `agent-work/reviews/PHASE-4/` | Agent B 维护 checkpoint、验证账本、初验、闸门及交接。独立复核原始材料置于获批的仓外目录。 |
| 获批仓外目录或 `work/stage4/` | 留存正式实验原始 STEP、参考体和日志。单测及独立复核使用仓外临时目录。 |

执行分支冻结正式 `docs/`、各工作域 `PHASE-2/` 和 `PHASE-3/` 及其既有测试、`experiments/exp1_legacy/`、旧轴环 `src/schema/`、`src/cad_compilation/`、`src/integration/` 及其测试、`src/demo/`、`src/llm/`、检索及历史批次、固定快照和 `work/benchcad-output/venv/`。正式 `docs/` 与 `main` 的收口由 Codex 中枢负责。BenchCAD 快照 `035f467142888edfd0bd7cd73906f9b155c8f43c` 的 MIT 源码仅用于已批准的本地科研，自产 STEP 和第三方参考标记 `license_scope_uncertain`。

插座底圆角映射是五族知识包唯一获附条件批准的写入例外，适用第 1 节条款。复核人核对单点差异、绑定可达性和 7 项冻结回归。

本阶段排除阶段 5 有界修复控制器、可编辑子图划界、自动补丁和实验三，亦排除阶段 6 沙箱和强模型实验、阶段 7 检索消融、任意外部脚本及通用静态 STEP 特征验收。阶段 4 交付逐项实测与关联操作、依赖证据，供后续阶段读取。

## 3. 样本、实验与防失真

1. **先冻结数据和契约。** 从审定目录行或受控参数取得正确模型，配对构造缺陷。用独立校准样例预定容差，校准与正式样本分账。冻结来源／许可、原始需求、检查 ID、单位、容差、绑定、适用性、单一变形目标及保持／联动项、独立几何真值、全部逻辑名额、预算和 SHA-256。缺陷覆盖漏孔／漏槽、孔位偏移、尺寸错、指定圆角遗漏、参数空转及无关尺寸耦合。规则拒绝独立建控制组。
2. **同候选、同名义 STEP、逐层追加证据。** A 校验构建、单实体有效、重复构造和 STEP 往返。A 层不得使用正确模型 Oracle 或原始需求作通过判据。A+B 在回读 B-Rep 上逐项测量独立送达的原始需求，记录要求值、实测值、容差、方法／版本、结论、绑定及依赖。A+B+C 重建同一候选的参数行为，核验目标有符号变化、非目标保持或预声明的联动。目录联动以单一独立选择变量驱动派生字段。禁止用正确包重建替换缺陷候选。数值目标的期望与实测差值绝对值均须严格大于容差，方向一致且差值误差在容差内。离散与布尔按冻结关系判定。
3. **证明缺陷可辨识。** B 类缺陷通过 A，C 独有缺陷在名义状态通过 A+B，变形后由独立实测证实故障。实测确认缺特征为失败，证据不足记 `unverifiable` 和原因。插座底圆角及尾件／插座参考几何按 D3 办理。
4. **物理隔离执行输入与真值。** 执行进程仅获不带标签的候选输入及获准的变形控制量，检查器另读原始需求和审定测量配置。缺陷标签、配对键及预期检出层只由独立评分进程读取，观测锁定后解盲。检查器只能从实测证据得出判定，禁止按样本 ID、文件名、注入开关或候选参数直接判定。前置核验路径、字段、ID、版本及哈希。用禁止标签访问、去标签复跑，以及声明相同几何不同、几何相同声明不同的反例验证边界。
5. **固定分母。** 以预标注缺陷项为检出／漏检分母，用相同分母分别报告 B 对 A、C 对 B 的新增正确检出数量和百分点。全局失败或阻断单列。以正确模型数为误拒分母，以全部冻结需求项为可检查覆盖分母，另报实测通过率。C 以预声明样本／参数对为分母，单列无法验证数。保留失败、超时、阻断、未执行以及原因，追加 attempt，禁止覆盖计划名额。结果按族与总体汇报，并列额外 CAD 次数与耗时。正式运行后的校准变更须保留原批次，另版审批并全矩阵重跑。
6. **外部模型预算为零。** 用确定性候选与缺陷夹具。替换上游的接口联调可用离线确定性桩并单列证据。禁止真实模型调用、凭据读取、HTTP、token 消耗和模型费用。正式离线批次按 D4 独立授权。

## 4. 四个暂停点与全量回归

1. **开工快检。** 当前仅提交本单。Codex 中枢审核科研范围、上下游接口及 ADR-0031、冻结边界、分母与回归基线。收到放行才开始数据与契约工作。
2. **数据／契约冻结。** 独立核验五族真值、来源和许可、缺陷可执行性、C 专属样本的名义／变形证据、容差、隔离和预分配分母。签收精确哈希后才能开始正式评测实现。实现开工即建立第 5 节公共严格 JSON 与结果落盘模块。
3. **实现冻结。** 执行者交付自检、改动清单、实际命令、原始结果及已知限制。按[三层交接协议](../../../docs/coordination/handoff-review-protocol.md)，续任复跑至少一条核心命令并检查正常与拒绝案例；独立复核精确提交、回归、评分重算、计量打点和真值隔离。正式离线批次执行、独立复核人指派和产物留存范围由负责人单独签批。
4. **闸门 3。** Agent B 提交初验和逐例账本，独立复核原始日志、STEP、标签和分母，中枢终验，负责人确认。D2 任一门槛未通过时进入 `review` 或 `blocked`，先校准测量器，再复核。通过闸门、中枢合入 `main` 并更新正式记录后才标记 `done`，随后按独立启动单移交阶段 5。

验收环境固定为 macOS arm64、Python 3.11.18、CadQuery 2.3.0、OCP 7.9.3.0、NumPy 1.26.4、jsonschema 4.26.0。从仓库根目录运行，先校验 BenchCAD 与 GOPR 固定快照。旧轨按 D4 隔离，单测全程零仓内写入。以下九项功能与契约回归及尾件默认入口沿用阶段 3。

- **阶段 4 工作树上的实验一功能回归。** 原样执行第 8 项冻结入口 `run_exp1.py`，只按退出码 `0`、三族双轨 6/6 名额通过、逐族在两轨名义与变形样件的需求覆盖均为 8/8、5/5、7/7，以及 12/12 Oracle 对齐和 STEP 回读判定。入口在功能判定后调用 `build_report()`。只读查证表明，`verification/` 新增文件与插座限点映射只影响当前树的 LOC 统计。47 行硬校验比较固定提交区间，这两处增量不会触发该断言或因此导致入口退出非零。如果统计调用实际抛异常，冻结入口仍会退出非零。`exp1-results.json` 附带的 `loc` 与 `shared_core_accounting` 属非权威副产品，禁止用于阶段 3 历史账目或限制阶段 4 代码增量。[实验入口](../../data/PHASE-3/run_exp1.py#L555) · [LOC 计算](../../data/PHASE-3/loc_accounting.py#L93)
- **阶段 3 历史 LOC 权威复算。** 永久锚定 `b3a702af184835cb8d243e90aa5310f8240d6a2f`。阶段 4 验收禁止在当前工作树单独执行 `loc_accounting.py`。如需复核历史账目，只能在仓外临时目录用 `git worktree add --detach` 检出该精确提交，以只读方式在该检出目录运行其 `loc_accounting.py`，核验后执行 `git worktree remove` 并清理临时目录。阶段 4 的 `verification/` 与插座限点映射均不得混入历史账目。

```sh
set -eu
out=$(mktemp -d /tmp/cadv2-phase4.XXXXXX)
mkdir "$out/tmp"
export TMPDIR="$out/tmp" PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.
CAD_PY=work/benchcad-output/venv/bin/python
P3=agent-work/data/PHASE-3

# 1. 旧轨 11 模块
"$CAD_PY" -m unittest \
  tests.schema.test_set_screw_shaft_collar \
  tests.typed_cad_ir.test_axis_mapping tests.typed_cad_ir.test_schema_contract \
  tests.cad_compilation.test_handoff tests.cad_compilation.test_compiler \
  tests.integration.test_pipeline tests.integration.test_schema_to_ir \
  tests.retrieval.test_ret005_pool tests.integration.test_ret005_pool_runner \
  tests.demo.test_ret005_pool_server tests.integration.test_ret006_paired_runner -v
# 2–4. Handoff、RET-001、轴环等价性
"$CAD_PY" -m tests.cad_compilation.test_handoff
"$CAD_PY" agent-work/reviews/PHASE-3/verify_ret001.py --tracked-only --out "$out/ret001.json"
"$CAD_PY" -m tests.cadv2.run_equivalence --out "$out/equivalence"
# 5. GOPR 输出及内容核验
"$CAD_PY" -m cadv2.probes.gopr \
  --spec-root work/stage2/gopr-source/efa8f167f00e95aa555ccd1f549d1a2acf757126 \
  --out "$out/gopr"
"$CAD_PY" -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["upstream_preflight"]["decision"] == "local_contract"; assert all(len(d[k]) == 6 and all(row["pass"] is True for row in d[k]) for k in ("offline_spec_mapping", "local_contract"))' "$out/gopr/gopr-results.json"
# 6–9. CAD v2、实验旧轨、实验一、尾件显式入口
"$CAD_PY" -m unittest discover -s tests/cadv2 -v
"$CAD_PY" -m unittest discover -s experiments/exp1_legacy -v
"$CAD_PY" "$P3/run_exp1.py" --requirements "$P3/requirements-v1.json" --out "$out/exp1"
"$CAD_PY" "$P3/run_stop_bar.py" --requirements "$P3/stop-bar-requirements-v1.json" --out "$out/stop-explicit"
# 附加回归及分支差异
"$CAD_PY" "$P3/run_stop_bar.py" --out "$out/stop-default"
git diff --check a30087ab..HEAD
# 阶段 4 新增入口，数据及执行参数按暂停点签批
"$CAD_PY" -m unittest discover -s tests/phase4 -v
"$CAD_PY" -m experiments.exp2_validation.run \
  --manifest agent-work/data/PHASE-4/run-manifest-v1.json --out "$out/exp2"
"$CAD_PY" -m experiments.exp2_validation.score \
  --labels agent-work/data/PHASE-4/evaluator-labels-v1.json \
  --observations "$out/exp2" --out "$out/score"
```

核验旧轨 300 通过、1 项 RET-005 因冻结池样本不足的既有 skip，Handoff 正常与规则拒绝，RET-001 15 行、660/660 且阶段 2 归档哈希保持一致。轴环等价性须达目录 15/15、规则拒绝 8/8、B 层 620/620、变形 2/2、偏移与跨拓扑各 1/1。CAD v2 为 38/38，实验旧轨 5/5，GOPR 两组各 6/6，实验一 6/6 名额、12/12 Oracle。尾件两入口的名义和变形各 17/17、每图 404 条绑定可达。另起进程回读实验一与两个尾件入口的 16 份持久化 STEP，核对有效单实体，并复验非法尾件输入零构建、零 STEP、结构化失败。新增专项覆盖五族正反例、B／C 独有缺陷、绑定、真值隔离、严格 JSON、失败／超时落盘、零模型预算和统计重算。D2 三次独立复跑各用全新输出目录，逐项核对分类稳定与原生／STEP 往返判定。核验授权路径白名单、冻结归档哈希及仓内零运行写入。

## 5. 复核分级、工程防御与过程度量

- **公共严格 JSON 与落盘。** 在 `experiments/exp2_validation/` 的实现开工时建立一套公共模块，由执行与评分入口共用。解码时拦截重复键、`NaN`、`±Infinity`、`±1e400` 等非有限值，读取阶段按冻结 schema 拒绝类型错误、缺项和不允许字段。前置失败或运行异常必须写出可解析的结构化失败 JSON，并为该失败入口或名额发布零 STEP。前置失败零构建。构建或导出阶段异常时清理暂存产物，输出已提交名额保存在各自独立目录。外层执行者记录子进程超时、异常退出和失败原因，覆盖正常错误路径的报告完整性。
- **`BLOCK`。** 实验真实性、核心测量／定位证据／评分算法、契约与 ADR-0031 不变量、真值泄露、冻结越界、回归失败或正常错误路径丢报告。**`NOTE`。** 与实验语义无关的外围 CLI 极端畸形 JSON fuzzing 变体、非主路径文案等观察项。收口复验轮次不得以上述外围 fuzzing 变体新增 `BLOCK`，仅记 `NOTE`。
- **收口轮次。** 一轮完整复核集中报告具名反例、影响及验收判据。返修后仅一轮定向复验，重跑具名反例和受影响核心回归。若仍有实质分歧，升级负责人和 Codex 中枢裁定并暂停推进。`NOTE` 进入待办，闸门按实质阻断项裁定。
- **强制自动打点。** 开工前固定事件和汇总契约，从首轮记录机器与实验侧可观测指标。先登记计划名额，逐事件追加到版本化 `events.jsonl`。必记 `run_id`、样本／需求／变形 ID、条件、阶段、attempt、壁钟时间戳、单调耗时、实际 CAD 构建／参考构建／测量／STEP 次数、状态与原因、方法版本、绑定与依赖证据、环境与输入输出哈希，以及零外部模型调用、零 token、零费用。成功、拒绝、超时和未执行均有终态。根据原始事件重算 `summary.json`，核对覆盖、定位证据、指标和矩阵完整性。首轮用受控成功、拒绝、超时证明打点完整，缺少必需事件按证据故障保留原始记录，禁止 `not_instrumented` 或事后补造。人工会话起止仅为可选的粗粒度元信息，单独保存，人工工时不列入 `BLOCK` 门槛。

## 6. D1–D4 裁定与待复核风险

| 裁定 | 批准口径及核验 |
|---|---|
| **D1 样本规模与配额** | 每族 2 正确、2 B 类缺陷、1 C 独有缺陷。合计 10 正确、15 缺陷，另设独立规则拒绝控制组。每个候选预注册 1 个合法变形对，结构性不可变形者在冻结前写明 ID 与理由。须覆盖方向书全部缺陷类别，15 个缺陷名额内难以覆盖时，仅能在数据冻结签收前微调配额，记录原因与名额变化。 |
| **D2 闸门 3 阈值与预算** | 分列核验固定环境下 3 次独立复跑确定性一致、原生与 STEP 往返判定一致。正确控制样本 B/C 零误拒、零意外 `unverifiable`，B 对 A、C 对 B 各至少正确检出 1 个预标注独有缺陷。按测量类型预注册噪声上限及容差边界，由校准轮确定各族超时，正式批次无自动重试。 |
| **D3 圆角与参考体** | 插座增补独立可核验的底圆角检查，优先留在验证层。按第 1 节中枢附条件批复，若数据冻结时确认确需原生绑定，须等数据冻结签收后，仅在 `src/cadv2/packs/speaker_pole_mount_socket/__init__.py` 新增圆角需求 ID 到已有可达底部圆弧参数或必要输出端口的映射。沿用 `locked`，保持原 7 项需求、构造拓扑与规则，`tests/cadv2` 须零退化。合格判定取自独立 B-Rep 几何实测，`_simple.py` 成品端口兜底不得计入特征覆盖。以获准的本地资产和 SHA-256 冻结尾件与插座参考几何。独立复核圆角遗漏、错径筛面、孔轴识别和参考体版本。 |
| **D4 旧轨隔离与授权** | 旧轨代码及测试零改动，以外层仓外 `TMPDIR` 隔离既有 `mkdtemp()`。阶段 4 新增单测和有输出的夹具逐例使用 `tempfile.TemporaryDirectory()`。正式离线批次执行、独立复核人指派和产物留存范围在实现冻结暂停点单独签批。 |

风险核验集中于三处：错径筛面或重复特征配对将错误几何判为不可测，C 变形重建时丢失原候选的缺陷行为，以及 STEP 往返或参考体差异扰动容差边界。分别用独立几何反例、名义／变形行为证据和固定环境复跑复核。缺陷真值与许可无法独立确认的样件须在冻结前处置。冻结后按原名额保留并记录原因。

本次提交仅修订启动单及归档中枢快检回执。保持在开工暂停点，等待中枢复核裁定 `APPROVE` 后再开展样本、数据与契约工作。
