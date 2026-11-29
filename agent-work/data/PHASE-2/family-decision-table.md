# 阶段 2 八族核查与终选建议

候选范围为阶段 1 固定的八个 BenchCAD 族。执行结果为 **8/8 有终态、8/8 上游 CLI 通过、8/8 规则冲突在构造前拒绝、16/16 定点原生构造及自产 STEP 回读达到有效单 solid、单 shell**。定点几何预期在 7/8 族的两个合法条件下均通过，电缆接头保留尺寸失败。终选还使用许可与适用范围。 [逐例结果](benchcad-results.json) · [许可矩阵](source-license-matrix.md)

| 目录与 family ID | 参数联动与独立几何证据 | 单实体边界及候选终态 |
|---|---|---|
| `slotted_din_rail`；`slotted_din_rail_th35_7_5` | DN-R35S 目录索引 0→3，长度 50→600 mm、槽数 2→24。截面宽 35、高 7.5、槽宽 6.3、槽距 25 mm 保持。槽数 3 的目录冲突前置拒绝。 | 整件，**推荐 1**。重复槽与目录联动提供差异。 |
| `clevis_fork_head` | DIN 71752 的 6 mm 销孔短→长版，横孔轴高 24→36 mm，销孔直径与叉口间隙均保持 6 mm。目录间隙改为 5 mm 前置拒绝。 | 整件，**推荐 2**。独立测横孔和叉槽，简化内螺纹超出本次测量。 |
| `speaker_pole_mount_socket` | 只改杯深 76→95 mm，B-rep 测得法兰外径 118 mm、4 孔 Ø6.6 mm、节圆 Ø82.6 mm 保持，中心轴采点证实封底。孔径 6 mm 前置拒绝。 | 整件，**推荐 3**。封底轴孔与法兰孔阵列同时验收。 |
| `stop_bar_tailpiece` | 只改弦孔距 10.3→10.4 mm。B-rep 保持六直轴孔与 Ø3 mm／Ø5.1 mm 阶梯，外长保持约 102 mm。把 web 孔径改为 4 mm 前置拒绝。 | 整件，**推荐 4**。曲面截面与分布孔互补，比例项沿固定 `spec.py`。 |
| `t_handle_ball_lock_pin` | GN 113.8 的 Ø5 mm 行，grip 10→20 mm。实测轴件总长 16→26 mm、轴径 5 mm、两处球窝与其共同 X 坐标 6 mm。把 pin_d 改为 6 mm 前置拒绝。 | 原整件为 5 solid。按名 `shaft` 从两次原生装配取单件，记录并应用世界变换，两次均为单位矩阵。**可选第 5 新族**，范围只含轴件，锁止功能、手柄和钢球排除。 |
| `single_row_deep_groove_ball_bearing` | 6000→6001，实测外径 26→28 mm，宽 8 mm 与一处环形沟槽保持。把外径改为 25 mm 前置拒绝。 | 两个定点原整件各 11 solid。命名 `outer_ring` 切片各为单 solid，世界变换为单位矩阵。**储备切片**，与轴环拓扑相近，内部比例与参考图像授权需保持独立口径。 |
| `metric_plastic_cable_gland` | M20 同行 relaxed→tightened，设定 C 37→34 mm，实测 36.093655→33.093655 mm，均短约 0.906345 mm，差值 −3 mm 成立。对边 25 mm 和轴向孔 Ø13 mm 保持。混用总长 36 mm 前置拒绝。 | 整件与 STEP 有效，**暂缓**。目录 C 与几何不符，保留两例失败，待上游定义或构造修正复核。 |
| `minifix_cam_housing` | 安装行 7→3，实测深 13.5→14.5 mm，法兰高 0→1 mm。把安装高度改为 16 mm 前置拒绝。 | 整件与 STEP 有效，**许可待核**。安装目录与第三方参考衍生内部几何分开留证。 |

## 负责人最终拍板

本阶段及后续核心实验正式锁定 5 族，全部运行在 `cadv2` 新架构上：

1. 新架构轴环；
2. `slotted_din_rail`；
3. `clevis_fork_head`；
4. `speaker_pole_mount_socket`；
5. `stop_bar_tailpiece`。

`t_handle_ball_lock_pin/shaft` 与 `single_row_deep_groove_ball_bearing/outer_ring` 为书面储备，本轮不纳入。 `metric_plastic_cable_gland` 因实测总长短 0.906345 mm 暂缓，`minifix_cam_housing` 因第三方 SLDPRT 来源与授权未核实暂缓。固定快照 MIT 源码仅获准用于本地科研实验。自产 STEP、供应商参考和第三方原件继续标记 `license_scope_uncertain`，对外发布或共享前另行确权。工业单实体替补条件未触发。

## 复跑与统计

从仓库根运行，指定新的输出目录。审计入口先核对环境和快照，再从固定 raw 快照根、显式使用其 `framework/`，逐族调用 `bench2 validate <directory_name> --seeds 1`。每族预设 CLI、合法基准、规则冲突、合法变体各一个名额。两次合法构造各自导出、自读、实测。位置及特征绝对容差为 0.001 mm，往返体积相对容差为 0.0001，二者是本次候选核查口径。原生构造失败、回读失败、超时和前置拒绝分别留终态。CLI 上限 180 秒，定点 worker 上限 120 秒。

```sh
PYTHONDONTWRITEBYTECODE=1 work/benchcad-output/venv/bin/python \
  agent-work/data/PHASE-2/audit_benchcad.py --out work/stage2/benchcad/review-01
```

全量复跑可加 `--family <directory_name>` 进行定向抽查。全量入口对两个预设合法条件分别检查参数规则与实际几何。用于项目内构造真值的尺寸来自固定 `spec.py` 及其中标明的名义来源，实际值从 B-rep 取证。几何尺寸一致性证据适用表中固定参数，最终族基准和样本量仍由后续阶段冻结。
