# ARCH-PPT-MATERIALS：讲稿与制作交接

- 日期：2026-11-20
- 执行者：Codex
- 工作区：`/Users/syd/Desktop/参数化 cad 工程辅助设计`
- 基线：`d51261d8ecd0e0d2ec71efddf1769b175369e7bd`，本地 `main`
- 状态：`review`，材料整理交付待用户审阅；PPT 制作尚未启动

## 本轮明确范围

负责人要求把之前的讲稿放进项目工作文件夹、为截图保留固定位置，并讨论由当前还是新对话框制作 PPT。负责人同时明确：强模型官方案例补证、RET-006 最终核对留到导师审议后，本轮不用推进，也不能作为制作前置条件。

本次只整理材料。没有生成 PPT、创建对话框、委派 Agent、重跑模型/CAD、核对 RET-006 最终批次或改动正式架构。最初未跟踪的技术方案文件不读取内容、不修改、不暂存。

## 文件位置

- 当前讲稿和交接：[工作包 README](../../../../docs/research/architecture-review-ppt/README.md)。
- 固定截图：[素材 README](../../../../docs/research/ppt-assets/README.md)。
- 范围决定：`docs/DECISIONS.md` 的 `PRESENTATION-DECISION-20261120`，仅确认材料存放与本轮汇报范围。
- 旧补充稿保留为来源，新增当前入口和暂缓说明，避免把历史待办当作本轮阻塞。

## 已完成整理

1. 将既有讨论内容整理为 20 个页面单元的讲稿，并为每页配上目的、图示建议和证据边界。
2. 为 19 张既有 PNG 分类：7 张论文图、4 张离线产品界面、6 张示意图、2 张后续备选 STEP 预览。像素和文件名不变。
3. 明确架构、流程、对比与实验图在 PPT 中原生绘制，图片只保留原图/界面用途。
4. 整理制作职责、可复制的启动说明和完成检查项；建议专门制作对话框，但未执行该建议。
5. 添加只读材料检查脚本，不调用生产代码、模型、网络或 CAD。

## 自检与后续重点

实际检查结果：

- `python3 docs/research/architecture-review-ppt/check-materials.py`：通过；5 份工作包文档、55 个相对链接、20 个对齐页面、19 个 PNG 头、6 个 SVG XML 及预览来源 JSON。
- `git diff --check`：通过。
- 只读负例：调用检查器读取不存在的素材路径，正确抛出 `Missing file`，没有创建或删除图片。
- 与基线逐字节 SHA-256 比对：25 份图片/SVG 全部不变；最初技术方案哈希仍为 `24fbf3d7aec752a4b61584c78498d60943e3153a9ad862dfd6bc8f6acdbd2a81`。
- `git diff --quiet d51261d -- src tests agent-work/integration`：通过，生产/测试及正式集成记录未修改。
- 工作包中没有 `.pptx`，没有运行制作技能的生成流程，也没有新增模型、CAD 或网络调用。

```text
handoff_self_check:
  changed=工作包、入口索引、当前范围说明、计划和本 checkpoint
  commands=上述材料检查、负例、图像哈希比对、git diff 检查
  confirmed=素材文件可定位，原生图要求和暂缓项已写入交接，未开始制作
  unresolved=用户尚未选择由当前或新对话框制作；20 页是内容建议，未锁定视觉方案
  next_agent_focus=先取得制作任务，再按当前工作包制作，不恢复已暂缓工作
```

下一位制作方先确认用户已经选择并启动制作，随后从工作包 README 读取当前范围，不把旧补充稿当唯一入口。P08 不使用 RET-006 最终数据；P10/P11 以改善单族限制为主；P16 不声称机制首次提出或已验证有效。
