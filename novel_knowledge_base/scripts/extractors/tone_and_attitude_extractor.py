"""
语气态度提取器 - 提取角色的语气特征和态度
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from extractors.base import BaseExtractor


class ToneAndAttitudeExtractor(BaseExtractor):
    """
    语气态度提取器
    提取角色的语气特征、说话方式和态度表现
    """

    EXTRACTOR_NAME = "语气态度"
    OUTPUT_SUBDIR = "03_语言与语气/语气态度"

    SYSTEM_PROMPT = """
    你是一个专业的小说知识提取器。

    任务：从小说文本中提取角色的语气特征和态度表现

    输出格式要求：
    必须返回严格的JSON格式：
    {
      "entries": [
        {
          "id": "临时ID（基类会重新分配）",
          "语气类型": "温和/激烈/冷静/热情/傲慢/谦卑等",
          "态度特征": "描述角色的态度特征",
          "说话方式": "直率委婉/简洁啰嗦/礼貌粗鲁等",
          "引用的原文": "相关原文",
          "相关人物": "角色名称",
          "使用场景": "该语气态度出现的场景",
          "对话对象": "与谁对话时使用",
          "变化规律": "何时会变化",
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
    SIMILARITY_THRESHOLD = 0.85

    def filter_entry(self, entry):
        """只保留有语气类型和相关人物的条目"""
        if entry.get("语气类型") and entry.get("相关人物"):
            return True
        return False