# 首轮支持范围与实验基线冻结单

- 状态为 `accepted`（阶段 1，2026-11-29）。
- 唯一盘点基线为 `303709223d75cb3546ebd0dd7c109bb94aa10eb8`。
- 固定环境为 macOS arm64、Python 3.11.18、CadQuery 2.3.0、OCP/cadquery-ocp 7.9.3.0、jsonschema 4.26.0、NumPy 1.26.4。
- BenchCAD 2.0 固定来源为 [benchcad-2](https://github.com/BenchCAD-org/benchcad-2) 的提交 `035f467142888edfd0bd7cd73906f9b155c8f43c`。本机 raw 快照位于 `work/benchcad-source/benchcad-2-035f467-raw/`。下文的 `framework/` 与 `designs/` 路径以该快照为根。

本冻结单确定阶段 2 开工前的能力边界、候选池和实验统计口径。最终 5–6 族名单由负责人在阶段 2 核查后冻结。具体样本量 `N`、模型版本和真实请求预算在对应实验启动单中另行确定。

## 1. 基线证据

### 参数化表示

- 入口为 `src/schema/set_screw_shaft_collar.py::validate_parameters()`、`resolve_parameters()`。
- 单位归一化、目录派生、目录耦合、第二螺钉边界和显式参数冲突均有固定测试。
- `tests/schema/test_set_screw_shaft_collar.py` 覆盖 15 个目录行及缺失、冲突、边界和非法输入。
- `src/integration/schema_to_ir.py::build_ir_from_schema_payload()` 保留来源和单位信息，将通过 Schema 的参数映射为 IR。
- 结论：**首轮纳入**。首族规则冻结为兼容回归基线，不在阶段 1 扩写。

### Typed CAD IR / 操作图

- `src/cad_compilation/ir.py::validate_document()` 校验 JSON Schema、节点顺序、依赖、表达式和冻结输入绑定。
- `src/cad_compilation/compiler.py::compile_ir()` 只执行白名单节点和声明式表达式，完成实体检查、STEP 导出和 STEP 回读。
- `tests/cad_compilation/test_compiler.py` 覆盖合法目录、硬边界、冻结绑定篡改、构造失败、导出失败和回读失败。
- 结论：**首轮纳入**。阶段 2 起在共享契约中增加需求绑定字段，旧轴环 IR 保持兼容基线。

### 受控 CadQuery 脚本

- 固定快照的 `framework/bench2/derive.py::derive_program()` 可从已审核族构造器派生脚本。
- `framework/bench2/execute.py::execute_cq_to_step()` 在子进程、超时和 OCP 兼容补丁下导出 STEP。
- 固定环境运行 `framework/bench2/anchor.py::measure_family()`，从轴环目录构造器派生脚本并导出、回读 STEP。孔径 20 mm 的目录样本得到单实体、`32 × 32 × 14 mm` 包围盒、`6712.645 mm³` 体积。
- 阶段 2–5 聚焦参数化表示与 Typed 操作图，覆盖共享契约、扩族验证、A/B/C 三层检查和离线有界局部修复。受控脚本限固定来源、已审核脚本。
- 阶段 6 为实验四保留扩展接口。统筹 Agent D 可在阶段 6 前置补齐最小权限隔离沙箱，用于受控执行强模型直出的 CadQuery Python 脚本。直出脚本主要支持 A/B 层实体和几何实测。C 层参数变形与节点级有界局部修复继续依托参数化表示或 Typed 操作图。
- 结论：**阶段 2–5 限量纳入，阶段 6 按独立启动单决定是否启用沙箱**。沙箱未实现前不得把任意脚本写成已支持能力。

### 外部静态 STEP 文件

- `src/cad_compilation/compiler.py` 的 `importStep()` 路径用于自产 IR→STEP 的回读比较。
- 固定 BenchCAD 快照的 `framework/bench2/anchor.py::measure()` 可以读取独立 STEP，测量实体数、包围盒、体积、面类型和圆柱面半径/轴向分组。用 RET-001 manifest 中的 `catalog-bore-020` 既有 STEP 实跑，SHA-256 匹配，实体数、包围盒和体积与上方脚本探针一致。缺失路径触发 `no such STEP file`。
- 当前没有足够证据支持外部静态 STEP 的通用孔位、语义孔数、通孔/盲孔和需求绑定自动验收，也没有参数历史可做 C 层变形。
- 结论：**自产 STEP 回读首轮纳入；外部静态 STEP 自动特征提取与测量延后至次轮**。测量探针作为阶段 2 研究参考，不代表外部 STEP 产品入口已经完成。

## 2. 族选择标准与候选池

选族标准为来源、目录或参数真值可追溯，构造器和检查入口可复现，许可边界可审计，至少有一项可独立测量的结构差异，具备合法/冲突边界，并能在单实体或明确单件切片上运行 A/B/C 检查。BenchCAD 的 `MERGED` 不等于 `release-qualified`，生成 STEP 和第三方引用材料继续保持 `license_scope_uncertain`。

本机 `SNAPSHOT-MANIFEST.json` 列出 217/217 个上游 tree blobs。`designs/` 下共有 13 个族目录，每个目录的 `family.json`、`part.py`、`spec.py` 均与清单 SHA-256 一致。阶段 2 将对候选逐项核查可用性和许可。轴环 `set_screw_shaft_collar` 已冻结为旧版历史基线和阶段 2 的新架构等价性探针。其余 12 个目录中，以下 8 个组成阶段 2 核查候选池。

| 候选族 | 首轮角色 | 主要差异或风险 |
|---|---|---|
| `slotted_din_rail` / family_id `slotted_din_rail_th35_7_5` | 首轮验证候选 | 折返截面、重复槽阵列；目录名和 family ID 必须分开保存 |
| `clevis_fork_head` | 首轮验证候选 | 叉口、横向销孔、台阶和圆角 |
| `speaker_pole_mount_socket` | 首轮验证候选 | 封底杯形、四孔法兰和节圆；供应商来源需复核 |
| `minifix_cam_housing` | 备选 | 非对称凹槽和驱动特征 |
| `stop_bar_tailpiece` | 备选 | 曲面截面和孔位间距 |
| `metric_plastic_cable_gland` | 备选 | 六角、圆柱和近似螺纹 |
| `single_row_deep_groove_ball_bearing` | 备选 | 多体/沟槽结构，需核查单实体任务切片 |
| `t_handle_ball_lock_pin` | 备选 | 构造器返回装配，需核查单件切片 |

轴环以外另有 4 个目录未纳入候选池，分别为 `gn866_pneumatic_power_clamp`、`single_friction_bearing_universal_joint`、`straub_grip_axial_restraint_pipe_coupling` 和 `three_jaw_scroll_chuck`。8 个入池候选的实验资格待阶段 2 审定。

阶段 2 必须逐族核查源文件、构造结果、单实体适用性、可测需求和许可证。若 8 个候选经核查后合规单实体不足 4–5 个，允许按同等选族标准从多体/装配族中切出明确的单件切片，或经负责人批准补充 1–2 个典型单实体工业零件，例如多孔安装板或 L 型支架。最终基准池统一采用双轨方案 A：**1 个新架构轴环 + 4–5 个新族**。

## 3. 实验分母与防剔除规则

所有实验在启动单中冻结任务 ID、条件、适用性、预算、成功判据和评价真值。每个计划条件占一个逻辑运行名额。重试、修复轮次和参数变体不得覆盖原名额。失败、超时、阻断、预算耗尽、无法验证和因前置失败未执行的记录均保留在计划分母，逐例记录终态和原因。不得根据结果回溯删除困难样本、替换输入或改变分母。

| 实验 | 分母和判定口径 |
|---|---|
| 实验一：扩族工作量 | 每个新族 × 旧方式/新方式各占计划名额。需求覆盖率以冻结需求项为分母，旧轴环回归以固定用例为分母。未交付适配仍占分母，首次共享层重构工时单列。 |
| 实验二：A/B/C 三层验证 | 正确模型集和人工缺陷集使用同一计划样本。缺陷检出/漏检以预标注缺陷项为分母，误拒以正确模型为分母，可检查需求占全部冻结需求项。C 层另以预声明可变形样本/参数对为分母，无法验证单列。 |
| 实验三：整体重写/局部修复 | 每轮为故障池 × 修复方式的配对计划名额。修复率以原始缺陷项为分母，全量通过率以计划修复 run 为分母，回归退化率以原先正确需求项为分母。**无关步骤改动率**按组计算，分子为发现至少一次允许修改子图外改动的计划修复 run 数，分母为该组全部计划修复 run 数。两组使用同一预先标定的子图作为评分边界，并另报范围外被改动的锁定操作节点数 / 全部锁定操作节点数。超时、预算耗尽、无产物或无法判定的 run 保留在分母并单列数量。 |
| 实验四：强模型与升级复测 | 每个模型版本 × 任务集 × 直出/加检查/加检查与修复各占计划名额。请求失败、检查阻断、修复耗尽和未完成分别保留，不能从分母剔除。 |
| 实验五：检索消融 | 既有预置输入 × C0/C1 构成完整配对分母。模型、请求、确认和验收固定，仅切换参考上下文。抽取、需求、CAD 阻断、STEP 和耗时逐例记录，确认后 STEP 成功率另报并同时保留计划、合资格和确认计数。 |

## 4. 旧轴环基线与阶段 2 交接

- 旧轴环兼容基线包括固定 CAD venv 的 11 个模块回归、CAD handoff smoke、RET-001 15 个合法目录行、Schema/IR/实体有效性/STEP 回读及运行隔离证据。阶段 1 实跑回归 301 项，300 项通过。RET-005 超大参考池用例要求至少 6 个样本，当前只有 3 个冻结 `retrieval_source` 样本，该用例跳过。命令与结果见 [工作日志](WORKLOG.md)。
- 阶段 2 重接轴环时使用同一组冻结参数、旧 Schema/规则、原生几何摘要和 `CAD-006.geometry-comparison.v1` 作为等价性对照。
- 统筹 Agent A 在阶段 2 启动单中规划候选族资产、几何和许可核查、GOPR-CAD 最小兼容性探针、共享操作契约、轴环等价性探针与替补规则。负责人确认启动单并通过中枢四条红线快检后开展这些工作。阶段 2 核查后由负责人冻结最终 5–6 族名单。

阶段 1 的范围和统计口径在本文件落库后冻结。阶段 2–7 的具体方案仍须各自启动单、负责人确认和独立只读复核。
