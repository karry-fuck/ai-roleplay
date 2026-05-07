"""
简化知识库管理器

基于固定的文件夹结构，支持向量检索。
移除了复杂的关键词检测和分类逻辑，直接使用向量检索。
"""

import os
import json
import yaml
from typing import List, Dict, Optional,Any
from pathlib import Path

# 处理导入：支持直接运行和模块导入两种模式
try:
    # 作为模块导入时
    from .memory_system import SimpleVectorStore
except ImportError:
    # 直接运行时
    try:
        from src.core.memory_system import SimpleVectorStore
    except ImportError:
        # 如果都失败了，先定义为None，后续再处理
        SimpleVectorStore = None


class KnowledgeManager:
    """知识库管理器 - 支持向量检索"""

    def __init__(self, knowledge_base_path: str = "novel_knowledge_base",
                 use_vector_search: bool = True):
        """
        初始化知识库管理器

        参数:
            knowledge_base_path: 知识库路径
            use_vector_search: 是否使用向量检索
        """
        self.project_root = Path(__file__).resolve().parents[2]
        kb_path = Path(knowledge_base_path)
        self.kb_path = kb_path if kb_path.is_absolute() else (self.project_root / kb_path)
        self.use_vector_search = use_vector_search

        # 向量存储（延迟加载）
        self._vector_stores = {}  # {category_id: SimpleVectorStore}
        self.vector_store_path = self.project_root / "data" / "knowledge_vectors"
        self.vector_store_path.mkdir(parents=True, exist_ok=True)

        # 固定的文件夹结构（根据实际目录结构更新）
        self.categories = {
            "01_角色系统": {
                "name": "角色系统",
                "description": "人物原型、身份标签、弱点配置",
                "keywords": ["角色", "身份", "原型", "弱点", "类型"],
            },
            "02_外貌与服装": {
                "name": "外貌与服装",
                "description": "身体描写、服装配置",
                "keywords": ["外貌", "服装", "身材", "饰品", "描写"],
            },
            "03_语言与语气": {
                "name": "语言与语气",
                "description": "各种语气和语言风格",
                "keywords": ["语气", "语言", "台词", "词语", "态度"],
            },
            "04_心理系统": {
                "name": "心理系统",
                "description": "心理阶段、内心独白",
                "keywords": ["心理", "情绪", "内心", "独白", "变化"],
            },
            "05_场景模板": {
                "name": "场景模板",
                "description": "各种场景模板",
                "keywords": ["场景", "流程", "条件", "模板", "环境"],
            },
            "06_剧情模板系统": {
                "name": "剧情模板系统",
                "description": "内容标签、强度分级",
                "keywords": ["剧情", "模板", "标签", "强度", "事件"],
            },
        }

    def _get_vector_store(self, category_id: str):
        """
        获取或创建指定分类的向量存储

        参数:
            category_id: 分类ID（文件夹ID如'01_角色系统'或中文名如'角色系统'）

        返回:
            SimpleVectorStore 实例
        """
        if not self.use_vector_search:
            return None

        # 如果是中文名，映射到文件夹ID
        if category_id in self.categories:
            folder_id = category_id
        elif category_id in [v['name'] for v in self.categories.values()]:
            # 中文名 -> 文件夹ID
            for fid, info in self.categories.items():
                if info['name'] == category_id:
                    folder_id = fid
                    break
            else:
                folder_id = category_id
        else:
            folder_id = category_id

        # 如果已加载，直接返回
        if folder_id in self._vector_stores:
            return self._vector_stores[folder_id]

        # 尝试加载已有的向量索引
        if SimpleVectorStore is None:
            return None

        index_file = self.vector_store_path / f"{folder_id}_vector.pkl"

        try:
            if index_file.exists():
                print(f"正在加载 {folder_id} 的向量索引...")
                vector_store = SimpleVectorStore.load(str(index_file))
                self._vector_stores[folder_id] = vector_store
                print(f"✓ {folder_id} 向量索引加载成功")
                return vector_store
            else:
                print(f"⚠ {folder_id} 没有向量索引，需要先构建")
                return None
        except Exception as e:
            print(f"⚠ 加载 {folder_id} 向量索引失败: {e}")
            return None

    def build_vector_index(self, category_id: str = None, force_rebuild: bool = False):
        """
        为指定分类构建向量索引

        参数:
            category_id: 分类ID，如 '01_character_system'。如果为None，则为所有分类构建
            force_rebuild: 是否强制重建
        """
        if not self.use_vector_search:
            print("⚠ 向量检索未启用")
            return

        # 检查 SimpleVectorStore 是否可用
        if SimpleVectorStore is None:
            print("⚠ SimpleVectorStore 未能成功导入，请检查 memory_system.py")
            return

        # 确定要构建索引的分类
        categories_to_build = []
        if category_id:
            if category_id in self.categories:
                categories_to_build = [category_id]
            else:
                print(f"⚠ 未知的分类: {category_id}")
                return
        else:
            categories_to_build = list(self.categories.keys())

        # 为每个分类构建索引
        for cat_id in categories_to_build:
            print(f"\n{'='*60}")
            print(f"正在为 {cat_id} ({self.categories[cat_id]['name']}) 构建向量索引")
            print(f"{'='*60}")

            # 检查是否需要重建
            index_file = self.vector_store_path / f"{cat_id}_vector.pkl"
            if not force_rebuild and index_file.exists():
                print(f"索引已存在，使用 force_rebuild=True 来强制重建")
                continue

            # 创建新的向量存储
            vector_store = SimpleVectorStore()
            # 使用中文分类名称作为 collection 名称
            collection_name = f"{self.categories[cat_id]['name']}_knowledge"
            vector_store.collections[collection_name] = {
                'ids': [],
                'embeddings': [],
                'documents': [],
                'metadatas': []
            }

            # 遍历该分类下的所有文件
            category_path = self.kb_path / cat_id
            if not category_path.exists():
                print(f"⚠ 目录不存在: {category_path}")
                continue

            total_items = 0

            for file_path in category_path.rglob('*'):
                if file_path.suffix not in ['.json', '.yaml', '.yml']:
                    continue

                try:
                    # 读取文件
                    with open(file_path, 'r', encoding='utf-8') as f:
                        if file_path.suffix == '.json':
                            data = json.load(f)
                        else:
                            data = yaml.safe_load(f)

                    # 使用新的提取方法（entry级别，不拆散字段）
                    items = self._extract_entries_from_json(
                        data,
                        source_file=str(file_path.relative_to(self.kb_path))
                    )

                    # 添加到向量存储
                    for item in items:
                        # 使用 entry 自己的 top_category 作为 collection 名称
                        collection_name = f"{item['top_category']}_knowledge"

                        vector_store.add_memory(
                            collection_name=collection_name,
                            document=item['text'],
                            metadata={
                                'entry': item['entry'],           # 完整 entry
                                'type': item['type'],             # 分类路径
                                'full_path': item['full_path'],   # 完整路径
                                'source_file': item['source_file']
                            },
                            memory_id=item['id']
                        )
                        total_items += 1

                    print(f"  ✓ {file_path.name}: {len(items)} 个 entries")

                except Exception as e:
                    print(f"  ✗ {file_path.name}: {e}")

            # 保存索引
            print(f"\n共索引 {total_items} 条知识")
            vector_store.save(str(index_file))
            self._vector_stores[cat_id] = vector_store
            print(f"✓ 索引已保存到: {index_file}")

    def _extract_entries_from_json(self, data: any, source_file: str) -> List[Dict]:
        """
        从 JSON 中提取完整的 entries（不拆散字段）
        直接使用 metadata.type 作为分类，无需映射

        确定的 JSON 结构：
        {
          "entries": [
            {
              "id": "xxx",
              ...用户自定义字段（动态，任意多个）...,
              "metadata": {...},
              "vector": []
            }
          ]
        }

        参数:
            data: JSON/YAML加载的数据
            source_file: 来源文件

        返回:
            entry 级别的条目列表
        """
        items = []

        # 获取 entries 数组
        if isinstance(data, dict) and 'entries' in data:
            entries = data['entries']
        elif isinstance(data, list):
            entries = data
        else:
            return []

        for entry in entries:
            # entry 必须是字典，且必须包含 metadata
            if not isinstance(entry, dict) or 'metadata' not in entry:
                continue

            metadata = entry.get('metadata', {})
            entry_type = metadata.get('type', [])

            # type 数组就是完整分类路径
            if not entry_type:
                continue

            top_category = entry_type[0]  # 顶层分类，如 "角色系统"
            full_path = '/'.join(entry_type)  # 完整路径，如 "角色系统/弱点档案"

            # 动态构建文档文本（排除 metadata 和 vector）
            doc_text = self._build_document_from_entry(entry)

            items.append({
                'id': entry.get('id', ''),
                'text': doc_text,
                'entry': entry,
                'type': entry_type,
                'top_category': top_category,
                'full_path': full_path,
                'source_file': source_file
            })

        return items

    def _build_document_from_entry(self, entry: Dict) -> str:
        """
        动态构建用于向量检索的文档文本
        遍历 entry 的所有字段，排除 metadata 和 vector

        参数:
            entry: 单个 entry 对象

        返回:
            组合后的文档文本
        """
        doc_parts = []

        # 遍历所有字段，动态处理
        for key, value in entry.items():
            # 只排除基类添加的两个固定字段
            if key in ['metadata', 'vector']:
                continue

            # 根据值的类型动态处理
            if isinstance(value, list):
                if value:
                    doc_parts.append(f"{key}: {', '.join(str(v) for v in value)}")
            elif isinstance(value, dict):
                # 嵌套字典展开
                nested = self._flatten_dict(value, parent_key=key)
                if nested:
                    doc_parts.append(nested)
            elif isinstance(value, str) and value.strip():
                doc_parts.append(f"{key}: {value}")
            elif value is not None:
                doc_parts.append(f"{key}: {value}")

        return '\n'.join(doc_parts)

    def _flatten_dict(self, d: Dict, parent_key: str = '') -> str:
        """展开嵌套字典为文本"""
        parts = []
        for key, value in d.items():
            full_key = f"{parent_key}.{key}"
            if isinstance(value, list):
                if value:
                    parts.append(f"{full_key}: {', '.join(str(v) for v in value)}")
            elif isinstance(value, str) and value.strip():
                parts.append(f"{full_key}: {value}")
            elif value is not None:
                parts.append(f"{full_key}: {value}")
        return '\n'.join(parts)

    def search_knowledge_vector(self, query: str, category_id: str, n_results: int = 5) -> List[Dict]:
        """
        在指定分类中向量检索知识

        参数:
            query: 查询文本
            category_id: 分类ID（文件夹ID或中文名）
            n_results: 返回结果数量

        返回:
            相关知识列表
        """
        if not self.use_vector_search:
            return []

        vector_store = self._get_vector_store(category_id)
        if not vector_store:
            print(f"⚠ {category_id} 没有向量索引，请先运行 build_vector_index('{category_id}')")
            return []

        # 获取中文分类名用于 collection 名称
        # 因为索引时使用的是中文名，如 "角色系统_knowledge"
        if category_id in self.categories:
            collection_name = f"{self.categories[category_id]['name']}_knowledge"
        else:
            # 如果是中文名，直接使用
            collection_name = f"{category_id}_knowledge"

        # 向量检索
        results = vector_store.search_memories(
            query=query,
            collection_name=collection_name,
            n_results=n_results
        )

        return results


    def _iter_category_search_order(self, context: Optional[Dict[str, Any]] = None) -> List[str]:
        """根据上下文生成分类检索顺序。"""
        category_order = list(self.categories.keys())
        if not context:
            return category_order

        hints: List[str] = []
        for key in ("category", "top_category", "subfolder", "type", "knowledge_hierarchy"):
            value = context.get(key)
            if isinstance(value, str):
                hints.append(value)
            elif isinstance(value, list):
                hints.extend([v for v in value if isinstance(v, str)])

        ordered: List[str] = []
        for hint in hints:
            for cat_id, info in self.categories.items():
                if hint == cat_id or hint == info.get('name') or hint in info.get('keywords', []):
                    if cat_id not in ordered:
                        ordered.append(cat_id)

        for cat_id in category_order:
            if cat_id not in ordered:
                ordered.append(cat_id)
        return ordered

    def search_all_categories(self, query: str, n_results: int = 5, min_similarity: float = 0.2,
                              context: Optional[Dict[str, Any]] = None) -> List[Dict]:
        """跨所有分类搜索并合并结果。"""
        if not self.use_vector_search:
            return []

        all_results: List[Dict] = []
        categories = self._iter_category_search_order(context)
        per_category = max(2, n_results)
        for category_id in categories:
            results = self.search_knowledge_vector(query=query, category_id=category_id, n_results=per_category)
            for result in results:
                result.setdefault('_category_id', category_id)
                result.setdefault('_category_name', self.categories.get(category_id, {}).get('name', category_id))
            all_results.extend(results)

        filtered = [r for r in all_results if r.get('similarity', 0) >= min_similarity]
        filtered.sort(key=lambda x: x.get('similarity', 0), reverse=True)
        return filtered[:n_results]

    def format_results_for_prompt(self, results: List[Dict]) -> str:
        """把检索结果整理为可注入提示词的文本。"""
        if not results:
            return ""

        grouped: Dict[str, List[Dict]] = {}
        for result in results:
            metadata = result.get('metadata', {}) or {}
            entry_type = metadata.get('type', [])
            top_category = result.get('_category_name') or (entry_type[0] if entry_type else metadata.get('category', '未知'))
            grouped.setdefault(top_category, []).append(result)

        sections = []
        for category, items in grouped.items():
            section = [f"#### {category}"]
            for item in items[:5]:
                doc = item.get('document', '')
                sim = item.get('similarity', 0)
                source = (item.get('metadata', {}) or {}).get('source_file', 'unknown')
                section.append(f"- {doc}")
                section.append(f"  (来源: {source}, 相似度: {sim:.2f})")
            sections.append("\n".join(section))

        return "\n" + "=" * 60 + "\n📚 参考知识库（基于语义检索）\n" + "=" * 60 + "\n" + "\n".join(sections) + "\n" + "=" * 60 + "\n"

    def get_contextual_knowledge(self, query: str, context: Optional[Dict[str, Any]] = None,
                                 use_vector: bool = True, max_results: int = 10,
                                 min_similarity: float = 0.2) -> str:
        """对外提供统一的知识检索入口。"""
        if not use_vector or not self.use_vector_search:
            return ""

        results = self.search_all_categories(
            query=query,
            n_results=max_results,
            min_similarity=min_similarity,
            context=context,
        )
        return self.format_results_for_prompt(results)
# 测试
if __name__ == "__main__":
    import sys

    km = KnowledgeManager()

    # 如果有命令行参数，执行构建索引
    if len(sys.argv) > 1 and sys.argv[1] == "build_index":
        category = sys.argv[2] if len(sys.argv) > 2 else None
        force = "--force" in sys.argv
        km.build_vector_index(category_id=category, force_rebuild=force)
    else:
        # 测试检索
        print("=" * 60)
        print("知识库检索测试")
        print("=" * 60)

        # 测试：直接检索角色系统
        print("\n测试：直接检索角色系统")
        print("-" * 40)
        results = km.search_knowledge_vector(
            query="高冷角色",
            category_id="01_角色系统",
            n_results=3
        )

        for i, result in enumerate(results, 1):
            print(f"\n结果 {i}:")
            print(f"相似度: {result.get('similarity', 0):.3f}")
            print(f"内容: {result['document'][:100]}...")
            print(f"来源: {result['metadata'].get('source_file', 'unknown')}")
