# 阶段 3A 闸门 2 五轮独立只读复核回执

**BLOCK。暂缓进入 3B。** 精确候选 `8b6958e18297b4968fba62e5a1cf1f1657d5e11b`，候选分支 `codex/phase-3-exp1-and-family-onboarding`。父锚点 `c9735076559dfdc5afb8b997b477243f147dbe53`，冻结基线及本地 main 为 `ddfa0937a73a8637f5aa1afe0e5d898a0ca38910`。

## 仍需返修

五轮修复拦截直接换组和零期望。变形目标的实测差为零时，仍可凭落入容差而通过。独立副本保留两组 ID，把插座变形深度改为合法输入 76 mm，杯深期望变化设为 +0.0005 mm，保留原容差 0.001 mm。两轨 STEP 均读得 76→76 mm，实测变化 0，`changed_targets["socket.cup_depth"]=true`，整链退出 0，生成 12 份 STEP。

`agent-work/data/PHASE-3/run_exp1.py:89` 检查期望变化非零，`:458` 允许实测变化 0 通过容差比较。终态应独立确认实测目标确实发生变化，再比较其与有符号期望的差值。增加本反例回归，并保留已有的非零正、反向合法覆盖。

## 三项复验

| 复验项 | 判定 | 独立结果 |
|---|---|---|
| 增量、归档、路径 | 通过 | 仅 1 新增、3 修改，符合指定清单。共享 CAD 源码、旧轨和冻结需求 JSON 相对上一轮零差异。冻结路径相对总基线零差异。扫描未发现 3B 实现或个人绝对路径。四轮归档与原件逐字节一致，diff check 通过。 |
| 变形分组、数值、对抗 | **BLOCK** | 指定反例全部前置拒绝。独立 18 例包含零／非零换组，目标和保持项的重复 JSON 键，整数零、浮点零、布尔、null、字符串、无穷、NaN，以及需求与变形各组的负值和两种布尔容差。均退出 1，落盘 requirements_validation 和具体 ValueError，零 STEP。保持原分组的容差内空转仍假通过。 |
| LOC 与只读卫生 | 通过 | CAD v2 相对总基线新增 440，较四轮 +86，目录共 1119。旧轨 202=135 族实现+67 公共，另有 14 夹具。新轨 370=292 族实现+78 公共。共享核心净增 47，旧轨测试净增 123。两套单测的产物使用 TemporaryDirectory，在禁止写入仓库条件下通过。 |

合法副本均完成构建并保留 12 份 STEP。实测 +19 mm 对 +19.002 mm 和 −19 mm 均使两轨失败，实测 −19 mm 对 −19 mm 通过。导轨期望改为 101，两轨 7/8。期望 100.0005 在合法容差 0.001 下通过，收紧为 0.0001 后失败。插座预期错误码改为 GEOMETRY_RULE，两轨仍实际返回 CATALOG_MISMATCH，因此冲突判据失败。原始证据为同目录 `independent-results.json` 和各探针目录。

## 增量文件

```text
M	agent-work/data/PHASE-3/run_exp1.py
A	agent-work/reviews/PHASE-3/gate2-independent-review-fourth-block.md
M	agent-work/reviews/PHASE-3/gate2-receipt.md
M	tests/cadv2/test_phase3_families.py
```

## 八条独立复跑

在精确候选上使用 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.` 和 `work/benchcad-output/venv/bin/python`，仓库写入及 IP 网络被禁用。TMPDIR 和复跑产物均在本目录。以下八条全部退出 0。

```text
-m unittest discover -s tests/cadv2 -v
-m unittest discover -s experiments/exp1_legacy -v
agent-work/data/PHASE-3/run_exp1.py --requirements agent-work/data/PHASE-3/requirements-v1.json --out /tmp/phase3-gate2-independent-review-r5/exp1
-m cadv2.probes.gopr --spec-root work/stage2/gopr-source/efa8f167f00e95aa555ccd1f549d1a2acf757126 --out /tmp/phase3-gate2-independent-review-r5/gopr
-m tests.cadv2.run_equivalence --out /tmp/phase3-gate2-independent-review-r5/equivalence
agent-work/reviews/PHASE-3/verify_ret001.py --tracked-only --out /tmp/phase3-gate2-independent-review-r5/ret001
-m unittest tests.schema.test_set_screw_shaft_collar tests.typed_cad_ir.test_axis_mapping tests.typed_cad_ir.test_schema_contract tests.cad_compilation.test_handoff tests.cad_compilation.test_compiler tests.integration.test_pipeline tests.integration.test_schema_to_ir tests.retrieval.test_ret005_pool tests.integration.test_ret005_pool_runner tests.demo.test_ret005_pool_server tests.integration.test_ret006_paired_runner -v
-m tests.cad_compilation.test_handoff
```

- CAD v2 26/26，实验旧轨 5/5。
- 常规矩阵 6/6、Oracle 12/12。
- GOPR JSON 断言 local_contract，离线规格映射与本地契约各 6/6。
- 轴环等价性目录 15/15、规则拒绝 8/8、变形 2/2、缺陷定位与跨拓扑各 1/1、B 层 620/620。
- RET-001 15 行、660/660，阶段 2 原报告和跟踪报告 SHA-256 前后一致。
- 旧轨 301 项中 300 通过、1 项既有样本数不足跳过。handoff 通过。

终检 `git status --short` 输出 0 字节，HEAD 保持精确候选。真实模型调用为 0。
