# 阶段 2 轴环双轨等价性与跨拓扑验证

状态为 `review`。本记录由验证执行者出具，交独立只读复核。起点为 `eaf077aa2347a74034b063f625780a457de19efe`。核查对象为同一输入下旧 Schema、IR 和编译入口，以及新知识包、v1 图和共享执行器。

## 实跑结论

| 验收项 | 结果 |
|---|---|
| 冻结目录 A 层 | 15/15。两轨各行均完成两次原生构造和一次有效单 solid、单 shell 的 STEP 回读。每轨原生摘要精确重复。两轨原生摘要的包围盒、体积、排序面面积和边长最大绝对差均为 0。 |
| B 层 | 620/620 条通过。15 行 × 两轨 × 原生与回读，每个实例 10 项，双径向孔实例追加 5 项。共 560 条几何观测和 60 条目录螺钉长度核对。 |
| 前置规则 | 8/8。两轨阶段、错误码、字段及消息一致，底座构造计数均为 0，每例均无产物。 |
| C 层 | 2/2，双轨原生与回读均通过。24→30 mm 的外径增 5 mm、壁厚减 0.5 mm，宽度、主孔角位、居中、公称径及孔数保持。70→80 mm 的孔数由 1 增至 2，新增 135° 径向孔，宽度增 2 mm，主孔轴向位置随中面移动 1 mm，壁厚和目录螺钉长度保持。 |
| 植入偏移 | 1/1。主孔从 0° 变为 20° 后，原生有效、几何重复和 STEP 回读均通过。B 层只有 `primary_angle` 失败，绑定定位到 `primary-angle`。修正该字段后，两种介质全部原始需求通过。 |
| 跨拓扑 | 1/1。名称及节点顺序被改变的合成图，与 GOPR 块体探针和新轴环共用执行器及注册表。16 × 12 × 8 mm 块体上实测两处直径均为 2 mm 的孔。盲孔位于 (-4, 2) mm、深 3 mm。通孔位于 (3, -2) mm、深 8 mm。两孔原生和回读测量一致。 |

## 判定与复跑

目录输入来自 `agent-work/data/RET-001-retrieval-manifest/inputs/`。独立期望使用 `tests/cadv2/shaft_collar_cases.py` 中从冻结目录与 IR 规范取得的数值。原生、回读与两轨横向比较使用冻结 `CAD-006.geometry-comparison.v1`。B 层从 B-rep 圆柱面、包围盒及实体分类与径向线段相交取得几何值，长度和角度容差分别为 0.00001 mm 和 0.00001°。孔计数及贯通结果精确相符。C 层以同一固定目录的基准和变形观测计算差分，只改变原始输入中的孔径。

在仓库根目录复跑，下列输出目录须是新目录。文内路径均相对仓库根目录。

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.
CAD_PY=work/benchcad-output/venv/bin/python
"$CAD_PY" -m tests.cad_compilation.test_handoff
"$CAD_PY" agent-work/reviews/PHASE-2/verify_ret001.py --tracked-only
"$CAD_PY" -m unittest tests.cadv2.test_cross_topology -v
"$CAD_PY" -m tests.cadv2.run_equivalence --out work/stage2/equivalence-review
```

环境为 macOS arm64、Python 3.11.18、CadQuery 2.3.0、OCP 7.9.3.0、NumPy 1.26.4 和 jsonschema 4.26.0。handoff 的合法构造及旧规则拒绝均通过。RET-001 隔离校验实跑 15 行、660 条检查，零失败。原始运行 JSON 和 STEP 在 `work/stage2/`，跟踪摘要为同目录的 `equivalence-results.json`，记录实际运行位置及 JSON SHA-256。

环形近似孔径是冻结模型的几何证据。真实螺旋牙与制造公差未验证。螺钉长度只核对旧 IR 和新知识包的规范化目录值。B 层测量范围限定在已知轴环和块体探针。STEP 哈希用于定位产物。
