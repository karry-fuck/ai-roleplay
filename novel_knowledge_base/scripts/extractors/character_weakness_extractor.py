"""
简单提取器模板 - 用户可以直接复制使用

使用方法：
1. 复制此文件：cp template.py my_extractor.py
2. 修改类名、输出目录和提示词
3. 在 learn_from_novel.py 中添加导入

特点：
- 继承 base.py 的所有功能（智能去重、元数据管理、自动ID分配）
- 只需要定义 3 个常量
- 输出格式统一为 {"entries": [...]}
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from extractors.base import BaseExtractor


class CharacterWeaknessExtractor(BaseExtractor):
    """
    我的提取器模板

    用户只需要修改下面的三个常量
    """

    # === 必须修改的部分 ===
    EXTRACTOR_NAME = "角色弱点提取器"
    OUTPUT_SUBDIR = "01_角色系统/弱点档案"

    SYSTEM_PROMPT = """
你是小说角色弱点识别提取器，专注于提取女性角色的心理、生理、关系、地位等方面的软肋、耻点、破防点。

## 参考分类体系（优先参考，但不强制必须套用，可自创更贴合原文的名称）：
### 心理类弱点（示例）：
- 权威崩塌、自尊破碎、控制欲失控、完美主义、羞耻触发、洁癖反差、保守观念冲击、情感动摇、依赖成瘾、斯德哥尔摩、孤独恐惧、渴望认可、道德沦陷、背叛罪恶感、认知失调、信念崩塌、失控恐惧
### 生理类弱点（示例）：
- 身体背叛、敏感体质、生理需求失控、身体弱点、疼痛敏感、生理反应诚实、声音失控
### 关系类弱点（示例）：
- 保护亲人、亲情绑架、家庭责任、爱情软肋、情感操控、嫉妒心、背叛朋友
### 地位类弱点（示例）：
- 权力欲望、地位焦虑、面子观念、名誉受损、隐私泄露

## 角色类型参考（用于判断适用范围，可多选或不选）：
冷傲权威型、霸气女王型、严师型、母亲权威型、女帝型、熟女御姐型、清冷仙子型、女强人型……

## 输出要求：
严格输出以下 JSON 结构，不要添加任何额外文字：
{
  "entries": [
    {
      "id": "temp-001",                     // 临时ID，基类会重新分配
      "character": "纪宁 或 文中明确名字",   // 优先用原文角色名，无名用"女主角"
      "weakness_name": "简短具体的弱点名称（4-10字，最好原创贴合原文）",   // 这是最核心字段，例如“杀夫真相暴露下的权威崩塌”
      "weakness_tags": ["心理类", "权威相关", "NTR相关"] 或其他你认为合适的标签数组（1-4个）
      "trigger": "一句话描述触发条件或场景",
      "core_effect": "弱点被触发后的核心表现（一句话）",
      "original_text": "直接引用的原文片段（保留上下文，50-200字）",
      "summary": "对这个弱点的简要总结（包含本质、触发、后果）",
      "applicable_roles": ["冷傲权威型", "母亲权威型"] 或 []（从参考中选或留空）
      "metadata": {
        "scene": "墓碑前 / 会议厅 / 被威胁时",
        "intensity": "中 / 高 / 极致"
      },
      "vector": []
    }
  ]
}

## 严格规则：
1. 每条必须有真实的“original_text”作为证据，没有原文支持的不要提取
2. weakness_name 要具体、有辨识度，不要只写大类（如不要只写“心理弱点”）
3. 优先提取最具冲击力、导致角色明显崩溃/堕落的弱点
4. 如果一段文本里没有明显弱点表现，entries 可以是空数组 []
5. 性别不需填写（默认针对女性角色）
6. 宁缺毋滥：宁可少提取，也不要幻觉或泛泛而谈
7. 目标：每段文本提取 0~5 条高质量弱点
8. id 从001开始递增，每条记录一个唯一id
"""



    # === 可选配置（按需修改） ===
    # 去重策略：similarity（相似度去重）、simple（简单去重）
    DEDUPLICATION_STRATEGY = "similarity"

    # 相似度阈值（0-1，越高越严格）
    SIMILARITY_THRESHOLD = 0.8


    # === 自定义后处理（可选） ===
    def post_process(self, entries):
        """
        后处理：在合并后对条目进行处理
        返回处理后的条目列表
        """
        # 示例：按名称排序
        entries.sort(key=lambda x: x.get("名称", ""))
        return entries

    # === 基础功能（一般不需要修改） ===
    def get_chinese_type(self):
        """获取中文类型描述"""
        parts = self.OUTPUT_SUBDIR.split('/')
        if len(parts) >= 2:
            return parts[1]
        return self.OUTPUT_SUBDIR


# === 使用示例 ===
if __name__ == "__main__":
    # 创建提取器实例
    extractor = CharacterWeaknessExtractor()

    # 测试基本功能
    print(f"提取器名称: {extractor.EXTRACTOR_NAME}")
    print(f"输出目录: {extractor.OUTPUT_SUBDIR}")
    print(f"去重策略: {extractor.DEDUPLICATION_STRATEGY}")
    print(f"相似度阈值: {extractor.SIMILARITY_THRESHOLD}")

    # 运行提取器
    extractor.run()
