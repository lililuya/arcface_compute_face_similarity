# ArcFace Face Similarity Service

这是一个基于 `FastAPI + InsightFace(ArcFace)` 的人脸相似度服务，适用于“1 张生成图 + 多张原始图”的相似度判定场景。

服务做的事情是：

1. 对生成图和每张原始图做人脸检测。
2. 选取每张图中面积最大的脸作为主脸。
3. 使用 ArcFace 特征向量做余弦相似度计算。
4. 对多张原始图的相似度求平均值。
5. 输出 JSON 结果和一张可视化报告图。

## 为什么选择 InsightFace

本项目默认选用 `InsightFace` 官方 Python 包中的 `buffalo_l` 模型组，而不是 `face_recognition/dlib`。原因是：

- `InsightFace` 官方文档给出的 `buffalo_l` 组合包包含 SCRFD 检测和 ResNet50@WebFace600K 识别，公开识别指标更高，LFW 为 `99.83`。[官方说明](https://pypi.org/project/insightface/)
- `face_recognition` 官方 README 说明其底层基于 `dlib`，并给出 LFW `99.38%` 的指标。[官方说明](https://github.com/ageitgey/face_recognition)
- 对你这个“相似度判定服务”场景来说，`InsightFace` 同时提供成熟的人脸检测和 ArcFace 特征提取链路，更适合直接做服务化。

## 功能特性

- 支持 `multipart/form-data` 上传 1 张生成图和多张原始图
- 使用 ArcFace 做特征提取与余弦相似度计算
- 对多张原始图结果做平均相似度聚合
- 输出每张图的检测框、单图相似度、平均相似度、判定结果
- 自动生成一张结果图，便于业务侧留档或人工复核
- 提供 OpenAPI 文档、部署文档、环境变量说明

## 项目结构

```text
app/
  api/routes/compare.py          # 核心接口
  core/config.py                 # 配置管理
  services/face_engine.py        # ArcFace/InsightFace 模型初始化与推理
  services/similarity_service.py # 相似度聚合和结果组织
  services/result_renderer.py    # 可视化结果图生成
  schemas/compare.py             # API 返回结构
  utils/images.py                # 图片读取与校验
  utils/scoring.py               # 相似度分数转换
docs/
  API.md
  DEPLOYMENT.md
```

## 快速开始

### 1. 推荐环境

- Python `3.11` / `3.12` / `3.13`
- Windows / Linux 均可
- CPU 可运行，GPU 可进一步提速

说明：当前项目已按 `InsightFace 0.7.3` 验证，当前工作区里的 Python `3.13.2` 也完成了安装和接口烟雾测试。生产环境仍建议优先使用 `3.11` 或 `3.12`，因为人脸推理依赖栈在这些版本上通常更稳。

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

如果要启用 GPU，请参考 [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)。

### 3. 启动服务

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

首次启动时，`InsightFace` 会自动下载 `buffalo_l` 模型到 `./models`。

### 4. 打开文档

- Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- ReDoc: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

## 核心接口

`POST /api/v1/face-similarity/compare`

上传字段：

- `generated_image`: 1 张生成图
- `reference_images`: 多张原始图，字段名重复传递
- `similarity_threshold`: 可选，平均余弦相似度阈值，默认 `0.35`
- `skip_invalid_references`: 可选，默认 `true`
- `save_result_image`: 可选，默认 `true`

### curl 示例

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/face-similarity/compare" \
  -F "generated_image=@./examples/generated.png" \
  -F "reference_images=@./examples/ref1.jpg" \
  -F "reference_images=@./examples/ref2.jpg" \
  -F "similarity_threshold=0.35" \
  -F "skip_invalid_references=true" \
  -F "save_result_image=true"
```

## 返回结果说明

接口会返回：

- 生成图的人脸框信息
- 每张原始图的人脸框信息
- 每张原始图与生成图的余弦相似度
- 每张原始图的线性换算百分比分数
- 平均余弦相似度
- 最终是否判定相似
- 结果图路径与 URL

注意：

- `mean_cosine_similarity` 是真正用于判定的值
- `mean_similarity_percentage` 是将余弦相似度线性映射到 `0-100` 后得到的展示分数
- 这个百分比更适合业务展示，不应直接当作统计学概率

## 输出结果图

当 `save_result_image=true` 时，服务会在 `outputs/YYYY/MM/DD/` 下生成 PNG 报告图，并在接口返回里给出：

- `result_image_path`
- `result_image_url`

## 详细文档

- API 文档：[docs/API.md](docs/API.md)
- 请求示例文档：[docs/REQUEST_EXAMPLES.md](docs/REQUEST_EXAMPLES.md)
- 部署文档：[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)
