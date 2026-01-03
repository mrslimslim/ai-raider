# AI Raider (Edge AI Finder)

用 `Crawl4AI` 抓取 AI 前沿信息源（GitHub Trending / HackerNoon #ai / Anthropic Engineering），提取为 Markdown（含图片链接），可选用 `DeepSeek` 翻译为中文，并将知识落盘到 `knowledge/`。

## 功能
- 一键抓取：从多个信息源发现最新条目并入库
- 图文入库：正文 Markdown + 关联图片下载到本地
- 中文翻译：使用 `.env` 中的 `DEEPSEEK_TOKEN` 翻译 Markdown
- 缓存去重：URL 归一化 + `knowledge/url_index.json`，避免重复抓取同一内容
- Web UI：浏览/搜索/查看详情、触发抓取任务

## 目录结构
- `ai_raider/`：后端 FastAPI + 爬取/翻译/存储逻辑
- `web/`：前端静态页面（无构建步骤）
- `knowledge/`：知识库落盘目录（已在仓库中保留 `.gitkeep`）

## 快速开始
1) 安装依赖
```powershell
python -m pip install -r requirements.txt
```

2) 配置环境变量（已存在 `.env`，只要包含 `DEEPSEEK_TOKEN` 即可）

3) 启动服务
```powershell
python -m uvicorn ai_raider.api:app --host 127.0.0.1 --port 8000
```

开发模式（热更新，避免写入 `knowledge/` 触发反复 reload 导致任务卡住）：
```powershell
python -m uvicorn ai_raider.api:app --reload --reload-exclude knowledge/** --reload-exclude knowledge/*
```

4) 打开 Web
- `http://127.0.0.1:8000/`

## API（简要）
- `POST /api/crawl`：触发抓取任务
- `GET /api/jobs/{job_id}`：查看任务进度
- `GET /api/jobs/{job_id}/log`：查看任务日志（便于 debug）
- `GET /api/items`：列出知识条目
- `GET /api/items/{item_id}`：获取条目详情（含中英文 Markdown）

## 配置
可通过环境变量调整：
- `AI_RAIDER_KNOWLEDGE_DIR`：知识库存放路径（默认 `knowledge`）
- `AI_RAIDER_SOURCES`：启用的源（逗号分隔，默认 `github_trending,hackernoon_ai,anthropic_engineering`）
- `AI_RAIDER_MAX_PER_SOURCE`：每个源抓取数量（默认 5）
- `AI_RAIDER_TRANSLATE`：是否翻译（默认 `true`，无 token 时自动跳过）
- `AI_RAIDER_HTTP_TIMEOUT_S`：抓取/发现 HTTP 超时（默认 `30`）
- `AI_RAIDER_HTTP_RETRIES`：HTTP 重试次数（默认 `2`，总请求次数=1+重试）
- `AI_RAIDER_HTTP_RETRY_BACKOFF_S`：HTTP 重试退避基数秒（默认 `0.8`，指数退避+少量抖动）
- `AI_RAIDER_HTTP_TRUST_ENV`：是否使用系统环境变量代理（`HTTP_PROXY/HTTPS_PROXY` 等，默认 `true`）
- `AI_RAIDER_CRAWL_TIMEOUT_S`：单条内容抽取超时（默认 `60`）
- `AI_RAIDER_TRANSLATE_TIMEOUT_S`：单条翻译超时（默认 `120`）
- `AI_RAIDER_DOWNLOAD_IMAGES`：是否下载图片（默认 `true`）
- `AI_RAIDER_MAX_IMAGES`：每条最多下载图片数（默认 `6`）
- `AI_RAIDER_IMAGE_TIMEOUT_S`：单张图片下载超时（默认 `8`）
- `AI_RAIDER_IMAGES_TIMEOUT_S`：单条图片总耗时上限（默认 `25`）
- `AI_RAIDER_IMAGE_MAX_BYTES`：单张图片最大字节数（默认 `8388608`）
