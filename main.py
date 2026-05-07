#!/usr/bin/env python
"""
AI叙事助手 - 主入口
双模式AI叙事系统：角色扮演 + 剧情推理
"""
import sys
import os

# 添加src到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.core.enhanced_ollama_client import EnhancedOllamaClient
from src.core.character import Character
from src.core.story import Story
from src.modes.roleplay_mode import RoleplayMode
from src.modes.story_mode import StoryMode
from src.utils.world_initializer import WorldInitializer
from src.utils.config_loader import ConfigLoader


def main():
    """主函数"""
    print("\n" + "="*50)
    print("🎭 AI 叙事助手")
    print("="*50)

    # 初始化世界
    initializer = WorldInitializer()

    if initializer.check_first_run():
        # 首次运行，进入初始化流程
        world_data = initializer.initialize()
        world_settings = world_data['world_settings']
        user_character = world_data['user_character']
        ai_characters = world_data['ai_characters']
    else:
        # 加载已有世界
        world_data = initializer.load_existing_world()
        world_settings = world_data['world_settings']
        user_character = world_data['user_character']
        ai_characters = world_data['ai_characters']

    # 初始化增强版Ollama客户端（集成向量检索功能）
    print("\n正在初始化增强版Ollama客户端...")

    # 使用ConfigLoader读取配置
    config_loader = ConfigLoader()

    ollama_client = EnhancedOllamaClient(config_loader=config_loader)

    if not ollama_client.is_available():
        print("\n⚠ 无法连接到Ollama服务")
        print("请确保:")
        print("  1. Ollama已安装: https://ollama.com")
        print("  2. Ollama服务正在运行: ollama serve")
        print("  3. 模型已下载（查看 configs/multi_model.yaml）")
        return

    # 创建故事（如果不存在）
    story_file = "data/stories/active_story/story.json"
    story = None

    if os.path.exists(story_file):
        print("\n正在加载故事...")
        # 这里可以添加加载已有故事的逻辑
        story = Story(world_settings.get('world_name', '我的故事'), world_settings.get('world_type_key', 'adventure'))
        story.world_settings = world_settings
    else:
        # 创建新故事
        story = Story(world_settings.get('world_name', '我的故事'), world_settings.get('world_type_key', 'adventure'))
        story.world_settings = world_settings

        if user_character:
            story.add_character(user_character.name, is_main=True)

        for ai_char in ai_characters:
            story.add_character(ai_char.name)

        # 创建故事目录
        os.makedirs("data/stories/active_story", exist_ok=True)

    # 构建角色字典
    characters = {}
    if user_character:
        characters[user_character.name] = user_character

    for ai_char in ai_characters:
        characters[ai_char.name] = ai_char

    # 主菜单
    while True:
        print("\n" + "="*50)
        print("【主菜单】")
        print("="*50)
        print(f"世界: {world_settings.get('world_name', '')}")
        print(f"角色: {', '.join(characters.keys())}")
        print("\n选择模式:")
        print("  [1] 角色扮演模式")
        print("  [2] 剧情推理模式")
        print("  [3] 角色管理")
        print("  [0] 退出")

        choice = input("\n请选择: ").strip()

        if choice == '1':
            # 角色扮演模式
            if not characters:
                print("\n⚠ 没有可用角色")
                continue

            print("\n可用角色:")
            for i, name in enumerate(characters.keys(), 1):
                char = characters[name]
                print(f"  [{i}] {name} ({char.role})")

            char_choice = input("\n选择角色（输入数字或名称）: ").strip()

            # 解析选择
            selected_char = None
            try:
                idx = int(char_choice) - 1
                if 0 <= idx < len(characters):
                    selected_char = list(characters.values())[idx]
            except ValueError:
                # 按名称查找
                if char_choice in characters:
                    selected_char = characters[char_choice]

            if selected_char:
                mode = RoleplayMode(selected_char, ollama_client, story)
                try:
                    mode.start()
                except Exception as e:
                    print(f"\n⚠ 角色扮演模式出错: {e}")
            else:
                print("\n⚠ 无效的角色选择")

        elif choice == '2':
            # 剧情推理模式
            if not story:
                print("\n⚠ 没有可用故事")
                continue

            mode = StoryMode(story, characters, ollama_client)
            try:
                mode.start()
            except Exception as e:
                print(f"\n⚠ 剧情推理模式出错: {e}")

        elif choice == '3':
            # 角色管理
            print("\n【角色管理】")
            for name, char in characters.items():
                print(f"\n{name}:")
                print(f"  职业: {char.role}")
                print(f"  位置: {char.location or '未知'}")
                print(f"  情绪: {char.current_emotional_state}")
                print(f"  记忆: {len(char.memories)}条")

        elif choice == '0':
            print("\n再见！")
            break

        else:
            print("\n⚠ 无效的选择")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n再见！")
    except Exception as e:
        print(f"\n⚠ 发生错误: {e}")
        import traceback
        traceback.print_exc()
