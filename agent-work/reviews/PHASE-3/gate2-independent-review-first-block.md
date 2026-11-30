# 阶段 3A 闸门 2 独立只读复核回执

结论：`BLOCK`。维持闸门 2 拦截，暂缓进入 3B。

复核基线：`97fbc2e0be676e5a0fb854ca47a8a585c9f1cf74`。

在新轨插座杯底加一个直径 **2 mm** 的贯通孔后，STEP 回读仍通过，`socket.closed_bottom` 仍为 `true`，实验整链仍退出 0 并报告 `passed=true`。

完整复核回执和原始审计产物位于 `/tmp/phase3-gate2-independent-review/gate2-independent-review.md`、`/tmp/phase3-gate2-independent-review/geometry-results.json`、`/tmp/phase3-gate2-independent-review/requirement-mismatch/exp1-results.json`、`/tmp/phase3-gate2-independent-review/loc-independent.txt`。这些仓外临时路径属于原始审计事实，按豁免口径保留。

## 必须返修

1. **补齐内特征验收。** 独立 STEP 反例复现了导轨盲槽、叉头单侧销孔堵塞、插座内底抬高、插座底穿孔和安装孔不同圆五种漏检。`socket.cup_depth` 当时按法兰下平面至外底计算，需按固定 Oracle 的开口端 `Z=2 mm` 至内底 `Z=-74 mm` 裁定为 76 mm。应按确认的基准验证内腔、底壁连续性和各孔槽的实际几何。

2. **让六个名额在失败时仍有可复查终态。** 把冻结副本中的导轨长度期望从 100 改成 101 后，命令退出 1，但旧轨 JSON 同时记录 `status=pass` 和 `passed=false`，新轨缺少 `status`，两轨覆盖率仍为 100%。注入合法构图异常则没有生成矩阵 JSON。应按冻结输入运行，为六名额保留终态和失败原因，按实测且通过计覆盖率，并核对预期拒绝原因与变形幅度。

3. **补足双轨对照与成本证据。** 旧轨三族独立构造，未调用 BenchCAD `part.py` 或 `cadv2`。`21 / 31 / 22` 是六个族函数的有效行数，其中规则为 `9 / 8 / 7`。旧轨另有 **38 行**公共实现，候选只计了其中 25 行。新轨自动统计漏掉 `_simple.py` 的 **57 行**有效实现。旧轨中间字典主要转发输入，两轨规则边界也有实跑差异。应补齐可消费的专用 IR、统一规则与计量口径，并披露缺失工时。

4. **修复契约工件和特征绑定。** 扩展 JSON 尾逗号导致解析失败，清单也缺 `boolean.intersect.v1` 与 `profile.arc_polygon.v1`。三个知识包当时把每项需求统一绑定到成品端口，应补齐逐需求的特征定位与测试。

## 独立复跑

| 检查 | 实测 |
|---|---|
| 变更边界 | 17 新增、5 修改。冻结路径零差异，`git diff --check` 通过，无个人绝对路径，无 3B 实现。 |
| Oracle | 六个合法名额以及六个变形结果均过原阈值。合法样件面数分别为导轨 `30/30`、叉头 `17/17`、插座 `13/13`，两轨一致。 |
| 共享核心 | 五文件净增 47 LOC，按 `union / intersect / arc_polygon / 共同契约适配` 拆为 `4 / 4 / 24 / 15`。未发现族专属规则进入核心。 |
| ADR-0031 | 圆弧共享截面的双拉伸、拉伸加回转均生成有效单实体并通过 STEP 回读。死绑定 8/8 返回 `UNREACHABLE_BINDING`，互换绑定顺序后 2/2 返回 `PATCH_LOCKED_TARGET`。 |
| 测试与回归 | CAD v2 17/17，实验旧轨 3/3。GOPR JSON 断言 `local_contract`，两套各 6/6。轴环等价性全过，RET-001 660/660，旧轨 301 项中 300 通过、1 skip，handoff 通过。 |

复跑进程禁止写入仓库，RET-001 显式指定仓库外 `--out`，阶段 2 报告保持原样。所有复核产物位于 `/tmp/phase3-gate2-independent-review/`。结束时 `git status --short` 输出 0 字节，HEAD 保持精确候选，真实模型调用为 0。
