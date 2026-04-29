"""FileBrain 主服务"""
import logging
import threading
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .config import HOST, PORT
from .mimoclient import MiMoClient
from .vector_store import VectorStore
from .scanner import FileScanner
from .search import SearchService

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("filebrain")

# ---------- 全局单例 ----------
vs = VectorStore()
mimo = MiMoClient()
search_svc = SearchService(vs, mimo)

# 索引状态
_indexing_status = {
    "running": False,
    "current": "",
    "total": 0,
    "done": 0,
    "errors": 0,
    "message": "",
}

def _on_file_parsed(file_path: str, chunks: list[dict]):
    docs = []
    for i, chunk in enumerate(chunks):
        doc_id = VectorStore.make_doc_id(file_path, chunk.get("page", 0), i)
        docs.append({
            "id": doc_id,
            "text": chunk["text"],
            "metadata": {
                "source": chunk["source"],
                "page": chunk.get("page", 0),
                "filename": Path(file_path).name,
            },
        })
    added = vs.add_documents(docs)

scanner = FileScanner(on_file_parsed=_on_file_parsed, mimo_client=mimo)


# ---------- 后台索引线程 ----------
def _index_in_background(directory: str):
    """在后台线程中索引目录"""
    try:
        _indexing_status["running"] = True
        _indexing_status["current"] = directory
        _indexing_status["done"] = 0
        _indexing_status["errors"] = 0
        _indexing_status["message"] = "正在扫描文件..."

        result = scanner.scan_directory(directory)
        _indexing_status["done"] = len(result)
        _indexing_status["total"] = len(result)
        _indexing_status["message"] = f"索引完成，共 {len(result)} 个文件"
        logger.info(f"索引完成: {directory} ({len(result)} 个文件)")
    except Exception as e:
        _indexing_status["errors"] += 1
        _indexing_status["message"] = f"索引失败: {e}"
        logger.error(f"索引失败: {e}")
    finally:
        _indexing_status["running"] = False


# ---------- Request/Response 模型 ----------

class SearchQuery(BaseModel):
    q: str
    top_k: int = 20

class IndexRequest(BaseModel):
    path: str

class ConfigUpdate(BaseModel):
    mimo_api_key: str = ""


# ---------- FastAPI 应用 ----------

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("FileBrain 服务启动")
    if mimo.ready:
        logger.info("MiMo API 已配置")
    else:
        logger.info("MiMo API 未配置（搜索仍可用）")
    yield
    mimo.close()
    logger.info("FileBrain 服务停止")

app = FastAPI(title="FileBrain", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- API 路由 ----------

@app.get("/api/status")
def get_status():
    return {
        "status": "ok",
        "mimo_ready": mimo.ready,
        "indexing": _indexing_status,
        "stats": vs.get_stats(),
    }


@app.post("/api/index")
def index_directory(req: IndexRequest):
    """启动后台索引"""
    path = Path(req.path)
    if not path.exists():
        raise HTTPException(404, f"目录不存在: {req.path}")
    if not path.is_dir():
        raise HTTPException(400, f"不是目录: {req.path}")
    if _indexing_status["running"]:
        raise HTTPException(400, "正在索引中，请等待完成")

    # 启动后台线程
    t = threading.Thread(target=_index_in_background, args=(str(path),), daemon=True)
    t.start()

    return {
        "message": "索引已启动",
        "path": req.path,
    }


@app.get("/api/index-status")
def get_index_status():
    """获取当前索引进度"""
    return _indexing_status


@app.post("/api/search")
def search_documents(query: SearchQuery):
    if not query.q.strip():
        return {"query": query.q, "results": [], "total": 0}
    return search_svc.search(query.q, top_k=query.top_k)


@app.post("/api/config")
def update_config(cfg: ConfigUpdate):
    if cfg.mimo_api_key:
        mimo.api_key = cfg.mimo_api_key
        return {"message": "API Key 已更新"}
    return {"message": "无需更新"}


@app.get("/api/stats")
def get_stats():
    return vs.get_stats()


@app.post("/api/clear")
def clear_index():
    vs.clear()
    return {"message": "索引已清空"}


# ---------- 前端静态文件 ----------

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")


# ---------- 启动入口 ----------

def main():
    import uvicorn
    mimo_status = "[OK]" if mimo.ready else "[  ]"
    print(f"""

    +-----------------------------------+
    |        FileBrain v1.0             |
    |      本地文件语义搜索引擎           |
    +-----------------------------------+

    服务地址: http://{HOST}:{PORT}
    MiMo API: {mimo_status}
    索引状态: {vs.get_stats().get('total_chunks', 0)} 个文本块

    在浏览器中打开 http://{HOST}:{PORT} 即可使用
    """)
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning")


if __name__ == "__main__":
    main()
