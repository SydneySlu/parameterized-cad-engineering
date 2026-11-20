# PPT 制作交接说明

任务 ID：ARCH-PPT-MATERIALS。当前完成的是页面正文和素材整理；PPT 制作尚未开始，没有创建或指派制作对话框。

## 内容主稿与制作职责

**唯一页面正文是 [presentation-content.md](presentation-content.md)。** 它按五部分承载此前讨论的主要内容。本次不需要口头讲稿或演讲备注；`speaker-notes.md` 已停用。

建议由专门制作对话框负责布局、可编辑图形、字体与图表、逐页渲染及修复。制作方应将完整主要论证组织为观众可见页面；文字较多时拆页或转成结构图，不把关键解释藏入备注，也不以极简提纲代替主稿。

C01—C23 是内容单元编号，不是页数。可以按密度拆并；编号仅用于工作包定位，不要求显示在成品页面。用户选择在当前对话框继续制作时，也使用相同主稿。

## 文件位置

- 仓库：`/Users/syd/Desktop/参数化 cad 工程辅助设计`。
- 页面正文：[presentation-content.md](presentation-content.md)。
- 配图和内容安排：[slide-outline.md](slide-outline.md)。
- 素材索引：[assets-index.md](assets-index.md)。
- 固定截图目录：[../ppt-assets/](../ppt-assets/README.md)。
- 研究来源：[ARCH-001](../ARCH-001-MULTI-FAMILY-CAD-ARCHITECTURE-LANDSCAPE-20261119.md)、[ARCH-002](../ARCH-002-VERIFIABLE-FAMILY-PORTABLE-OPERATION-GRAPH.md)。
- 整理记录：[checkpoint](../../../agent-work/project-planning/ARCH-PPT-MATERIALS/checkpoint.md)。

后续制作源文件、可编辑 PPT 和预览建议保存在被忽略的 `artifacts/generated/architecture-review-ppt/`。本轮不创建制作输出。

## 已明确的要求

1. 讲演稿指 PPT 上呈现的正文。保留此前讨论的原型设计解释、调研改进、开源选择、扩族对比、创新推导和实验指标，不要求演讲备注。
2. 五部分依次递进。第二部分重点讲调研怎样改善首族垂直性和研究区分度；相近架构可同页并列，不要求每个项目单独一页。
3. 密度过高就拆页，用原生图形或表格表达关系；不固定总页数，不把“留白”当作删除重要内容的理由。
4. 架构、流程、扩族对比和实验图使用 PPT 原生形状、文本框、表格与连接线。既有 PNG/SVG 是内容参考，不能整页贴图替代可编辑结构。
5. APP-004 截图标注 FakeTransport 离线演示；论文案例保留作者来源和图号；已完成实验保留分母与证据边界。
6. 新架构与创新是提案。扩族效率、需求检查、局部修复和强模型增量价值都是待测目标，不预填工时或提升比例。
7. 强模型官方案例补证、RET-006 最终核对暂缓，不阻塞制作；RET-006 预览本轮不作为最终成果证据。
8. 不实施新架构，不跑模型/网络/CAD，不操作历史批次，不改正式 gate、生产代码或最初的技术方案文件，不 push。

## 用户选定制作方后可复制的启动说明

下面是任务模板，保存在此不代表已经发出或启动。

```text
请制作导师汇报用的可编辑 PPT。

先确认 Git 根目录为 /Users/syd/Desktop/参数化 cad 工程辅助设计，阅读 AGENTS.md 和当前状态、计划、决策及交接约定。

材料在 docs/research/architecture-review-ppt/。先读 README.md，完整阅读 presentation-content.md；这是唯一页面正文主稿，按五部分保留了此前讨论的主要内容。本次不需要口头讲稿或演讲备注，不使用已停用的 speaker-notes.md。

再读 slide-outline.md、assets-index.md、production-handoff.md，运行 python3 docs/research/architecture-review-ppt/check-materials.py。不要重新做整套调研。

C01—C23 是内容单元，不是固定 23 页，也不受此前 20 页限制。可以按密度拆页、把文字变成图表，但必须保留正文里的设计解释、案例、架构比较、创新推导和实验指标，不能只剩标题或把主要内容移到备注。采用中文科研汇报风格。

原型、目标架构、扩族对比和实验图用 PPT 原生对象绘制；论文图和软件截图作为图片，保留来源。APP-004 截图是 FakeTransport 离线演示。

新架构和创新有效性都是待验证提案。强模型官方案例补证和 RET-006 最终核对暂缓，不因缺这两项停止制作；本轮成果不使用 RET-006 最终数据。

本任务只做视觉制作。使用适用的演示文稿技能，完成后逐页渲染检查中文字体、正文完整性、遮挡、图形、箭头和来源。保存 PPT、制作源文件和预览到 artifacts/generated/architecture-review-ppt/；不改生产代码、正式实验记录或最初的技术方案文件，不 push。
```

## 制作完成检查

- 五部分主要内容可在页面上读到，保留论证关系和关键例子；没有把正文仅放在演讲备注。
- 架构和流程确为原生可编辑对象；来源、离线演示和计划状态清楚。
- 渲染后没有中文丢字、遮挡、截断或箭头关系错误。
- 保留可编辑 PPT、源文件、逐页预览及检查记录；没有虚构实验结果。
