# 阶段 3 综合初验与独立只读复核交接

状态为 `review`。负责人有条件放行闸门 2。3A 终态锚点为 `2dba2cf409e6855481940ccabd0e56fa4de26322`，尾件需求冻结提交为 `60904c64e23557346846e3598ba1efee384daa17`。候选分支为 `codex/phase-3-exp1-and-family-onboarding`，总基线为 `ddfa0937a73a8637f5aa1afe0e5d898a0ca38910`。原独立会话接手后，按当前分支提交和下列命令复核。

## 实验一

构建前要求每项变形目标的期望变化绝对值严格大于容差。回读后要求实测变化的绝对值也超过容差，变化方向与期望相同，误差在容差内。杯深 `+0.0005 mm` 对 `0.001 mm`、宽容差和相等边界都退出 1，落盘 `requirements_validation`，零 STEP。运行期实测 `0 mm` 与 `+0.00075 mm` 均失败，合法负向 `−19 mm` 通过。详见 [闸门 2 终态回执](gate2-receipt.md)。

| 族 | 旧轨 / 新轨需求 | 合法与变形 Oracle | 阶段 2 操作复用 | 阶段 2+3 通用复用 |
|---|---:|---:|---:|---:|
| 导轨 | 8/8、8/8 | 4/4 | 43/51 · 84.31% | 51/51 · 100% |
| 叉头 | 5/5、5/5 | 4/4 | 17/20 · 85.00% | 20/20 · 100% |
| 插座 | 7/7、7/7 | 4/4 | 24/28 · 85.71% | 28/28 · 100% |
| 尾件（3B） | 无旧轨、17/17 | 2/2 | 94/152 · 61.84% | 152/152 · 100% |

实验一仍为 6/6 名额及 12/12 Oracle，旧轨无 DAG 复用指标。三族新轨用 47 行共享核心增量接入，族实现 LOC 是旧轨的 2.16 倍，包含显式 DAG 和逐需求特征绑定。工时首轮 `untracked_in_round1`，后续返修和 3B `not_instrumented`。

## 尾件与放样

| 样件 | STEP 实测 | 回读体积 mm³ | Oracle 原生体积 mm³ | 最大包围盒差 mm | 相对体积误差 | 面数 |
|---|---:|---:|---:|---:|---:|---:|
| 名义 | 17/17 | 13253.833857 | 13253.832952 | 3.55e-15 | 6.83e-8 | 183/183 |
| 弦孔距变形 | 17/17 | 13254.170058 | 13254.169152 | 3.55e-15 | 6.84e-8 | 183/183 |

两件均有效单实体，STEP 持久化并回读。变形实测弦孔距由 10.3 mm 至 10.4 mm，带符号变化为 +0.1 mm，16/16 保持项通过。`web_d=4` 前置拒绝为 `COUNTERBORE_STEP`，零构建、零 STEP。17 项需求各有可达特征级绑定，两图各 404 条。槽宽及中心距覆盖两槽，弦孔覆盖六组内孔和两侧台阶，台阶深度关联肩面切削和外侧截面。7 个截面的占据面积差均为 0，孔槽体积探针读得零阻挡。

堵弦孔、盲 U 槽和肩部缺口三个破坏件均为可回读有效单实体，且通过全局 Oracle 阈值。特征测量逐一判失败并扣减需求覆盖。Oracle 固定源码只在验收使用，STEP 标注 `license_scope_uncertain`。

`solid.loft.v1` 按序消费共面的不可变截面，输入使用 `section-0` 等编号，并用严格递增的 `stations` 指明法向坐标。`profile.multi_arc_polygon.v1` 保留任意指定边的圆弧中点，覆盖尾件冠部三段切圆弧、耳面两段圆角和单段 U 槽。测试确认同一圆弧截面可驱动两个放样与一个拉伸，无 pending wire 消耗。放样死绑定的四种角色/可变性组合均返回 `UNREACHABLE_BINDING`，两种次序的跨需求字段锁均返回 `PATCH_LOCKED_TARGET`。

五族联合测试使用轴环冻结样件及四个新族的需求清单，覆盖合法、前置拒绝、变形及 STEP 验收。轴环仍通过 `src/cadv2/packs/shaft_collar/` 暴露 `set_screw_shaft_collar` 族 ID。尾件的参考验证固定在名义和一组预注册变形，特征反例覆盖本轮验收所列三类。

## LOC 分账

| 范围 | 3A | 3B |
|---|---:|---:|
| 共享核心 | 5 文件，+56 / −9 / 净 47 | 4 文件，+64 / −13 / 净 51 |
| 旧轨导轨 / 叉头 / 插座 | 50 / 49 / 36（规则 29 / 15 / 12） | 0 |
| 旧轨公共 / 适配合计 | 67 / 202 | 0 |
| 新轨导轨 / 叉头 / 插座 | 108 / 96 / 88（规则 27 / 14 / 13） | 0 |
| 新轨公共 / 适配合计 | 78 / 370 | 尾件 186（含规则 24） |
| 旧轨测试净增 | 123 | 0 |
| CAD v2 测试净增 | 448 | 184 |

3A 核心分项为并集 4、交集 4、圆弧截面 24、契约与注册适配 15。3B 的放样和多段圆弧均由尾件触发，核心分文件净增为 backend 16、registry 10、serialization 6、validate 19。用 `loc_accounting.py` 可按两段基线复算。两阶段测试合计净增 CAD v2 632 行。规则计入族总额，旧轨另有 14 行夹具，新轨剔除 121 行阶段 2 存量。尾件验收入口 215 有效行单列。实现 LOC 排除测试、文档、空行、纯注释与静态 JSON。

## 固定环境复跑

固定为 macOS arm64、Python 3.11.18、CadQuery 2.3.0、OCP 7.9.3.0、NumPy 1.26.4、jsonschema 4.26.0。只读复核可把下列 `out` 指向仓外临时目录。交接候选终验产物位于 `work/stage3/phase3-final.n2LcVz/`，各命令的退出码见 `exit-codes.json`。

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.
CAD_PY=work/benchcad-output/venv/bin/python
out=$(mktemp -d work/stage3/phase3-review.XXXXXX)
"$CAD_PY" -m unittest tests.schema.test_set_screw_shaft_collar tests.typed_cad_ir.test_axis_mapping tests.typed_cad_ir.test_schema_contract tests.cad_compilation.test_handoff tests.cad_compilation.test_compiler tests.integration.test_pipeline tests.integration.test_schema_to_ir tests.retrieval.test_ret005_pool tests.integration.test_ret005_pool_runner tests.demo.test_ret005_pool_server tests.integration.test_ret006_paired_runner -v
"$CAD_PY" -m tests.cad_compilation.test_handoff
"$CAD_PY" agent-work/reviews/PHASE-3/verify_ret001.py --tracked-only --out "$out/ret001.json"
"$CAD_PY" -m tests.cadv2.run_equivalence --out "$out/equivalence"
"$CAD_PY" -m cadv2.probes.gopr --spec-root work/stage2/gopr-source/efa8f167f00e95aa555ccd1f549d1a2acf757126 --out "$out/gopr"
"$CAD_PY" -c 'import json,sys; d=json.load(open(sys.argv[1])); assert d["upstream_preflight"]["decision"] == "local_contract"; assert all(len(d[k]) == 6 and all(row["pass"] is True for row in d[k]) for k in ("offline_spec_mapping", "local_contract"))' "$out/gopr/gopr-results.json"
"$CAD_PY" -m unittest discover -s tests/cadv2 -v
"$CAD_PY" -m unittest discover -s experiments/exp1_legacy -v
"$CAD_PY" agent-work/data/PHASE-3/run_exp1.py --requirements agent-work/data/PHASE-3/requirements-v1.json --out "$out/exp1"
"$CAD_PY" agent-work/data/PHASE-3/run_stop_bar.py --out "$out/stop"
"$CAD_PY" agent-work/data/PHASE-3/loc_accounting.py
git diff --check ddfa093..HEAD
```

全量门槛为旧轨 301 项（RET-005 过大池用例因样本少于 6 个而有 1 项既有跳过）、handoff、RET-001 660/660、轴环目录 15/15、规则拒绝 8/8、B 620/620、变形 2/2、偏移与跨拓扑各 1/1、GOPR 两组各 6/6。CAD v2 候选预检为 34/34，实验旧轨基线为 5/5。终验预期同时核对阶段 2 报告哈希、六名额和尾件持久化 STEP 路径。

独立会话重点复验亚容差副本、尾件三类坏件、放样 DAG 与锁定优先，再按 3A 锚点重算共享核心。阶段 4 接手用例与报告入口即本页所列路径，候选等待独立复核和中枢验收。
