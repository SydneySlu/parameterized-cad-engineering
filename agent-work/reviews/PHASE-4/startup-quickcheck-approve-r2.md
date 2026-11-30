# 阶段 4 开工快检二轮回执

**裁定 `APPROVE`。** 放行进入「阶段 4 · 数据与评分契约冻结」，到数据冻结暂停点提交签收。实现须待冻结签收后启动，`main` 保持只读。

1. **双文件增量与路径卫生｜通过。** 相对 `10557bd`，仅修改启动单并新增首轮 `REVISE` 回执。归档与首轮裁定一致，相对 `a30087ab` 其余路径零改动。两份文件均无个人本机绝对路径，`git diff --check a30087ab..9e3d997` 通过。 [启动单](phase4-launch-charter.md) · [首轮回执](startup-quickcheck-revise-r1.md)
2. **实验一功能回归与历史 LOC｜通过。** 功能回归保留退出码 `0`、6/6 名额、两轨名义与变形各族覆盖 8/8、5/5、7/7、12/12 Oracle 和 STEP 回读。`run_exp1.py` 仍调用 `build_report()`，统计异常仍会导致非零退出。复核确认 47 行断言比较两个固定提交，新增 `verification/` 和插座限点映射只影响随运行产生的 LOC 数值，不会触发该断言。历史 LOC 仅在仓外临时 worktree 检出 `b3a702af` 复算，复核后清理。本轮 LOC 定向单测 1/1 通过，完整实验一矩阵留待阶段 4 验收。 [实验入口](../../data/PHASE-3/run_exp1.py#L555) · [LOC 校验](../../data/PHASE-3/loc_accounting.py#L92)
3. **插座底圆角｜附条件批复已固化。** 第 1、6 节均要求先确认原生绑定的必要性，冻结签收后仅在插座 `__init__.py` 增加到现有可达底部圆弧参数或端口的 `locked` 映射。原 7 项需求、拓扑和规则须保留，`tests/cadv2` 须零退化。合格判定取自独立 B-Rep 实测，成品端口兜底不计入特征覆盖。

**终检状态。** 分支为 `codex/phase-4-benchmark-exp2`，HEAD 为 `9e3d9970b458a893031ffaccd3a073ce5f704b64`，`git status --short` 为空。本地 `main` 和 `phase-3-done` 均指向 `a30087ab48e485adc8a93e7f8f8dbed4a8d287d3`。
