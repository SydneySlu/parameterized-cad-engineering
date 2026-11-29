# 阶段 2 GOPR-CAD 兼容性与闸门 1

闸门结论为 `local_contract`。直接接入上游包在固定环境的依赖预检被阻断。离线规格子集可映射到本地执行器，正反例的几何结果支持保留这条映射作为研究探针。

## 固定来源及复现

上游提交 `efa8f167f00e95aa555ccd1f549d1a2acf757126`，树 `39ae323887a372ccee48d1a502ae5b940130159d`。快照只含 `LICENSE`、`pyproject.toml`、`src/gopr/oplib/ops/{block,hole}/spec.yaml`、`src/gopr/oplib/relations/{on_face,through}/spec.yaml` 及生成的 `SHA256SUMS`。六个文件与固定树的 Git blob 一致，MIT 文本已核对。Raw 下载超时的规格通过 GitHub blob API 取得相同字节。复跑读取本地快照，校验每个 Git blob 和 SHA-256，以系统 Ruby 的安全 YAML 解析器读取规格数据。

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src:.
work/benchcad-output/venv/bin/python -m cadv2.probes.gopr \
  --spec-root work/stage2/gopr-source/efa8f167f00e95aa555ccd1f549d1a2acf757126 \
  --out work/stage2/gopr-review
```

输出目录须为新目录。原始运行回执见 `work/stage2/gopr/gopr-results.json`，检查日志见 `work/stage2/gopr.log`。

| 上游依赖 | 冻结环境 | 预检 |
|---|---:|---|
| CadQuery ≥2.7.0 | 2.3.0 | 阻断 |
| cadquery-ocp ≥7.8.1.1.post1 | 7.9.3.0 | 通过 |
| NumPy ≥2.0 | 1.26.4 | 阻断 |
| scipy ≥1.13 | 缺失 | 阻断 |
| PyYAML ≥6.0 | 缺失 | 阻断 |

上游包未安装或运行。冻结 venv 未发生变更。离线映射只处理方端块体、平顶面、圆柱直孔和沿平面法线的有界切削。以平面端口语义反转入料方向。贯通深度由宿主厚度导出，并对布尔工具施加端面余量。圆端、埋头、钻尖、通用曲面放置和任意规格表达式留在该探针之外。

## 实跑结果

| 用例 | 独立核查 | 离线规格映射 | 本地操作契约 |
|---|---|---|---|
| 方端块体 | 16 × 12 × 8 mm，零孔，STEP 回读 | 通过 | 通过 |
| 定深盲孔 | 中心 (-3, 0) mm，直径 2 mm，深 3 mm，未贯通 | 通过 | 通过 |
| 偏置通孔 | 中心 (3, 0) mm，直径 2 mm，深 8 mm，贯通 | 通过 | 通过 |
| 错端口 | `GOPR_PORT_TYPE`，无 CAD 产物 | 拒绝 | 拒绝 |
| 非法深度 | `GOPR_DEPTH`，无 CAD 产物 | 拒绝 | 拒绝 |
| 缺失宿主 | `GOPR_HOST`，无 CAD 产物 | 拒绝 | 拒绝 |

两组各 3/3 正例和 3/3 反例符合预期。v1 使用本地注册表与执行器。GOPR 规格读取和适配局限在探针包。
