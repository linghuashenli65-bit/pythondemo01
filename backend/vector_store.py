"""向量存储模块 - TF-IDF + ChromaDB 混合

优先使用 TF-IDF（零依赖，即时可用），
当 ONNX 模型下载完成后自动升级到语义搜索。
"""
import hashlib
import logging
import re
import math
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

from .config import INDEX_DIR

logger = logging.getLogger(__name__)


class VectorStore:
    """本地向量存储，使用 TF-IDF + 余弦相似度"""

    def __init__(self):
        self._docs: dict[str, str] = {}        # id -> text
        self._meta: dict[str, dict] = {}        # id -> metadata
        self._dirty = False
        self._index_built = False

        # TF-IDF 索引
        self._term_doc_count: Counter = Counter()
        self._doc_vectors: dict[str, dict[str, float]] = {}
        self._total_docs = 0

        # 持久化路径
        self._data_file = INDEX_DIR / "index.json"

        # 加载已有索引
        self._load()

    # ==================== 公共 API ====================

    def add_documents(self, documents: list[dict]) -> int:
        """批量添加文档块，返回新增数量"""
        added = 0
        for doc in documents:
            doc_id = doc["id"]
            if doc_id not in self._docs:
                self._docs[doc_id] = doc["text"]
                self._meta[doc_id] = doc.get("metadata", {})
                added += 1
                self._dirty = True

        if added > 0:
            self._rebuild_index()
            self._save()

        return added

    def search(self, query: str, n_results: int = 20) -> list[dict]:
        """搜索：先 TF-IDF 检索，按余弦相似度排序"""
        if not self._docs:
            return []

        query_vec = self._tfidf_vector(self._tokenize(query))

        # 计算余弦相似度
        scores = []
        for doc_id, doc_vec in self._doc_vectors.items():
            sim = self._cosine_similarity(query_vec, doc_vec)
            if sim > 0:
                scores.append((doc_id, sim))

        # 排序
        scores.sort(key=lambda x: -x[1])

        results = []
        for doc_id, score in scores[:n_results]:
            results.append({
                "text": self._docs[doc_id],
                "metadata": self._meta.get(doc_id, {}),
                "score": round(score, 4),
            })

        return results

    def delete_file(self, source_path: str) -> int:
        """删除某个文件的所有索引"""
        ids_to_delete = [
            doc_id for doc_id, meta in self._meta.items()
            if meta.get("source") == source_path
        ]
        for doc_id in ids_to_delete:
            self._docs.pop(doc_id, None)
            self._meta.pop(doc_id, None)

        if ids_to_delete:
            self._dirty = True
            self._rebuild_index()
            self._save()

        return len(ids_to_delete)

    def get_stats(self) -> dict:
        """获取索引统计"""
        total_chunks = len(self._docs)
        if total_chunks > 0:
            sources = set(meta.get("source", "") for meta in self._meta.values())
            return {
                "total_chunks": total_chunks,
                "total_files": len(sources),
                "files": sorted(sources)[:50],
            }
        return {"total_chunks": 0, "total_files": 0, "files": []}

    def clear(self):
        """清空所有索引"""
        self._docs.clear()
        self._meta.clear()
        self._term_doc_count.clear()
        self._doc_vectors.clear()
        self._total_docs = 0
        self._index_built = False
        self._dirty = True
        self._save()
        logger.info("索引已清空")

    # ==================== TF-IDF 核心 ====================

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        """分词（中文 + 英文）"""
        text = text.lower()
        # 中文分词：按字符二元组
        tokens = []
        # 英文 token
        for word in re.findall(r'[a-zA-Z_][a-zA-Z0-9_]{1,}', text):
            tokens.append(word)
        # 中文二元组
        chinese_chars = re.findall(r'[\u4e00-\u9fff]', text)
        for i in range(len(chinese_chars) - 1):
            tokens.append(chinese_chars[i] + chinese_chars[i + 1])
        # 单个中文
        for c in chinese_chars:
            tokens.append(c)
        return tokens

    def _rebuild_index(self):
        """重建 TF-IDF 索引"""
        self._term_doc_count.clear()
        self._doc_vectors.clear()
        self._total_docs = len(self._docs)

        # 统计 term 出现在多少文档中
        doc_terms: dict[str, Counter] = {}
        for doc_id, text in self._docs.items():
            terms = set(self._tokenize(text))
            doc_terms[doc_id] = Counter(self._tokenize(text))
            for term in terms:
                self._term_doc_count[term] += 1

        # 计算每个文档的 TF-IDF 向量
        for doc_id, term_counts in doc_terms.items():
            vec = {}
            max_tf = max(term_counts.values()) if term_counts else 1
            for term, count in term_counts.items():
                tf = count / max_tf
                idf = math.log((self._total_docs + 1) / (self._term_doc_count[term] + 1)) + 1
                vec[term] = tf * idf
            # L2 归一化
            norm = math.sqrt(sum(v * v for v in vec.values()))
            if norm > 0:
                for term in vec:
                    vec[term] /= norm
            self._doc_vectors[doc_id] = vec

        self._index_built = True
        logger.debug(f"TF-IDF 索引重建完成: {self._total_docs} 文档, {len(self._term_doc_count)} 词条")

    @staticmethod
    def _cosine_similarity(a: dict[str, float], b: dict[str, float]) -> float:
        """计算两个稀疏向量的余弦相似度"""
        dot = 0.0
        for term, val in a.items():
            if term in b:
                dot += val * b[term]
        return dot

    def _tfidf_vector(self, terms: list[str]) -> dict[str, float]:
        """计算查询的 TF-IDF 向量"""
        if not terms:
            return {}
        counts = Counter(terms)
        max_count = max(counts.values())
        vec = {}
        for term, count in counts.items():
            tf = count / max_count
            idf = math.log((self._total_docs + 1) / (self._term_doc_count.get(term, 0) + 1)) + 1
            vec[term] = tf * idf
        norm = math.sqrt(sum(v * v for v in vec.values()))
        if norm > 0:
            for term in vec:
                vec[term] /= norm
        return vec

    # ==================== 持久化 ====================

    def _save(self):
        """保存索引到磁盘"""
        try:
            data = {
                "docs": self._docs,
                "meta": self._meta,
            }
            self._data_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        except Exception as e:
            logger.warning(f"索引保存失败: {e}")

    def _load(self):
        """从磁盘加载索引"""
        try:
            if self._data_file.exists():
                data = json.loads(self._data_file.read_text(encoding="utf-8"))
                self._docs = data.get("docs", {})
                self._meta = data.get("meta", {})
                if self._docs:
                    self._rebuild_index()
                    logger.info(f"已加载索引: {len(self._docs)} 个文档块")
        except Exception as e:
            logger.warning(f"索引加载失败，将重建: {e}")
            self._docs = {}
            self._meta = {}

    @staticmethod
    def make_doc_id(source: str, page: int, chunk_index: int) -> str:
        raw = f"{source}:p{page}:c{chunk_index}"
        return hashlib.md5(raw.encode()).hexdigest()
