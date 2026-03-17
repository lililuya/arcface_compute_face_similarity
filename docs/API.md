# API 文档

## 1. 接口总览

### `POST /api/v1/face-similarity/compare`

用途：

- 接收 1 张生成图
- 接收多张原始图
- 基于 ArcFace 计算逐张相似度
- 对原始图结果取平均值
- 输出最终判定和结果图

## 2. 请求格式

请求类型：`multipart/form-data`

### 请求字段

| 字段名 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `generated_image` | file | 是 | 生成图，只传 1 张 |
| `reference_images` | file[] | 是 | 原始图列表，至少 1 张 |
| `similarity_threshold` | float | 否 | 平均余弦相似度阈值，默认 `0.35` |
| `skip_invalid_references` | bool | 否 | 原始图检测不到脸时是否跳过，默认 `true` |
| `save_result_image` | bool | 否 | 是否保存结果图，默认 `true` |

### 约束

- 单图大小默认不超过 `10 MB`
- 原始图数量默认不超过 `10` 张
- 每张图如果检测到多张脸，会自动选择面积最大的一张脸

## 3. 响应格式

### 响应主体

```json
{
  "request_id": "530cc5e3c2b34d0b94ef2b9899f0118e",
  "generated_image": {
    "filename": "generated.png",
    "width": 1024,
    "height": 1024,
    "face_count_detected": 1,
    "face_selection_strategy": "largest_face_by_area",
    "detection_score": 0.9984,
    "bbox": {
      "x1": 224.8,
      "y1": 182.1,
      "x2": 811.5,
      "y2": 912.4
    },
    "warnings": []
  },
  "reference_images": [
    {
      "filename": "origin_1.jpg",
      "width": 960,
      "height": 1280,
      "face_count_detected": 1,
      "face_selection_strategy": "largest_face_by_area",
      "detection_score": 0.9961,
      "bbox": {
        "x1": 130.2,
        "y1": 210.7,
        "x2": 730.9,
        "y2": 1034.1
      },
      "warnings": [],
      "cosine_similarity": 0.6415,
      "similarity_percentage": 82.08,
      "is_match": true
    }
  ],
  "failures": [],
  "summary": {
    "model_name": "buffalo_l",
    "execution_providers": [
      "CPUExecutionProvider"
    ],
    "compared_reference_count": 1,
    "failed_reference_count": 0,
    "mean_cosine_similarity": 0.6415,
    "mean_similarity_percentage": 82.08,
    "decision_threshold": 0.35,
    "decision_threshold_percentage_hint": 67.5,
    "is_match": true,
    "processing_time_ms": 428.24,
    "result_image_path": "2026/03/18/530cc5e3c2b34d0b94ef2b9899f0118e.png",
    "result_image_url": "http://127.0.0.1:8000/outputs/2026/03/18/530cc5e3c2b34d0b94ef2b9899f0118e.png"
  }
}
```

## 4. 字段解释

### `generated_image`

生成图的检测结果。

### `reference_images`

每张原始图对应一条结果，包含：

- 人脸框坐标
- 检测分数
- 与生成图的余弦相似度
- 线性映射后的百分比分数
- 单图是否过阈值

### `failures`

如果某些原始图：

- 文件损坏
- 没有人脸
- 无法提取 embedding

并且 `skip_invalid_references=true`，则这些图片不会中断整个请求，而是进入 `failures`。

### `summary`

聚合后的总体结果。

核心字段：

- `mean_cosine_similarity`: 多张原始图相似度的平均值，最终判定使用它
- `mean_similarity_percentage`: 将平均余弦相似度线性映射后的展示分数
- `decision_threshold`: 当前判定阈值
- `is_match`: 最终是否判定为相似

## 5. 判定逻辑

### 单张相似度

对生成图和每张原始图提取 ArcFace embedding，使用余弦相似度：

```text
sim = dot(emb1, emb2)
```

前提是 embedding 已归一化。

### 多图聚合

对所有有效原始图的单图相似度取平均：

```text
mean_similarity = (sim1 + sim2 + ... + simN) / N
```

### 最终判定

```text
is_match = mean_similarity >= similarity_threshold
```

## 6. 错误码

| HTTP 状态码 | 场景 |
| --- | --- |
| `400` | 参数错误，例如未上传原始图、阈值非法 |
| `413` | 图片超过大小限制 |
| `422` | 上传图片中未检测到可用人脸 |
| `500` | 依赖缺失、模型初始化失败、推理异常 |

## 7. 结果图说明

结果图默认保存到：

```text
outputs/YYYY/MM/DD/{request_id}.png
```

图中包含：

- 生成图面板
- 每张原始图面板
- 每张图的检测框
- 每张原始图的相似度
- 平均相似度概览

## 8. 自动文档地址

启动服务后可直接访问：

- `/docs`
- `/redoc`

