import math
import os
import re
from collections import Counter
from pathlib import Path

# 默认知识库目录: rag_llm_server/knowledge
DEFAULT_ROOT = Path(__file__).resolve().parent.parent / "knowledge"
SUPPORTED_SUFFIXES = {".md", ".txt"}


class LocalKnowledgeBase:
    """极简本地知识库: 文档切片 + 字符二元组 BM25 检索, 不依赖任何外部服务"""

    def __init__(self, root: str | Path | None = None):
        self.root = Path(root or os.getenv("LOCAL_KB_DIR", DEFAULT_ROOT))
        self.top_k = int(os.getenv("LOCAL_KB_TOP_K", "3"))
        self.min_score = float(os.getenv("LOCAL_KB_MIN_SCORE", "1.9"))
        self._chunks: list[str] = []
        self._tfs: list[Counter] = []
        self._doc_len: list[int] = []
        self._df: Counter = Counter()
        self._avg_len = 0.0
        self._mtime = -1.0
        self._reload_if_changed()

    # --- 索引构建 ---

    def _files(self) -> list[Path]:
        if not self.root.exists():
            return []
        return [
            p
            for p in sorted(self.root.rglob("*"))
            if p.is_file() and p.suffix.lower() in SUPPORTED_SUFFIXES
        ]

    def _fingerprint(self) -> float:
        return max((p.stat().st_mtime for p in self._files()), default=0.0)

    def _reload_if_changed(self):
        mtime = self._fingerprint()
        if mtime == self._mtime:
            return
        self._mtime = mtime
        self._build_index()

    def _build_index(self):
        self._chunks = []
        for path in self._files():
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError as e:
                print(f"⚠️ [LocalKB] 读取失败 {path.name}: {e}")
                continue
            self._chunks.extend(self._split(text))

        self._tfs = []
        self._df = Counter()
        self._doc_len = []
        for chunk in self._chunks:
            tf = Counter(self._tokenize(chunk))
            self._tfs.append(tf)
            self._doc_len.append(sum(tf.values()))
            for term in tf:
                self._df[term] += 1

        total = len(self._chunks)
        self._avg_len = (sum(self._doc_len) / total) if total else 0.0
        if total:
            print(f"📚 [LocalKB] 已加载 {len(self._files())} 个文件, {total} 个片段")
        else:
            print(f"⚠️ [LocalKB] 知识库为空, 请把 md/txt 文档放到 {self.root}")

    @staticmethod
    def _split(text: str) -> list[str]:
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        chunks: list[str] = []
        for para in paragraphs:
            if len(para) <= 400:
                chunks.append(para)
                continue
            # 长段落按 320 字滑窗切分, 保留 80 字重叠, 避免语义被截断
            step, size = 320, 400
            for start in range(0, len(para), step):
                seg = para[start : start + size].strip()
                if seg:
                    chunks.append(seg)
                if start + size >= len(para):
                    break
        return chunks

    @staticmethod
    def _tokenize(text: str) -> list[str]:
        # 去掉空白和标点, 中文用字符二元组, 英文/数字保持连续串
        text = re.sub(r"\s+", "", text.lower())
        text = re.sub(r"[^\w\u4e00-\u9fff]+", "", text)
        if not text:
            return []
        if len(text) == 1:
            return [text]
        return [text[i : i + 2] for i in range(len(text) - 1)]

    # --- 检索 ---

    def search(self, query: str) -> str:
        self._reload_if_changed()
        if not self._chunks or not query.strip():
            return ""

        q_terms = self._tokenize(query)
        if not q_terms:
            return ""

        total = len(self._chunks)
        k1, b = 1.5, 0.75
        scores: list[float] = []

        for idx, tf in enumerate(self._tfs):
            score = 0.0
            norm = k1 * (1 - b + b * (self._doc_len[idx] / self._avg_len if self._avg_len else 0))
            for term in set(q_terms):
                freq = tf.get(term, 0)
                if not freq:
                    continue
                df = self._df.get(term, 0) or 1
                idf = math.log(1 + (total - df + 0.5) / (df + 0.5))
                score += idf * (freq * (k1 + 1)) / (freq + norm)
            # 原句包含完整问题时给一个额外加分
            normalized_q = re.sub(r"\s+", "", query.lower())
            if len(normalized_q) >= 2 and normalized_q in re.sub(r"\s+", "", self._chunks[idx].lower()):
                score += 2.0
            scores.append(score)

        ranked = sorted(range(total), key=lambda i: scores[i], reverse=True)
        picked = [i for i in ranked[: self.top_k] if scores[i] >= self.min_score]
        if not picked:
            return ""
        return "\n\n".join(self._chunks[i] for i in picked)


local_kb = LocalKnowledgeBase()
