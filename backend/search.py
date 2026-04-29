"""搜索服务"""
import logging

from .vector_store import VectorStore
from .mimoclient import MiMoClient

logger = logging.getLogger(__name__)


class SearchService:
    """组合向量搜索 + MiMo 重排序的搜索服务"""

    def __init__(self, vector_store: VectorStore, mimo_client: MiMoClient):
        self.vs = vector_store
        self.mimo = mimo_client

    def search(self, query: str, top_k: int = 20) -> dict:
        """
        执行搜索。
        1. 先用向量检索初选
        2. 如果有 MiMo API key，用推理模型重排序
        """
        # 1. 向量搜索
        hits = self.vs.search(query, n_results=top_k)
        if not hits:
            return {"query": query, "results": [], "total": 0}

        # 2. 如果 MiMo 可用，用推理模型重排序
        if self.mimo and self.mimo.ready:
            try:
                candidates = [h["text"][:500] for h in hits]
                reranked = self.mimo.rerank(query, candidates, top_k=min(top_k, 10))
                if reranked:
                    # 按重排序得分排列
                    ordered = []
                    seen = set()
                    for idx, score in reranked:
                        if idx < len(hits) and idx not in seen:
                            h = dict(hits[idx])
                            h["rerank_score"] = round(score, 3)
                            ordered.append(h)
                            seen.add(idx)
                    # 补充未在重排序结果中的
                    for i, h in enumerate(hits):
                        if i not in seen:
                            ordered.append(h)
                    hits = ordered
            except Exception as e:
                logger.warning(f"重排序失败，使用原始排序: {e}")

        # 3. 合并相同文件的结果
        file_groups = {}
        for h in hits:
            source = h["metadata"].get("source", "")
            if source not in file_groups:
                file_groups[source] = {
                    "file": source,
                    "filename": source.split("\\")[-1].split("/")[-1],
                    "score": h.get("rerank_score", h["score"]),
                    "matches": [],
                }
            file_groups[source]["matches"].append({
                "text": h["text"][:500],
                "page": h["metadata"].get("page"),
                "score": h.get("rerank_score", h["score"]),
            })

        results = sorted(file_groups.values(), key=lambda x: -x["score"])

        return {
            "query": query,
            "results": results,
            "total": len(results),
        }
