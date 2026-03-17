# 请求示例文档

## 1. 环境版本建议

### Python 版本

- 推荐：`Python 3.11` 或 `Python 3.12`
- 已验证：`Python 3.13.2`

说明：

- 当前项目依赖在本地临时环境中已用 `Python 3.13.2` 完成安装、模型预热和接口烟雾测试
- 如果是生产环境，仍建议优先使用 `Python 3.11` 或 `3.12`

### 服务启动命令

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

服务地址默认：

```text
http://127.0.0.1:8000
```

核心接口：

```text
POST /api/v1/face-similarity/compare
```

## 2. 请求参数说明

请求类型：`multipart/form-data`

| 字段名 | 类型 | 必填 | 示例 | 说明 |
| --- | --- | --- | --- | --- |
| `generated_image` | file | 是 | `generated.png` | 生成图 |
| `reference_images` | file[] | 是 | `ref1.jpg`, `ref2.jpg` | 原始图列表，字段名重复传 |
| `similarity_threshold` | float | 否 | `0.35` | 平均余弦相似度阈值 |
| `skip_invalid_references` | bool | 否 | `true` | 是否跳过无效原始图 |
| `save_result_image` | bool | 否 | `true` | 是否保存结果图 |

## 3. curl 请求示例

### 3.1 Linux / macOS

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/face-similarity/compare" \
  -F "generated_image=@./examples/generated.png" \
  -F "reference_images=@./examples/ref1.jpg" \
  -F "reference_images=@./examples/ref2.jpg" \
  -F "reference_images=@./examples/ref3.jpg" \
  -F "similarity_threshold=0.35" \
  -F "skip_invalid_references=true" \
  -F "save_result_image=true"
```

### 3.2 Windows PowerShell

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/v1/face-similarity/compare" `
  -F "generated_image=@.\examples\generated.png" `
  -F "reference_images=@.\examples\ref1.jpg" `
  -F "reference_images=@.\examples\ref2.jpg" `
  -F "reference_images=@.\examples\ref3.jpg" `
  -F "similarity_threshold=0.35" `
  -F "skip_invalid_references=true" `
  -F "save_result_image=true"
```

## 4. Python requests 示例

```python
import requests

url = "http://127.0.0.1:8000/api/v1/face-similarity/compare"

files = [
    ("generated_image", ("generated.png", open("./examples/generated.png", "rb"), "image/png")),
    ("reference_images", ("ref1.jpg", open("./examples/ref1.jpg", "rb"), "image/jpeg")),
    ("reference_images", ("ref2.jpg", open("./examples/ref2.jpg", "rb"), "image/jpeg")),
    ("reference_images", ("ref3.jpg", open("./examples/ref3.jpg", "rb"), "image/jpeg")),
]

data = {
    "similarity_threshold": "0.35",
    "skip_invalid_references": "true",
    "save_result_image": "true",
}

response = requests.post(url, files=files, data=data, timeout=180)
response.raise_for_status()

payload = response.json()
print("is_match:", payload["summary"]["is_match"])
print("mean_cosine_similarity:", payload["summary"]["mean_cosine_similarity"])
print("mean_similarity_percentage:", payload["summary"]["mean_similarity_percentage"])
print("result_image_url:", payload["summary"]["result_image_url"])
```

## 5. Python httpx 示例

```python
import httpx

url = "http://127.0.0.1:8000/api/v1/face-similarity/compare"

files = [
    ("generated_image", ("generated.png", open("./examples/generated.png", "rb"), "image/png")),
    ("reference_images", ("ref1.jpg", open("./examples/ref1.jpg", "rb"), "image/jpeg")),
    ("reference_images", ("ref2.jpg", open("./examples/ref2.jpg", "rb"), "image/jpeg")),
    ("reference_images", ("ref3.jpg", open("./examples/ref3.jpg", "rb"), "image/jpeg")),
]

data = {
    "similarity_threshold": "0.35",
    "skip_invalid_references": "true",
    "save_result_image": "true",
}

with httpx.Client(timeout=180.0) as client:
    response = client.post(url, files=files, data=data)
    response.raise_for_status()
    payload = response.json()

print("request_id:", payload["request_id"])
print("is_match:", payload["summary"]["is_match"])
print("result_image_path:", payload["summary"]["result_image_path"])
```

## 6. 返回结果示例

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

## 7. 成功响应里最常用的字段

| 字段 | 说明 |
| --- | --- |
| `summary.is_match` | 最终是否判定相似 |
| `summary.mean_cosine_similarity` | 平均余弦相似度 |
| `summary.mean_similarity_percentage` | 平均展示分数 |
| `summary.result_image_url` | 结果图 URL |
| `reference_images[].cosine_similarity` | 单张原始图相似度 |
| `reference_images[].is_match` | 单张原始图是否过阈值 |

## 8. 常见调用说明

### 8.1 如果有些原始图可能没人脸

保持：

```text
skip_invalid_references=true
```

这样服务会尽量跳过异常原始图，只对可用图片做平均。

### 8.2 如果你想严格控制质量

设置：

```text
skip_invalid_references=false
```

这样只要有任意一张原始图异常，接口就直接返回错误。

### 8.3 如果你只想拿 JSON，不需要结果图

设置：

```text
save_result_image=false
```

这样不会在 `outputs/` 下生成 PNG 文件。
