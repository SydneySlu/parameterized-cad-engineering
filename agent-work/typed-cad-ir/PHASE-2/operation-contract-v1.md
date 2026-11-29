# 共享操作契约 v1

状态为候选冻结，随阶段 2 候选提交等待独立只读复核。闸门 1 技术止损后采用本地注册表。外部规格的映射探针、固定版本及许可证据见 [GOPR 兼容性报告](gopr-compatibility.md)。

## 图和操作

公共入口位于 `src/cadv2/`。`Graph.version` 固定为 `cadv2.operation-graph.v1`。图的 `family_id` 是调用方标识，共享执行器按操作版本分派。`nodes` 可按任意顺序输入，类型化输入端口组成 DAG，确定性拓扑排序以图节点和注册表端口的声明顺序为准。`result` 显式引用 solid 输出。`provenance` 记录不参与执行的来源引用。语义特征以稳定名称、作用域和类型化端口定义，特征名可用点号表示层级。

[JSON Schema](operation-graph-v1.schema.json) 检查记录结构，`parse_graph()` 在结构检查后运行和 Python 图相同的语义检查。引用 `Ref(node_id, "result")` 的 port type 由注册表确定。需要坐标时使用注册平面、旋转轴、旋转中心及平移量。注册表在 `src/cadv2/registry.py`，执行实现位于 `src/cadv2/backend.py`。

| 操作版本 | 输入端口 → 输出类型 | 参数 |
|---|---|---|
| `profile.polygon.v1` | 空 → profile | 以 mm 为单位的二维顶点列表，按顺序闭合。平面为 XY、XZ 或 YZ，默认 XY。 |
| `profile.circle.v1` | 空 → profile | 正半径 mm，使用同一平面约定。 |
| `solid.extrude.v1` | profile → solid | 有符号非零拉伸距离 mm，沿截面局部法向执行。 |
| `solid.revolve.v1` | profile → solid | 截面局部二维轴起止端 mm，默认 `(0,0) → (0,1)`。扫掠角在 `(0,360]` deg，默认 360。 |
| `shape.transform.v1` | solid → solid | 依次绕指定中心和轴方向旋转，再平移。中心与平移向量为 mm，角度为 deg，轴为无量纲非零方向。缺省为恒等变换。 |
| `boolean.cut.v1` | base solid、tool solid → solid | 使用 CadQuery 的布尔差及默认清理。 |

图中参数为带显式单位的有限值。来源单位统一和族规则在知识包内完成。v1 接受 `mm`、`deg`、`1`，几何数据按操作定义解析。禁止注入表达式代码、未登记操作、错误单位、无类型引用、环依赖、稳定命名之外的面边序号选择。阶段 2 仅提供列出的参数和端口，后续扩展须版本化并补验证。

## Requirement Binding

需求事实由调用方独立提供，记录 `id`、`source_ref`、`expected`、`unit`、`tolerance`、`check_id`。候选操作参数的值和事实预期允许不同，由 B 层独立判定。绑定唯一事实表记录 `requirement_id`、`node_id`、`target_ref`、`role`、`check_id`、`mutability`。目标可以是 `parameter:<name>`、`port:result` 或 `feature:<name>`，`check_id` 须与需求事实匹配。每项已列需求至少有一条 `realizes` 绑定，可追加 `supports` 绑定。校验派生 `by_requirement`、`by_node` 与直接 `dependencies`。缺项、悬空、重复、检查 ID 不同和角色错误均拒绝。

每条绑定的 `node_id` 必须指向 `Graph.result` 节点自身或其传递依赖。节点引用存在后，先校验可达性，再校验目标、角色与可变性。不可达绑定统一在构造前以 `UNREACHABLE_BINDING` 拒绝，禁止进入 `by_requirement`、`by_node` 或任何其他绑定索引。可达的 `supports` 绑定须为 `locked`。

允许写入的范围由每条需求的 `realizes + editable` 参数绑定决定。跨需求权限采用 deny-overrides：若同一 `(node_id, target_ref)` 在任一有效需求中为 `locked`，则另一个需求中的 `editable` 不能通过补丁写入，返回 `PATCH_LOCKED_TARGET`。`apply_patch()` 接收审核通过的需求 ID 和 `(node_id, parameter)` 到新 Quantity 的映射，返回经重新校验的新图。其余字段、索引和节点保持锁定。调用方从依赖 DAG 定位受影响的闭包并重建，修后复查失败项以及所有原通过项。v1 提供确定性边界和验证入口，修复建议仍由后续阶段提供。

## 执行和验证

`execute()` 先完成图和绑定校验，随后调用固定 CadQuery/OCP。它记录执行顺序，对原生形体做两次构造和摘要精确比较，导出临时 STEP，回读后按 `CAD-006.geometry-comparison.v1` 检查，成功后才发布由 SHA-256 命名的 STEP。返回原生形体、原生与回读摘要、两项几何比较及图／STEP 哈希。合同错误、内核构造错误、原生几何失败与 STEP 阶段失败分别标识。测试或实验调用方须为每个 run 提供隔离目录。

B 检查记录至少包含需求 ID、预期与实测、方法及版本、容差、判定、关联操作节点和依赖。C 检查额外记录输入变形、两端实测与预期变化／保持关系。两种检查读取实际几何和冻结真值，引用图中的绑定用于定位。STEP 哈希只用于追溯，几何等价执行冻结比较策略。

旧版几何摘要/比较函数通过只读接口复用。兼容回归另行执行原冻结链路。两轨只在对照测试和轴环包的输入规则适配点相遇。
