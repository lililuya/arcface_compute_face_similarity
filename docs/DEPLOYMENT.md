# 部署文档

## 1. 推荐部署方案

### 生产推荐

- Python `3.11` / `3.12` / `3.13`
- Linux 服务器
- `uvicorn` 或 `gunicorn + uvicorn worker`
- CPU 可用，GPU 推荐用于高并发或大批量场景

### 当前默认实现

- 默认是 CPU 版本
- 默认模型是 `buffalo_l`
- 首次启动自动下载模型到 `MODEL_ROOT`
- 当前代码在本机 Python `3.13.2` 环境做过安装和接口级烟雾验证

## 2. 本地部署

### 2.1 创建虚拟环境

```bash
python -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2.2 安装依赖

```bash
pip install -r requirements.txt
```

### 2.3 配置环境变量

复制 `.env.example` 为 `.env`，或直接通过环境变量注入。

关键配置如下：

| 变量名 | 默认值 | 说明 |
| --- | --- | --- |
| `MODEL_NAME` | `buffalo_l` | 使用的 InsightFace 模型组 |
| `MODEL_ROOT` | `./models` | 模型下载目录 |
| `OUTPUT_DIR` | `./outputs` | 结果图输出目录 |
| `EXECUTION_PROVIDERS` | `CPUExecutionProvider` | ONNX Runtime provider 列表 |
| `DEFAULT_SIMILARITY_THRESHOLD` | `0.35` | 平均余弦相似度阈值 |
| `DETECTION_THRESHOLD` | `0.50` | 人脸检测阈值 |
| `DETECTION_WIDTH` | `640` | 检测输入宽度 |
| `DETECTION_HEIGHT` | `640` | 检测输入高度 |
| `MAX_REFERENCE_IMAGES` | `10` | 单次请求最大原始图数量 |
| `MAX_IMAGE_SIZE_MB` | `10` | 单图最大大小 |

### 2.4 启动服务

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## 3. Docker 部署

### 3.1 构建镜像

```bash
docker build -t arcface-face-similarity:latest .
```

### 3.2 运行容器

```bash
docker run -d \
  --name arcface-face-similarity \
  -p 8000:8000 \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/outputs:/app/outputs \
  arcface-face-similarity:latest
```

Windows PowerShell:

```powershell
docker run -d `
  --name arcface-face-similarity `
  -p 8000:8000 `
  -v ${PWD}/models:/app/models `
  -v ${PWD}/outputs:/app/outputs `
  arcface-face-similarity:latest
```

说明：

- 建议把 `models` 和 `outputs` 挂载到宿主机
- 第一次启动会下载模型，冷启动会慢一些

## 4. GPU 部署

### 4.1 前提

- NVIDIA GPU
- 正确的驱动/CUDA 环境
- `onnxruntime-gpu`

### 4.2 依赖安装建议

CPU 依赖和 GPU 依赖不要同时混装到同一个全新环境里做试错，建议新建独立虚拟环境后安装：

```bash
pip install -r requirements-gpu.txt
```

然后设置：

```bash
EXECUTION_PROVIDERS=CUDAExecutionProvider,CPUExecutionProvider
```

说明：

- 服务会优先使用可用的 provider
- 如果 CUDA provider 不可用，会回退到 CPU

## 5. 生产建议

### 5.1 并发与性能

- CPU 环境下，建议先从低并发开始压测
- GPU 环境下，吞吐会更稳定
- 模型首次加载较慢，建议开启启动预热

### 5.2 图片质量要求

为了保证识别稳定性，建议：

- 人脸清晰
- 避免过度遮挡
- 避免强逆光
- 尽量保证主脸占图像足够比例

### 5.3 阈值调优

默认阈值 `0.35` 只是通用起点，不应直接当成最终业务阈值。

更稳妥的方式是：

1. 收集你的业务真实样本
2. 统计同人/不同人的相似度分布
3. 用 ROC、FAR、FRR 等指标反推业务阈值

## 6. 运维检查项

### 启动后检查

- 访问 `/healthz`
- 访问 `/docs`
- 上传一组测试图片验证结果图是否落盘

### 常见问题

#### 启动时下载模型很慢

- 属于首次冷启动现象
- 可提前在构建阶段或上线前手工拉取模型

#### GPU 没生效

- 检查 `onnxruntime-gpu` 是否正确安装
- 检查 `EXECUTION_PROVIDERS`
- 检查 CUDA 运行时是否匹配

#### 结果偏差较大

- 检查上传图片是否是同一主体
- 检查是否存在多人图被错误选脸
- 用你自己的数据重新标定阈值
