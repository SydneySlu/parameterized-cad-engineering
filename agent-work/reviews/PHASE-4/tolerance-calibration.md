# 容差校准与逐例预验证

固定环境为 macOS arm64、Python 3.11.18、CadQuery 2.3.0、OCP 7.9.3.0、NumPy 1.26.4、jsonschema 4.26.0。

校准样件与正式 25 个候选分账：轴环孔径 20、导轨长 300、叉头横向圆柱半径 2.2 的解析件、插座深 85、尾件弦孔距 10.35。逐件真实构造、导出并重新回读，比较原生与 STEP 同一测量结果。详细数值和最大波动见 [逐例证据](prevalidation-v1.json)。校准与三轮预验证都在忽略目录运行。固定既有量测容差，独立设置噪声上限并验证阈值内、边界、超界三个数值判例。布尔／整数按精确语义判定。冻结的容差是判读阈值，禁止用作制造公差。

三轮均为临时探针预验证。使用冻结 CAD 执行器做原生复建与 STEP 往返，另外独立导入 STEP 并在两种介质上逐项测量。每轮 25×2 状态均通过 A，10 个正确候选的两态逐项通过，10 个 B 类名义样件均有预标注的实测失败，5 个 C 类名义全过 A+B 且变形失败，5 个规则控制在构建前得到期望错误码、零原生构建、零 STEP。三轮同一候选的图哈希和逐项判定一致，原生与 STEP 判定一致。STEP 内容哈希按各轮实物记录。

## 族预算

按名义、变形及二者测量全流程的单候选实测最大值设独立进程的上限，取至少三倍余量后向上留档。耗时为秒。正式批次无自动重试。参考读取与构建开销另列，运行时校验仍按该族 cap。单轮重复使用同一候选哈希的已完成证据。

| 族 | 最大候选全程 | 最大单态构建／回读 | 最大单态测量 | 冻结超时秒 |
|---|---:|---:|---:|---:|
| set_screw_shaft_collar | 0.516 | 0.347 | 0.011 | 5 |
| slotted_din_rail_th35_7_5 | 0.562 | 0.342 | 0.019 | 5 |
| clevis_fork_head | 0.359 | 0.157 | 0.025 | 5 |
| speaker_pole_mount_socket | 0.493 | 0.094 | 0.160 | 5 |
| stop_bar_tailpiece | 8.883 | 2.905 | 1.707 | 40 |

## 正式候选的冻结缺陷实测

候选短 ID 只为回执阅读，完整映射在评分清单。编号与标签不得进入执行视图。缺陷分母每个候选登记一个因果缺陷项，伴随失败与不可验证仍保留逐项结果。C 空转的执行证据是期望变化严格超过容差、实测变化落在零附近并据此判失败。

| 族 | ID 前缀 | 类别 | 预标注项 | 三轮稳定读数 |
|---|---|---|---|---|
| set_screw_shaft_collar | 0300c4e0 | hole_position | primary_angle | `{"observed":20.0,"expected":0,"state":"nominal"}` |
| slotted_din_rail_th35_7_5 | 0867f638 | dimension | rail.length | `{"observed":52.0,"expected":50,"state":"nominal"}` |
| slotted_din_rail_th35_7_5 | 1ff340a3 | parameter_noop | rail.length | `{"observed":100.0,"expected":50,"state":"variation","primary":"rail.length","expected_delta":-50,"actual_delta":0.0}` |
| stop_bar_tailpiece | 41475bdb | missing_hole | stop_bar.strings_through | `{"observed":false,"expected":true,"state":"nominal"}` |
| slotted_din_rail_th35_7_5 | 569a3920 | missing_slot | rail.slot_count | `{"observed":3,"expected":4,"state":"nominal"}` |
| clevis_fork_head | 615935b0 | dimension | clevis.pin_hole_diameter | `{"observed":[5.5,5.5],"expected":6.0,"state":"nominal"}` |
| set_screw_shaft_collar | 7bc1192a | hole_position | primary_center | `{"observed":11.000000000000002,"expected":10.0,"state":"nominal"}` |
| stop_bar_tailpiece | 7d10f3eb | dimension | stop_bar.web_diameter | `{"observed":[2.8,2.8,2.8,2.8,2.8,2.8],"expected":3,"state":"nominal"}` |
| clevis_fork_head | 878d4f80 | hole_position | clevis.pin_hole_axis_height | `{"observed":[25.0,25.0],"expected":24.0,"state":"nominal"}` |
| speaker_pole_mount_socket | 8e43fa9c | missing_fillet | socket.bottom_fillet_radius | `{"observed":0,"expected":3,"state":"nominal"}` |
| speaker_pole_mount_socket | 92ef4ed0 | hole_position | socket.mount_hole_layout | `{"observed":false,"expected":true,"state":"nominal"}` |
| clevis_fork_head | 9f208139 | parameter_noop | clevis.total_length | `{"observed":30.604232002407997,"expected":42.738935427499996,"state":"variation","primary":"clevis.total_length","expected_delta":12.134703425099996,"actual_delta":0.0}` |
| stop_bar_tailpiece | ac7a3516 | parameter_noop | stop_bar.string_pitch | `{"observed":[10.3,10.299999999999999,10.3,10.299999999999999,10.3],"expected":10.4,"state":"variation","primary":"stop_bar.string_pitch","expected_delta":0.09999999999999964,"actual_delta":0.0}` |
| set_screw_shaft_collar | eacf77f8 | parameter_noop | bore | `{"observed":24.0,"expected":30,"state":"variation","primary":"bore","expected_delta":6,"actual_delta":0.0}` |
| speaker_pole_mount_socket | fc93c4a8 | coupling_drift | socket.flange_od | `{"observed":120.0,"expected":118.0,"state":"variation","primary":"socket.cup_depth","expected_delta":19,"actual_delta":19.0}` |

## 固定独立参考

四件 STEP 仅使用固定 BenchCAD 来源的独立构造器。核对快照清单源文件 SHA-256，使用相同参数在仓外临时目录重新导出，STEP 头时间统一为 2000-01-01T00:00:00，规范化后 4/4 与冻结参考的字节哈希相同。参考体和自产 STEP 均为 license_scope_uncertain。入口只使用参考几何的特定量测域。

| 族 | 控制值 | SHA-256 |
|---|---:|---|
| speaker_pole_mount_socket | 76 | `dfe5d32283c1e51b5db29f2a52612b0784ee1fdd47477e1b2b80f360a7058837` |
| speaker_pole_mount_socket | 95 | `6f013cdf93e2e2481bd817d3fb7d8da0d4fc5834796074224fe8cd8be925915f` |
| stop_bar_tailpiece | 10.3 | `37e14a3858cb64f59972deaa032b59c567ecf625de45a2312de60b7dacfb5d66` |
| stop_bar_tailpiece | 10.4 | `4bdb6bfd511ac739c062c456611958788ada6f62a4c98942734b1981230e2814` |
