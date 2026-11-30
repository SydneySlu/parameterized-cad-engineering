# 阶段 4 实现冻结独立只读复核回执（首轮 BLOCK）

暂不签收提交 0296b69bb287d074f30a1f68e8b89f16b07ce8ba，正式三轮离线运行授权条件未满足。

发现一项会把测量歧义计作缺陷命中的实质问题。最小验收判据是：对单实体中一侧耳孔存在多个候选轴、另一侧只有一个候选轴的正常与 STEP 回读几何，测量结果应为 unverifiable；评分不能将其算作缺陷命中。须补充覆盖该反例的回归，再定向复验测量和评分。
审查项	判定	结果
1. 变更边界与路径	PASS	9457566..0296b69 恰为 17 个预期文件；累计 eb81bc8..0296b69 为 18 项，含已归档的数据冻结复核回执。冻结数据零差异，指定旧代码、测试、正式文档、阶段 2/3 文件、快照和 venv 均无差异。改动文件未发现个人本机绝对路径。`git diff --check` 通过。
2. 插座映射与阶段范围	PASS	插座包仅增加 socket.bottom_fillet_radius → cup-profile / parameter:points / realizes / locked。原 7 项需求、18 条绑定、构造拓扑与规则保持不变，底圆角限点专项通过。未发现修复控制器、自动补丁或其他阶段 5 功能。
3. 验证与评分逻辑	BLOCK	合成叉头为有效单实体，一侧耳有两个候选 Y 轴圆柱、另一侧一个。原生与 STEP 回读均返回 through=False、轴高状态 fail，实际值仍为 [24.0]，符合值也是 24.0。冻结测量契约要求多解记 unverifiable。此外，评分命中函数对该 fail 和匹配的实际值会返回命中，可能造成假阳性。相关路径见 `src/cadv2/verification/surfaces.py:57`、`src/cadv2/verification/measure.py:43`、`experiments/exp2_validation/score.py:92`。
4. 方案 1 证据链与受控烟测	PASS	CLI 烟测覆盖正确、缺陷、规则拒绝及受控超时。80 个名额均有终态，逐行事件通过冻结 Schema，summary 与独立重算一致，零外部预算。超时失败 JSON 的字段、路径、大小和 SHA-256 与事件输出一致。篡改或删除失败 JSON、事件流及测量观测后，评分均以非零退出，未产出分数。标签、配对键、重复键、非有限数和越界输入的前置探针均拒绝，零 CAD 动作、零 STEP。受控运行异常专项也通过。
5. 全量 11 项回归	PASS	下表列出实际结果。正式三轮批次未运行。
#	回归	实测结果
1	旧轨 11 模块	301 项，300 通过，1 项既有 skip。skip 原因为受控样本少于测试所需的 6 个 ID。
2	CAD handoff	退出码 0，合法目录行构造成功，非法第二螺钉被规则拒绝。
3	RET-001 tracked-only	15 行，660/660 通过，0 失败。manifest、verification report、manifest schema 和 IR schema 的 SHA-256 均与阶段 4 基线一致。
4	轴环等价性	目录 15/15，拒绝 8/8，B 层 620/620，变形 2/2，缺陷定位 1/1，跨拓扑 1/1。
5	GOPR	决策为 local_contract，离线映射 6/6，本地契约 6/6。
6	tests/cadv2	38/38 通过。
7	experiments/exp1_legacy	5/5 通过。
8	阶段 3 实验一	6/6 名额通过，三族两轨覆盖分别为 8/8、5/5、7/7，Oracle 12/12。
9	尾件显式与默认入口	两入口均退出码 0，名义与变形各 17/17，绑定各 404 项。
10	tests/phase4	12/12 通过。运行前后 work/stage4 文件清单和哈希一致。
11	差异空白检查	git diff --check a30087ab..0296b69 通过。
受控烟测曾在并行运行 CAD 回归时出现一次非注入轴环超时。串行重跑后该候选通过，受控超时样本仍按预期落盘。全程未发起真实模型调用或外部 HTTP 调用。
分支为 codex/phase-4-benchmark-exp2，`HEAD` 为 0296b69bb287d074f30a1f68e8b89f16b07ce8ba。`main` 与 phase-3-done 均为 a30087ab48e485adc8a93e7f8f8dbed4a8d287d3。`git status --short` 输出 0 字节。复核脚本、探针和产物均在 /tmp/phase4-impl-freeze-independent-review/。
