"""
场景模板提取器 - 提取场景设置和环境条件
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from extractors.base import BaseExtractor


class SceneConditionExtractor(BaseExtractor):
    """
    场景模板提取器
    提取场景的设置和环境条件
    """

    EXTRACTOR_NAME = "场景模板"
    OUTPUT_SUBDIR = "05_场景模板"

    SYSTEM_PROMPT = """
    你是一个专业的小说知识提取器。

    任务：从小说文本中提取场景的设置和环境条件

    输出格式要求：
    必须返回严格的JSON格式：
    {
      "entries": [
        {
          "id": "临时ID（基类会重新分配）",
          "场景类型": "室内/室外/街道/房屋/办公室等",
          "时间设定": "白天/夜晚/黄昏/特定时间",
          "地点描述": "具体地点和环境",
          "氛围特征": "温馨/紧张/浪漫/恐怖/肃穆等",
          "环境细节": "温度、湿度、光线、声音等",
          "引用的原文": "相关原文",
          "相关人物": "在场人物",
          "时间背景": "故事中的时间背景",
          "特殊条件": "特殊天气或事件",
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
        """只保留有场景类型和地点描述的条目"""
        if entry.get("场景类型") and entry.get("地点描述"):
            return True
        return False