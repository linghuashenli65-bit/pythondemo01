"""文件解析模块"""
import logging
from pathlib import Path
from typing import Optional

from .parsers.text_parser import parse_text_file, parse_code_file
from .parsers.pdf_parser import parse_pdf
from .parsers.image_parser import parse_image

logger = logging.getLogger(__name__)

# 大文件限制 (50MB)
MAX_FILE_SIZE = 50 * 1024 * 1024


def parse_file(file_path: str, mimo_client=None) -> list[dict]:
    """
    解析文件，返回文本块列表。
    每个块: {"text": str, "source": str, "page": int or None}
    """
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        logger.warning(f"文件不存在: {file_path}")
        return []

    ext = path.suffix.lower()
    size = path.stat().st_size

    if size > MAX_FILE_SIZE:
        logger.warning(f"文件过大，跳过: {file_path} ({size / 1024 / 1024:.1f}MB)")
        return []

    try:
        if ext == ".pdf":
            return parse_pdf(file_path)
        elif ext in {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}:
            return parse_image(file_path, mimo_client)
        elif ext in {".txt", ".md", ".json", ".yaml", ".yml", ".toml", ".xml", ".csv",
                      ".log", ".conf", ".ini", ".cfg", ".sql"}:
            return parse_text_file(file_path)
        elif ext in {".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".rs",
                      ".c", ".cpp", ".h", ".hpp",
                      ".html", ".css", ".scss", ".less",
                      ".sh", ".bash", ".bat", ".ps1"}:
            return parse_code_file(file_path)
        elif ext in {".docx", ".xlsx", ".pptx"}:
            return parse_text_file(file_path)
        else:
            logger.debug(f"不支持的文件类型: {ext}")
            return []
    except Exception as e:
        logger.error(f"解析文件失败 [{file_path}]: {e}")
        return []
