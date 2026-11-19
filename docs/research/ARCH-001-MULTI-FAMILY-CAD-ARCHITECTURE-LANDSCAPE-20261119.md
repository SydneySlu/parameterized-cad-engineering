# ARCH-001：面向多零件族的 LLM 参数化 CAD 架构研究

状态：`research`，不改变生产架构

日期：2026-11-19

## 0. 结论先行

本轮没有发现一个可以直接替换当前原型、并且已经证明能够低成本支持多种机械零件族的开源系统。现有工作大多解决其中一个问题：CAD 操作序列表示、自然语言到代码、检索增强、执行反馈、B-Rep 边面指代，或多模态输入；它们很少同时提供族级规则隔离、确定性编译、STEP 回读、用户确认、预算和审计边界。

最适合本项目的方向是固定一个**通用生命周期和插件契约**，而不是寻找一个所有零件共享的固定几何图：

```text
用户输入
  -> 输入归一化 / 族候选选择
  -> 族插件提供的参数 Schema 与规则
  -> 真实 LLM 抽取结构化意图
  -> 通用确认、审计、预算和失败门
  -> 族插件的 Typed IR profile
  -> 通用编译接口 / CadQuery-OCP 后端
  -> 几何、STEP 和来源验证
```

其中，零件族插件至少声明 `family manifest`、参数/单位/别名、规则集、IR profile、确定性 builder、验证器和检索 query projector。这样扩展第二族时主要新增插件资产，而不是修改 LLM、确认、审计和运行器的核心流程。

推荐吸收的思想是：

- 从 **AIDL** 吸收层次结构、语义命名和 solver-aided 约束的接口思想；不直接把 AIDL 代码当作本项目 3D IR 或生产后端。
- 从 **Seek-CAD** 吸收检索上下文、显式程序表示和有限执行反馈；保留当前项目更严格的 Schema、确认和 fail-closed 门。
- 从 **FutureCAD** 吸收执行时 B-Rep 实体 grounding 的模块边界；仅在后续确实需要圆角、倒角、抽壳等动态拓扑选择时验证。
- 从 **Text-to-CadQuery / CAD-Coder** 吸收 CadQuery 的可执行后端和几何执行验证；不把自由 Python 代码生成当作当前安全的替代路径。

本报告不批准改造、引入外部代码、改变 `FORMAL_EVALUATION_ALLOWED=False`，也不改变 RET-004/RET-006 历史证据。

## 1. 研究问题与范围

研究问题是：是否存在一个与本项目“自然语言 -> 参数化 CAD -> 可执行/可验证几何”相近、具有较强跨零件族复用性的开源架构，可以直接采用或作为升级基础？

本轮覆盖：

1. 论文的输入、输出、中间表示、约束/求解、执行验证和数据依赖；
2. 官方论文页面、预印本页面和公开仓库的可见代码结构、README、仓库元数据及许可证字段；
3. 与本仓库当前 Schema、Typed CAD IR、检索、CadQuery/STEP 和审计链路的逐层对照。

本轮不做：

- 下载模型权重、训练或运行论文代码；
- 读取项目凭据、raw、evaluator labels 或历史 batch；
- 声称论文指标已经在本项目环境复现；
- 在没有新的 ADR 和架构探针之前修改生产代码。

检索日期为 2026-11-19。论文原文优先使用 arXiv/ar5iv 或项目内已有阅读报告；开放性和许可证只按公开仓库当前元数据核对，不能替代法律审查。

## 2. 研究语料与证据等级

### 2.1 重点工作

| 工作 | 主要路线 | 原文/仓库 | 本轮证据 | 直接可复用性 |
|---|---|---|---|---|
| A Solver-Aided Hierarchical Language for LLM-Driven CAD Design (AIDL) | 层次 DSL + 约束求解器 | [论文](https://arxiv.org/abs/2502.09819)，[代码](https://github.com/deGravity/aidl) | ar5iv 原文、README、源码树和仓库元数据 | 接口思想高；代码低 |
| Seek-CAD | 检索 + SSR 程序表示 + 执行/视觉反馈 | [论文](https://arxiv.org/abs/2505.17702)，本仓库已有 [阅读报告](seek-cad-reading-report.md) | 项目内逐条报告和原文入口 | 方法思想中高；生产代码低 |
| FutureCAD | CadQuery + 执行时 B-Rep grounding + 几何奖励 | [论文](https://arxiv.org/abs/2603.11831)，本仓库已有 [阅读报告](futurecad-reading-report.md)，[代码](https://github.com/JohanStackk/FutureCAD) | 项目内报告、官方仓库/数据文档入口 | 局部模块中；不宜整体替换 |
| Text2CAD | 文本到 CAD 操作序列的训练模型 | [论文](https://arxiv.org/abs/2409.17106)，[代码](https://github.com/SadilKhan/Text2CAD) | ar5iv 摘要、论文入口、仓库元数据 | 数据/表示参考；服务架构低 |
| Text-to-CadQuery | 文本到 CadQuery Python，专门微调 | [论文](https://arxiv.org/abs/2505.06507)，[代码](https://github.com/Text-to-CadQuery/Text-to-CadQuery) | ar5iv 摘要、README、推理目录和仓库元数据 | 后端/基线中；安全核心低 |
| CAD-Coder | CadQuery + CoT + 几何奖励/GRPO | [论文](https://arxiv.org/abs/2505.19713) | ar5iv 摘要和论文入口；本轮未验证官方代码许可 | 评测思想中；直接采用低 |
| CAD-MLLM | 文本、图像、点云到统一 CAD command sequence | [论文](https://arxiv.org/abs/2411.04954) | ar5iv 摘要和论文入口 | 输入适配思想中；模型耦合高 |
| CAD-Llama | SPCC 层次参数化 CAD code + instruction tuning | [论文](https://arxiv.org/abs/2505.04481) | ar5iv 摘要和论文入口 | 表示参考中；直接部署低 |
| DeepCAD / SkexGen | 参数化操作序列/因素化 codebook | [DeepCAD 论文](https://arxiv.org/abs/2105.09492)，[代码](https://github.com/rundiwu/DeepCAD) | ar5iv 摘要、官方仓库元数据 | 表示/数据参考；产品架构低 |

证据等级定义：

- **A：**论文原文和官方代码/README 均核对到具体接口或流程；
- **B：**论文原文核对到方法和结果，但本轮没有运行官方代码；
- **C：**仅有公开摘要、元数据或搜索入口，不能支持实现细节结论。

本报告对 AIDL、Seek-CAD、FutureCAD 的架构判断主要为 A/B 级；其余工作主要为 B/C 级。论文数值只作为论文协议内的证据，不作为本项目指标。

## 3. 论文路线比较

### 3.1 AIDL：最接近“通用核心”的语言层候选

AIDL 的论文核心不是训练一个 CAD 专用模型，而是设计一个供通用 LLM 使用的 solver-aided、hierarchical DSL。论文明确把四个设计目标分开：依赖引用、约束、语义抽象和层次结构；高层语言描述结构与关系，低层 solver 处理精确几何约束。公开 README 进一步把系统分成高层 `Structure`/`Geometry`/`Constraint` 和基于 SolveSpace 的低层求解器，并提供语义命名、渲染和 OpenCascade 输出接口。

这对本项目的启发是：通用性应主要来自**稳定的语言/中间表示契约和求解接口**，而不是让每个零件族共享一组固定字段。AIDL 的层次节点、语义名称和约束作用域可以启发族无关的结构关系模型；确定性 solver 则对应本项目需要保留的规则与几何验证边界。

但 AIDL 不能直接替代当前链路：论文实验重点是 2D text-to-CAD；公开仓库没有声明可直接采用的 SPDX 许可证；其几何类型、SolveSpace 约束和 OpenCascade 渲染边界与本项目 CadQuery/STEP、BenchCAD 目录规则不相同。它也没有提供本项目需要的族 manifest、真实 LLM 预算、用户确认和审计协议。

**判断：**吸收结构和约束的设计原则，暂不引入其代码；先做 family-neutral IR profile 的架构探针。

### 3.2 Seek-CAD：检索和有限反馈闭环的参考

Seek-CAD 使用本地 CAD 代码检索、SSR（sketch、sketch-based feature、refinement）表示、程序执行与逐步渲染，并用视觉/文本反馈进行有限轮修正。项目内报告已经指出：一轮反馈在作者测试协议中有收益，但几何指标条件于编译成功样本，反馈模型与评分存在耦合，且对工业约束正确性没有充分证明。

它与本项目 RET-005/RET-006 的共同点是把检索结果作为上下文，而不是让检索样本直接决定几何。当前项目已经额外固定了 `retrieval_source` 隔离、显式用户参数优先、Schema/规则阻断、确认前不进 CAD 和真实请求审计，这些边界不能被论文的提示结构替代。

Seek-CAD 的 SSR/CapType 更像一种特征/程序表示和拓扑引用方案，不是跨零件族插件框架。其检索语料、渲染执行器和反馈模型都属于部署资产，扩族时仍需要对表示和验证器做适配。

**判断：**保留检索和有限反馈作为可插拔服务；不把 SSR 或视觉反馈设为所有零件族的强制 IR。

### 3.3 FutureCAD：动态拓扑 grounding 的局部模块

FutureCAD 让 LLM 生成 CadQuery 程序，在执行到 fillet、chamfer、shell 等操作时，把自然语言查询交给 BRepGround，结合当前 B-Rep 的面/边几何和拓扑邻接选择目标实体，再继续执行。它把“生成代码”和“动态选择当前拓扑实体”分成两个运行时模块，正好说明了为什么实体 grounding 不应塞进族级参数 Schema。

项目内阅读报告核对了其公开流程、数据转换、模型和标签约定，并指出它依赖 CAD 内核版本、实体遍历顺序和 grounding 标注。论文的跨数据集结果主要覆盖 Standard 操作，高级特征跨域能力不足以证明通用机械设计泛化。

**判断：**若第二族需要动态边/面选择，可将 grounding 作为通用后端能力或族插件可选能力；当前首族固定构造器不应为了论文路线提前复杂化。

### 3.4 Text-to-CadQuery 与 CAD-Coder：可执行代码路线

Text-to-CadQuery 直接把自然语言映射为 CadQuery Python，论文摘要报告用约 170,000 条 CadQuery 标注对多个开源模型微调；公开仓库包含训练、推理、清理执行、渲染和 Gemini 评测步骤。CAD-Coder 进一步将 CadQuery 代码生成、CoT 和几何奖励/GRPO 结合。

这条路线的优点是复用 Python/CadQuery 生态，模型可以覆盖多种零件而不需要为每族手写固定节点图；缺点是语义约束、代码安全、规则解释、权限和失败审计都要另外建立。它们的训练数据和模型格式也带来很强的数据集耦合。Text-to-CadQuery 的 GitHub API 当前未返回明确许可证；Text2CAD 仓库显示为 `Other/NOASSERTION`，因此不能把公开代码或数据直接当作可合并依赖。

**判断：**适合作为自由代码生成基线或离线对照，不适合取代当前“Schema -> Typed IR -> 确定性 builder”的安全主干。后端可以继续使用 CadQuery，但生成权限应限制在经过验证的族插件接口内。

### 3.5 Text2CAD、CAD-Llama、CAD-MLLM、DeepCAD/SkexGen：表示和模型路线

这些工作证明了几类可学习 CAD 表示：操作序列、sketch/extrude codebook、层次化 SPCC、统一多模态 command sequence。它们对数据组织和未来模型训练有参考价值，但主要回答“如何训练模型生成某种 CAD 序列”，没有提供本项目需要的跨族插件契约、Schema/规则版本绑定、确认状态、审计和 STEP 回读。

DeepCAD 的官方代码仓库当前声明 MIT，适合作为表示/数据处理参考；Text2CAD 仓库的许可证字段为 `NOASSERTION`；CAD-MLLM 和 CAD-Llama 本轮未核到可直接嵌入本项目的稳定开源服务接口。多模态统一输入也不应被误认为自动解决零件族选择和工程约束。

**判断：**把它们放在数据/模型基线层，不作为当前架构替换对象。

## 4. 与当前原型的逐层对照

### 4.1 当前已经做对的部分

当前主线已有一条论文中常缺失的工程边界：真实 LLM 只负责抽取/决策，后续由确定性 Schema、规则、Typed CAD IR、CadQuery、几何和 STEP 验证完成；RET-004/RET-006 还固定了 C0/C1 配对、参考上下文隔离、预算、确认、raw 哈希和失败分母。这些边界应作为通用核心保留。

RET-005 已证明共享上下文组装和参考池接口可以独立于一次实验运行。它仍然是单族实现，但已经提供了未来把 retrieval projector 和 family manifest 分离的切入点。

### 4.2 当前硬编码边界

| 层 | 当前证据 | 扩族成本 |
|---|---|---|
| Schema | `src/schema/set_screw_shaft_collar.py` 固定 `FAMILY_ID`、六字段、目录和规则 | 高：字段、单位、目录、规则都在模块级常量/函数中 |
| Schema→IR | `src/integration/schema_to_ir.py` 固定参数顺序、七节点图、`GN705.catalog_row` 和 `set_screw_shaft_collar.v0` | 高：第二族不能只注册一个新 builder，必须绕过固定 binding |
| IR 校验 | `src/cad_compilation/ir.py` 固定 `SCHEMA_VERSION`、参数表、公式和 canonical node contract | 高：IR 是单族图而非可注册 profile |
| Retrieval | `src/retrieval/config.py` 从首族 Schema 导入目录和版本；`baseline.py` 要求单一 `family_id` | 中高：需重写索引/查询分派和 per-family projector |
| Pool/Web | `src/retrieval/pool.py` 与 `ret005_pool_runner.py` 只允许单一参考族 | 中：生命周期可复用，数据和 query 需插件化 |
| Pipeline | `src/integration/pipeline.py` 直接导入首族 `validate_parameters` | 高：后端入口缺少 family registry/adapter |
| Demo | `src/demo/server.py` 文案和路由显示单族名称 | 低中：产品显示层需读取 manifest，而不是写死族名 |

这说明问题主要在**注册与适配边界**，不是 LLM 是否能再读更多样例。单纯把 prompt 写得更通用，不会消除上述依赖。

## 5. 目标架构建议：通用核心 + 零件族插件

### 5.1 通用核心固定什么

通用核心应固定以下生命周期和数据契约：

1. `RequestEnvelope`：输入文本、可选图像/参考样本 ID、请求版本和安全元数据；
2. `FamilyResolver`：根据用户选择或显式族 ID 产生候选族，不能从参考样本隐式越界；
3. `ExtractionContract`：真实 LLM 输出结构化意图、字段来源、缺失/冲突和决策，不携带族的 CAD 代码；
4. `ReferenceContextAssembler`：只接受插件提供的安全展示字段和 query projector 结果，统一标记不可信参考；
5. `ConfirmationService`：pending 状态、revision/fingerprint、确认者、超时、重复确认和 run 隔离；
6. `ValidationPipeline`：按固定顺序执行 schema、规则、IR、编译、几何和 STEP readback；
7. `ExecutionBudget` / `AuditLedger`：模型、HTTP、重试、raw hash、artifact hash 和 scope/profile hash；
8. `ArtifactBoundary`：输出目录、路径 containment、跨 run 隔离和失败不发布旧产物。

这些部分应当与具体零件族无关，并继续服从 `FORMAL_EVALUATION_ALLOWED=False` 和现有授权边界。

### 5.2 每个零件族插件声明什么

建议形成版本化的 `FamilyPlugin` 契约：

```text
FamilyPlugin
  manifest() -> FamilyManifest
  aliases_and_units() -> AliasTable
  schema() -> ParameterSchema
  rules() -> RuleSet
  to_ir(normalized_parameters) -> TypedIRDocument
  builder(ir_document, runtime) -> CadArtifact
  validators() -> GeometryAndStepValidators
  retrieval_projector(parameters, intent) -> RetrievalQuery
  safe_reference_fields(record) -> ReferenceDisplay
```

`FamilyManifest` 至少包括 `family_id`、schema/IR/builder 版本、来源 commit、许可证范围、参数目录或范围、支持的 feature profile、validator profile 和 hash。插件不得读取 evaluator labels、raw 正文或不属于它的 artifact。

首族的当前代码可以先作为 `SetScrewShaftCollarPlugin` 实现上述契约；第二族只需新增另一个插件并通过 contract tests，而不是修改通用 runner 的每个分支。

### 5.3 IR 不应追求“所有族一张固定图”

AIDL 的经验说明层次和约束可以跨任务复用，但当前首族七节点图不能直接推广为所有机械零件的统一节点集合。建议采用两层 IR：

- **Core IR**：版本化的实体、结构、参数引用、单位、约束、依赖、来源和输出接口；
- **Family IR profile**：族专属 feature/node、公式、catalog lookup、拓扑引用和 builder binding。

通用校验器检查 Core IR 的类型、引用、依赖、来源和安全边界；族 profile 校验具体节点、公式和参数。这样既保留当前确定性编译，又避免第二族修改核心 IR schema。

### 5.4 检索如何跨族

检索索引不应再要求整个索引只有一个 `family_id`。建议索引记录携带族 manifest hash，查询流程为：

```text
用户选择/解析族
  -> 该族 plugin.retrieval_projector(intent)
  -> family_id + query_schema_version
  -> 族内候选过滤与距离策略
  -> 安全字段组装
```

跨族混合检索只有在明确设计了统一特征空间后才允许；否则必须先按族隔离。产品模式可保留 RET-005 的“用户选参考池，池内排序”；实验模式继续冻结池、策略和 top-k。

## 6. 可以复用什么，不能直接复用什么

| 来源 | 可复用 | 不应直接复用 |
|---|---|---|
| AIDL | 语义命名、层次结构、约束作用域、solver adapter 边界 | 2D 类型系统、SolveSpace 绑定、未核对许可证的仓库代码 |
| Seek-CAD | 检索上下文、显式程序/特征表示、有限反馈循环 | 把 SSR/CapType 当作所有零件族的唯一 IR；把论文指标当工程成功率 |
| FutureCAD | B-Rep grounding 作为运行时模块、查询与实体选择分离 | 直接依赖其内核遍历、标签和训练权重；将 grounding 当参数 Schema |
| Text-to-CadQuery | CadQuery 作为可执行后端、程序执行/渲染评估 | 无沙箱的任意 Python 生成；未核对许可证的数据/代码直接合入 |
| CAD-Coder | 几何执行奖励、执行失败证据、代码基线评测 | 未验证的 GRPO 训练方案和 CoT 作为安全接口 |
| Text2CAD/DeepCAD/SkexGen/CAD-Llama | 操作序列、层次表示、数据切分和 benchmark 设计 | 训练模型直接替代 Schema/规则/确认/审计主干 |
| CAD-MLLM | 输入适配器的多模态统一思想 | 450K 级数据和模型耦合的整体迁移 |

## 7. 最小架构探针，而不是立即重构

研究结论之后，建议单独建立 `ARCH-002-MULTI-FAMILY-CONTRACT-PROBE`，只做以下可判别探针：

1. 把当前首族包装成 `FamilyPlugin`，不改变现有 Schema、IR、builder 和结果字节；
2. 用一个极小的第二族 fake plugin，只实现字段解析、规则拒绝和一个 fake builder，不接真实模型、不生成正式 batch；
3. 对两个插件运行相同的通用 lifecycle contract tests：族选择、reference context 隔离、用户参数优先、确认前 CAD=0、失败不发布 artifact、路径 containment、scope/profile hash；
4. 证明通用 runner 不再导入 `schema.set_screw_shaft_collar`，而由 registry 解析插件；
5. 量化“新增第二族改动面”：新增插件文件和 manifest 的数量、通用核心改动文件数、需要重新冻结的接口数；
6. 只有探针通过后，才决定是否把当前 `schema_to_ir`/`pipeline` 做渐进式迁移。

探针的成功标准不是第二族功能完整，而是：首族行为和 STEP 哈希不变；通用核心没有新增族名分支；第二族只需实现插件契约；失败路径和审计路径与首族一致。

## 8. 不能从本轮研究推出的结论

- 没有证据证明 AIDL、Seek-CAD 或 FutureCAD 可以在当前 BenchCAD/CadQuery 环境直接运行。
- 没有证据证明任一论文在多个机械零件族上实现了低成本插件式扩展。
- 没有测量当前项目重构后的性能、成功率、延迟、成本或真实模型收益。
- 没有完成外部仓库逐文件许可证和第三方数据条款审计；公开仓库的 `NOASSERTION` 或缺少 license 字段不能视为可自由合并。
- 论文中的几何距离、编译率、Novel、F1 或 reward 不能直接转换为本项目的参数正确率、CAD/STEP 成功率或制造可行性。
- 不能因为引入一个更通用的 IR 就宣称开放域 CAD 泛化；族插件仍包含工程规则和 builder。

## 9. 给导师讨论的决策选项

### 选项 A：采用插件化渐进重构（推荐）

保留当前确定性主干和审计边界，先做 ARCH-002 探针，再把首族包到插件契约。优点是风险和迁移成本可控，能直接回答“扩第二族是否还要改架构”。缺点是短期仍有两套兼容层。

### 选项 B：引入 AIDL/solver 思想作为新 IR 实验

只在独立实验中测试层次结构、语义命名和约束求解，不改变当前首族生产链。优点是研究价值高；缺点是 2D AIDL 与当前 3D 机械零件和 STEP 要求有明显距离，不能短期替换主线。

### 选项 C：改成 Text-to-CadQuery/CAD-Coder 式自由代码生成

不建议作为当前架构升级。它可以很快展示多形体，但会把 Schema、规则、权限、失败证据和确定性验证问题重新暴露出来，并且公开数据/代码许可需要单独核对。

## 10. 参考资料与复核入口

### 论文

- Jones et al., *A Solver-Aided Hierarchical Language for LLM-Driven CAD Design*, arXiv:2502.09819，Computer Graphics Forum 2025。<https://arxiv.org/abs/2502.09819>
- Li et al., *Seek-CAD: A Self-refined Generative Modeling for 3D Parametric CAD Using Local Inference via DeepSeek*, arXiv:2505.17702。<https://arxiv.org/abs/2505.17702>
- *Towards High-Fidelity CAD Generation via LLM-Driven Program Generation and Text-Based B-Rep Primitive Grounding*, arXiv:2603.11831。<https://arxiv.org/abs/2603.11831>
- Khan et al., *Text2CAD: Generating Sequential CAD Models from Beginner-to-Expert Level Text Prompts*, arXiv:2409.17106 / NeurIPS 2024。<https://arxiv.org/abs/2409.17106>
- Xie et al., *Text-to-CadQuery: A New Paradigm for CAD Generation with Scalable Large Model Capabilities*, arXiv:2505.06507。<https://arxiv.org/abs/2505.06507>
- Guan et al., *CAD-Coder: Text-to-CAD Generation with Chain-of-Thought and Geometric Reward*, arXiv:2505.19713。<https://arxiv.org/abs/2505.19713>
- Xu et al., *CAD-MLLM: Unifying Multimodality-Conditioned CAD Generation With MLLM*, arXiv:2411.04954。<https://arxiv.org/abs/2411.04954>
- Li et al., *CAD-Llama: Leveraging Large Language Models for Computer-Aided Design Parametric 3D Model Generation*, arXiv:2505.04481。<https://arxiv.org/abs/2505.04481>
- Wu et al., *DeepCAD: A Deep Generative Network for Computer-Aided Design Models*, ICCV 2021 / arXiv:2105.09492。<https://arxiv.org/abs/2105.09492>
- Pang et al., *GOPR-CAD: Graph-of-Operations Progressive Reasoning for CAD Generation*, arXiv:2611.11470。<https://arxiv.org/abs/2611.11470>
- Rafi et al., *CRAFT: Corrective and Robust Multi-Agent Framework for Text-to-Parametric CAD*, arXiv:2611.00076。<https://arxiv.org/abs/2611.00076>
- Cui et al., *PhyCAD: Physics-Aware Text-to-CAD Generation via Hierarchical Reinforcement Learning*, arXiv:2611.09401。<https://arxiv.org/abs/2611.09401>
- *Intent2CAD: How Semantic-Parametric Supervision Shapes Text-to-CAD Generation*, arXiv:2611.03449。<https://arxiv.org/abs/2611.03449>
- *CAD-WAM: Anticipating Geometry for Text-to-CAD Generation*, arXiv:2610.39306。<https://arxiv.org/abs/2610.39306>
- *Done Is Not Correct: Measuring Silent Failures and Self-Verification Calibration When LLM Agents Take CAD Actions*, arXiv:2611.10063。<https://arxiv.org/abs/2611.10063>
- *Parametric CAD Bench v3: Evaluating Agentic Parametric CAD Authoring from Text and Engineering Drawings*, arXiv:2611.02659。<https://arxiv.org/abs/2611.02659>
- *Composable CAD: Sketch-to-CAD Program Synthesis in Parts*, arXiv:2611.01165。<https://arxiv.org/abs/2611.01165>
- *Artificial Intelligence for Engineering-Grade Parametric CAD: A Critical Review of Representations, Large Language Models, and Agentic Design Systems*, Machines 2026。<https://doi.org/10.3390/machines14101206>
- *KDH-CAD: Knowledge–data hybrid CAD learning under data scarcity—A case study on part classification*, Computer-Aided Design 2026。<https://doi.org/10.1016/j.cad.2026.104158>

### 代码和数据入口

- AIDL：<https://github.com/deGravity/aidl>。仓库 README 描述高层 DSL、低层 SolveSpace wrapper 和 OpenCascade 输出；GitHub API 当前未返回明确 license。
- Text-to-CadQuery：<https://github.com/Text-to-CadQuery/Text-to-CadQuery>。README 显示训练、推理、CadQuery 执行、Blender 渲染和 Gemini 评测目录；GitHub API 当前未返回明确 license。
- Text2CAD：<https://github.com/SadilKhan/Text2CAD>。GitHub API license 为 `Other/NOASSERTION`。
- DeepCAD：<https://github.com/rundiwu/DeepCAD>。GitHub API license 为 MIT；代码是操作序列生成研究实现，不是多族服务框架。
- FutureCAD：<https://github.com/JohanStackk/FutureCAD>。项目内阅读报告已记录其代码、数据和模型入口，但复用前仍需分别审计代码、数据、依赖和生成资产条款。
- GOPR-CAD：<https://github.com/pangyt233/GOPR-CAD>。MIT；源码核对到 `oplib/ops`、`oplib/relations`、`agent/build_worker.py` 和 benchmark checks。研究原型，不应未经探针直接替换当前主干。
- CRAFT：<https://github.com/idealab-isu/CRAFT>。MIT；`pipeline/core`、`pipeline/kb`、OpenSCAD compiler 和多层恢复均在 README/公开布局中说明。
- Scriber：<https://github.com/usman7384/scriber>。Apache-2.0；README 描述 typed design IR、build123d compiler、隔离 worker、requirements checks 和版本化交付。尚未证明其 family registry/跨族插件契约。
- Mechanical Engineering Skills：<https://github.com/BaratiLab/mechanical-engineering-skills>。MIT；skill 目录包含 `cadsmith-text-to-cad`、`parametric-part-cad` 和 verification procedures，适合作为 domain-pack 组织参考。
- werk：<https://github.com/aaddrick/werk>。Apache-2.0；以 domain packs、独立 venv、UNMEASURED 检查和 `COVER.md` 验证缺口为核心，明确标注 proof-of-concept 和 NOT FOR CONSTRUCTION。
- OpenSkyfall：<https://github.com/intgral-ai/open-skyfall>。MIT；技能驱动的装配/STEP 原型，README 明确区分 bounded native example 与尚未交付的 arbitrary reconstruction。
- Text-to-CAD（dantinha）：<https://github.com/dantinha/text-to-cad>。MIT；Zod CSG IR、Manifold worker 和确定性 STL/SCAD 导出，适合前端/浏览器 IR 参考，不是当前 STEP/CadQuery 替代。

## 11. 2026-11-19 追加检索：近期论文与 GitHub 架构核对

本节是对首版报告的增补，检索截止到 2026-11-19。论文入口使用 arXiv、OpenAlex/Crossref 可解析的 DOI/预印本元数据；实现判断使用 GitHub 官方仓库的 README、公开源码路径、仓库元数据和许可证字段。没有下载权重、运行外部仓库或把其 benchmark 数字当作本项目结果。GitHub 的“最近更新”不等于成熟度，尤其要区分研究代码、工程原型和可作为依赖的库。

### 11.1 最相关的近期论文

| 工作 | 时间 | 架构证据 | 对跨零件族的实际含义 |
|---|---:|---|---|
| GOPR-CAD | 2026-11-08 | LLM 只选择封装操作，逐步构建 operation graph；确定性 compiler 执行；MHCAD 使用 STEP/B-rep 结构检查 | 通用性来自 operation/relation library。新增族若能映射已有 operation，成本较低；超出词汇仍需新增 operation、spec、kernel 和检查器 |
| CRAFT | 2026-10-16 | JSON CAD plan、symbolic expressions、NopSCADlib retrieval、OpenSCAD compiler、渲染/组件验证/分层恢复 | plan/lifecycle 可复用，但知识库、primitive/operation 集合和验证规则仍绑定后端与数据源 |
| Mechanical Engineering Skills | 2026-11-03 | agent skill = instructions + executable tools + verification procedures；包含 CAD 生成、FreeCAD 查询和参数化零件技能 | 证明“通用 agent + 可安装领域技能 + 验证器”是近期可行组织方式，但 skill 本身不是严格的跨族 schema/IR 契约 |
| Intent2CAD | 2026-11-02 | primitive、semantic、semantic-parametric 三种表示；semantic/parametric lifting；执行与几何检查 | 表示层可分层，但公开材料更接近数据/训练方法，没有运行时 plugin registry 或审计生命周期 |
| CAD-WAM | 2026-10-29 | geometry-conditioned action 与 next-state prediction，CAD kernel 执行后反馈下一步 | 强调“动作选择”和“执行状态”分离；没有证据表明新增族可只注册配置 |
| PhyCAD | 2026-11-06 | CadQuery 程序、几何检查和 CAE verifier 的分层奖励 | 说明 verifier 可按层扩展；物理约束属于后续 validator profile，不应提前塞入通用 IR |
| Done Is Not Correct | 2026-11-06 | B-rep machine-checkable facts；measure-then-claim 将 silent failure 从论文协议中的 14.1% 降到 3.2% | 强化当前项目“独立事实检查 + 完成声明契约”的设计；可迁移的是验证协议，不是其任务数据 |
| CADFather / CADForge | 2026-10-06 | 多工具候选程序、执行反馈、参数优化或视觉 review agent | 多候选和工具路由可复用；仍未提供族级契约，且重建任务与文本参数化设计不同 |
| MillBill | 2026-11-17 | 将加工决策与几何执行/仿真反馈分离，设置可达性与材料去除检查 | 是“决策层—确定性执行—独立验证”在制造任务中的最新旁证，不是 Text-to-CAD 零件族框架 |

其中，GOPR-CAD 的论文摘要给出 300 条 Machinery's Handbook 机械需求和 82.7% Structural Yield；这些是论文自己的 MHCAD 协议结果，不能等同于本项目的抽取正确率、CAD 成功率或多族扩展效率。`Mechanical Engineering Skills` 的三十余个 skill 和 `werk` 等工程原型说明技能/领域包方向正在形成，但它们也公开记录了需要人工审查、未测量检查和许可证/环境边界。

### 11.2 GitHub 源码结构给出的直接证据

**GOPR-CAD（MIT，仓库 2026-11-15 更新）**是目前论文与代码都最接近本项目主链的候选。其 `src/gopr/oplib/ops/<operation>/spec.yaml + kernel.py` 和 `relations/<relation>/spec.yaml + rule.py` 形成机器可读操作/关系目录；`src/gopr/oplib/spec.py` 负责 schema、参数、端口、派生值和关系声明的加载与校验；`src/gopr/agent/build_worker.py` 在隔离子进程中执行 native CAD，并要求结构化 report、roundtrip receipt 和 STEP hash。这个边界比“LLM 直接写 CadQuery”更适合工程化。

但源码也直接回答了扩族成本问题：新增能力不是新增一个 `family_id` 配置，而是通常要新增或修改 operation/relationship specification、kernel、ports/graph 约束和 benchmark checks。它更像**通用操作库 + 可组合图**，不是**零件族插件免开发**。对本项目的可取部分是把当前 `schema_to_ir` 的固定七节点逐步拆成通用 Core IR 节点与族 profile，而不是照搬其 kernel 或 benchmark。

**Scriber（Apache-2.0，2026-11-15 更新）**的公开 README 描述了另一条很接近当前原型的工程实现：请求中的数字变成可测量 requirements，模型输出 typed design IR，确定性 compiler 生成 build123d，独立 worker 构造并检查实体，失败 findings 回送修复，最后保存 STEP/STL/GLB、参数和版本。它展示了“requirements → typed IR → compiler → sandboxed kernel → checks → repair”的通用生命周期，也支持齿轮、支架、安装板等多个形态。

Scriber 的公开材料没有证明存在零件族 registry、独立族 schema 版本和跨族检索契约；其 feature 集合、检查器和 build123d compiler 仍是项目代码的一部分。因此它是当前最值得拿来做架构对照的开源工程原型，但不能直接声称已经解决本项目的多族扩展问题。

**CRAFT（MIT）**的仓库布局把 `pipeline/core`、`pipeline/kb`、`experiments` 和 OpenSCAD 编译/验证分开。README 明确写出五种 NopSCADlib 检索策略、JSON schema、symbolic expression、六视图反馈和五层恢复；其跨数据集评估包含 ABC 与 Slice-100K。它证明“知识库、计划 IR、编译、反馈、验证”可以被组织成可复用流水线，但 `NopSCADlib` 与 OpenSCAD 是强后端绑定，不能直接代替当前 CadQuery/STEP 主干。

**Mechanical Engineering Skills（MIT）**以及近期的 **Scriber/OpenSkyfall/werk** 等仓库进一步显示，工程系统开始把 CAD 能力包装成 skill/domain pack：技能负责入口、工具和检查，通用 agent 负责路由、状态和审计。`werk` 的 architecture 文档明确把 domain pack 放在独立 venv，检查无法测量时报告 `UNMEASURED`，并用 manifest、hash 和 verification gaps 输出交付边界；OpenSkyfall 则明确承认某些族只有 bounded path，任意重建尚未交付。它们对本项目的直接启发是把 `FamilyPlugin` 放在领域包边界，而不是把族名散落到通用 runner。

**许可证和成熟度结论：**GOPR-CAD、CRAFT、Scriber、Mechanical Engineering Skills、OpenSkyfall 的仓库元数据分别显示 MIT/Apache-2.0 等公开许可，但这不等于其数据、模型、第三方依赖或全部资产均可合入。LLM4CAD-DSL 和 Intent2CAD 当前 GitHub 元数据显示无明确 SPDX license/`NOASSERTION`，只能作为论文/表示参考，不能直接作为生产依赖。多数仓库在 2026-11 才创建或更新，star、issue 和长期维护证据不足，必须把“可读源码”与“可承担生产依赖”分开。

### 11.3 国内与国际检索的结果

截至 2026-11-19，OpenAlex、Crossref 和 arXiv 的近两个月检索能找到较多国际/跨国团队成果：GOPR-CAD、CRAFT、PhyCAD、Intent2CAD、CAD-WAM、CADFather、CADForge、Parametric CAD Bench v3、IndustrialCAD-1400、CIT-CAD、Composable CAD、UniFuse-CAD、Done Is Not Correct 等。国内团队或国内合作作者的工作也出现在这批预印本和 CAD 会议/期刊入口中，例如 PhyCAD、GOPR-CAD、Intent2CAD 等；但公开页面对作者机构、仓库许可证和可复用服务接口的披露并不一致。

检索到的国内期刊/会议入口还包括 `Artificial Intelligence for Engineering-Grade Parametric CAD`（Machines，2026-10-16）、`KDH-CAD: Knowledge–data hybrid CAD learning under data scarcity`（Computer-Aided Design，2026-09-15）、`Natural-language control of parametric road design`（2026-09-28）和 `Design and implementation of an industrial software cloud platform integrating knowledge graphs and large language models`（2026-11-01）。这些工作说明知识、参数化和工程验证的结合正在扩展到工业设计场景，但当前公开摘要不足以证明它们提供了可直接安装的多零件族 CAD agent 架构；其中道路设计和工业云平台也不应与机械零件 Text-to-CAD 直接混为同一任务。

因此，国内外文献的共同趋势不是“一个万能零件族模型”，而是将通用 agent/表示/编译/验证骨架与领域知识、操作库、规则和工具包组合。族级工作仍然存在，但更应该收缩为可注册资产，而不是重复实现生命周期。

### 11.4 更新后的判断：扩族成本应如何控制

对导师问题的直接回答是：**成熟路线通常仍需要零件族或领域特有的定制，但不应再定制整套架构。**

可以把扩族工作分为三档：

1. **已有 operation vocabulary 可表达的族：**新增 manifest、参数别名/单位、catalog/规则、IR profile、builder binding 和 validators；通用 LLM 调度、确认、审计、编译 worker、artifact boundary 可以复用。这是 GOPR-CAD/Scriber 式路线能够降低成本的部分。
2. **需要新 feature 但仍属于同一 CAD kernel 的族：**除上述资产外，新增 typed operation/relation、kernel adapter 和结构检查；这是不可避免的工程定制，但应通过 registry 和 contract tests 局部化。
3. **需要新内核、拓扑推理或物理约束的族：**新增后端/grounding/CAE validator profile，不能靠 prompt 或 retrieval 解决。必须独立评估，不应和普通族扩展混成“配置项”。

所以“每族都改架构”是当前原型的缺陷，而“零件族完全不需要定制”不是近期论文和开源项目支持的事实。更高效的目标是把每族改动压缩到一组版本化 `FamilyPlugin`/domain-pack 文件，并用量化探针验证：新增第二族时通用核心改动文件为 0 或仅限 registry/adapter，族特有改动集中在插件目录，现有首族 STEP 字节和审计行为不变。

### 11.5 对当前项目的修订建议

首版建议保留，但优先级调整如下：

- **第一参考：Scriber + GOPR-CAD 的组合。**用 Scriber 对照 typed design IR、requirements-as-checks、确定性 compiler 和隔离 worker；用 GOPR 对照 operation/relation spec、graph ports、topological provenance 和结构检查。两者都只借鉴边界，不直接引入代码。
- **第二参考：CRAFT 与 Mechanical Engineering Skills。**前者用于 retrieval/knowledge base 与分层恢复的边界，后者用于 skill/domain-pack 的安装和验证接口。
- **当前不引入：**自由 Python/CadQuery 生成、OpenSCAD 后端替换、CAE/物理奖励、图片精确尺寸识别和动态 B-rep grounding。它们会扩大变量，不能回答“第二族是否低成本”。
- **下一步探针：**建立 `ARCH-002-MULTI-FAMILY-CONTRACT-PROBE`；首族只做 adapter 包装，第二族只做 fake plugin，量化通用核心修改面、插件文件数、重新冻结的 hash/接口数量和生命周期 contract tests。

本次追加检索没有改变当前正式范围、没有新增 ADR，也没有修改 `src/`、formal gate、历史 batch 或未跟踪技术方案文件。

## 12. 当前建议

在用户和导师确认方向前，不新增 ADR，不改 `src/`。下一步应先审阅本报告和 ARCH-002 探针范围；若接受“插件契约优先、保留现有确定性主干”的方向，再建立新的架构决策记录和独立工作单元。
