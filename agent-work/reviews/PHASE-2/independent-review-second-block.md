# 阶段 2 二次独立只读复核回执

**总体结论：`BLOCK`。** 首轮三项缺陷均已修复，新增单测、只读仓库全量 CAD v2 测试及回归复跑通过。但边界探针仍发现一类可通过校验的悬空绑定：`supports + locked` 可以指向不参与 `Graph.result` 的节点。支持性绑定会因此记录一项实际没有支撑最终几何的证据，故暂不建议冻结共享契约 v1。其余结果符合进入初验的条件，修复并复验这一项后再决定是否转为 `PASS`。

复核锚点为候选 `03ca754b684a9740db6830a95ad72bfd0a3e5865`，基线 `eaf077aa2347a74034b063f625780a457de19efe`。HEAD 与候选一致，工作区干净。

## 10 个增量文件

`59ab3e2..03ca754` 的增量为 7 个修改、3 个新增；`git diff --check` 两个比较范围均通过。新增的 12 个阶段 2 Markdown 文件均未发现本机绝对路径。冻结路径零触碰。

- 修改：`agent-work/data/PHASE-2/family-decision-table.md`
- 新增：`agent-work/reviews/PHASE-2/approved-stage2-startup.md`
- 新增：`agent-work/reviews/PHASE-2/codex-four-red-lines-pass.md`
- 新增：`agent-work/reviews/PHASE-2/independent-review-first-block.md`
- 修改：`agent-work/reviews/PHASE-2/pre-review-handoff.md`
- 修改：`agent-work/typed-cad-ir/PHASE-2/operation-contract-v1.md`
- 修改：`src/cadv2/backend.py`
- 修改：`src/cadv2/validate.py`
- 修改：`tests/cadv2/test_contract.py`
- 修改：`tests/cadv2/test_cross_topology.py`

## 五项定向复核

| 项目 | 判定 | 独立核验结果 |
|---|---|---|
| **1. 变更边界与路径卫生** | **通过** | 增量恰为上述 10 个文件。全基线差异共 34 个文件，仍只包含指定的阶段 2 新增目录。Markdown 路径扫描和两次 `git diff --check` 均通过。启动单、四条红线 PASS 回执、首轮 BLOCK 回执均已归档。 |
| **2. 三项阻塞缺陷与对抗探针** | **部分通过，仍阻塞** | 死分支 `realizes + editable` 已在构造前以 `UNREACHABLE_BINDING` 拒绝。JSON 解析、`port:result` 和 `feature` 目标变体也拒绝。跨需求同字段 `locked`／`editable` 以及绑定顺序变化均以 `PATCH_LOCKED_TARGET` 拒绝；无关的授权补丁仍能通过。**剩余缺陷**：死分支 `supports + locked` 可通过校验并出现在 `by_requirement` 中。共享截面机制已改为不可变 `ProfileGeometry`，拉伸与回转都从截面值重建 Workplane，通用复用测试通过。 |
| **3. 只读仓库单测** | **通过** | 按原命令直接运行 `"$CAD_PY" -m unittest discover -s tests/cadv2 -v`，只读仓库下 **11/11** 通过，无软链变通，未写入 `work/stage2/`。 |
| **4. 归档与最终五族** | **通过** | 决策表已明确锁定新架构轴环及导轨、叉头、扬声器座、尾件四族。锁销 `shaft` 与轴承 `outer_ring` 为书面储备。电缆接头因约 0.906345 mm 长度偏差暂缓，Minifix 因第三方 SLDPRT 来源及授权未核实暂缓。决策表注明固定 MIT 源码仅用于本地科研实验，STEP 和第三方材料保持许可边界限制。三份要求的阶段 2 归档文件均存在。 |
| **5. 防回归抽检** | **通过** | GOPR 探针退出码 0，两套映射各 6/6 正反例通过。轴环双轨等价性退出码 0，目录 15/15、拒绝 8/8、变形 2/2、偏移定位 1/1、跨拓扑 1/1、B 层 620/620。旧轨 11 模块回归 301 项，300 通过、1 个既有跳过。 |

可达性逻辑目前仅约束 `realizes`，而规范允许每项需求追加 `supports`，所以孤立支持项仍会成为需求索引中的支持证据。

## 六项审计明细

| 审计项 | 结论与证据 |
|---|---|
| **1. 变更边界与路径卫生** | **通过。** 增量恰为上述 10 个文件。全基线差异共 34 个文件，仍只包含指定阶段 2 新增目录。新增 Markdown 未发现本机绝对路径，`git diff --check` 两个比较范围均通过。冻结路径零触碰。 |
| **2. 共享核心与 Requirement Binding** | **阻塞冻结。** 共享核心没有轴环字段、目录分支或族名；旧 Schema 的直接调用位于轴环包。块体实跑会经旧几何包初始化间接载入旧编译器和轴环 IR 模块，几何比较仍使用原策略。悬空引用、错误检查 ID、注入索引、跨需求补丁、非法参数值均被拒绝。但输出依赖链外的节点可以被标为 `realizes + editable`，将它从 10 改到 11 mm 会改变图哈希，输出高度和体积完全相同。同一字段同时绑定为 `locked` 与 `editable` 时，补丁也能写入，锁的作用域需明确。两个参与最终布尔差的拉伸节点共用一个截面时，第二个报 `No pending wires present`；改用两个等价截面节点后，单实体及 STEP 回读通过。此次剩余问题是死分支 `supports + locked` 可通过校验并进入 `by_requirement`。 |
| **3. RET-001 的 825 与 660** | **通过。** 两种模式均独立复跑，15 行、零失败，manifest SHA-256 一致。差额为 `15 × 11 = 165`，来自 Git 忽略区 STEP 存在性、字节数和哈希，以及验证 JSON 的存在性、哈希、编译状态、IR 绑定和几何摘要核对。660 模式仍检查受跟踪的 manifest、输入、IR、Schema、语义和 split。包装器只重定向最终报告写入。三份历史报告在基线与候选的 Git blob 逐一相同。 |
| **4. 闸门 1 与离线快照** | **技术止损通过，归档证据待补。** 六文件 SHA-256 和固定 Git blob 均通过，已读 MIT 正文。CadQuery、NumPy 版本不足，SciPy、PyYAML 缺失，OCP 满足要求。切换本地契约符合方向书闸门 1。两套离线路径各通过 3 正、3 拒绝。探针退出码只汇总本地契约，本次另逐条检查映射结果。同目录 `.tgz` 已截断，实际复跑使用六文件快照。仓库内未找到获批阶段 2 启动单或阶段开工前 venv 全量哈希，因而该启动单专属条款与历史环境逐字节状态无法追认。本轮没有写入 venv。 |
| **5. BenchCAD 八族与许可** | **通过本地候选筛选。** `audit-01`、`audit-02`、跟踪 JSON 和独立复跑均保留同一八族计划。首跑失败仍在，原始日志及 STEP 哈希吻合。独立复跑核对源快照 217/217、CLI 8/8、冲突前置拒绝 8/8、合法原生与回读有效单 solid／单 shell 16/16，定点几何 7/8 族通过。电缆接头两例尺寸失败和 Minifix 的许可待核均保留。 |
| **6. 独立复跑与 20° 偏移** | **指定样本通过。** 孔角由 B-rep 圆柱轴方向和面位置计算，之后才按失败需求反查绑定。原生与 STEP 回读均测得 **20.0°**，仅 `primary_angle` 失败，并定位 `primary-angle`。直接读取三份 STEP 得到基准、缺陷、修正分别为 **0°／20°／0°**。原运行和复核轮各 33 个等价性 STEP 的哈希均与各自记录一致。620 条 B 记录含 560 条几何观测与 60 条目录螺钉长度核对。 |

## 复跑摘要

| 复跑项 | 结果 |
|---|---|
| `unittest discover -s tests/cadv2 -v` | **11/11**，退出 0。 |
| 首轮对抗探针及新增边界探针 | `realizes` 孤立目标、JSON、port、feature 变体拒绝；跨需求锁定覆盖拒绝，绑定顺序变化仍拒绝，无关的授权补丁仍可通过；拉伸共享截面、回转共享截面及混合消费均为有效单实体且 STEP 回读通过。孤立 `supports` 绑定被接受。 |
| GOPR | 退出 0，`local_contract`，正反例均通过。 |
| 等价性回归 | 退出 0，目录 15/15、拒绝 8/8、B 620/620、C 2/2、偏移 1/1、跨拓扑 1/1。 |
| 旧轨 11 模块 | 退出 0，301 项，300 通过、1 个既有 skip。 |
| 最终工作区 | `git status --short` 无输出。 |

只读复跑环境为 macOS arm64、Python 3.11.18、CadQuery 2.3.0、OCP 7.9.3.0、NumPy 1.26.4、jsonschema 4.26.0，运行设置为 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.`。所有复跑产物均在独立复核方临时目录。旧轨 301 项中 300 项通过、1 项既有跳过；跳过项要求至少 6 个 `retrieval_source` 样本，冻结池只有 3 个。`tests/cadv2` 从仓库根直接运行，候选现已将跨拓扑输出改至系统临时目录。HEAD 保持指定候选，未修改仓库、venv 或分支，也未调用真实模型 API。

## 给负责人的拍板建议

**先选 5 族。** 轴环加四个新整件已覆盖重复槽、横向销孔、封底杯与法兰孔阵列、曲面尾件与阶梯孔。以下真值来自固定 BenchCAD 源码与独立回读，供应商原件的权利未获确认。

| 候选 | 实测依据与适用边界 |
|---|---|
| `slotted_din_rail` | DN-R35S 目录端点 50→600 mm、2→24 槽，截面 35 × 7.5 mm、槽距 25 mm、槽宽 6.3 mm 保持。目录联动可作真值，折边比例单列。 |
| `clevis_fork_head` | DIN 71752 的 Ø6 mm 短／长款孔轴高 24→36 mm，叉口 6 mm。供应商 M4 STEP 曾用于拟合外形和倒角比例，本轮只运行 BenchCAD 构造器。先以目录孔径、孔位和叉口做本地判据。 |
| `speaker_pole_mount_socket` | 杯深 76→95 mm，法兰 Ø118 mm、4 孔 Ø6.6 mm、节圆 Ø82.6 mm，中心轴采点证实封底。规格混合厂家与零售标称值，底部圆角为比例，可作为 BenchCAD 参数化试样。 |
| `stop_bar_tailpiece` | 六孔保持 Ø3／5.1 mm 阶梯，孔距 10.3→10.4 mm，外长约 102 mm。10.3 mm 有 Gotoh 名义来源，10.4 mm 属于声明的变形，过渡曲面按比例构造。 |

**第 6 族可保留为备选。** `t_handle_ball_lock_pin/shaft` 能增加命名装配切片及球面凹穴的验证。两例均从 5-solid 父装配按名提取，应用的世界变换为单位矩阵。轴长 16→26 mm、轴径 5 mm，两个球窝的共同轴向位置为 6 mm。纳入会增加切片身份、变换和比例球窝的维护成本。若选 6 族，应把范围明确限定为 `shaft` 单件几何，验证范围止于轴件尺寸和球窝。轴承 `outer_ring` 同样通过两个切片条件，可继续保留为储备。

电缆接头暂缓有实测依据。M20 两态目录总长为 37／34 mm，STEP 实测为 36.093655／33.093655 mm，均短 **0.906345 mm**。Minifix 的定点几何通过，内部结构依赖制造商、SKU 和授权均未核实的第三方 SLDPRT，暂缓纳入合理。

未核实文件级 CC BY 4.0 **不阻断当前仅运行固定源码、在本地保留自产结果的科研实验**。固定版 README 声明代码和设计为 MIT，官方发布数据另列 CC BY 4.0，快照状态为 `0 release-qualified`。自产 STEP、供应商 STEP／图纸及第三方原件仍按 `license_scope_uncertain` 管理。公开发布、对外共享或纳入公共训练和检索语料前，应按实际资产核实权利。
