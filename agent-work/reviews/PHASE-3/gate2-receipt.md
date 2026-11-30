# 阶段 3A 闸门 2 三轮独立复核交接回执

状态为 `review`。二轮独立复核维持 `BLOCK`，本候选提交后停在闸门 2，待原独立会话三轮复验。

- 候选分支 `codex/phase-3-exp1-and-family-onboarding`，本轮父提交 `f58af4249609f2c6b8d2c3a4c10a0f5f5d6ac973`，冻结基线 `ddfa0937a73a8637f5aa1afe0e5d898a0ca38910`。
- 二轮原件见 [独立复核 BLOCK 回执](gate2-independent-review-second-block.md)。本轮实测原始证据目录为 `work/stage3/gate2-r3-final.R1jTw2/`。
- 冻结路径零差异。无 3B 实现，真实模型调用为 0。首轮工时 `untracked_in_round1`，返修 `not_instrumented`。

## 四项返修与对抗用例

1. 封底用 Oracle 底壁在整个内腔圆盘和壁厚区间内的实体，与 STEP 回读体执行布尔差。中心、距中心 5 mm 和 16 mm 的直径 2 mm 穿孔均测得约 `6.2831853 mm³` 缺料。偏心孔整链测试保留有效单实体及 Oracle 总量通过，`closed_bottom_continuous=false`，需求 6/7，整链退出 1。开口 `Z=2 mm`、内底 `Z=-74 mm`、杯深 76 mm。导轨盲槽使槽需求失分，叉头单侧堵孔使直径和轴高需求失分。
2. 合法、冲突、变形输入与预期由传入 JSON 驱动。改冲突输入为合法值、改预期错误码、改叉头变化量为 120 mm，均触发相应失败。插座实测 −19 mm 对 +19 mm 失败。12 份正常与变形 STEP 可在进程退出后按 JSON 相对路径回读。真实旧轨构造器异常与新轨构图异常各保留六名额，失败记录统一包含 `status`、`stage`、`error_type`、`message`。期望错配仍按 7/8 计分。
3. 两轨接受同一目录与输入类型边界。叉头 `d2=5`、导轨 `slot_count=4.5` 均前置返回 `CATALOG_MISMATCH`；插座 `hole_bcd=120` 两轨均返回 `GEOMETRY_RULE`。三族逐字段缺失、类型与关键几何边界纳入旧轨测试；独立改写已编译的三个专用 IR 字段后 STEP 尺寸随之变化。
4. 导轨计数关联四个槽工具，插座计数关联四个孔工具。导轨宽度关联所有槽端半径，长度关联各槽桥接轮廓及合成工具，节距关联各槽中心。插座直径与 BCD 关联全部四实例；杯深关联法兰挤出高度、腔底切削工具位移与切削结果。20/20 需求的全部绑定可达 `Graph.result`，锁定优先与不可变截面复用回归通过。

## 实验一与 LOC

| 零件族 | 旧轨 / 新轨覆盖率 | Oracle 合法及变形 | 新轨阶段 2 / 全部通用操作复用 |
|---|---:|---:|---:|
| 导轨 | 8/8、8/8 | 4/4 | 84.31% / 100% |
| 叉头 | 5/5、5/5 | 4/4 | 85.00% / 100% |
| 插座 | 7/7、7/7 | 4/4 | 85.71% / 100% |

六名额均通过，Oracle 12/12，包围盒各轴差小于 `1e-12 mm`，最大相对体积误差小于 `1.21e-9`。两轨在合法样件的面数分别为 30、17、13。旧轨无操作 DAG，复用率不适用。

| 分栏 | 旧轨实现 LOC | 旧轨规则 LOC | 新轨实现 LOC | 新轨规则 LOC |
|---|---:|---:|---:|---:|
| 导轨 | 48 | 27 | 108 | 27 |
| 叉头 | 49 | 15 | 96 | 14 |
| 插座 | 36 | 12 | 88 | 13 |
| 族合计 | 133 | 54 | 292 | 54 |
| 公共实现 | 65 | | 76 | |
| 适配实现合计 | 198 | | 368 | |
| 旧轨夹具 / 新轨冻结存量，另列 | 14 | | 121 | |
| 阶段 3A 测试净增 | 121 | | 289 | |

有效行排除空行及纯注释，保留 docstring。规则已含于族实现。旧轨 `runner.py` 为 212 有效行，等于 133 族实现 + 65 公共实现 + 14 夹具，每行只计一次。新轨公共项仅计 `_simple.py` 增量，剔除阶段 2 的轴环包和包入口共 121 行。完整 CAD v2 测试目录为 968 有效行，其中 289 行为 3A 增量。共享核心独立计 5 文件，加 56 行、删 9 行、净增 47 行，分为 union 4、intersect 4、arc_polygon 24、契约/注册适配 15。本轮共享核心零差异。

新轨族代码约为精简垂直旧轨的 2.20 倍，额外代码表达显式 DAG 和需求到特征的双向索引。47 行共享核心增量支持三族 84%–86% 的阶段 2 原语复用。本轮数据支持复用与可追踪性，族代码量更高，工时缺失。

## 固定环境全量复跑

使用 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.` 与 `work/benchcad-output/venv/bin/python`。下列验收退出 0。

- 旧轨 11 模块 301 项，300 通过、1 项既有跳过。模块清单见二轮独立回执。
- `-m tests.cad_compilation.test_handoff` 通过。
- `agent-work/reviews/PHASE-3/verify_ret001.py --tracked-only` 通过 660/660，报告显式写到本轮证据目录，原报告哈希复核一致。
- `-m tests.cadv2.run_equivalence` 通过，目录 15/15、拒绝 8/8、B 层 620/620、变形 2/2、偏移及跨拓扑各 1/1。
- `-m cadv2.probes.gopr` 通过，JSON `upstream_preflight.decision=local_contract`，离线规格映射 6/6、本地契约 6/6。
- `-m unittest discover -s tests/cadv2 -v` 通过 23 项；`-m unittest discover -s experiments/exp1_legacy -v` 通过 5 项。
- `agent-work/data/PHASE-3/run_exp1.py --requirements agent-work/data/PHASE-3/requirements-v1.json` 通过 6/6，12 份 STEP 在本轮证据目录内复读通过。
- 提交终检以 `git diff --check ddfa093..HEAD`、冻结路径和个人绝对路径扫描为准。

三轮复验优先复跑偏心穿孔、冻结副本、旧轨构造器异常和逐实例绑定，再独立核对 LOC。闸门 2 继续拦截。
