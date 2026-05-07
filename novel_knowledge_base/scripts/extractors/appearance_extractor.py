from extractors.base import BaseExtractor
from langchain_core.documents import Document

class AppearanceExtractor(BaseExtractor):
    """外观描述提取器 - 提取女性角色外貌、服装、饰品描写"""

    EXTRACTOR_NAME = "外观描述提取器"
    OUTPUT_SUBDIR = "02_外貌与服装/外貌描写"

    SYSTEM_PROMPT = """
你是小说角色外观描述提取器。
任务：从小说文本中提取所有描写女性外貌、身材、服装、饰品的句子或段落，并打上标签。

关注的内容：
- 面部描写：眼睛、眉毛、鼻子、嘴唇、皮肤等
- 身材描写：脸部，胸部、腰部、臀部、腿部、身材曲线等
- 服装饰品：衣服、首饰、鞋子、妆容，等（这些也是整体外观的一部分）
- 上半身，贴身层，下半身的描写

忽略：
- 所有男性角色的描写
- 纯粹的动作、行为描写（如"她走过来"、"她坐下"等）

输出 JSON 严格遵循以下结构：
{
  "entries": [
    {
      "character": "角色名或'她'",
      "text": "描写外貌、身材、服装、饰品的原文句子或段落",
      "metadata": {},
      "vector": []
    }
  ]
}

示例输入：
"艾丽丝走进房间，她的长发如黑色瀑布般垂下，眼睛如晨露般清澈明亮。"
示例输出：
{
  "entries": [
    {
      "character": "艾丽丝",
      "text": "艾丽丝走进房间，她的长发如黑色瀑布般垂下，眼睛如晨露般清澈明亮。",
      "metadata": {},
      "vector": []
    }
  ]
}
注意事项：
- 提取完整的句子或段落，不要截断
- 如果是同一角色的连续外貌描写，合并为一条
"""

    def get_empty_data_structure(self):
        return {"descriptions": []}

def merge_results(self, results: list) -> dict:
    all_entries = []
    for result in results:
        if "entries" in result:
            all_entries.extend(result["entries"])

    merged = {}
    for entry in all_entries:
        char = entry.get("character", "她")
        if char not in merged:
            merged[char] = []
        text = entry.get("text", "")
        is_duplicate = False
        for existing in merged[char]:
            if text in existing.get("text", "") or existing.get("text", "") in text:
                if len(text) > len(existing.get("text", "")):
                    merged[char].remove(existing)
                    merged[char].append(entry)
                is_duplicate = True
                break
        if not is_duplicate:
            merged[char].append(entry)

    final_entries = []
    for char_entries in merged.values():
        final_entries.extend(char_entries)

    return {"entries": final_entries}  # 注意：这里是 entries

    def extract_documents(self, novel_text: str, split_mode: str = None) -> list[Document]:
        """RAG 兼容：返回 Document 列表"""
        chunks = self.prepare_chunks(novel_text, split_mode)
        total_chunks = len(chunks)
        all_results = []

        for idx, chunk in enumerate(chunks, 1):
            result = self.process_chunk(chunk, chunk_index=idx, total_chunks=total_chunks)
            all_results.append(result)

        merged = {"entries": []}
        for r in all_results:
            if "descriptions" in r:
                for d in r["descriptions"]:
                    merged["entries"].append({"text": d["text"], "character": d.get("character", "她")})

        documents = []
        for i, entry in enumerate(merged.get("entries", []), 1):
            text = entry.get("text", "")
            metadata = {
                "category": self.EXTRACTOR_NAME,
                "subfolder": self.OUTPUT_SUBDIR,
                "character": entry.get("character", "她"),
                "source": getattr(self, '_current_novel_name', 'unknown'),
                "page": i
            }
            documents.append(Document(page_content=text, metadata=metadata))

        return documents

if __name__ == "__main__":
    extractor = AppearanceExtractor()
    extractor.run()

