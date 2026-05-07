"""
简化知识检索器

提供统一的知识检索接口，直接检索所有分类并按相似度排序。

核心流程：
1. 直接向量检索所有6个分类
2. 按相似度降序排序
3. 返回 Top K 结果
"""

from typing import Dict, List
import sys
from pathlib import Path

# 添加父目录到路径（使core模块可导入）
src_path = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(src_path))

from core.knowledge_manager import KnowledgeManager


class KnowledgeRetriever:
    """简化知识检索器 - 全量检索 + 相似度排序"""

    def __init__(self, knowledge_base_path: str = "novel_knowledge_base"):
        """
        初始化知识检索器

        参数:
            knowledge_base_path: 知识库路径
        """
        self.knowledge_manager = KnowledgeManager(
            knowledge_base_path=knowledge_base_path,
            use_vector_search=True
        )

    def retrieve(self, query: str, max_results: int = 30, min_similarity: float = 0.2) -> Dict:
        """
        统一检索接口 - 搜索所有分类并按相似度排序

        参数:
            query: 用户查询
            max_results: 总共返回的结果数量
            min_similarity: 最小相似度阈值

        返回:
            {
                'query': str,                    # 用户原始查询
                'results': List[Dict],           # 按相似度降序的检索结果
                'total_count': int,              # 总结果数
                'categories_searched': List[str]  # 搜索的分类列表
            }
        """
        print(f"\n{'='*60}")
        print(f"🔍 知识检索")
        print(f"{'='*60}")
        print(f"查询: {query}")
        print(f"最大结果数: {max_results}")
        print(f"相似度阈值: {min_similarity}")
        print()

        # 检索所有分类
        all_results = []
        for category_id in self.knowledge_manager.categories.keys():
            per_category = max_results // 6 + 2  # 每个分类检索的数量
            category_results = self.knowledge_manager.search_knowledge_vector(
                query=query,
                category_id=category_id,
                n_results=per_category
            )

            if category_results:
                print(f"✓ {category_id}: {len(category_results)} 条")
                all_results.extend(category_results)
            else:
                print(f"- {category_id}: 无结果")

        # 过滤低相似度结果
        filtered = [r for r in all_results if r.get('similarity', 0) >= min_similarity]
        filtered.sort(key=lambda x: x.get('similarity', 0), reverse=True)

        # 最终结果
        final_results = filtered[:max_results]

        print(f"\n结果汇总:")
        print(f"  总检索数: {len(all_results)}")
        print(f"  过滤后: {len(filtered)}")
        print(f"  最终返回: {len(final_results)}")

        if final_results:
            print(f"\n前3条最相关结果:")
            for i, item in enumerate(final_results[:3], 1):
                print(f"  {i}. 相似度: {item.get('similarity', 0):.3f}")
                print(f"     内容: {item['document'][:60]}...")
                category = item['metadata'].get('top_category', '未知')
                source = item['metadata'].get('source_file', 'unknown')
                print(f"     分类: {category} | 来源: {source}")
                print()

        return {
            'query': query,
            'results': final_results,
            'total_count': len(final_results),
            'categories_searched': list(self.knowledge_manager.categories.keys())
        }

    def format_for_prompt(self, retrieval_result: Dict) -> str:
        """
        将检索结果格式化为提示词片段

        参数:
            retrieval_result: retrieve() 返回的结果

        返回:
            格式化的文本，可直接插入提示词
        """
        if not retrieval_result['results']:
            return ""

        # 按顶层分类分组
        grouped = {}
        for result in retrieval_result['results']:
            # 从 type 数组获取顶层分类
            entry_type = result['metadata'].get('type', [])
            top_category = entry_type[0] if entry_type else '未知'
            if top_category not in grouped:
                grouped[top_category] = []
            grouped[top_category].append(result)

        # 构建文本
        sections = []
        for category, items in grouped.items():
            section = f"\n#### {category}\n"
            for item in items[:5]:  # 每个分类最多5条
                doc = item['document']
                sim = item.get('similarity', 0)
                source = item['metadata'].get('source_file', 'unknown')

                section += f"- {doc}\n"
                section += f"  (来源: {source}, 相似度: {sim:.2f})\n"
            sections.append(section)

        if not sections:
            return ""

        result = "\n" + "="*60 + "\n"
        result += "📚 参考知识库（基于语义检索）\n"
        result += "="*60
        result += "\n".join(sections)
        result += "\n" + "="*60 + "\n"

        return result


# ========== 测试代码 ==========
if __name__ == "__main__":
    import sys

    print("\n" + "="*60)
    print("🔧 简化知识检索器测试")
    print("="*60 + "\n")

    # 创建检索器
    retriever = KnowledgeRetriever()

    # 测试查询
    test_queries = [
        "黑丝",
        "高冷角色",
        "怎么描写黑丝",
        "角色心理活动",
    ]

    for query in test_queries:
        print(f"\n{'🔍'*40}")
        print(f"查询: {query}")
        print(f"{'🔍'*40}\n")

        result = retriever.retrieve(query, max_results=15)

        print(f"\n{'📊'*40}")
        print(f"结果汇总")
        print(f"{'📊'*40}")
        print(f"  使用查询: {result['query']}")
        print(f"  搜索分类: {result['categories_searched']}")
        print(f"  结果数量: {result['total_count']}")

        if result['results']:
            print(f"\n  前3条最相关结果:")
            for i, item in enumerate(result['results'][:3], 1):
                print(f"    {i}. [{item.get('similarity', 0):.4f}] {item['document'][:50]}...")

        # 格式化为提示词
        formatted = retriever.format_for_prompt(result)
        if formatted:
            print(f"\n  提示词格式（前300字符）:")
            print(f"    {formatted[:300]}...")

        print()