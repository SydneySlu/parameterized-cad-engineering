# 架构研究汇报工作包

用途：向导师说明三周原型的实现、单族限制、调研后的调整建议，以及希望开展的研究实验。

状态：材料供审阅；尚未制作 PPT。目标架构与创新假设仍待导师讨论，不把整理材料视为架构获批。

## 当前主稿

**[presentation-content.md](presentation-content.md) 是 PPT 的主要讲演稿，内容直接用于页面正文。** 本次不需要口头讲稿或演讲备注。此前反复讨论的设计解释、案例、架构比较和实验指标都保留在正文中。

| 部分 | 主要内容 |
|---|---|
| 第一部分 | 原先的计划与三周形成的原型：Prompt、Schema、Typed CAD IR、CAD 链路和关键实验 |
| 第二部分 | 重新调研怎样改善首族系统：可组合表示、共享操作、独立检查与优先复用资源 |
| 第三部分 | 拟形成的新架构：通用能力、按需领域知识、扩族工作和前后对比 |
| 第四部分 | 研究重点：具体痛点、主要参考、需求变化检查、修复及验证实验 |
| 第五部分 | 模型增强后的适配、项目增量价值和推进计划 |

C01—C23 是内容单元编号，不是固定页码；可以按信息量拆页，不能通过删去主要论证来强行压成固定页数。

## 文件入口

| 文件 | 用途 |
|---|---|
| [presentation-content.md](presentation-content.md) | 唯一页面正文主稿 |
| [slide-outline.md](slide-outline.md) | 内容单元的图表、图片与证据安排，不取代主稿 |
| [production-handoff.md](production-handoff.md) | 制作要求、交接边界与可复制的启动说明 |
| [assets-index.md](assets-index.md) | 图片、备选图和需在 PPT 内原生绘制的示意图 |
| [check-materials.py](check-materials.py) | 检查本地链接、图片及内容与提纲对应关系 |

原 [speaker-notes.md](speaker-notes.md) 已停用，只保留跳转；[前序补充稿](../PPT-MATERIAL-SUPPLEMENT-20261120.md) 保留为来源材料。

## 固定素材目录

截图和既有图像统一保存在 [../ppt-assets/](../ppt-assets/README.md)，不复制到本目录。论文原图、离线产品截图、几何预览和讨论图各有来源说明。

架构、流程、扩族对比和实验示意图使用 PPT 原生形状、文本框、表格及连接线。既有 PNG/SVG 供内容参考；论文原图和软件界面截图作为图片插入并保留来源。

## 当前范围与制作安排

强模型官方案例补证、RET-006 最终结果核对按负责人意见暂缓至导师审议后，不阻塞本轮材料或 PPT 制作；当前成果页不使用未经核实的 RET-006 最终数据。新实验只作为计划，不在制作中执行。

建议专门制作对话框直接读取工作包，负责页面布局、原生图形及渲染检查。完整的主要内容应放在观众可见页面；密度过高就拆页。本次不要求制作演讲备注，也不需要重新研究整套架构。

本轮只修订材料，没有新建对话框、委派 Agent 或生成 PPT。

## 材料检查

在仓库根目录运行：

```bash
python3 docs/research/architecture-review-ppt/check-materials.py
```

检查记录见 [checkpoint](../../../agent-work/project-planning/ARCH-PPT-MATERIALS/checkpoint.md)。生产代码、正式实验记录和最初的未跟踪技术方案文件保持不变。
