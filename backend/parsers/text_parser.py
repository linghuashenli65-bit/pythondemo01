"""文本和代码文件解析"""
import logging
from pathlib import Path

from ..config import CHUNK_SIZE, IGNORE_DIRS

logger = logging.getLogger(__name__)


def _chunk_text(text: str, source: str) -> list[dict]:
    """将文本按大小分块"""
    lines = text.split("\n")
    chunks = []
    current_chunk = []
    current_size = 0
    chunk_idx = 0

    for line in lines:
        line_len = len(line) + 1
        if current_size + line_len > CHUNK_SIZE and current_chunk:
            chunks.append({
                "text": "\n".join(current_chunk),
                "source": source,
                "page": chunk_idx,
            })
            current_chunk = [line]
            current_size = line_len
            chunk_idx += 1
        else:
            current_chunk.append(line)
            current_size += line_len

    if current_chunk:
        chunks.append({
            "text": "\n".join(current_chunk),
            "source": source,
            "page": chunk_idx,
        })

    return chunks


def parse_text_file(file_path: str) -> list[dict]:
    """解析纯文本文件"""
    path = Path(file_path)
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        try:
            text = path.read_text(encoding="gbk", errors="replace")
        except Exception:
            text = path.read_text(encoding="latin-1", errors="replace")

    if not text.strip():
        return []

    return _chunk_text(text, str(path))


def parse_code_file(file_path: str) -> list[dict]:
    """解析代码文件，保留结构和注释"""
    path = Path(file_path)
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        text = path.read_text(encoding="latin-1", errors="replace")

    if not text.strip():
        return []

    lines = text.split("\n")
    # 提取函数/类定义作为结构信息
    structure_lines = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if any(stripped.startswith(kw) for kw in
               ["def ", "class ", "function ", "pub fn ", "fn ", "public ",
                "private ", "protected ", "async def", "export ",
                "interface ", "type ", "enum ", "struct ", "impl "]):
            structure_lines.append(f"L{i+1}: {line}")

    header = f"文件: {path.name}\n路径: {path}\n"
    if structure_lines:
        header += "结构:\n" + "\n".join(structure_lines[:30]) + "\n\n"

    full_text = header + text
    return _chunk_text(full_text, str(path))
