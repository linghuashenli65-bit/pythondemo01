"""FileBrain 配置"""
import os
from pathlib import Path

# 数据存储目录
DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)

# 索引数据持久化路径
INDEX_DIR = DATA_DIR / "index"
INDEX_DIR.mkdir(exist_ok=True)

# 索引配置
WATCH_DIRS = []  # 用户添加的扫描目录
WATCH_EXTENSIONS = {
    ".txt", ".md", ".pdf",
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".rs", ".c", ".cpp", ".h", ".hpp",
    ".json", ".yaml", ".yml", ".toml", ".xml", ".csv",
    ".html", ".css", ".scss", ".less",
    ".sh", ".bash", ".bat", ".ps1",
    ".sql", ".conf", ".ini", ".cfg",
    ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp",
    ".docx", ".xlsx", ".pptx",
    ".log",
}
IGNORE_DIRS = {
    "__pycache__", "node_modules", ".git", ".svn", ".venv", ".env",
    "venv", "dist", "build", ".next", ".nuxt",
    "target", "bin", "obj", ".idea", ".vscode",
    "vendor", "third_party", "bower_components",
}

# 搜索配置
SEARCH_RESULT_COUNT = 20
CHUNK_SIZE = 500  # 文本分块大小（字符数）

# MiMo API 配置
MIMO_API_BASE = "https://api.mimo.xiaomi.com/v1"
MIMO_API_KEY = os.environ.get("MIMO_API_KEY", "")
MIMO_MODEL_REASONING = "MiMo-v2.5-reasoning"
MIMO_MODEL_MULTIMODAL = "MiMo-v2.5-vision"
MIMO_MODEL_EMBEDDING = "MiMo-v2.5-embedding"

# 服务器配置
HOST = "127.0.0.1"
PORT = 18632
