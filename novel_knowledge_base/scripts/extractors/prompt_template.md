- [ ]  主要改进：

    1. 增强了 base.py，集成了优秀功能：

    - 高级相似度去重（基于 CharacterWeaknessExtractor）
    - 自动ID分配（从001开始递增）
    - 统一元数据管理（自动添加系统元数据）
    - 智能字段查找（自动适配不同输出结构）

    2. 创建了简单模板 template.py：

    - 用户只需要复制并修改3个常量
    - 自动继承所有基类功能
    - 统一输出格式 {"entries": [...]}

    3. 创建了 NTR 提取器示例 ntr_extractor.py：

    - 展示如何使用模板
    - 包含具体的提示词和配置

    使用方法：

    创建新提取器：

    # 1. 复制模板
    cp template.py my_new_extractor.py

    # 2. 修改 my_new_extractor.py 中的三个常量
    # 3. 在 learn_from_novel.py 中添加导入

    修改 learn_from_novel.py：

    # 添加新提取器
    from extractors.ntr_extractor import NTRExtractor

    # 在 SUBDIR_TO_EXTRACTOR 中添加映射
    SUBDIR_TO_EXTRACTOR = {
        "NTR": ("NTR", NTRExtractor, "NTR"),
    }

    核心特点：

    1. 智能去重：支持相似度去重，不依赖特定字段
    2. 自动合并：相同内容自动合并，保留更完整的
    3. 元数据自动管理：自动添加来源、日期等信息
    4. 统一输出格式：所有提取器都输出 {"entries": [...]}
    5. 极简开发：只需要写提示词，其他功能自动继承

    现在用户只需要复制 template.py，修改提示词即可创建新的提取器！