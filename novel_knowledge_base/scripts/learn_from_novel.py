import os
import sys
import json
import shutil
from pathlib import Path
from langchain_core.documents import Document

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_DIR = Path(__file__).resolve().parent
for p in (PROJECT_ROOT, SCRIPT_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

# 导入提取器
from extractors.appearance_extractor import AppearanceExtractor
from extractors.clothing_extractor import ClothingExtractor
from extractors.character_type_extractor import CharacterTypeExtractor
from extractors.character_role_extractor import CharacterRoleExtractor
from extractors.character_weakness_extractor import CharacterWeaknessExtractor
from extractors.word_and_action_extractor import WordAndActionExtractor
from extractors.tone_and_attitude_extractor import ToneAndAttitudeExtractor
from extractors.SceneExtractor import SceneConditionExtractor
from extractors.psychology_extractor import PsychologyExtractor
from extractors.ntr_extractor import NtrExtractor



NOVEL_DIR = PROJECT_ROOT / "novel_knowledge_base" / "00_raw_sources"
KNOWLEDGE_BASE_DIR = PROJECT_ROOT / "novel_knowledge_base"
TEMP_CHUNKS_DIR = Path("temp_chunks")
TEMP_OUTPUT_DIR = Path("temp_output")


# 子文件夹名到提取器类的映射
SUBDIR_TO_EXTRACTOR = {
    "弱点档案": ("弱点档案", CharacterWeaknessExtractor, "弱点档案"),
    "角色类型": ("角色类型", CharacterTypeExtractor, "角色类型"),
    "角色身份": ("角色身份", CharacterRoleExtractor, "角色身份"),
    "外貌描写": ("外貌描写", AppearanceExtractor, "外貌描写"),
    "服装配置": ("服装配置", ClothingExtractor, "服装配置"),
    "词语偏好": ("词语偏好", WordAndActionExtractor, "词语偏好"),
    "语气态度": ("语气态度", ToneAndAttitudeExtractor, "语气态度"),
    "场景条件": ("场景条件", SceneConditionExtractor, "场景条件"),
    "NTR":("NTR", NtrExtractor, "NTR")
    
}

# 学习目标和提取器的映射
LEARNING_TARGETS = {
    "1": {
        "name": "01_角色系统",
        "display_name": "角色系统",
        "description": "性格、身份、weakness_profiles",
        "extractors": {
            "1": ("character_type", CharacterTypeExtractor, "Character type"),
            "2": ("character_role", CharacterRoleExtractor, "roles"),
            "3": ("character_weakness", CharacterWeaknessExtractor, "weakness_profiles"),
        }
    },
    "2": {
        "name": "02_外貌与服装",
        "display_name": "外貌与服装描写",
        "description": "女性外貌、服装描写",
        "extractors": {
            "1": ("appearance", AppearanceExtractor, "appearance_describe"),
            "2": ("clothing", ClothingExtractor, "clothing"),
        }
    },
    "3": {
        "name": "03_语言与语气",
        "display_name": "语言风格与语气",
        "description": "语言习惯、语气态度",
        "extractors": {
            "1": ("tone_and_attitude", ToneAndAttitudeExtractor, "语气态度"),
            "2": ("word_and_action", WordAndActionExtractor, "词语偏好"),
        }
    },
    "4": {
        "name": "04_心理系统",
        "display_name": "心理描写与情感",
        "description": "心理活动、情感变化",
        "extractors": {
            "1": ("psychology", PsychologyExtractor, ""),
        }
    },
    "5": {
        "name": "05_场景模板",
        "display_name": "场景模板",
        "description": "场景条件、流程",
        "extractors": {
            "1": ("scene_condition", SceneConditionExtractor, "scene_conditions"),
        }
    },
    "6": {
        "name": "06_剧情模板系统",
        "display_name": "剧情模板系统",
        "description": "各类剧情模板和元素",
        "extractors": {
            "1": ("ntr", NtrExtractor, "NTR"),
        }
    },
}


def get_novels():
    """获取可用的小说列表"""
    novels = []
    if NOVEL_DIR.exists():
        for f in sorted(NOVEL_DIR.glob("*.txt")):
            novels.append(f.name)
    return novels


def select_novel():
    """选择小说"""
    novels = get_novels()
    if not novels:
        print("[ERROR] 没有找到可用的小说文件！")
        return None

    print("\n可用小说：")
    for i, novel in enumerate(novels, 1):
        print(f"  [{i}] {novel}")

    choice = input("\n选择小说（输入数字）: ").strip()
    try:
        idx = int(choice) - 1
        if 0 <= idx < len(novels):
            return NOVEL_DIR / novels[idx]
    except:
        pass

    print("[ERROR] 无效选择")
    return None


def select_learning_target():
    """选择学习目标"""
    print("\n学习目标：")
    for key, target in LEARNING_TARGETS.items():
        print(f"  [{key}] {target['display_name']} - {target['description']}")

    choice = input("\n选择学习目标（输入编号）: ").strip()
    if choice in LEARNING_TARGETS:
        return LEARNING_TARGETS[choice]

    print("[ERROR] 无效选择")
    return None


def select_extractor(target):
    """选择具体的提取器"""
    # 直接使用动态读取模式
    return select_extractor_from_subdirs(target)


def select_extractor_from_subdirs(target):
    """从目标目录的子文件夹中动态选择提取器"""
    target_dir = KNOWLEDGE_BASE_DIR / target['name']

    if not target_dir.exists():
        print(f"[ERROR] 目录不存在: {target_dir}")
        return None

    # 获取所有子文件夹
    subdirs = [d.name for d in target_dir.iterdir() if d.is_dir()]

    if not subdirs:
        print(f"[ERROR] 目录中没有子文件夹: {target_dir}")
        return None

    print(f"\n当前目标: {target['display_name']}")
    print("可用提取子文件夹：")
    valid_extractors = []
    for i, subdir in enumerate(subdirs, 1):
        # 检查是否有对应的提取器
        if subdir in SUBDIR_TO_EXTRACTOR:
            extractor_info = SUBDIR_TO_EXTRACTOR[subdir]
            print(f"    [{i}] {subdir} - {extractor_info[2]}")
            valid_extractors.append((subdir, extractor_info))
        else:
            print(f"    [{i}] {subdir} - [无对应提取器]")

    if not valid_extractors:
        print("[ERROR] 没有找到有效的提取器子文件夹")
        return None

    choice = input("\n选择提取子文件夹（输入数字）: ").strip()
    try:
        idx = int(choice) - 1
        if 0 <= idx < len(valid_extractors):
            selected_subdir, extractor_info = valid_extractors[idx]
            return extractor_info
    except:
        pass

    print("[ERROR] 无效选择")
    return None


def display_extraction_result(result):
    """显示提取结果"""
    print("\n" + "="*60)
    print("📖 提取的知识")
    print("="*60)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("="*60)


def save_knowledge(result, output_path):
    """保存知识到文件"""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    return output_path

def run_extraction(extractor_class, novel_path, return_documents=False):
    """
    使用 BaseExtractor 新版的 extract_documents 执行提取
    返回提取器实例、最终结果，以及可选的 Document 列表
    """
    extractor = extractor_class()

    # 读取小说文本
    with open(novel_path, 'r', encoding='utf-8') as f:
        novel_text = f.read().replace('\n', '')

    # 使用新的 extract_documents 生成 Document
    documents = extractor.extract_documents(novel_text)

    # 将所有文档的 metadata 提取出来，合并为最终结果
    extracted_results = [doc.metadata for doc in documents]  # 或者根据你的提取器返回的 dict 结构调整

    # 合并结果并保存
    merged_result = extractor.merge_results(extracted_results)
    extractor.save_results(merged_result, novel_name=Path(novel_path).stem)

    if return_documents:
        return extractor, merged_result, documents
    else:
        return extractor, merged_result, []


def main():
    print("\n📚 小说知识库学习工具")
    print("="*60)

    novel_path = select_novel()
    if not novel_path:
        return

    print(f"\n已选择小说: {novel_path.name}")

    while True:
        learning_target = select_learning_target()
        if not learning_target:
            return

        extractor_info = select_extractor(learning_target)
        if not extractor_info:
            return

        extractor_name, extractor_class, output_subdir = extractor_info
        print(f"\n正在从小说中提取知识: {extractor_name}")

        # 执行提取，同时返回 Document 列表
        extractor, final_result, documents = run_extraction(extractor_class, novel_path, return_documents=True)

        # 显示结果
        display_extraction_result(final_result)
        print(f"[INFO] RAG Document列表长度: {len(documents)}")

        save_choice = input("\n是否创建或者更新知识？(y/n): ").strip().lower()
        if save_choice != 'y':
            print("已取消保存。")
            output_dir = extractor.output_base_dir / extractor.OUTPUT_SUBDIR
            novel_name = novel_path.stem
            extracted_file = output_dir / f"{novel_name}_extracted.json"
            if extracted_file.exists():
                extracted_file.unlink()
                print("[INFO] 已删除提取结果文件")
        
        continue_choice = input("\n是否继续提取其他知识？(y/n): ").strip().lower()
        if continue_choice != 'y':
            print("\n感谢使用小说知识库学习工具！")
            break

if __name__ == "__main__":
    main()
