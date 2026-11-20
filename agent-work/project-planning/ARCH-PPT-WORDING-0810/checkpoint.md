# ARCH-PPT-WORDING-0810

- 日期：2026-11-20；执行：Codex；基线：main `e1fe1ec`。
- 状态：done（指定页面文案修改，不是新实验或架构验收）。
- 输入与交付：`/Users/syd/Desktop/参数化CAD_导师汇报_20261120.pptx`；用户要求使用humanizer直接修改第8至10页。
- 页码核对：第8页为交付流程，第9页为截图中的实验汇总，第10页为真实C0/C1与离线参考池。按实际内容对应用户要求，未扩大到其他页。
- 输出工作区：`artifacts/generated/architecture-review-ppt/wording-revision_20261120/`（ignored）。最终导出为`exports/wording-revision_20261120_20261120_230142_native_charts_tables.pptx`，相同字节已写回桌面输入路径。
- 原文件备份：工作区`sources/source.pptx`，SHA-256=`a162228cdf9feab900c0ad972388b4ad52526cf1db8e133fd0094e22b63ad664`。
- 交付SHA-256：`cfcc33999493217d04b0c21a9201e282357a7eb6d9a3f8387534ba2b94420fe2`。

## 修改与证据边界

- 第8页：写清参数建模、实体/几何检查、STEP回读和下载；失败不提供上次结果；保留运行记录、环形近似螺纹及未完成工程认证的限制。
- 第9页：原生表格改成“验证目的 / 怎么验证 / 结果与结论”，避免以测试数量代替实验意义；1,709/1,717、8项跳过及RET-005专项159项、1项跳过仍保留为既有记录，不推算或重跑。
- 第10页：说明只改变有无参考、两条输入在两条件下分别发生什么，以及这些结果为何不能证明检索收益；区分RET-004真实模型与RET-005的FakeTransport预置响应。
- 未使用RET-006最终数据。未改唯一页面主稿、生产代码、正式gate、历史batch、原始技术方案或其他页面。

## handoff_successor_check

- predecessor=ARCH-PPT-PRODUCTION，checkpoint和交付记录已读；桌面文件实际SHA与原交付相同，但始终以桌面PPT为导入源。
- files_format=完整读取当前32页正文；roundtrip导入与原生表格元数据可用。
- core_rerun=`python3 docs/research/architecture-review-ppt/check-materials.py`通过：6文档、58链接、五部分/23单元、19 PNG、6 SVG。
- normal_case=原主稿和提纲返回23个对齐单元。
- failure_case=内存中将C14改成C99被ValueError拒绝；未改任何原稿。
- interface=只润色当前PPT的指定页，用户已授权直接修改；其他页逐字节保留。
- limits=单族、小样本、预置响应、未做制造级认证等边界保留。
- result=pass（低风险文案与排版定向复核）。

## 验证与中枢复核

- ppt-master attribution_guard退出0；Edit Native PPTX roundtrip导入并编辑选定页，没有重建整套。
- `svg_quality_checker.py <workspace> --roundtrip --json`通过，无错误/警告；最终导出32页，passthrough=29、rebuilt=3，postflight/quality gate均passed。
- `pptx_delivery_check.py <final.pptx>`通过：ZIP、关系、32页、0备注、0 errors/advisories；第9页仍为原生表格。
- `source_to_md/ppt_to_md.py`读回最终文字；ZIP逐部件比较，只有`ppt/slides/slide8.xml`、`slide9.xml`、`slide10.xml`变化，其他部件字节相同。
- LibreOffice转PDF、Poppler渲染第8至10页并逐页目检；修复第10页右栏“运行次数”自动换行后复看第9、10页。第8页两版XML字节相同，沿用本轮已检查渲染。中文无缺字、遮挡或截断。
- 桌面文件写回前确认仍为原SHA，写回后确认SHA与最终导出相同；保留原文件备份。
- QA、最终readback、delivery JSON、integrity JSON、导入与编辑SVG及逐页预览在ignored工作区。没有PowerPoint原生应用验收；跨设备字体仍需目标系统支持。

## handoff_self_check

- changed=桌面PPT第8至10页、ignored修改源与预览；PROJECT_PLAN及本checkpoint，随后追加WORKLOG提交回执。
- commands=材料检查及内存正负例、roundtrip checker/export、delivery check、最终文字读回、LibreOffice/Poppler渲染、ZIP全包差异、交付SHA核对、git diff --check。
- confirmed=指定3页文案与原生表格可读可编辑，其余29页及所有非目标部件不变；未新增实验结果。
- unresolved=未做PowerPoint原生应用或跨设备字体验收；没有运行模型、网络或CAD。
- next_agent_focus=用户继续修改时，从桌面当前PPT或本次最终交付重新导入，不能用早期全量SVG覆盖用户修改；新实验仍需独立授权。
