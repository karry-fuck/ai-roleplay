"""
统一简化提取器
基于base.py和learn_from_novel.py的最简实现

核心思想：
1. 只需要定义：提取器名称、输出目录、提示词模板
2. 输出结构统一为固定格式
3. 基类功能全部复用

使用方法：
class MyExtractor(SimpleExtractor):
    EXTRACTOR_NAME = "我的提取器"
    OUTPUT_SUBDIR = "01分类/子分类"
    SYSTEM_PROMPT = '''
    你的提示词，重点说明：
    1. 要提取什么内容
    2. 分类标准
    3. JSON格式：{"entries": [{"字段名": "值"}]}
    '''
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from extractors.base import BaseExtractor


class SimpleExtractor(BaseExtractor):
    """统一简化提取器"""

    # 必须定义的常量
    EXTRACTOR_NAME = ""  # 提取器名称
    OUTPUT_SUBDIR = ""   # 输出目录
    SYSTEM_PROMPT = ""   # 提示词（重点说明JSON格式）

    # 固定输出结构
    def get_empty_data_structure(self):
        return {"entries": []}

    def process_chunk(self, text: str, chunk_index: int = 0, total_chunks: int = 1) -> dict:
        """处理文本块"""
        # 构建提示词
        prompt = f"""{self.SYSTEM_PROMPT}

=== 待处理文本 ===
{text[:1000]}

=== 输出格式要求 ===
必须返回JSON格式：
{{
  "entries": [
    {{
      "id": "唯一标识",
      # 用户自定义字段
    }}
  ]
}}

=== 处理进度 ===
第 {chunk_index + 1}/{total_chunks} 个文本块

请返回JSON："""

        # 调用AI
        response = self.ollama_client.generate(
            prompt=prompt,
            system_prompt=self.SYSTEM_PROMPT,
            temperature=0.3,
            max_tokens=4000
        )

        # 解析结果
        try:
            import json
            result = json.loads(response)
            if "entries" not in result:
                result["entries"] = []
            return result
        except:
            return {"entries": []}

    def merge_results(self, all_results: list) -> dict:
        """合并结果"""
        if not all_results:
            return {"entries": []}

        merged = {"entries": []}
        for result in all_results:
            if isinstance(result, dict) and "entries" in result:
                for entry in result["entries"]:
                    # 简单去重
                    if entry.get("id") not in [e.get("id") for e in merged["entries"]]:
                        merged["entries"].append(entry)

        # 重新分配ID
        for i, entry in enumerate(merged["entries"]):
            entry["id"] = f"{i+1:03d}"

        return merged

    def get_chinese_type(self):
        """获取中文类型"""
        parts = self.OUTPUT_SUBDIR.split('/')
        return parts[1] if len(parts) >= 2 else self.OUTPUT_SUBDIR