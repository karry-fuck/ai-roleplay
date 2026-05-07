"""
NTR剧情提取器示例 - 使用模板创建

使用方法：
1. 已创建，直接在 learn_from_novel.py 中导入使用
2. 或者复制此文件修改
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from extractors.template import MyExtractor


class NtrExtractor(MyExtractor):
    """
    NTR剧情提取器
    从小说中提取NTR相关的剧情元素
    """

    # === 修改这些常量 ===
    EXTRACTOR_NAME = "NTR剧情提取器"
    OUTPUT_SUBDIR = "06_剧情模板系统/NTR"

    SYSTEM_PROMPT = """
    你是NTR剧情提取器。
    任务：从小说文本中提取NTR（寝取）相关的剧情元素和描写。

    # NTR类型分类
    1. 纯爱NTR：原本相爱，一方被他人夺走
    2. 强制NTR：通过强迫、威胁等手段进行
    3. 诱导NTR：通过诱导、欺骗等手段进行
    4. 复仇NTR：为了报复而故意让对方NTR
    5. 愿望NTR：一方自愿或暗中渴望被NTR

    # 输出要求
    对识别出的每个NTR情节，提取：
    1. id: 临时ID（基类会重新分配）
    2. 场景描述: 具体的场景描述（如"房间内"、"办公室"等）
    3. 参与角色: ["主角", "妻子", "情人"] 等
    4. NTR类型: 从上述分类中选择
    5. 情节阶段: ["萌芽期", "发展期", "高潮期", "结束期"]
    6. 情感变化: ["愤怒", "屈辱", "兴奋", "痛苦", "麻木"]
    7. 引用的原文: 相关的原文片段
    8. 总结: 对该NTR情节的简要描述

    # 输出格式
    必须返回严格的JSON格式：
    {
      "entries": [
        {
          "id": "临时ID",
          "场景描述": "房间内",
          "参与角色": ["妻子", "主角", "情人"],
          "NTR类型": "纯爱NTR",
          "情节阶段": "发展期",
          "情感变化": ["屈辱", "愤怒"],
          "引用的原文": "她看着情人，眼中充满了从未对主角表现过的热情。",
          "总结": "妻子对情人表现出强烈的好感，主角感到被背叛",
          "metadata": {},
          "vector": []
        }
      ]
    }

    # 重要提示
    1. 每个条目必须包含所有字段，缺失的用空数组[]或空字符串""
    2. 确保JSON格式正确
    3. 不要省略任何字段
    4. id字段使用临时值即可，基类会重新分配
    """

    # === 可选配置 ===
    # 使用相似度去重
    DEDUPLICATION_STRATEGY = "similarity"
    SIMILARITY_THRESHOLD = 0.8

    # === 自定义过滤（可选） ===
    def filter_entry(self, entry):
        """过滤掉不完整的条目"""
        # 必须有NTR类型和参与角色
        if entry.get("NTR类型") and entry.get("参与角色"):
            # 参与角色必须是一个非空列表
            if isinstance(entry["参与角色"], list) and len(entry["参与角色"]) > 0:
                return True
        return False

    # === 自定义后处理（可选） ===
    def post_process(self, entries):
        """按NTR类型和情节阶段排序"""
        return sorted(
            entries,
            key=lambda x: (
                x.get("NTR类型", ""),
                x.get("情节阶段", "")
            )
        )


# === 使用示例 ===
if __name__ == "__main__":
    # 运行提取器
    extractor = NTRExtractor()
    extractor.run()