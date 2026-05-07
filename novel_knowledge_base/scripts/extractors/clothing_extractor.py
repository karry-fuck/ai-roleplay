"""
服装提取器
从小说中提取女性角色的服装和服装描述
对应 02_appearance_and_clothing/clothing

输出格式为知识库条目，支持向量检索
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from extractors.base import BaseExtractor


class ClothingExtractor(BaseExtractor):
    """服装信息提取器"""

    EXTRACTOR_NAME = "服装信息提取器"
    OUTPUT_SUBDIR = "02_外貌与服装/服装配置"

    SYSTEM_PROMPT = """
你是小说角色服装信息提取器。
任务：从小说文本中提取每个女性角色的服装、贴身衣物、外搭、鞋子、丝袜和饰物。

## 女性角色类型参考（用于判断"适用的角色类型"字段）：
- 冷傲权威型：高冷、威严、俯视他人、习惯性掌控
- 霸气女王型：强势、霸气、不容置疑、天生领袖
- 严师型：严格、苛刻、高标准、不近人情
- 母亲权威型：既有母性又有威严、恩威并施
- 女帝/女皇型：帝王之姿、掌控一切、高高在上
- 妖媚控制型：魅惑、善于操纵、性感诱惑、以柔克刚
- 狐狸精型：狡黠、善用美色、心机深沉
- 熟女御姐型：成熟、风韵犹存、经验丰富、优雅从容
- 清冷仙子型：出尘、不染凡俗、高远、不食人间烟火
- 娇羞少女型：害羞、天真、可爱、不谙世事
- 纯真无邪型：天真烂漫、善良、毫无心机
- 邻家女孩型：亲切、平易近人、温柔可人
- 傲娇型：表面高傲内心柔软、口是心非
- 顺从型：温顺、听话、依赖、易于掌控
- 泼辣型：直爽、火爆、敢爱敢恨、性格鲜明
- 冷酷无情型：冷血、残忍、无情、以自我为中心
- 女强人型：事业心强、独立自主、不服输
- 病娇型：病态的爱、极端占有欲、情感不稳定
- 腹黑型：外表无害内心阴险、善于伪装
- 反差萌型：外表与内心反差巨大
- 母亲/母亲角色
- 师尊/师父/师太
- 贵妇/夫人/大小姐/千金
- 丫鬟/侍女/婢女
- 女帝/女王/公主/郡主

## 重要规则：
1. 只提取女性角色的服装，忽略所有男性角色
2. 如果文本中没有明确女性角色名字，用"她"表示该角色
3. **不要把身体、胸部、臀部、乳峰等肉体描写当作衣物**
4. 每条记录只保留最典型的 1-2 句服装描述
5. 同一角色的服装列表可以合并去重，但不要过度积累

## 输出要求：

对识别出的每个角色服装，提取：
1. id: 唯一编号（从001开始递增）
2. 类别: 固定为"角色服装"
3. 角色名: 角色的名字（如"武笑菊"、"文月竹"）或"她"
4. 性别: 该角色的性别（女性）
5. 穿搭适用的角色类型: **重要** - 该服装适合哪些角色类型（数组，如["清冷仙子型", "邻家女孩型"]），从服装风格和角色特征中判断
6. 服装列表: 按部位分类的服装列表
   - 上身: 上衣、外套等
   - 下身: 裙子、裤子、丝袜等
   - 足部: 鞋子等
   - 贴身层: 内衣、内裤等
   - 外搭层: 外套、披肩等
   - 饰物: 首饰、发饰等
7. 原文描述: 原文服装描述（最多提取100字）
8. metadata: 空对象，用于后续处理
9. vector: 空数组，用于后续向量处理

输出 JSON 结构：
{
  "entries": [
    {
      "id": "001",
      "角色名": "她",
      "性别": "女性",
      "穿搭适用的角色类型":["邻家女孩型"]
      "服装列表": {
        "上身": ["白色襦裙", "薄纱衫"],
        "下身": ["短裙", "冰蓝色丝袜"],
        "足部": ["蝴蝶结小皮鞋"],
        "贴身层": [],
        "外搭层": [],
        "饰物": []
      },
      "原文服装描述": "白色的洛丽塔裙子层层叠叠，搭配着白丝袜和小皮鞋，一头粉色的长发梳成双马尾，末端系着可爱的蝴蝶结。",
      "metadata": {},
      "vector": []
    }
  ]
}

## 注意事项：
- 只提取女性角色的服装
- 服装列表中的每一项应该是简洁的服装名称，可以有原文的修辞
- 相同角色的服装可以合并去重，但要保持精简
- 如果某个服装类别为空，用空数组表示
"""

    def get_empty_data_structure(self):
        return {"entries": []}

    def filter_body_parts(self, items: list) -> list:
        """过滤掉身体部位描写"""
        body_keywords = ["乳", "臀", "胸", "肌肤", "玉体", "柔软", "香汗", "汗珠", "腰肢", "腹", "阴",
                        "巨乳", "双峰", "乳房", "乳头", "肉体", "丰满", "胴体", "蜜穴", "私处"]
        filtered = []
        for item in items:
            # 检查是否包含身体部位关键词
            if not any(word in item for word in body_keywords):
                filtered.append(item)
        return filtered

    def merge_results(self, results: list) -> dict:
        """
        合并所有chunk的结果

        策略：
        1. 按角色名分组
        2. 相同角色的服装列表合并去重
        3. 典型穿搭保留最长的描述（通常最完整）
        4. 不强制角色统一（不把所有"她"替换成某个角色名）
        """
        merged_by_character = {}

        for result in results:
            entries = result.get("entries", [])
            for entry in entries:
                char = entry.get("角色名", "她")

                if char not in merged_by_character:
                    # 初始化该角色的数据
                    merged_by_character[char] = {
                        "id": entry.get("id", ""),
                        "类别": entry.get("类别", "角色服装"),
                        "角色名": char,
                        "性别": entry.get("性别", "女性"),
                        "服装列表": {
                            "上身": [],
                            "下身": [],
                            "足部": [],
                            "贴身层": [],
                            "外搭层": [],
                            "饰物": []
                        },
                        "典型穿搭": entry.get("典型穿搭", ""),
                        "总结": entry.get("总结", ""),
                        "metadata": entry.get("metadata", {}),
                        "vector": []
                    }

                # 合并服装列表（去重）
                clothing_list = entry.get("服装列表", {})
                for category, items in clothing_list.items():
                    if category in merged_by_character[char]["服装列表"]:
                        # 过滤身体部位
                        filtered_items = self.filter_body_parts(items)
                        for item in filtered_items:
                            # 去重：检查是否已存在
                            if item and item not in merged_by_character[char]["服装列表"][category]:
                                merged_by_character[char]["服装列表"][category].append(item)

                # 保留更长的典型穿搭描述（通常更完整）
                current_typical = merged_by_character[char]["典型穿搭"]
                new_typical = entry.get("典型穿搭", "")
                if len(new_typical) > len(current_typical):
                    merged_by_character[char]["典型穿搭"] = new_typical

                # 更新总结（保留更详细的）
                current_summary = merged_by_character[char]["总结"]
                new_summary = entry.get("总结", "")
                if len(new_summary) > len(current_summary):
                    merged_by_character[char]["总结"] = new_summary

                # 合并 metadata 中的标签
                if "metadata" in entry:
                    entry_metadata = entry["metadata"]
                    for key in ["风格标签", "适用场景", "色彩倾向"]:
                        if key in entry_metadata and isinstance(entry_metadata[key], list):
                            if key not in merged_by_character[char]["metadata"]:
                                merged_by_character[char]["metadata"][key] = []
                            # 合并去重
                            for tag in entry_metadata[key]:
                                if tag and tag not in merged_by_character[char]["metadata"][key]:
                                    merged_by_character[char]["metadata"][key].append(tag)

                    # 更新小说原名
                    if "小说原名" in entry_metadata:
                        merged_by_character[char]["metadata"]["小说原名"] = entry_metadata["小说原名"]

        # 转换为 entries 格式，并分配ID
        final_entries = []
        id_counter = 1
        for char in sorted(merged_by_character.keys()):
            entry = merged_by_character[char]
            entry["id"] = f"{id_counter:03d}"
            id_counter += 1
            final_entries.append(entry)

        return {"entries": final_entries}

    def get_chinese_type(self):
        """返回中文类型描述"""
        return "服装配置"


if __name__ == "__main__":
    extractor = ClothingExtractor()
    extractor.run()
