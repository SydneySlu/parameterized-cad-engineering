# PPT 图片素材

这些图片用于项目架构汇报，图片本身来自公开论文页面渲染或项目本地验证记录。PPT 使用时请保留图片下方的来源说明。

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

论文图片用于解释研究路线，不代表本项目实验结果。图片来自公开论文 PDF 的页面裁剪，建议在 PPT 中同时标注论文名和 Figure 编号。

APP-004 图片用于展示本项目已经实现的页面链路：输入选择、参数抽取、用户确认、STEP 结果和阻断分支。截图是在本机 `127.0.0.1:8765/app004-live` 页面中生成的，服务端使用预置响应和 `FakeTransport`，没有新的真实模型请求、网络访问或凭据读取。因此 PPT 中应称为“本地离线原型演示截图”，不能把它们当作新的真实模型效果或 CAD 制造认证证据。
