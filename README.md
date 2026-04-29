# FileBrain - 本地文件语义搜索引擎

用自然语言搜索你的本地文件内容，不再依赖文件名和文件夹。

## 快速开始

### 1. 安装依赖

```bash
pip install fastapi uvicorn watchdog PyMuPDF Pillow aiofiles httpx python-multipart
```

### 2. 启动

**Windows:** 双击 `start.bat`

**或者手动启动：**
```bash
cd FileBrain
python run.py
```

### 3. 在浏览器中打开

访问 http://127.0.0.1:18632

## 使用方法

1. 打开页面后，进入「索引管理」标签
2. 输入你想搜索的文件目录路径（例如 `C:\Users\27644\Documents`）
3. 点击「开始索引」，等待完成
4. 切换到「搜索」标签，用自然语言搜索

### 搜索示例

- `数据库迁移` — 找到关于数据库迁移的文档
- `JWT 认证` — 找到身份认证相关的文档
- `性能优化` — 找到性能优化的记录
- `fibonacci` — 找到相关的代码文件

## 支持的格式

| 类别 | 格式 |
|------|------|
| 文档 | .txt .md .pdf .docx |
| 代码 | .py .js .ts .jsx .tsx .java .go .rs .c .cpp .html .css .sh .bash |
| 图片 | .jpg .png .gif .bmp .webp（配置 MiMo API 后可做 OCR） |
| 数据 | .json .yaml .xml .csv .sql .log .ini .cfg |

## 配置 MiMo API（可选提升搜索质量）

在「设置」页面填入 MiMo API Key 后可启用：
- **推理模型重排序** — 搜索结果按语义相关性重新排序，更精准
- **多模态图片识别** — 自动识别图片中的文字和内容

## 技术架构

```
前端 (HTML+JS) → FastAPI 后端 → TF-IDF 向量搜索引擎
                                     ↕
                              JSON 文件持久化
```

搜索核心使用 TF-IDF + 余弦相似度，无需下载任何 ML 模型，即开即用。

## 数据安全

所有数据存储在 `backend/data/` 目录，不上传任何文件到云端。
