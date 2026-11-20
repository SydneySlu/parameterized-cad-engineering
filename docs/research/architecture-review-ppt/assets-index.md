# 固定素材索引

素材目录固定为 [docs/research/ppt-assets](../ppt-assets/README.md)。本工作包只引用这一份素材，不复制图片。下面的分类按本轮汇报范围执行；原图片像素与文件名保持不变。

## 论文原图：可直接放图，保留来源

| 文件 | 原来源 | 本轮用途 |
|---|---|---|
| [seek_cad_framework.png](../ppt-assets/seek_cad_framework.png) | Seek-CAD，Figure 1，p.4 | 反馈路线的辅助图；主结构可在 PPT 内原生重绘 |
| [seek_cad_generation_feedback.png](../ppt-assets/seek_cad_generation_feedback.png) | Seek-CAD，Figure 13，p.20 | 作者完整生成与反馈案例，备选，不是本项目实验 |
| [seek_cad_showcases.png](../ppt-assets/seek_cad_showcases.png) | Seek-CAD，Figure 10，p.19 | 作者多种生成结果，备选，不证明本系统跨族效果 |
| [futurecad_framework.png](../ppt-assets/futurecad_framework.png) | FutureCAD，Figure 2，p.3 | 必要时辅助解释生成与 B-Rep 定位，不展开训练复现 |
| [futurecad_failure_cases_page13.png](../ppt-assets/futurecad_failure_cases_page13.png) | FutureCAD，Figure 7，p.13 | C16 痛点案例图；裁切图及必要图注，原页保留 |
| [aidl_hierarchical_cad.png](../ppt-assets/aidl_hierarchical_cad.png) | AIDL，Figure 1，p.2 | C09 层次约束参考 |
| [aidl_editability.png](../ppt-assets/aidl_editability.png) | AIDL，Figure 7，p.17 | 参数/部件修改案例，备选 |

原论文截图只用于说明作者架构、结果和限制，不能作为本项目效果证据。裁切不能改变图中关系、抹去限制或省去结果所需上下文。来源和当前项目解读见 [ARCH-001](../ARCH-001-MULTI-FAMILY-CAD-ARCHITECTURE-LANDSCAPE-20261119.md)、[FutureCAD 报告](../futurecad-reading-report.md)、[Seek-CAD 报告](../seek-cad-reading-report.md)。

## 原型界面：可用，但统一标注离线演示

| 文件 | 画面内容 | 必须保留的说明 |
|---|---|---|
| [app004_ui_input_selection.png](../ppt-assets/app004_ui_input_selection.png) | 冻结输入选择和模式 | 本机 APP-004 / FakeTransport 离线演示 |
| [app004_d01_needs_confirmation.png](../ppt-assets/app004_d01_needs_confirmation.png) | 结构化参数与确认按钮 | 是预置响应展示，不是这张图中新发真实模型请求 |
| [app004_d01_step_result.png](../ppt-assets/app004_d01_step_result.png) | 成功、STEP hash 与下载 | 不能作为 RET-004 单次真实实验的截图 |
| [app004_d02_scope_denied.png](../ppt-assets/app004_d02_scope_denied.png) | unsupported 与范围拒绝 | 无确认绕过入口，属于离线产品演示 |

## 示意图：只参考内容，正式 PPT 原生绘制

| 参考图 | 在 PPT 中的处理 |
|---|---|
| [prototype-architecture.png](../ppt-assets/prototype-architecture.png) | 重绘形状和连接线；确认在 CAD 之前 |
| [research-lessons-map.png](../ppt-assets/research-lessons-map.png) | 按 C09/C10 分成同页两个相关架构，不照搬整张四卡图 |
| [target-architecture.png](../ppt-assets/target-architecture.png) | 候选入口分支清楚；领域知识包侧接；标记拟议方案 |
| [family-expansion-comparison.png](../ppt-assets/family-expansion-comparison.png) | 原生并列图展示改动面和剩余工作，不写工期估算 |
| [experiment-evidence-map.png](../ppt-assets/experiment-evidence-map.png) | 含旧 RET-006 行，按当前页面正文删去相应成果主张后原生重绘，不整图使用 |
| [model-adaptation-path.png](../ppt-assets/model-adaptation-path.png) | 原生适配图；区分代码与静态 STEP 可验证的能力 |

每张图的同名 SVG 继续保留作内容参考。无需再生成一轮 PNG，也不需要先制作外部图片才能画 PPT 架构图。

## 暂存备选：本轮不列入成果证据

- [ret006_h03_c0_step_preview.png](../ppt-assets/ret006_h03_c0_step_preview.png)
- [ret006_h08_c0_step_preview.png](../ppt-assets/ret006_h08_c0_step_preview.png)
- [step-preview-provenance.json](../ppt-assets/step-preview-provenance.json)

这些是已有 STEP 的三角网格预览，来源已登记，文件保持原样。负责人已将 RET-006 最终结果核对移出本轮；本次不开展该核对，也不据这些图声称已完成最终收束。导师审议后另行安排。

## 本轮不再索取的材料

强模型官方 AIGC/CAD 案例、截图与相关后续补证按负责人意见暂缓。C20—C22 用适配与实验设计说明模型升级方向，不补写未经核验的具体型号、能力排名或产品演示。
