#!/usr/bin/env python3
"""
知识库向量索引构建脚本
为所有知识库分类构建向量索引，支持语义检索
"""
import sys
import os
from pathlib import Path

# 添加src到路径
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core.knowledge_manager import KnowledgeManager


def interactive_test():
    """交互式测试检索功能"""
    print("\n" + "="*70)
    print("🔍 向量检索测试")
    print("="*70)

    km = KnowledgeManager(use_vector_search=True)
    vector_dir = Path("data/knowledge_vectors")

    # 列出可用分类
    categories = []
    for cat_id, info in km.categories.items():
        index_file = vector_dir / f"{cat_id}_vector.pkl"
        if index_file.exists() and index_file.stat().st_size > 0:
            categories.append((cat_id, info['name'], index_file.stat().st_size))

    if not categories:
        print("\n⚠ 没有可用的向量索引！")
        return

    print("\n📚 可用分类:")
    for i, (cat_id, cat_name, size) in enumerate(categories, 1):
        size_kb = size / 1024
        print(f"  {i}. {cat_id} ({cat_name}) - {size_kb:.2f} KB")

    print("\n" + "="*70)
    print("提示: 回车默认检索所有分类，输入 'quit' 退出")
    print("="*70 + "\n")

    while True:
        try:
            # 选择分类
            choice = input("🔍 选择分类 (编号/all/quit, 回车默认all): ").strip()

            if not choice:
                choice = "all"

            if choice.lower() in ['quit', 'exit', 'q', '退出']:
                print("\n👋 测试结束")
                break

            # 输入查询
            query = input("📝 请输入查询: ").strip()

            if not query:
                continue

            if choice.lower() in ['all', '全部']:
                print(f"\n{'─'*70}")
                print(f"正在所有分类中检索: {query}")
                print(f"{'─'*70}")

                all_results = []
                for cat_id, cat_name, _ in categories:
                    results = km.search_knowledge_vector(
                        query=query,
                        category_id=cat_id,
                        n_results=5
                    )
                    for result in results:
                        result['_category'] = cat_name
                    all_results.extend(results)

                all_results.sort(key=lambda x: x.get('similarity', 0), reverse=True)
                results = all_results[:10]
            else:
                try:
                    idx = int(choice) - 1
                    if 0 <= idx < len(categories):
                        cat_id, cat_name, _ = categories[idx]
                        print(f"\n{'─'*70}")
                        print(f"正在 {cat_name} 中检索: {query}")
                        print(f"{'─'*70}")

                        results = km.search_knowledge_vector(
                            query=query,
                            category_id=cat_id,
                            n_results=10
                        )
                    else:
                        print(f"❌ 无效的编号，请输入 1-{len(categories)}")
                        continue
                except ValueError:
                    print(f"❌ 无效的输入")
                    continue

            if not results:
                print("❌ 没有检索到结果\n")
                continue

            print(f"\n✓ 检索到 {len(results)} 条结果:\n")

            for i, result in enumerate(results, 1):
                similarity = result.get('similarity', 0)
                metadata = result.get('metadata', {})
                entry = metadata.get('entry', {})
                source_file = metadata.get('source_file', 'unknown')
                category = result.get('_category', metadata.get('type', ['未知'])[0])

                print(f"【结果 {i}】相似度: {similarity:.4f} | 分类: {category}")
                print(f"   来源: {source_file}")

                # 动态显示所有字段
                for key, value in entry.items():
                    if key in ['metadata', 'vector', 'id']:
                        continue

                    if isinstance(value, list):
                        if value:
                            value_str = ', '.join(str(v) for v in value[:5])
                            if len(value) > 5:
                                value_str += f"... (共{len(value)}项)"
                            print(f"   {key}: {value_str}")
                    elif isinstance(value, str) and len(value) > 150:
                        print(f"   {key}: {value[:150]}...")
                    elif isinstance(value, dict):
                        nested_str = ', '.join(f"{k}={v}" for k, v in list(value.items())[:3])
                        print(f"   {key}: {{{nested_str}...}}")
                    else:
                        print(f"   {key}: {value}")

                print()

        except KeyboardInterrupt:
            print("\n\n👋 测试结束")
            break
        except Exception as e:
            print(f"❌ 出错了: {e}\n")


def build_all_indices(force_rebuild=False):
    """为所有知识库分类构建向量索引"""
    print("\n" + "="*60)
    print("🔧 知识库向量索引构建工具")
    print("="*60)

    # 删除旧的向量索引文件
    vector_dir = Path("data/knowledge_vectors")
    if vector_dir.exists():
        print("\n🗑️ 清理旧的向量索引文件...")
        index_files = list(vector_dir.glob("*.pkl"))
        if index_files:
            for idx_file in index_files:
                idx_file.unlink()
                print(f"   删除: {idx_file.name}")
        print("✅ 旧索引文件清理完成\n")
    else:
        vector_dir.mkdir(parents=True, exist_ok=True)

    # 初始化知识管理器
    kb_manager = KnowledgeManager(
        knowledge_base_path="novel_knowledge_base",
        use_vector_search=True
    )

    # 构建所有分类的索引
    print(f"\n开始构建向量索引...")
    print(f"知识库路径: novel_knowledge_base")
    print(f"强制重建: {force_rebuild}")
    print(f"\n{'='*60}\n")

    kb_manager.build_vector_index(category_id=None, force_rebuild=force_rebuild)

    print(f"\n{'='*60}")
    print("✓ 向量索引构建完成！")
    print(f"{'='*60}\n")

    # 显示统计信息
    vector_dir = Path("data/knowledge_vectors")
    if vector_dir.exists():
        index_files = list(vector_dir.glob("*.pkl"))
        print(f"已构建的索引文件（{len(index_files)}个）：")
        for idx_file in sorted(index_files):
            size_kb = idx_file.stat().st_size / 1024
            print(f"  - {idx_file.name}: {size_kb:.2f} KB")
        print()

    # 询问是否测试
    print("="*60)
    test_choice = input("是否测试检索功能？(y/n, 回车默认y): ").strip().lower()
    if not test_choice or test_choice in ['y', 'yes', '是']:
        interactive_test()
    else:
        print("可以使用语义检索功能了！")
        print("向量检索会自动根据上下文智能加载相关知识。\n")


def build_single_category(category_id, force_rebuild=False):
    """为单个分类构建向量索引"""
    print(f"\n为分类 {category_id} 构建向量索引...")

    # 删除该分类的旧索引文件
    vector_dir = Path("data/knowledge_vectors")
    if vector_dir.exists():
        old_index_file = vector_dir / f"{category_id}_vector.pkl"
        if old_index_file.exists():
            old_index_file.unlink()
            print(f"   🗑️ 删除旧索引: {category_id}_vector.pkl")

    kb_manager = KnowledgeManager(
        knowledge_base_path="novel_knowledge_base",
        use_vector_search=True
    )

    kb_manager.build_vector_index(category_id=category_id, force_rebuild=force_rebuild)

    print(f"✓ {category_id} 索引构建完成\n")


def list_categories():
    """列出所有可用的知识库分类"""
    kb_manager = KnowledgeManager(
        knowledge_base_path="novel_knowledge_base",
        use_vector_search=False
    )

    print("\n可用的知识库分类：\n")
    for folder_id, info in kb_manager.categories.items():
        folder_num = folder_id.split('_')[0]
        print(f"  [{folder_num}] {info['name']}")
        keywords = info.get('keywords', [])
        kw_text = '，'.join(keywords[:5]) if keywords else '无'
        print(f"      关键词: {kw_text}")
        print(f"      描述: {info['description']}\n")


def check_index_status():
    """检查索引状态"""
    vector_dir = Path("data/knowledge_vectors")

    if not vector_dir.exists():
        print("\n⚠ 向量索引目录不存在")
        print("请先运行: python build_knowledge_index.py --all\n")
        return

    index_files = list(vector_dir.glob("*.pkl"))

    if not index_files:
        print("\n⚠ 没有找到向量索引文件")
        print("请运行: python build_knowledge_index.py --all\n")
        return

    print("\n向量索引状态：\n")
    kb_manager = KnowledgeManager(
        knowledge_base_path="novel_knowledge_base",
        use_vector_search=True
    )

    for folder_id in kb_manager.categories.keys():
        index_file = vector_dir / f"{folder_id}_vector.pkl"
        if index_file.exists():
            size_mb = index_file.stat().st_size / (1024 * 1024)
            print(f"  ✓ {folder_id}: {size_mb:.2f} MB")
        else:
            print(f"  ✗ {folder_id}: 未构建")
    print()


def main():
    """主函数"""
    if len(sys.argv) == 1:
        # 默认：构建所有索引
        build_all_indices(force_rebuild=False)
        return

    # 解析命令行参数
    arg = sys.argv[1]

    if arg == "--all" or arg == "-a":
        # 构建所有索引
        force = "--force" in sys.argv or "-f" in sys.argv
        build_all_indices(force_rebuild=force)

    elif arg == "--force" or arg == "-f":
        # 强制重建所有索引
        build_all_indices(force_rebuild=True)

    elif arg == "--list" or arg == "-l":
        # 列出所有分类
        list_categories()

    elif arg == "--status" or arg == "-s":
        # 检查索引状态
        check_index_status()

    elif arg == "--test" or arg == "-t":
        # 测试检索功能
        interactive_test()

    elif arg.startswith("--category=") or arg.startswith("-c="):
        # 构建单个分类
        category = arg.split("=")[1]
        force = "--force" in sys.argv or "-f" in sys.argv
        build_single_category(category, force_rebuild=force)

    else:
        # 显示帮助
        print("""
知识库向量索引构建工具

用法:
  python build_knowledge_index.py [选项]

选项:
  --all, -a          构建所有分类的向量索引（默认）
  --force, -f        强制重建（覆盖已有索引）
  --list, -l         列出所有知识库分类
  --status, -s       检查索引构建状态
  --test, -t         测试向量检索功能
  --category=ID, -c=ID  为指定分类构建索引

示例:
  # 构建所有索引（完成后可测试）
  python build_knowledge_index.py --all

  # 强制重建所有索引
  python build_knowledge_index.py --force

  # 只构建角色系统的索引
  python build_knowledge_index.py --category=01_角色系统

  # 查看索引状态
  python build_knowledge_index.py --status

  # 列出所有分类
  python build_knowledge_index.py --list

  # 测试检索功能
  python build_knowledge_index.py --test
        """)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n用户中断")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
