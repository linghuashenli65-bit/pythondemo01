"""MiMo API 客户端"""
import json
import logging
from typing import Optional

import httpx

from .config import (
    MIMO_API_BASE, MIMO_API_KEY,
    MIMO_MODEL_REASONING, MIMO_MODEL_MULTIMODAL, MIMO_MODEL_EMBEDDING,
)

logger = logging.getLogger(__name__)


class MiMoClient:
    """小米 MiMo API 客户端"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or MIMO_API_KEY
        self.base_url = MIMO_API_BASE
        self._client = httpx.Client(timeout=120.0, base_url=self.base_url)

    @property
    def ready(self) -> bool:
        return bool(self.api_key) and self.api_key != "your-api-key-here"

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def chat(self, model: str, messages: list, **kwargs) -> Optional[str]:
        if not self.ready:
            logger.warning("MiMo API key 未配置，跳过 API 调用")
            return None
        payload = {
            "model": model,
            "messages": messages,
            **kwargs,
        }
        try:
            resp = self._client.post(
                "/chat/completions",
                headers=self._headers(),
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"MiMo API 调用失败: {e}")
            return None

    def summarize_text(self, text: str) -> Optional[str]:
        """用推理模型生成文本摘要"""
        return self.chat(
            model=MIMO_MODEL_REASONING,
            messages=[
                {"role": "system", "content": "你是一个文本摘要助手。用一句话总结以下内容的核心要点。"},
                {"role": "user", "content": f"请总结：\n\n{text[:2000]}"},
            ],
            max_tokens=128,
        )

    def describe_image(self, base64_image: str) -> Optional[str]:
        """用多模态模型描述图片内容"""
        if not self.ready:
            return None
        try:
            resp = self._client.post(
                "/chat/completions",
                headers=self._headers(),
                json={
                    "model": MIMO_MODEL_MULTIMODAL,
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": "请详细描述这张图片中的所有文字内容和画面内容。"},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}},
                            ],
                        }
                    ],
                    "max_tokens": 512,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception as e:
            logger.error(f"图片分析失败: {e}")
            return None

    def rerank(self, query: str, candidates: list[str], top_k: int = 5) -> list[tuple[int, float]]:
        """用推理模型对搜索结果重排序"""
        if not self.ready or not candidates:
            return [(i, 1.0) for i in range(len(candidates))]

        prompt = f"""查询: {query}

候选结果:
"""
        for i, c in enumerate(candidates):
            prompt += f"\n[{i}] {c[:300]}"

        prompt += "\n\n请根据与查询的相关性对以上候选结果排序，从最相关到最不相关。只输出序号列表，格式: [3, 0, 1, 2, ...]"

        result = self.chat(
            model=MIMO_MODEL_REASONING,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=256,
        )
        if not result:
            return [(i, 1.0) for i in range(len(candidates))]

        try:
            indices = json.loads(result.strip())
            scored = [(idx, 1.0 - i * 0.1) for i, idx in enumerate(indices) if idx < len(candidates)]
            return scored[:top_k]
        except (json.JSONDecodeError, ValueError):
            return [(i, 1.0) for i in range(len(candidates))]

    def close(self):
        self._client.close()
