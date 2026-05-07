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


class MyExtractor(BaseExtractor):
    """
    我的提取器模板

    用户只需要修改下面的三个常量
    """

    # === 必须修改的部分 ===
    EXTRACTOR_NAME = "我的提取器"
    OUTPUT_SUBDIR = "01_分类/子分类"  # 使用中文，如 "01_角色系统/弱点档案"

    SYSTEM_PROMPT = """
    你是一个专业的小说知识提取器。

    任务：从小说文本中提取[你要提取的内容]

    # 输出格式要求
    必须返回严格的JSON格式：
    {
      "entries": [
        {
          "id": "临时ID（基类会重新分配）",
          # 根据你的需求添加自定义字段，例如：
          "名称": "提取的内容",
          "类型": ["类型1", "类型2"],
          "描述": "详细描述",
          "引用的原文": "相关原文",
          # metadata 和 vector 字段基类会自动添加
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

    # === 可选配置（按需修改） ===
    # 去重策略：similarity（相似度去重）、simple（简单去重）
    DEDUPLICATION_STRATEGY = "similarity"

    # 相似度阈值（0-1，越高越严格）
    SIMILARITY_THRESHOLD = 0.8

    # === 自定义过滤（可选） ===
    def filter_entry(self, entry):
        """
        条件过滤：只保留符合条件的条目
        返回True表示保留，False表示过滤掉
        """
        # 示例：只保留有名称的条目
        if entry.get("名称"):
            return True
        return False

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
    extractor = MyExtractor()

    # 测试基本功能
    print(f"提取器名称: {extractor.EXTRACTOR_NAME}")
    print(f"输出目录: {extractor.OUTPUT_SUBDIR}")
    print(f"去重策略: {extractor.DEDUPLICATION_STRATEGY}")
    print(f"相似度阈值: {extractor.SIMILARITY_THRESHOLD}")

    # 运行提取器
    extractor.run()