# BenchCAD 2.0 来源与许可矩阵

阶段 2 数据核查使用 BenchCAD 2.0 提交 `035f467142888edfd0bd7cd73906f9b155c8f43c` 的 raw 快照。对清单内 **217/217** 个文件复核字节数、SHA-256 和 Git blob SHA，证据子集在 [benchcad-results.json](benchcad-results.json) 的 `snapshot.review_files` 中。快照口径为 `reproducibility_partial`。本次上游状态取自固定快照的 `docs/STATUS.md`，其中记录 **0 release-qualified**。 [上游快照](https://github.com/BenchCAD-org/benchcad-2/tree/035f467142888edfd0bd7cd73906f9b155c8f43c)

| 资产类别 | 条款或状态 | 在本阶段的用途 |
|---|---|---|
| `part.py`、`spec.py`、`family.json` 及框架代码 | 固定版 `README.md` 许可段明确“Code and designs are MIT licensed”。`LICENSE` 正文为 MIT，附记区分 BenchCAD 代码与数据。再分发 MIT 源码时需保留版权和许可声明 | 运行固定源码并审计参数规则，记录文件、哈希、测量与终态 |
| 官方已发布数据资产 | 固定版 `LICENSE` 和 `README.md` 单列 CC BY 4.0。八个候选均未核实具体已发布数据条目、版本或文件级授权，也没有下载数据集 | 本阶段不用发布数据资产。以后使用具体 CC BY 4.0 文件需核验资产适用条款，保留署名、来源、许可链接和修改说明 |
| 自产 STEP、上游预览及第三方参考原件 | `license_scope_uncertain` | 自产 STEP 仅用于本地审计，留在 `work/stage2/benchcad/`。上游预览和供应商图纸、STEP、截图、SLDPRT 等未复制或加入候选提交 |

| 目录 | 固定快照状态 | 规格证据及第三方边界 |
|---|---|---|
| `slotted_din_rail` | `MERGED`；family ID 为 `slotted_din_rail_th35_7_5` | `spec.py` 固定 DN-R35S 目录行及 TH35 名义截面。AutomationDirect 图纸与 EN 60715 原件授权待核，内部测量使用版本化参数值。 |
| `clevis_fork_head` | `MERGED` | `spec.py` 固定 Ganter DIN 71752 目录。`NOTES.md` 记录厂家 M4 STEP 及哈希。厂家 STEP 与图纸授权未核实，本次只运行 BenchCAD 构造器。 |
| `speaker_pole_mount_socket` | `MERGED` | `family.json`、`spec.py` 区分 Penn Elcom／Adam Hall 目录与比例项。厂家图纸和零售页面素材授权待核。封底与四孔用于本地几何核查。 |
| `stop_bar_tailpiece` | 未列入固定快照状态表 | `spec.py`、`NOTES.md` 引 Gotoh GE101Z／GE101A 等图纸，保留出处及公制与英制柱距的区别。外部图纸和零售素材授权待核，现有结果仅限定点 GE101Z 名义尺寸和已声明变形。 |
| `metric_plastic_cable_gland` | 未列入固定快照状态表 | `spec.py` 引 LAPP SKINTOP ST-M DB53111000EN v17 和 EN 60423。原始目录授权待核。代码采用环状近似螺纹，目录总长与实测偏差见决策表。 |
| `minifix_cam_housing` | 未列入固定快照状态表 | Häfele 安装尺寸可追溯到固定 `spec.py`。内部结构依赖 `NOTES.md` 所列 SKU 未核实的第三方 SLDPRT，权利链待澄清。只保留已实跑的本地来源核查，暂缓终选。 |
| `single_row_deep_groove_ball_bearing` | 未列入固定快照状态表 | ISO 15／SKF 是边界尺寸来源。6000 球参数有 TraceParts 图示校准成分，沟槽形状为比例构造。图像与原始 CAD 待核许可，仅把 `outer_ring` 作为条件切片。 |
| `t_handle_ball_lock_pin` | 未列入固定快照状态表 | `spec.py` 固定 Elesa+Ganter GN 113.8 的目录行。原始数据表素材待核许可。切片的端部倒角及锁球凹穴是代码内注明的比例构造，验收范围限 `shaft` 几何。 |

固定快照中未发现这八族单独的许可证文件。上游状态表未列出的五族只确认固定提交内存在源码。两项许可依据及出处详见 [MIT 与数据许可附记](https://github.com/BenchCAD-org/benchcad-2/blob/035f467142888edfd0bd7cd73906f9b155c8f43c/LICENSE) 和 [README 许可段](https://github.com/BenchCAD-org/benchcad-2/blob/035f467142888edfd0bd7cd73906f9b155c8f43c/README.md#license)。
