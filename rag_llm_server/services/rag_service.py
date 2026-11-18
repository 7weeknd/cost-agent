from services.local_kb import local_kb


class RagService:
    """知识库检索入口: 目前使用本地知识库 (rag_llm_server/knowledge 下的 md/txt)"""

    async def retrieve(self, query: str) -> str:
        """
        根据用户问题检索本地知识库
        :param query: 用户查询语句
        :return: 拼接后的上下文文本, 未命中返回空字符串
        """
        if not query or not query.strip():
            return ""

        try:
            context = local_kb.search(query)
        except Exception as e:
            print(f"❌ [RagService] 检索异常: {e}")
            return ""

        if context:
            print(f"✅ [RagService] 命中本地知识库, 上下文长度 {len(context)}")
            print(f"【传给 LLM 的上下文】:\n{context}")
        else:
            print(f"⚠️ [RagService] 本地知识库未命中: {query}")
        return context


# 实例化单例
rag_service = RagService()
