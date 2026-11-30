# 阶段 3 全量候选独立只读终审二轮回执

**BLOCK。** 精确候选 `d58f6ef2fc02540473f6d8d59dc0d4de16c84ae5` 已通过首轮具名反例复验，9 条指定复跑及默认尾件入口全部退出 0。尾件 CLI 仍有一条可复现的失败报告丢失路径，暂缓移交 Codex 中枢终验及合入 `main`。

**阻断缺陷**　只把仓外需求副本的 `conflict_case.expected_error_code` 改为 JSON 数值 `1e400`。解析得到的 `inf` 通过前置校验并进入冲突结果。程序生成两份 STEP 后，在 `json.dumps(..., allow_nan=False)` 处抛出 `ValueError`，退出 1，缺失 `stop-bar-results.json`。须在构建前校验预期错误码为非空字符串，并让该反例落盘 `requirements_validation`、生成 0 份 STEP。 [读取错误码的源码（候选行 272）](../../data/PHASE-3/run_stop_bar.py#L272) · [反例副本](/tmp/phase3-final-independent-review-r2/extra/nonfinite-code.json) · [实跑日志](/tmp/phase3-final-independent-review-r2/extra/nonfinite-code.log)

| 复验项 | 判定 | 独立实测 |
|---|---|---|
| 1. 增量、归档与路径 | PASS | 严格限于指定 4 文件。共享核心、五族生产代码、实验旧轨、`run_exp1.py`、`loc_accounting.py`、两份冻结 JSON 和冻结路径均零差异。首轮归档仅将两处源码链接改为仓库相对路径。累计 33 个变更文件未检出个人绝对路径，`git diff --check` 通过。 |
| 2. 尾件 CLI 与失败落盘 | BLOCK | 双入口各退出 0，每件 17/17，每图 404 条绑定全部可达。原始删项、换组、亚容差及宽容差、重复键、布尔值等共 13 个反例均前置退出 1、零构建、零 STEP，落盘 `status=fail`、`passed=false`、`stage=requirements_validation`、异常类型和具体原因。构建 `RuntimeError` 注入也完整落盘。合法覆盖中，总长期望错配降至 16/17，错码和反向差值分别触发失败。实测变化为 0 和 +0.00075 mm 均退出 1，`changes.passed=false`，保留诊断 STEP。额外反例仍丢失报告。 |
| 3. LOC 与只读卫生 | PASS | 共享核心 3A/3B 为 47/51，旧轨 202，3A 新轨 370，3B 尾件 186。旧轨测试 123，CAD v2 3A/3B 测试净增 448/302，3B 较上轮 +118。尾件入口有效行 215 → 291。两套单测在禁止写入仓库的环境中通过，临时产物均定向仓外。 |
| 4. 精确提交复跑 | PASS | 9 条命令及默认尾件入口全部退出 0。16 份报告所列 STEP 均在生成进程退出后独立回读为有效单实体。 |

[首轮反例复验日志](/tmp/phase3-final-independent-review-r2/stop-review.log) · [绑定、STEP 回读与 LOC 复算](/tmp/phase3-final-independent-review-r2/report-and-loc.log)

## 九条全量复跑

| 命令 | 退出码 | 实测结果 |
|---|---:|---|
| `unittest discover -s tests/cadv2 -v` | 0 | 38/38 |
| `unittest discover -s experiments/exp1_legacy -v` | 0 | 5/5 |
| `run_exp1.py` | 0 | 6/6 名额，Oracle 12/12 |
| `run_stop_bar.py` 显式与默认入口 | 0 / 0 | 各 2 件，每件 17/17、404 条绑定可达，保持项 16/16 |
| `cadv2.probes.gopr` | 0 | `local_contract`，离线映射和本地契约各 6/6 |
| `tests.cadv2.run_equivalence` | 0 | 目录 15/15，规则 8/8，变形 2/2，偏移与跨拓扑各 1/1，B 层 620/620 |
| `verify_ret001.py --tracked-only` | 0 | 660/660，两份阶段 2 原报告 SHA-256 前后一致 |
| 旧轨 11 模块 | 0 | 301 项，300 通过，1 项既有跳过 |
| `tests.cad_compilation.test_handoff` | 0 | `status=pass`，合法构建与规则拒绝均通过 |

终检 `HEAD` 为指定候选，`main` 仍为冻结基线 `ddfa0937a73a8637f5aa1afe0e5d898a0ca38910`，`git status --short` 输出 0 字节。 [仓外回执](/tmp/phase3-final-independent-review-r2/final-independent-review-r2.md) · [终检记录](/tmp/phase3-final-independent-review-r2/final-git-status.txt)
