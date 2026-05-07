#!/usr/bin/env python3
"""
模拟用户操作，展示提取器的最终输出效果
"""
import sys
import os
import json
from pathlib import Path

# 添加路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'novel_knowledge_base/scripts/extractors'))

from character_weakness_extractor import CharacterWeaknessExtractor

def demo_extraction_output():
    """模拟角色弱点提取器的输出效果"""
    print("="*80)
    print("📚 模拟用户操作：角色弱点提取器输出效果")
    print("="*80)

    # 创建提取器
    extractor = CharacterWeaknessExtractor()

    # 模拟从小说文本中提取的数据
    sample_novel_data = {
        "entries": [
            {
                "id": "001",
                "类别": "人物弱点",
                "具体弱点": "权威崩塌",
                "弱点类型": ["心理类", "权威相关"],
                "引用的原文": "她不敢相信，自己的权威竟然被这个毛头小子挑战了。她的眼神从愤怒逐渐变成了迷茫和绝望，长期以来建立的威严在这一刻轰然倒塌。",
                "总结": "权威崩塌弱点。角色长期建立的自尊和权威被公开质疑时，会产生强烈的不知所措和心理崩溃反应，经历愤怒、挣扎、自我怀疑到最终接受或彻底崩溃的过程。",
                "metadata": {
                    "角色名": "她",
                    "性别": "女性",
                    "适用原型": ["冷傲权威型", "师尊"],
                    "触发条件": ["公开质疑权威", "证明角色是错的"],
                    "典型反应": ["愤怒否认", "试图反击", "自我怀疑"]
                }
            },
            {
                "id": "002",
                "类别": "人物弱点",
                "具体弱点": "身体背叛",
                "弱点类型": ["心理类", "生理类"],
                "引用的原文": "她的身体背叛了她的意志，在那种刺激下不受控制地颤抖、迎合。她想抗拒，但身体却诚实地做出了反应。这种羞耻感让她想要死去。",
                "总结": "身体背叛弱点。角色的身体违背其意志产生快感反应，导致心理防线崩溃，产生强烈的自我怀疑和羞耻感。",
                "metadata": {
                    "角色名": "阿尔托莉雅",
                    "性别": "女性",
                    "适用原型": ["冷傲权威型", "清冷仙子型"],
                    "触发条件": ["被迫接受刺激", "身体敏感点被触发"],
                    "典型反应": ["身体颤抖", "产生快感", "内心羞耻"]
                }
            },
            {
                "id": "003",
                "类别": "人物弱点",
                "具体弱点": "保护亲人",
                "弱点类型": ["关系类", "亲情相关"],
                "引用的原文": "她可以忍受一切羞辱，但当她看到女儿被威胁时，她立刻屈服了。为了保护女儿，她愿意做任何事。",
                "总结": "保护亲人弱点。为了保护亲人（子女、父母、兄弟姐妹等）而愿意屈服或牺牲自己。这是很多角色的最终软肋。",
                "metadata": {
                    "角色名": "母亲",
                    "性别": "女性",
                    "适用原型": ["母亲型", "有家庭责任者"],
                    "触发条件": ["亲人被威胁", "亲人被伤害"],
                    "典型反应": ["立即屈服", "牺牲自己", "妥协"]
                }
            }
        ]
    }

    # 创建输出目录
    output_dir = Path("novel_knowledge_base/01_角色系统/弱点档案")
    output_dir.mkdir(parents=True, exist_ok=True)

    # 模拟保存过程（会自动添加metadata）
    print("📁 模拟保存过程...")

    # 获取提取器的metadata配置
    auto_metadata = extractor.metadata_config

    print(f"自动添加的metadata配置:")
    print(json.dumps(auto_metadata, ensure_ascii=False, indent=2))

    # 为数据添加自动metadata
    for entry in sample_novel_data["entries"]:
        if "metadata" not in entry:
            entry["metadata"] = {}
        # 更新metadata，保留原有字段
        entry["metadata"].update(auto_metadata)

    # 保存最终文件
    output_file = output_dir / "sample_novel_extracted.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(sample_novel_data, f, ensure_ascii=False, indent=2)

    print(f"\n✅ 已保存到: {output_file}")

    # 显示最终输出效果
    print("\n" + "="*80)
    print("📖 最终JSON输出效果:")
    print("="*80)

    with open(output_file, 'r', encoding='utf-8') as f:
        final_data = json.load(f)

    print(json.dumps(final_data, ensure_ascii=False, indent=2))

    # 分析metadata效果
    print("\n" + "="*80)
    print("📊 metadata分析:")
    print("="*80)

    for i, entry in enumerate(final_data["entries"], 1):
        print(f"\n🔍 条目 {i}: {entry['具体弱点']}")

        metadata = entry["metadata"]
        print(f"   自动添加的字段:")
        for key, value in metadata.items():
            if key in ["category", "subfolder", "type", "knowledge_hierarchy"]:
                print(f"     ✓ {key}: {value}")

        print(f"   原有字段:")
        for key, value in metadata.items():
            if key not in ["category", "subfolder", "type", "knowledge_hierarchy"]:
                print(f"     - {key}: {value}")

    print("\n" + "="*80)
    print("✅ 模拟完成！")
    print("="*80)

if __name__ == "__main__":
    demo_extraction_output()