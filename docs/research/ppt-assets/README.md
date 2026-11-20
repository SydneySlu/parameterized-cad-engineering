# PPT 图片素材

这些图片用于项目架构汇报，图片本身来自公开论文页面渲染或项目本地验证记录。PPT 使用时请保留图片下方的来源说明。

固定存放约定（2026-11-20）：本目录是截图和既有图像的唯一素材目录，不复制到聊天缓存或另一套工作目录。当前使用范围见 [汇报工作包](../architecture-review-ppt/README.md) 和 [素材索引](../architecture-review-ppt/assets-index.md)。架构/流程示意图在 PPT 中原生绘制；强模型官方案例补证与 RET-006 最终核对暂缓，不再阻塞本轮制作。

| 文件 | 用途 | 来源 |
|---|---|---|
| `seek_cad_framework.png` | 检索、初始 CAD 生成、逐步视觉反馈和代码修正 | Seek-CAD, arXiv:2505.17702, Figure 1, page 4 |
| `seek_cad_generation_feedback.png` | 两个完整生成案例，展示初始结果、反馈和最终结果 | Seek-CAD, arXiv:2505.17702, Figure 13, page 20 |
| `seek_cad_showcases.png` | 多种生成结果示例 | Seek-CAD, arXiv:2505.17702, Figure 10, page 19 |
| `futurecad_framework.png` | CadQuery 生成、瞬时 B-Rep、文字查询和 BRepGround | FutureCAD, arXiv:2603.11831, Figure 2, page 3 |
| `aidl_hierarchical_cad.png` | 分层 CAD 代码、语义部件、约束和求解结果 | AIDL, arXiv:2502.09819, Figure 1, page 2 |
| `aidl_editability.png` | 修改单个语义部件后得到一组相关 CAD 结果 | AIDL, arXiv:2502.09819, Figure 7, page 17 |
| `app004_ui_input_selection.png` | 本项目 APP-004 本机演示入口：冻结输入、运行模式和安全提示 | 本项目本地页面；FakeTransport 离线演示 |
| `app004_d01_needs_confirmation.png` | D01 的结构化抽取结果：原始需求、`bore_d=24`、`needs_confirmation` 和确认按钮 | 本项目 APP-004 本地页面；FakeTransport 离线演示 |
| `app004_d01_step_result.png` | D01 确认后的 CAD/STEP 结果：成功状态、STEP SHA-256 和下载链接 | 本项目 APP-004 本地页面；FakeTransport 离线演示 |
| `app004_d02_scope_denied.png` | D02 边界案例：阳极氧化请求被安全门阻断，显示 `SCOPE_CAD_DENIED` 且没有确认按钮 | 本项目 APP-004 本地页面；FakeTransport 离线演示 |
| `prototype-architecture.png` / `.svg` | 按源码重绘的当前单族执行链，用户确认位于 CAD 构造之前 | 本项目当前源码和冻结 v5 契约；非多族架构证据 |
| `research-lessons-map.png` / `.svg` | GOPR-CAD、Scriber、AIDL、Seek-CAD 的结构与借鉴边界重绘 | ARCH-001 阅读报告；不是论文原图或移植代码 |
| `family-expansion-comparison.png` / `.svg` | 当前扩族改动面和按缺口补齐的目标对照 | 架构讨论稿；效率改善尚未实验 |
| `target-architecture.png` / `.svg` | 多候选入口、共享执行/验证和可选知识包 | 研究讨论稿，不是已接受的架构决策 |
| `experiment-evidence-map.png` / `.svg` | 已完成工程证据与待验证假设 | 旧图含 RET-006 行；本轮不整图使用，按当前页面正文在 PPT 原生重绘 |
| `model-adaptation-path.png` / `.svg` | 模型候选增强与适用性声明的讨论图 | 待测架构韧性假设，不是能力保证 |
| `futurecad_failure_cases_page13.png` | FutureCAD 原论文第 13 页，含 Figure 7 作者失败案例 | FutureCAD arXiv:2603.11831v2，Figure 7；需在 PPT 中标注作者论文案例 |
| `ret006_h03_c0_step_preview.png` | 后续备选：H03 C0 已有 STEP 网格预览 | 本轮不列入成果；来源见 `step-preview-provenance.json`，不代表新 CAD 执行 |
| `ret006_h08_c0_step_preview.png` | 后续备选：H08 C0 已有 STEP 网格预览 | 本轮不列入成果；来源见 `step-preview-provenance.json`，不代表新 CAD 执行 |

论文图片用于解释研究路线，不代表本项目实验结果。图片来自公开论文 PDF 的页面裁剪，建议在 PPT 中同时标注论文名和 Figure 编号。

APP-004 图片用于展示本项目已经实现的页面链路：输入选择、参数抽取、用户确认、STEP 结果和阻断分支。截图是在本机 `127.0.0.1:8765/app004-live` 页面中生成的，服务端使用预置响应和 `FakeTransport`，没有新的真实模型请求、网络访问或凭据读取。因此 PPT 中应称为“本地离线原型演示截图”，不能把它们当作新的真实模型效果或 CAD 制造认证证据。

新增架构图均为本项目重绘的讨论素材。它们说明已有研究如何启发后续结构调整，不代表相关开源代码已移植，也不代表 ARCH-002 提案已获批。目标架构、扩族效率和需求变化检查都须由后续实验验证。

两张 RET-006 STEP 预览只从已有 STEP 文件导入并三角化，没有重新生成 CAD。尝试用 FreeCAD 1.1.4 打开 H03 STEP 时应用退出，因此没有可用的 FreeCAD 界面截图；当前交付的是带来源标记的网格预览。它不能替代尺寸、公差或制造可行性检查。
