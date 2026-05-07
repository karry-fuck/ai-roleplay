"""
词语偏好提取器 - 提取角色常用的词语和行为偏好
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from extractors.base import BaseExtractor


class WordAndActionExtractor(BaseExtractor):
    """
    词语偏好提取器
    提取角色常用的词语、语气词、口头禅和行为偏好
    """

    EXTRACTOR_NAME = "词语偏好"
    OUTPUT_SUBDIR = "03_语言与语气/词语偏好"

    SYSTEM_PROMPT = """
    你是一个专业的小说词语知识提取器。

    任务：从小说文本中提取角色的词语偏好和行为习惯

    输出格式要求：
    必须返回严格的JSON格式：
    {
      "entries": [
        {
          "id": "临时ID（基类会重新分配）",
          "类型": "词语偏好/行为偏好",
          "描述": "具体的词语或行为描述",
          "引用的原文": "相关原文",
          "相关人物": "角色名称",
          "使用场景": "使用该词语或行为的具体场景",
          "情感色彩": "正面/负面/中性",
          "频繁程度": "高频/中频/低频",
          "metadata": {},
          "vector": []
        }
      ]
    }

    重要提示：
    1. 每个条目必须包含所有字段，缺失的用空数组[]或空字符串""
    2. 确保JSON格式正确
    3. 不要省略任何字段
    4. id字段使用临时值即可，基类会重新分配
    """

    DEDUPLICATION_STRATEGY = "similarity"
    SIMILARITY_THRESHOLD = 0.8

    def filter_entry(self, entry):
        """只保留有具体描述的条目"""
        if entry.get("描述") and entry.get("相关人物"):
            return True
        return False
