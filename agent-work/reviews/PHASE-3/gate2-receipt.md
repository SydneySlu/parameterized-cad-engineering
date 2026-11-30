# 阶段 3A 闸门 2 有条件放行与终态回执

负责人有条件放行 3B。本提交闭环五轮独立复核指出的亚容差空转。阶段 3 整体仍待独立只读复核。

[五轮独立复核回执](gate2-independent-review-fifth-block.md)对应父提交 `8b6958e18297b4968fba62e5a1cf1f1657d5e11b`。两项专项单测通过，覆盖 `+0.0005 mm` 对 `0.001 mm`、宽容差与等于容差的前置拒绝。回读实测为零或未超过容差均失败，同号且满足距离和幅度条件的负向变形通过。

- 候选分支 `codex/phase-3-exp1-and-family-onboarding`，父提交 `c9735076559dfdc5afb8b997b477243f147dbe53`，冻结基线 `ddfa0937a73a8637f5aa1afe0e5d898a0ca38910`。
- [四轮独立复核回执](gate2-independent-review-fourth-block.md)。本轮实测证据位于 `work/stage3/gate2-r5.8MTarF/`。首轮工时 `untracked_in_round1`，返修 `not_instrumented`。

## 变形校验返修

逐族分别核对冻结目标组与保持组的精确 ID 集合，解析时拒绝重复 JSON 键。目标期望变化量须为非零有限数值，需求与变形共用的容差须为非负有限数值，两项均排除布尔值。

四轮插座反例、非零换组、两组各自重复键及零值和非法数值共 18 个副本，均在构建前退出 1，JSON 记录 `requirements_validation` 和具体原因，未生成 STEP。杯深实测 +19 mm 对 +19.002 mm 或 −19 mm 均失败，实测 −19 mm 对 −19 mm 通过。导轨期望由 100 改为 101 后两轨均为 7/8，合法容差放宽后通过。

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
| 阶段 3A 测试净增 | 123 | | 448 | |

有效行排除空行及纯注释，保留 docstring。规则已含于族实现。旧轨 `runner.py` 为 216 行，等于 135 族实现 + 67 公共实现 + 14 夹具。新轨公共项剔除阶段 2 冻结存量 121 行。完整 CAD v2 测试目录 1127 行。共享核心相对总基线 5 文件加 56 行、删 9 行、净增 47 行，并集 4、交集 4、圆弧截面 24、契约与注册适配 15。新轨族代码为旧轨的 2.16 倍，包含显式 DAG 和逐需求特征绑定。

## 父提交固定环境实跑

使用 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.` 和 `work/benchcad-output/venv/bin/python`，八条验收均确认退出 0。最终分组修正后复跑 CAD v2 和实验矩阵，分别见 `cadv2-recheck.log` 和 `exp1-recheck/`。其余六条使用同轮首跑记录。

- 旧轨 11 模块 301 项，300 通过、1 项既有跳过。模块清单见四轮独立回执。
- `-m tests.cad_compilation.test_handoff` 通过。
- 阶段 3 `verify_ret001.py --tracked-only` 通过 660/660，报告写入本轮证据目录，阶段 2 归档 SHA-256 前后一致。
- `-m tests.cadv2.run_equivalence` 通过，目录 15/15、拒绝 8/8、B 层 620/620、变形 2/2、偏移和跨拓扑各 1/1。
- `-m cadv2.probes.gopr` 通过，JSON 断言 `local_contract`、离线规格映射 6/6、本地契约 6/6。
- `-m unittest discover -s tests/cadv2 -v` 通过 26/26，含冻结变形分组、非法数值与合法副本覆盖。
- `-m unittest discover -s experiments/exp1_legacy -v` 通过 5/5，含逐字段类型及双轨错误码。
- `run_exp1.py --requirements agent-work/data/PHASE-3/requirements-v1.json` 通过 6/6，Oracle 12/12。

提交终检包含 `git diff --check ddfa093..HEAD`、冻结路径与个人绝对路径扫描。阶段 3B 实施后在全量候选上复跑整套验收。
