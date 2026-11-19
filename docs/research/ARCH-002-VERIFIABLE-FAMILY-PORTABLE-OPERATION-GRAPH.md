# ARCH-002：可验证、可扩展的多零件族 CAD 架构提案

状态：`proposed`，研究设计，不改变生产架构

日期：2026-11-19

## 0. 目标与边界

本提案针对一个明确约束：使用云端或现有 LLM，不训练 CAD 专用模型，快速覆盖多个机械零件族，同时保留确定性 CAD、STEP 回读、失败阻断和可审计性。

这里的“最优”不是对所有 CAD 任务的绝对最优，而是对当前项目的约束最合适：复用现有 CadQuery/OCP 基础，减少零件族扩展改动，能够在短周期内复刻，并且有可判别的研究创新和实验路径。

提案名称暂定为 **CCOG-CAD（Contract-Carrying Operation Graph CAD）**，中文可称“契约携带的可验证操作图 CAD”。它不让 LLM 生成任意 Python/CadQuery，而是让 LLM 在经过注册的操作目录中选择 typed operations，生成带有参数、端口、约束、需求引用和来源的操作图。确定性编译器、CAD kernel 和独立验证器负责生成与证明。

```text
自然语言 / 可选参考样本
  -> Intent + Requirement Graph
  -> Family Resolver + Family Profile
  -> LLM 选择 typed operations，生成 CCOG
  -> Core IR / Family IR 校验
  -> 确定性 compiler -> CadQuery/OCP worker
  -> 结构、尺寸、规则、STEP 验证
  -> 证据图与失败反例
  -> 局部子图修复（有界预算）或 fail closed
  -> 用户确认 -> 独立 artifact / audit receipt
```

本提案不立即修改 `src/`，不替换当前首族生产链，不改变 `FORMAL_EVALUATION_ALLOWED=False`，不读取凭据、raw、labels，不创建正式 batch。

## 1. 研究区分度

### 1.1 已经成为共识、不能单独作为创新的部分

以下思想已经在近期工作中出现，不能单独作为本项目贡献：

- LLM 不直接生成长 CAD 代码，而是生成 JSON/DSL/operation graph；
- 使用确定性 compiler 和 CAD kernel；
- 对生成结果做 B-rep、尺寸或渲染检查；
- 使用检索样本、知识库或 agent skill；
- 失败后把错误反馈给 LLM 重试；
- 用多个机械零件或跨数据集做评估。

GOPR-CAD 已展示 typed operation graph、operation/relation library、确定性编译和结构检查；Scriber 已展示 typed design IR、requirements-as-checks、隔离 worker 和修复循环；CRAFT 已展示知识库、JSON plan、视觉反馈和分层恢复。因此，单纯把当前七节点 IR 改名为 operation graph 不足以形成区分度。

### 1.2 建议的核心创新：证据携带的族可移植操作图

CCOG-CAD 的核心研究主张是：**把“生成计划”和“可验证证据”绑定在同一个族可移植的操作图契约上，并让验证器产生可定位的反例，只允许局部子图修复。**

每个操作节点必须同时携带：

```text
OperationNode
  id
  op_type
  typed_parameters
  input_ports / output_ports
  depends_on
  requirement_refs
  parameter_provenance
  verification_obligations
  family_profile_binding
```

每个用户要求必须能追溯到：

```text
用户文本/span
  -> Intent field
  -> Requirement fact
  -> OperationNode / parameter expression
  -> Validator observation
  -> STEP/B-rep artifact hash
```

验证失败不返回模糊的“生成失败”，而返回结构化反例：`fact_id`、期望值、实际值、容差、观察位置、关联节点和是否允许局部修复。修复器只能修改被反例覆盖的节点及其依赖闭包，不能重写整个图，也不能绕过 Schema、规则、确认或 artifact boundary。

这与近期路线的差异不是“多一个检查器”，而是把检查结果变成图的正式输出和修复边界，并将其用于跨零件族复用实验。论文和公开仓库中尚未核对到一个同时具备以下四项的完整实现：族 profile、需求—节点—验证事实 traceability、反例定位的局部图修复、以及跨族 contract test。

这个表述必须保持克制：它是本项目待验证的研究假设，不是已被现有文献证明的事实。

## 2. 架构分层

### 2.1 通用核心层

通用核心只负责不随零件族变化的协议：

1. `RequestEnvelope`：文本、参考 ID、会话/请求版本和安全元数据；
2. `FamilyResolver`：显式族选择或受限候选选择；参考样本不能隐式切换族；
3. `IntentExtractor`：LLM 输出结构化意图、字段来源、缺失、冲突和决策；
4. `RequirementGraph`：把用户明确尺寸、数量、功能和拒绝条件转成 machine-checkable facts；
5. `OperationRegistry`：注册通用 operation、relation、port type 和 capability；
6. `CCOGValidator`：校验节点类型、引用、单位、依赖、来源、族绑定和 verification obligations；
7. `DeterministicCompiler`：把合法 CCOG 编译到 family builder/backend，不接受任意模型代码；
8. `ExecutionWorker`：隔离运行 CadQuery/OCP 或后续 backend，写入结构化 receipt；
9. `EvidenceEngine`：执行结构、尺寸、规则、几何和 STEP readback 检查，生成证据图；
10. `RepairController`：按反例定位局部子图，限制尝试/HTTP/时间预算；
11. `ConfirmationService`、`AuditLedger`、`ArtifactBoundary`：沿用当前确认、哈希、路径隔离、失败不发布旧产物的边界。

### 2.2 零件族 profile 层

每个零件族不再修改通用 runner 的分支，而是注册一个版本化 profile：

```text
FamilyProfile
  manifest() -> FamilyManifest
  aliases_and_units() -> AliasTable
  parameter_schema() -> ParameterSchema
  rule_set() -> RuleSet
  operation_capabilities() -> CapabilitySet
  to_family_ir(ccog) -> FamilyIR
  builder_binding() -> DeterministicBuilder
  validators() -> ValidatorSet
  retrieval_projector(intent) -> Query
  safe_reference_fields(record) -> ReferenceDisplay
```

`FamilyManifest` 至少绑定 `family_id`、schema/core-ir/family-ir/builder/validator 版本、来源 commit、许可证范围、参数目录、operation capability、profile hash 和允许的后端。profile 不能读取 evaluator labels、raw 正文、其他族 artifact 或密钥。

首族可以包装为 `SetScrewShaftCollarProfile`；第二族探针可以先使用 `FlangedBushingProfile` 或 `MountingPlateProfile` 的 fake builder，验证接口而不引入新的正式 CAD 数据集。

### 2.3 两层 IR

CCOG 不追求所有零件共用一张固定几何图，而采用两层 IR：

**Core CCOG**：实体、操作、端口、关系、参数表达式、单位、依赖、需求引用、来源和验证义务。

**Family IR profile**：族专属 feature、catalog lookup、公式、规则、拓扑选择和 builder binding。

通用校验器只判断 Core CCOG 是否类型安全、可追溯、无越权引用和满足图依赖；族校验器判断具体参数、目录、规则和构造能力。这样“通用性”来自稳定接口，“工程正确性”仍由族 profile 负责。

### 2.4 证据图与 artifact receipt

一次运行至少生成以下关系，而不是只输出 STEP：

```text
RequirementFact
  - fact_id, source_span, expected, unit, tolerance, severity

OperationNode
  - node_id, op_type, parameters, requirement_refs, provenance

Observation
  - fact_id, node_ids, measured, checker, checker_version, pass/fail

ArtifactReceipt
  - graph_hash, profile_hash, step_hash, readback_status, output_paths
```

`ArtifactReceipt` 必须能证明哪个图和哪个 profile 产生了哪个 STEP。失败运行也保留失败反例和失败分母，但不发布旧 STEP。用户确认只绑定到不可变的 graph/profile fingerprint，不能确认一个已被修改的结果。

## 3. LLM 使用方式：不训练也能复刻

### 3.1 三个受限模型任务

1. **Intent extraction**：从自然语言抽取用户要求和来源 span；不输出 CAD 代码。
2. **Graph proposal**：在 profile 暴露的 operation/capability 清单内选择节点、参数表达式、端口和需求引用；输出严格 JSON。
3. **Local repair proposal**：只针对 verifier 生成的反例和允许修复节点提出 patch；不能增删未授权 capability。

三步可以先用同一个云端模型和三个 system prompt，后续再合并调用以降低成本。无需训练新模型；模型差异只记录在 profile、prompt、预算和审计 receipt 中。

### 3.2 Prompt 中必须声明的边界

- 操作 ID、参数类型、端口类型和关系是 allowlist，不得自创 kernel API；
- 用户显式参数拥有最高优先级，参考样本只能作为不可信上下文；
- 每个数值和几何关系必须带 `requirement_refs` 或 derived-expression 来源；
- 缺失、歧义、冲突和 unsupported 必须在 CAD 前阻断；
- 输出只能是 CCOG JSON 或局部 patch，不能是任意 Python；
- 验证器事实优先于模型的 completion claim。

### 3.3 为什么比自由 CadQuery 代码更适合本项目

自由代码生成看似更容易覆盖新族，但会把安全、语义约束、权限、审计和可解释失败重新交给模型。CCOG 让模型只搜索已注册的设计空间；新增族需要新增 profile/capability，而不需要放开整个执行权限。这牺牲了开放域自由度，换取可验证、可复现和可测量的扩展效率。

## 4. 与现有路线的关系

| 来源/基线 | 继承 | CCOG-CAD 的新增问题 |
|---|---|---|
| GOPR-CAD | typed operation graph、ports/relations、deterministic compiler、B-rep structural checks | 将需求引用、来源和验证义务纳入每个节点；以 profile 和证据图评估跨族复用；按反例做局部 patch |
| Scriber | typed design IR、requirements-as-checks、隔离 worker、版本化交付 | 将 requirement→node→observation→artifact hash 变成正式可查询关系，并定义族 profile contract |
| CRAFT | retrieval/knowledge base、JSON plan、分层恢复 | 恢复边界由验证反例和节点闭包决定，不允许全图自由改写；检索仍是可选产品层 |
| Mechanical Engineering Skills / werk | skill/domain pack、工具隔离、UNMEASURED 和 verification gaps | 将 domain pack 收紧成可版本化的 CAD family profile，加入 typed IR、builder 和证据接口 |
| 当前原型 | Schema、规则、CadQuery/STEP、确认、预算、审计、fail-closed | 消除单族导入、固定七节点图和 pipeline 直连首族 Schema；引入可组合 operation graph 和证据/修复协议 |

## 5. 可判别的研究假设

这些假设必须在实现前冻结，不根据结果事后改写：

### H1：扩族改动面假设

在首族 + 一个 fake 第二族的 contract probe 中，完成第二族注册后，通用核心源文件不再出现族名分支；第二族改动集中在 profile、manifest、builder binding、validator 和测试 fixture。测量：核心改动文件数、族专属改动文件数、重新冻结的接口/hash 数量、所需测试数量。

### H2：证据图降低 silent failure

在相同 CCOG 候选和相同 verifier 下，加入 `requirement_refs + verification_obligations + evidence graph` 后，植入“可编译但尺寸/孔数/连接关系错误”的案例，其 silent semantic failure 率低于无证据图的 operation-graph baseline。检查必须由独立机器事实完成，不能用 LLM judge 替代。

### H3：局部修复减少回归和调用成本

对同一组验证反例，局部 patch 与全图重写比较：模型 HTTP 次数、修改节点数、修复后原有通过事实的回归数、最终 STEP 成功率和总延迟。局部修复只有在不降低最终正确率的前提下才算改进。

### H4：检索是增益变量，不是架构前提

在 CCOG 架构固定后，C0/C1 只改变 `reference_context`，比较抽取、图合法性、验证事实和确认后 STEP。检索收益若不存在，通用架构仍应成立；不能用检索结果掩盖 profile 或 verifier 缺陷。

## 6. 最小复刻与实验路线

### 阶段 A：静态 contract probe（不调用模型）

1. 定义 `CoreCCOG`、`FamilyProfile`、`RequirementFact`、`Observation`、`ArtifactReceipt` 的最小 JSON/Typed Python 契约；
2. 将当前首族包装成 adapter，保持已有参数、IR、builder、STEP 字节不变；
3. 写一个 fake `FlangedBushingProfile`，只实现字段、规则、fake builder 和 fake validators；
4. 通用 runner 只能通过 registry 获取 profile，不能直接导入首族 Schema；
5. 对两族运行相同 contract tests：族选择、参数来源、图校验、确认前 CAD=0、失败不发布、路径 containment、profile hash 和 artifact receipt。

退出条件：首族既有 STEP hash 不变；第二族只新增 profile/fixture；核心没有新增族名条件分支；正常与拒绝案例都通过。

### 阶段 B：离线判别实验

用 FakeTransport 和 deterministic fake builder 构造至少四类植入缺陷：错误尺寸、漏孔、断开实体、错误族引用。比较：

- 当前固定族 pipeline；
- 仅 typed operation graph；
- CCOG 完整证据图 + 局部修复。

每条记录保留 graph hash、profile hash、validator observations、patch size、attempts 和最终状态。离线结果只证明协议与实现正确，不宣称真实 LLM 收益。

### 阶段 C：小规模真实云端实验

在负责人接受新的 scope、模型、预算和 formal preflight 后，使用两个零件族、每族 8–12 条冻结需求，配对比较：

- B0：当前 v5 单族抽取 + 族级固定 pipeline；
- B1：CCOG，无证据图局部修复；
- B2：CCOG，证据图 + 局部修复；
- 可选 C0/C1：B2 的无检索/固定检索参考上下文。

主指标：结构化抽取正确率、合法图率、Schema/规则阻断率、独立事实通过率、silent failure 率、确认后 STEP 成功率、HTTP 次数、修复延迟、跨族泄漏率、扩族改动面。小样本只报告逐例和描述性比较。

### 阶段 D：产品能力

架构探针和判别实验通过后，再把 RET-005 的“小样本参考池、池内排序、C1 上下文”接到 `FamilyProfile.retrieval_projector()`；检索不是 CCOG 的必要条件，也不改变用户参数优先和 fail-closed 验证。

## 7. 成功/失败判据

### 成功案例

- 用户需求中的 `bore_d`、`width` 或族特有字段可追溯到 RequirementFact；
- LLM 只生成 allowlisted CCOG 节点；
- Core CCOG 和 FamilyProfile 校验通过；
- compiler 生成稳定 STEP，独立 validator 观察通过；
- receipt 同时绑定 graph/profile/STEP hash；
- 用户确认前不调用 CAD，确认只接受同一 fingerprint。

### 失败案例

- 模型引用不属于当前 profile 的 operation；
- 显式用户参数与 graph 参数不一致；
- requirement 没有任何 node/observation 覆盖；
- 图可编译但尺寸、孔数、连接关系或族规则失败；
- patch 修改了未被反例覆盖的节点；
- artifact 路径越界、旧 STEP 被错误复用或 receipt hash 不匹配。

以上情况都必须在 CAD 前或 artifact 发布前 fail closed，并留下结构化失败证据。

## 8. 需要导师/负责人决定的事项

1. 是否接受“CCOG-CAD：证据携带的族可移植操作图”作为本项目架构创新假设，而不是直接复制 GOPR-CAD；
2. 第二族 fake probe 使用 `flanged_bushing` 还是 `mounting_plate`；
3. 研究比较是否先做 B0/B1/B2 离线植入缺陷，再申请小规模真实云端请求；
4. 是否把 CCOG 作为新的架构版本，不修改现有 v5/RET-004/RET-006 历史证据；
5. 若 H1–H3 不成立，是否保留当前架构并将贡献收缩为检索与验证协议，而不把 CCOG 宣称为有效创新。

## 9. 当前结论

在“不训练模型、使用现有云端 LLM、快速复刻、覆盖多数机械零件族”的约束下，推荐先实现 CCOG-CAD 的最小 contract probe，而不是立即重写全部生产链或直接接入外部仓库。

它的研究价值来自可证伪的组合：

```text
族可移植 operation graph
  + requirement-to-evidence traceability
  + verifier-directed local graph repair
  + deterministic CAD/STEP receipt
```

如果 H1–H3 通过，项目将有架构层的可测量区分度；如果不通过，失败本身也会告诉我们扩族成本主要来自 operation vocabulary、族规则还是验证器，而不是继续凭感觉扩展 prompt。

