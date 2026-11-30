# 阶段 4 实现冻结回执

2026-12-01 · `RESEARCH-PHASE-4` · 统筹 Agent B · 状态 `review`，停在实现冻结二轮定向复验交接点。

## 首轮阻断与定向返修

[首轮独立复核回执](impl-freeze-independent-review-first-block.md)对 `0296b69bb287d074f30a1f68e8b89f16b07ce8ba` 的第 3 项裁定 `BLOCK`。测量原先丢弃多候选侧的轴信息，把无法唯一配对当成不贯通。评分又将轴高仍为标称 24.0 mm 的 `fail` 算作命中。

- `surfaces.py` 保留叉头两侧候选轴及其包围跨度。任一侧多解返回 `through=null` 和 `ambiguous_clevis_ear_axes`。单侧缺候选时以跨耳壁阻挡探针区分实体阻挡和未确认轴。导轨槽端或侧壁多解、槽端复用，以及插座孔轴或基准卡位多解也单列原因。
- `measure.py` 将歧义原因传入相关义务的 `unverifiable`。只在贯通失败经几何确认时写叉头轴线义务 `fail`，并保留具体原因。
- `score.py` 要求 `geometrically_confirmed_fail`、绑定证据、冻结判据一致及实测偏离。数值需超过容差，圆周角取最短角差，布尔义务需实测反值。C 类继续核验名义通过及对应变形行为。
- 定向预检 14/14。合成叉头原生与 STEP 均为有效单实体，候选轴数量为 1 和 2，两种视图均为 `unverifiable`。评分拒绝歧义观测以及实测为 24.0 mm 或处于容差内的假阳性，接受超差正对照。冻结正确件覆盖 10/10，预标注缺陷覆盖 15/15。

## 返修提交串行验收

验收使用本回执所在提交的检出树。仓外日志目录为 `/tmp/phase4-revise-final.18qLV6/`，`commit` 记录实际检出哈希，`status` 记录命令及内容断言结果。按以下顺序串行运行，固定解释器和环境沿用历史验收。未启动正式三轮批次。

| 日志 | 核验项目 | 验收结果 |
|---|---|---|
| `01-old.log` | 旧轨 11 模块 | 300 通过，1 项既有跳过 |
| `02-handoff.log` | CAD handoff | 合法单实体，非法第二螺钉前置拒绝 |
| `03-ret.log` | RET-001 | 660/660，原归档 SHA-256 一致 |
| `04-equivalence.log` | 轴环等价性 | 目录 15/15，前置拒绝 8/8，几何 620/620，变形 2/2，缺陷和跨拓扑各 1/1 |
| `05-gopr.log` | GOPR | `local_contract`，两组各 6/6 |
| `06-cadv2.log` | CAD v2 | 38/38 |
| `07-exp1legacy.log` | 实验一旧轨 | 5/5 |
| `08-exp1.log` | 阶段 3 实验一 | 6/6，双轨双态覆盖 8/8、5/5、7/7，Oracle 12/12 |
| `09-tail-explicit.log`、`10-tail-default.log` | 尾件双入口 | 名义和变形各 17/17，各图 404 绑定 |
| `11-phase4.log` | 阶段 4 专项 | 14/14，逐例使用仓外 `TemporaryDirectory()` |
| `12-smoke-run.log`、`13-smoke-score.log` | 受控 CLI 烟测 | 四类受控样本，80 终态，Schema 和失败 JSON 哈希核验通过，汇总重算一致，外部预算为零 |

`confirm.log` 记录持久化 STEP 回读、烟测逐项断言与最终卫生检查。冻结数据、已验绿的插座映射和其余红线路径沿用 `0296b69`。正式批次与合入仍待二轮定向复验及后续授权。

## 依据与变更

- 数据冻结 `eb81bc821ad1720ffc222e884469fdc43a00335f` 经[独立只读复核](data-freeze-independent-review-pass.md)签收。负责人在复工指令中批准方案 1，解除 `9457566dd5c458f4fbbc65c511b4d876b9f44d7d` 记录的 Schema 阻断。由本回执所在提交标识实现复核候选。
- 公共读取严格解析 UTF-8 JSON，拒绝重复键、非有限数值及 NUL，使用冻结哈希约束输入字段和值，使用目录文件描述符和无符号链接打开方式核验相对产物路径。终态沿用冻结事件字段。失败 JSON 独立保存 `status`、`stage`、`error_type`、`message`，事件以 `outputs` 绑定路径、字节数与 SHA-256。评分前按冻结 Schema 逐行验证事件，并交叉检查失败 JSON 字段、状态与哈希。
- 唯一知识包差异位于 [插座绑定](../../../src/cadv2/packs/speaker_pole_mount_socket/__init__.py)，新增 `socket.bottom_fillet_radius → cup-profile / parameter:points / realizes / locked`。专项测试核验传递可达、原 7 项需求对应的 18 条绑定、拓扑及 ADR-0031 三项不变量。布局子检查引用既有 BCD 绑定。
- [验证层](../../../src/cadv2/verification/)读取五族 B-Rep，逐项保留测量、状态和容差证据。四份参考 STEP 仅规范化头部 `FILE_NAME` 时间戳后验哈希。轴环目录螺钉长度单列。A 核对构建、单实体与回读，AB 核对独立测量，ABC 使用同候选的两态响应检查变化、保持及联动。
- [盲测入口](../../../experiments/exp2_validation/run.py)分离构造和测量子进程，沙箱拒绝仓内标签、Git、校准证据和网络访问。按族 5/40 秒限制，无自动重试。实际动作开始即落盘，`execute()` 双原生构建单独计数。[评分入口](../../../experiments/exp2_validation/score.py)先验观测锁，再读标签，从原始事件生成 80 名额、24 分组的汇总。阶段 4 专项覆盖标签读拒绝、执行端标签不可用复跑、同几何改变目录声明和同声明改变几何。
- 冻结数据、共享核心与其余知识包、历史测试和实验、正式文档及 `main` 保持原样。冻结资产留在本地，STEP 许可为 `license_scope_uncertain`。

## 首次实现冻结的验收记录

从仓库根目录，使用 `work/benchcad-output/venv/bin/python`，仓外 `TMPDIR`，`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.`。已核对 BenchCAD 固定快照和 GOPR 校验和。完整命令见[启动单第 4 节](phase4-launch-charter.md#4-四个暂停点与全量回归)。正式入口在本阶段仅用选定样本执行，另见下文。预验收日志在 `/tmp/phase4-accept.o1h4i4/`。

| 验收入口 | 预验收实测 |
|---|---|
| 旧轨 11 模块 | 300 通过，1 既有 skip |
| CAD handoff | 退出 0，合法单实体，非法第二螺钉拒绝 |
| RET-001 `--tracked-only` | 15 行，660/660，原归档 SHA-256 不变 |
| 轴环等价性 | 目录 15/15，拒绝 8/8，B 620/620，变形 2/2，偏移与跨拓扑各 1/1 |
| GOPR | `local_contract`，两组各 6/6 |
| CAD v2 | 38/38 |
| 实验旧轨 | 5/5 |
| 实验一 | 6/6，双轨双态覆盖 8/8、5/5、7/7，Oracle 12/12 |
| 尾件显式与默认入口 | 两入口均为双态各 17/17，拒绝前置且零构建、零 STEP |
| 阶段 4 专项 | 12 个测试方法，包含五族正反例、五个规则控制和作用域对抗 |
| 受控 CLI 烟测 | 执行与评分退出 0，独立回算 80 名额、24 分组 |

实验一与尾件共 16 份持久化 STEP 由独立进程回读为有效单实体。实验一附带 LOC 字段属于非权威副产品，未单独运行当前工作树的 `loc_accounting.py`。

烟测使用下列四个样本 ID，参数均为 `--sample`，最后一个 ID 同时传给 `--inject-timeout`。评分使用冻结标签、新建独立输出目录及烟测观测目录。其余 70 个名额记为 `not_run`。

- `2c6a6e31-04ad-413e-a425-23a7c4db4039`，正确尾件，三层通过。
- `0300c4e0-1256-4667-a256-7359675f95dc`，轴环角度缺陷，A 通过、AB 与 ABC 检出。
- `1217ae3d-5135-46ef-b060-a12c2210ce21`，导轨规则前置拒绝。
- `1ff340a3-c19a-4f9f-a6e3-5b64ab0ea61b`，受控超时，A 超时、后续两层阻断，零 STEP。

烟测实际 8 次原生构建、0 次参考构建、8 次测量、4 次 STEP 写出与 10 次 STEP 读取。全部事件通过冻结 Schema。超时 JSON 的四字段、大小与 SHA-256 校验通过，观测锁覆盖事件和产物。事件重算与评分 `summary.json` 一致。模型调用、HTTP、token 与费用均为 0。

## 暂停与待签批参数

独立复核需核验本提交、冻结路径、原始日志、打点、分母和真值隔离，并用受控子集复跑至少一条核心命令。尚待负责人批准正式运行、复核人和产物留存范围。

申请在同一固定环境运行三轮，每轮 25 候选、5 规则控制和 80 名额。每轮新进程、新仓外输出目录、无共享可写缓存。使用 `python -m experiments.exp2_validation.run --manifest agent-work/data/PHASE-4/run-manifest-v1.json --out <独立观测目录>`。每轮观测锁定后，由独立评分执行 `python -m experiments.exp2_validation.score --labels agent-work/data/PHASE-4/evaluator-labels-v1.json --observations <独立观测目录> --out <独立评分目录>`。正式参数无样本筛选或超时注入。按族 5/5/5/5/40 秒，尝试次数 1，外部预算为零。申请仓外保留事件、独立失败 JSON、观测锁、各轮评分和 STEP 供复核。在闸门 3 分列核验跨三轮噪声及判定一致性、轮内原生/STEP 一致性、正确控制零误拒和零意外不可测、B/C 独有检出及规则组。

三轮一致性在三份独立观测就绪后复核。受控烟测只验证执行和重算链路。正式三轮批次与合入仍停在授权边界。
