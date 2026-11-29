# 阶段 2 三次独立只读复核回执

**PASS。** 候选 `6560d6e0d87184e6754b0785185e2f24ef5dbfe8` 已修复二次复核发现的唯一阻塞点，指定回归全部通过。同意冻结共享操作契约 v1，并进入初验与终验。

| 快速复验项 | 判定与证据 |
|---|---|
| 1. 五文件增量与路径卫生 | **通过。** `03ca754..6560d6e` 恰为 1 新增、4 修改。相对 `eaf077a` 的 35 个文件均为允许范围内的新增，冻结路径零触碰。两个范围的 `git diff --check` 均通过，三份 Markdown 未发现本机绝对路径。二次 `BLOCK` 归档的锚点与阻塞原因吻合。交接页原第 61 行仍把父提交 `1d72aef` 写作最新候选。已核对两提交之间仅有回执与交接文档变化，本轮实跑锚定 `6560d6e`。 |
| 2. 全绑定角色可达性 | **通过。** 校验从 `Graph.result` 计算传递依赖闭包，对每条有效引用先检查可达性，再检查角色与可变性，最后写入索引。独立探针覆盖四种死分支角色与可变性组合，全部返回 `UNREACHABLE_BINDING`，构造调用为零且无输出。结果节点和传递依赖上的合法 `supports + locked` 均进入 `by_requirement` 与 `by_node`，可达的 `supports + editable` 仍返回 `INVALID_BINDING`。校验源码位于 `src/cadv2/validate.py:146`，契约条款位于 `agent-work/typed-cad-ir/PHASE-2/operation-contract-v1.md:26`。 |
| 3. 只读单测与防回归 | **通过。** CAD v2 单测从仓库根直接运行，13/13 通过。GOPR、等价性及旧轨 11 模块均退出 0，未发现新增回归。 |

五文件清单为新增 `agent-work/reviews/PHASE-2/independent-review-second-block.md`，修改 `agent-work/reviews/PHASE-2/pre-review-handoff.md`、`agent-work/typed-cad-ir/PHASE-2/operation-contract-v1.md`、`src/cadv2/validate.py` 和 `tests/cadv2/test_contract.py`。

## 复跑命令与结果

使用冻结 `CAD_PY`，设置 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.`。运行时禁止联网和写入仓库，产物位于复核方临时目录 `/tmp/phase2-independent-review-r3/`。

| 命令 | 原始结果摘要 |
|---|---|
| `"$CAD_PY" /tmp/phase2-independent-review-r3/binding-probe.py` | 退出 0，死分支拒绝与合法绑定入索引断言全部通过。日志：`/tmp/phase2-independent-review-r3/binding.log`。 |
| `"$CAD_PY" -m unittest discover -s tests/cadv2 -v` | `Ran 13 tests`，`OK`。日志：`/tmp/phase2-independent-review-r3/cadv2.log`。 |
| `"$CAD_PY" -m cadv2.probes.gopr`，使用指定离线快照，输出至 `gopr/` | `gate=local_contract local_pass=True`。逐条核对 JSON，离线规格映射和本地契约各 6/6。结果：`/tmp/phase2-independent-review-r3/gopr/gopr-results.json`。 |
| `"$CAD_PY" -m tests.cadv2.run_equivalence`，输出至 `equivalence/` | 目录 15/15、规则拒绝 8/8、B 层 620/620、C 层 2/2、20° 偏移定位 1/1、跨拓扑 1/1。结果：`/tmp/phase2-independent-review-r3/equivalence/equivalence-results.json`。 |
| `"$CAD_PY" /tmp/phase2-independent-review-r3/legacy-regression.py` | `Ran 301 tests`，`OK (skipped=1)`，即 300 通过。既有跳过项要求至少 6 个 manifest 样本。包装器仅将 4 个硬编码的临时输出路径重定向到本轮目录。日志：`/tmp/phase2-independent-review-r3/legacy.log`。 |

最终 `git status --short` 无输出（0 字节），工作区干净，HEAD 仍为指定候选。状态日志：`/tmp/phase2-independent-review-r3/git-status-final.log`。
