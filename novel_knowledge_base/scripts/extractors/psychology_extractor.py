"""
心理系统提取器 - 提取角色的心理活动和情感描写
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from extractors.base import BaseExtractor


class PsychologyExtractor(BaseExtractor):
    """
    心理系统提取器
    提取角色的心理活动、情感变化和内心描写
    """

    EXTRACTOR_NAME = "心理系统"
    OUTPUT_SUBDIR = "04_心理系统"

    SYSTEM_PROMPT = """
    你是一个专业的小说知识提取器。

    任务：从小说文本中提取角色的心理活动和情感描写

    输出格式要求：
    必须返回严格的JSON格式：
    {
      "entries": [
        {
          "id": "临时ID（基类会重新分配）",
          "心理状态": "喜悦/愤怒/悲伤/恐惧/惊讶/厌恶",
          "情感强度": "强烈/中等/微弱",
          "心理描述": "具体的心理活动描述",
          "引发原因": "导致该心理状态的原因",
          "行为表现": "该心理状态下的行为表现",
          "引用的原文": "相关原文",
          "相关人物": "角色名称",
          "情感变化": "从什么情感变化到当前情感",
          "持续时间": "该状态持续的时间",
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
        """只保留有心理状态和引用原文的条目"""
        if entry.get("心理状态") and entry.get("引用的原文"):
            return True
        return False