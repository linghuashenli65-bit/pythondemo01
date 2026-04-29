"""PDF 文件解析"""
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


def parse_pdf(file_path: str) -> list[dict]:
    """解析 PDF 文件，按页提取文本"""
    import fitz  # PyMuPDF

    path = Path(file_path)
    chunks = []
    doc = fitz.open(str(path))
    total_pages = len(doc)

    for page_num in range(total_pages):
        page = doc[page_num]
        text = page.get_text()
        if text.strip():
            chunks.append({
                "text": f"[PDF {path.name} 第{page_num+1}页]\n{text.strip()}",
                "source": str(path),
                "page": page_num,
            })

    doc.close()

    if not chunks:
        chunks.append({
            "text": f"[PDF 文件: {path.name}，共 {total_pages} 页，无可提取文本]",
            "source": str(path),
            "page": 0,
        })

    return chunks
