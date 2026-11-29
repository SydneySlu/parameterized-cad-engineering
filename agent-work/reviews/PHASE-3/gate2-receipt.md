# 阶段 3A 闸门 2 回执与实验一对照报告

状态：3A 返修已完成，二次报审闸门 2。未获明确放行前不进入 3B。

## 基线与范围

- 基线：`ddfa0937a73a8637f5aa1afe0e5d898a0ca38910`
- 候选分支：`codex/phase-3-exp1-and-family-onboarding`
- 本候选限于实验一三族双轨、通用 `boolean.union.v1`、`boolean.intersect.v1`、`profile.arc_polygon.v1` 和阶段 3 归档。未实现 `solid.loft`，未编写 `stop_bar_tailpiece`。
- 阶段 2 归档、冻结旧轴环模块、正式 `docs/`、前端和固定环境未修改。

## 实验一结果

六个预注册名额均保留并完成严格终态判定。每个族的旧轨和新轨均完成合法构造、单实体 STEP 回读、Oracle 包围盒/体积比对、规则冲突前置拒绝、参数变形目标与不变量核验，以及全部冻结需求逐 ID B-Rep/STEP 实测。

| 族 | 冻结需求数 | 已测需求 | 需求覆盖率 | 阶段 2 操作复用率 | 含阶段 3 通用操作复用率 |
|---|---:|---:|---:|---:|---:|
| `slotted_din_rail_th35_7_5` | 8 | 8/8（旧/新） | 100% | 84.31% | 100% |
| `clevis_fork_head` | 5 | 5/5（旧/新） | 100% | 85.00% | 100% |
| `speaker_pole_mount_socket` | 7 | 7/7（旧/新） | 100% | 85.71% | 100% |

每族复用率取合法新轨操作图。共享核心相对基线的有效实现增量由自动脚本按文件和原语拆分。新轨族实现 LOC、旧轨族实现 LOC、各族规则 LOC 和测试 LOC 均单列，规则 LOC 已包含在对应族总额中，不重复加总。`boolean.union.v1` 由三族触发，`boolean.intersect.v1` 由叉头触发，`profile.arc_polygon.v1` 由叉头与插座触发；`solid.loft.v1` 单列为 `stop_bar_tailpiece` 阶段 3B 延后成本。首轮 `c38d1c8` 未记录工时，本轮分项标注 `untracked_in_round1`/`not_recorded`，没有事后估算。机器结果位于忽略目录 `work/stage3/exp1-repair-run-final/exp1-results.json` 与 `work/stage3/phase3-loc-accounting-final.json`。

由于几何核验没有覆盖全部冻结需求，本回执不将 3/3 组对照称为验收通过。未发生名额剔除，覆盖率分母为冻结清单 8、5、7 项；复用率和构造状态按各自实际口径单独报告。

## 验证

- 固定解释器下旧轨 11 模块：301 项，300 通过、1 项既有 skip。skip 为参考池至少 6 个样本的前置条件未满足。
- `tests.cad_compilation.test_handoff`：通过。
- `agent-work/reviews/PHASE-3/verify_ret001.py --tracked-only`：15 行、660 项通过、0 失败。阶段 2 报告未改写。
- 轴环等价性：目录 15/15、规则拒绝 8/8、变形 2/2、缺陷定位 1/1、跨拓扑 1/1、B 层 620/620。
- GOPR JSON 已解析断言：`gate=local_contract`，离线规格映射 6/6、本地契约 6/6。
- `unittest discover -s tests/cadv2 -v`：17 项通过，含阶段 2 原有 13 项与圆弧截面 DAG 共享复用测试。
- `unittest discover -s experiments/exp1_legacy -v`：3 项通过。
- `run_exp1.py`：6 个逻辑名额均通过严格终态判据，20/20 冻结需求在旧/新两轨逐项实测，Oracle 体积相对误差均低于 1%，包围盒逐轴差值均不超过 0.05 mm。
- `git diff --check ddfa093..HEAD`：通过。单元测试产物均使用 `tempfile.TemporaryDirectory()`。

## 自检与闸门结论

- `HEAD` 起点和 `main` 锚定冻结基线。候选分支差异仅包含阶段 3 归档、`cadv2` 共享核心、三族知识包、隔离旧轨和测试。
- `agent-work/*/PHASE-2/`、冻结旧轴环路径及 `solid.loft` / `stop_bar_tailpiece` 实现均未触碰。
- 当前共享增量包含实际被调用的 `boolean.union.v1`、`boolean.intersect.v1` 和不可变 `ProfileGeometry` 的 `profile.arc_polygon.v1`。三项均通过全量 CAD v2 回归和共享截面复用测试。
- 阶段 2 既有共享操作回归未见退化；`locked` 优先和不可变截面共享由 13 项既有契约测试覆盖。
- **闸门 2 二次结论**：3/3 族双轨严格对照均通过，6/6 名额保留且无剔除，20/20 需求逐 ID 实测通过，Oracle 对齐通过，契约 v1 三大不变量与阶段 2 回归零退化。请求负责人审阅后决定是否放行 3B。本候选未进入 3B。

handoff_self_check:
  changed=本提交中的阶段 3A 代码、测试、冻结实验材料和本回执
  commands=回执验证列表均已实跑；失败或未完成项按上文注明
  confirmed=阶段 2 回归、GOPR JSON 判据、轴环等价性和六名额双轨合法终态
  unresolved=负责人对二次闸门 2 的放行决定
  next_agent_focus=若放行则进入 3B，否则按复核意见继续 3A 修订

## 二次报审命令摘要

- 旧轨 11 模块：301 项，300 通过、1 个既有 skip。
- `tests.cad_compilation.test_handoff`：通过。
- `verify_ret001.py --tracked-only`：15 行、660 项通过、0 失败。
- 轴环等价性：15/15、8/8、B 620/620、C 2/2、偏移 1/1、跨拓扑 1/1。
- GOPR JSON：`gate=local_contract`，离线规格映射 6/6，本地契约 6/6。
- `unittest discover -s tests/cadv2 -v`：17 项通过。
- `unittest discover -s experiments/exp1_legacy -v`：3 项通过。
- `run_exp1.py`：`planned_slots=6`、`families=3`、`passed=true`。
- `git diff --check ddfa093..HEAD`：通过，受跟踪文件无个人仓库绝对路径命中。
