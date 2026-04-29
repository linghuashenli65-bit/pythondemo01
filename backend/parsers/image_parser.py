"""图片文件解析 - 用 MiMo 多模态模型做 OCR"""
import base64
import io
import logging
from pathlib import Path
from typing import Optional

from PIL import Image

logger = logging.getLogger(__name__)
MAX_IMAGE_SIZE = 20 * 1024 * 1024  # 20MB


def parse_image(file_path: str, mimo_client=None) -> list[dict]:
    """
    解析图片文件。
    如果有 MiMo API key，调用多模态模型提取文字和内容描述。
    否则返回基本信息。
    """
    path = Path(file_path)
    if path.stat().st_size > MAX_IMAGE_SIZE:
        logger.warning(f"图片过大，跳过: {file_path}")
        return []

    try:
        img = Image.open(str(path))
        width, height = img.size
        fmt = img.format or "PNG"

        # 图片基本信息
        info = f"[图片] {path.name} ({width}x{height}, {fmt})"

        # 如果 MiMo 可用，提取内容
        if mimo_client and mimo_client.ready:
            max_dim = 2048
            if width > max_dim or height > max_dim:
                ratio = min(max_dim / width, max_dim / height)
                img = img.resize((int(width * ratio), int(height * ratio)), Image.LANCZOS)

            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=85)
            buf.seek(0)
            b64 = base64.b64encode(buf.read()).decode("utf-8")

            description = mimo_client.describe_image(b64)
            if description:
                info += f"\n[MiMo 识别]: {description.strip()}"
        else:
            info += "\n[提示: 配置 MiMo API key 后可自动识别图片内容]"

        return [{
            "text": info,
            "source": str(path),
            "page": 0,
        }]

    except Exception as e:
        logger.error(f"解析图片失败: {file_path}: {e}")
        return [{
            "text": f"[图片文件: {path.name}]",
            "source": str(path),
            "page": 0,
        }]
