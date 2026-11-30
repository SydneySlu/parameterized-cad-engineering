# 阶段 3A 闸门 2 四轮独立复核交接回执

状态为 `review`。三轮复核维持 `BLOCK`。本轮候选交原独立只读复核会话做四轮复验，仍停在闸门 2。

- 候选分支 `codex/phase-3-exp1-and-family-onboarding`，父提交 `f2deec616993e23fd93380c96e828ee8690d60f3`，冻结基线 `ddfa0937a73a8637f5aa1afe0e5d898a0ca38910`。
- [三轮独立复核回执](gate2-independent-review-third-block.md)。本轮实测证据位于 `work/stage3/gate2-r4.Ng9Fjl/`。首轮工时 `untracked_in_round1`，返修 `not_instrumented`。

## 两项返修

1. 在任何构建前对照仓库内冻结清单，校验六名额、三族目录和正式 ID、每族需求精确集合及唯一性、变形目标与保持项的完整互斥分组。删掉 `rail.width` 和保持项、删族、重复或加入未知 ID 等输入均退出 1，结果 JSON 记录 `requirements_validation`、错误类型和具体原因，未产生构建产物。合法副本仍按其期望、容差、冲突输入及错误码、变形输入和有符号差值执行。
2. 导轨 `slot_count`、`model_index` 与叉头 `is_long` 在双轨统一以 `CATALOG_MISMATCH` 拒绝浮点和布尔输入。导轨 `side_relief` 同样只接受非布尔整数，错误码为 `UNSUPPORTED_SIDE_RELIEF`。导轨 8 个、叉头 9 个、插座 8 个公开尺寸字段的 `True` 和 `False` 均双轨返回 `INVALID_PARAMETER`。插座安装四孔是固定构造，`socket.mount_hole_count` 是实测需求 ID。双轨测试逐字段断言同码。

## 实验一与 LOC

| 零件族 | 旧轨 / 新轨覆盖率 | Oracle 合法及变形 | 新轨阶段 2 / 全部通用操作复用 |
|---|---:|---:|---:|
| 导轨 | 8/8、8/8 | 4/4 | 84.31% / 100.00% |
| 叉头 | 5/5、5/5 | 4/4 | 85.00% / 100.00% |
| 插座 | 7/7、7/7 | 4/4 | 85.71% / 100.00% |

六名额与 12 组 Oracle 均通过。旧轨没有操作 DAG，复用率不适用。三轮独立复核已核实全底壁穿孔与减薄检出、逐需求覆盖率联动、20/20 特征级绑定和 ADR-0031 不变量，本轮回归覆盖相应边界。

| 分栏 | 旧轨实现 LOC | 旧轨规则 LOC | 新轨实现 LOC | 新轨规则 LOC |
|---|---:|---:|---:|---:|
| 导轨 | 50 | 29 | 108 | 27 |
| 叉头 | 49 | 15 | 96 | 14 |
| 插座 | 36 | 12 | 88 | 13 |
| 族合计 | 135 | 56 | 292 | 54 |
| 公共实现 | 67 | | 78 | |
| 适配实现合计 | 202 | | 370 | |
| 旧轨夹具 / 新轨冻结存量，另列 | 14 | | 121 | |
| 阶段 3A 测试净增 | 123 | | 354 | |

有效行排除空行及纯注释，保留 docstring。规则已含于族实现。旧轨 `runner.py` 为 216 行，等于 135 族实现 + 67 公共实现 + 14 夹具。新轨公共项剔除阶段 2 冻结存量 121 行。完整 CAD v2 测试目录 1033 行。共享核心相对总基线 5 文件加 56 行、删 9 行、净增 47 行，并集 4、交集 4、圆弧截面 24、契约与注册适配 15。新轨族代码为旧轨的 2.16 倍，包含显式 DAG 和逐需求特征绑定。

## 固定环境实跑

使用 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.` 和 `work/benchcad-output/venv/bin/python`，以下八条退出 0。

- 旧轨 11 模块 301 项，300 通过、1 项既有跳过。模块清单见三轮独立回执。
- `-m tests.cad_compilation.test_handoff` 通过。
- 阶段 3 `verify_ret001.py --tracked-only` 通过 660/660，报告写入本轮证据目录，阶段 2 归档 SHA-256 前后一致。
- `-m tests.cadv2.run_equivalence` 通过，目录 15/15、拒绝 8/8、B 层 620/620、变形 2/2、偏移和跨拓扑各 1/1。
- `-m cadv2.probes.gopr` 通过，JSON 断言 `local_contract`、离线规格映射 6/6、本地契约 6/6。
- `-m unittest discover -s tests/cadv2 -v` 通过 24/24，含冻结分母对抗及副本覆盖值。
- `-m unittest discover -s experiments/exp1_legacy -v` 通过 5/5，含逐字段类型及双轨错误码。
- `run_exp1.py --requirements agent-work/data/PHASE-3/requirements-v1.json` 通过 6/6，Oracle 12/12。

提交终检包含 `git diff --check ddfa093..HEAD`、冻结路径与个人绝对路径扫描。四轮复验重点是冻结 ID 分母及双轨计数和尺寸类型。
