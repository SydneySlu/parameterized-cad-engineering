# 阶段 3 全量候选独立只读终审回执

**BLOCK。** 候选 `dbfaaade14dc9178f8b2c0fbb3dcbb17c9ff5783` 暂缓交付 Codex 中枢合并验收。阻断集中在 3B 尾件验收链。

1. 尾件验收允许改写冻结分母及变形分组。独立副本删除 `stop_bar.overall_length` 和对应保持项后，整链退出 0 并报告 16/16。保持 17 项但把唯一目标由 `string_pitch` 换为 `overall_length` 后，整链仍退出 0，接受总长 +0.1 mm 且弦孔距保持不变。两例各生成 2 份 STEP。修复须按冻结清单逐项核对唯一 ID 和两组各自成员。[前置校验](<agent-work/data/PHASE-3/run_stop_bar.py:203>) · [探针日志](/tmp/phase3-final-independent-review/stop-probes.log)
2. 尾件构建异常丢失验收记录。注入 `RuntimeError` 后停止在首个样件，结果 JSON 缺失。亚容差定义虽在构建前被拒绝且零 STEP，也仅抛出 `ValueError`。修复须保留失败阶段、错误类型和原因的结构化终态。[执行和落盘](<agent-work/data/PHASE-3/run_stop_bar.py:226>)

| 终审项 | 判定 | 证据 |
|---|---|---|
| 1. 提交链与卫生 | PASS | 三提交直接相连。R5 至 3A 终态仅 4 文件，随后冻结提交仅新增尾件清单及更新协议。R5 至候选 16 文件，实验旧轨和 3A 清单零差异。冻结路径零差异，累计 32 个变更文件扫描未发现个人绝对路径，`git diff --check` 通过。R5 归档与仓外原件字节一致。 |
| 2. 3A 亚容差 | PASS，产物 NOTE | +0.0005 对 0.001 mm、+19 对 20 mm 均退出 1，落盘 `requirements_validation` 且零 STEP。对合法预期 +0.00125 mm，两轨回读观察到 0、+0.00075 mm 均失败且整链退出 1，共各保留 12 份诊断 STEP，与若将零 STEP 要求应用于运行期时的要求有差异。实际与预期同为 −19 mm 时两轨通过。实验一 6/6，Oracle 12/12。 |
| 3. 3B 共享核心 | PASS | 扩展 JSON、运行时 schema、registry、kernel 的五个原语集合一致。共享核心无尾件专属常量。独立两圆弧轮廓含闭合边圆弧，经两个 loft 和一个 extrude 联合后回读为有效单实体。每个新原语的四组不可达绑定均报 `UNREACHABLE_BINDING`，两种绑定顺序均报 `PATCH_LOCKED_TARGET`。 |
| 4. 尾件、测量与绑定 | BLOCK | 生产包不依赖 BenchCAD part.py。两件 17/17，+0.1 mm，保持 16/16，STEP 持久回读。六种坏件均退出 1 且持续通过全局 Oracle。名义件与变形件各 404 个可达绑定、覆盖 17/17 项。冻结分母、变形分组和结构化异常存在上述两项阻断。 |
| 5. LOC 与五族 | PASS | Git blob、AST 分组和分段 diff 复算与交接表一致。五包均有规则校验与可达需求绑定，五族联合回归通过。 |
| 6. 全量复跑 | 8 条退出 0，指定尾件命令退出 2 | 尾件 CLI 无 `--requirements`。以其实际支持的 `--out` 入口补跑退出 0，读取仓内已冻结清单。仓库与固定 venv 在命令执行期间处于禁止写入的沙箱中，远端网络禁用。 |

## 尾件实测

| STEP 破坏 | 需求失分 | 覆盖 | 退出 |
|---|---|---:|---:|
| 外侧弦孔堵塞 | `strings_through`，另有六项联动 | 10/17 | 1 |
| 盲 U 槽 | `slots_through`，并扣两项关联尺寸 | 14/17 | 1 |
| 肩部缺口 | `section_contours`、`ramp_height` | 15/17 | 1 |
| 非首弦孔堵塞，X=−15.45 mm | `strings_through`，另有六项联动 | 10/17 | 1 |
| 沉孔台阶加深 0.35 mm | 仅 `entry_depth` | 16/17 | 1 |
| 一侧 U 槽局部扩宽 0.75 mm | 仅 `slot_width` | 16/17 | 1 |

两件使用 STEP 中心及双侧截面、圆柱壁、直槽壁与空腔占体探针实施 17 项核验。孔轴高度比较 STEP 提取的轴线与需求公式基准。`web_d=4` 前置报 `COUNTERBORE_STEP`，11 个尺寸字段分别传入 `True`、`False` 的 22 例及零值均报 `INVALID_PARAMETER`。窄身、过宽槽、极短耳部也在截面构图前被拒。生产包无用户可写的离散计数字段。

404 条绑定覆盖 18 个弦孔工具位置、12 处入口半径、6 个内孔半径及两侧槽，所有 17 项都有上游特征来源。最终节点本身仅关联最后一次槽切削这一条绑定。两份逐条绑定清单在 [名义件](/tmp/phase3-final-independent-review/tail-bindings-legal.json) 与 [变形件](/tmp/phase3-final-independent-review/tail-bindings-deformation.json)。

| 尾件 | STEP 体积 mm³ | Oracle 体积 mm³ | 最大包围盒差 mm | 相对体积误差 | 面数 |
|---|---:|---:|---:|---:|---:|
| 名义件 | 13253.833857 | 13253.832952 | 3.553e-15 | 6.826e-8 | 183/183 |
| +0.1 mm 件 | 13254.170058 | 13254.169152 | 3.553e-15 | 6.835e-8 | 183/183 |

## 分账

| 有效 LOC | 3A | 3B |
|---|---:|---:|
| 核心 | 净 47，5 文件，+56/−9 | 净 51，4 文件，+64/−13 |
| 旧轨族及公共 | 50 / 49 / 36 + 67 = 202，规则 29 / 15 / 12 | 0 |
| 新轨族及公共 | 108 / 96 / 88 + 78 = 370，规则 27 / 14 / 13 | 186，含规则 24 |
| 旧轨测试净增 | 123 | 0 |
| CAD v2 测试净增 | 448 | 184 |

3A 核心归属为并集 4、交集 4、圆弧 24、契约适配 15。3B 核心按 backend、registry、serialization、validate 顺序为 16 / 10 / 6 / 19。旧轨另列 14 行夹具。新轨剔除冻结存量 121 行。尾件验收入口另列 215 行。阶段 2 操作复用率导轨 43/51、叉头 17/20、插座 24/28、尾件 94/152，即 84.31%、85.00%、85.71%、61.84%。阶段 2+3 复用四族各 100%。工时保留 `untracked_in_round1` 与 `not_instrumented`。[LOC 复算](/tmp/phase3-final-independent-review/loc-independent.log) · [回读与复用](/tmp/phase3-final-independent-review/readback-probe.log)

## 九条复跑

| 命令摘要 | 退出 | 结果 |
|---|---:|---|
| `unittest discover -s tests/cadv2 -v` | 0 | 34/34，含五族联合 |
| `unittest discover -s experiments/exp1_legacy -v` | 0 | 5/5 |
| `run_exp1.py --requirements … --out …` | 0 | 六名额全过，Oracle 12/12 |
| `run_stop_bar.py --requirements … --out …` | 2 | 未识别参数。实际支持的 `--out` 补跑退出 0，两件各 17/17 |
| `cadv2.probes.gopr` | 0 | 解析断言 `local_contract`，离线与本地各 6/6 |
| `tests.cadv2.run_equivalence` | 0 | 目录 15/15、规则 8/8、变形 2/2、偏移与跨拓扑各 1/1、B 620/620 |
| `verify_ret001.py --tracked-only --out …` | 0 | 660/660，阶段 2 工作报告及源报告 SHA-256 前后相同 |
| 旧轨 11 模块 `unittest` | 0 | 301 项，300 通过、1 既有跳过 |
| `python -m tests.cad_compilation.test_handoff` | 0 | 独立 smoke `status=pass`，合法件单实体及规则拒绝均通过 |

验收报告记录的 14/14 路径均在对应仓外输出目录，退出后通过 CadQuery/OCP 单实体回读。终检分支为 `codex/phase-3-exp1-and-family-onboarding`，HEAD 为精确候选，`main` 为 `ddfa0937a73a8637f5aa1afe0e5d898a0ca38910`，`git status --short` 输出 0 字节。
