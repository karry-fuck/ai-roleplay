"""
首次使用初始化流程
引导用户创建世界设定、用户角色、AI角色
"""
import os
import yaml
from typing import Dict, List, Optional
from ..core.character import Character, PersonalityTraits
from ..core.story import Story


class WorldInitializer:
    """世界初始化器"""

    def __init__(self, config_dir: str = "configs", data_dir: str = "data"):
        """
        初始化

        参数:
            config_dir: 配置目录
            data_dir: 数据目录
        """
        self.config_dir = config_dir
        self.data_dir = data_dir
        self.world_settings = None
        self.user_character = None
        self.ai_characters = []

        # 确保目录存在
        os.makedirs(config_dir, exist_ok=True)
        os.makedirs(data_dir, exist_ok=True)
        os.makedirs(os.path.join(data_dir, "characters"), exist_ok=True)

    def check_first_run(self) -> bool:
        """检查是否首次运行"""
        return not os.path.exists(os.path.join(self.config_dir, "world_settings.yaml"))

    def initialize(self) -> Dict:
        """初始化世界"""
        if not self.check_first_run():
            print("✓ 世界设定已存在，加载中...")
            return self.load_existing_world()

        print("\n" + "="*50)
        print("🎭 AI 叙事助手 - 首次使用向导")
        print("="*50)
        print("\n检测到这是您第一次使用！让我们创建您的世界。\n")

        # 步骤1：世界设定
        print("【步骤1：世界设定】")
        self.world_settings = self._create_world_settings()

        # 步骤2：用户角色
        print("\n【步骤2：创建您的角色】")
        self.user_character = self._create_user_character()

        # 步骤3：AI角色
        print("\n【步骤3：创建 AI 角色】")
        self.ai_characters = self._create_ai_characters()

        # 步骤4：保存并显示概述
        print("\n【步骤4：世界概述】")
        self._save_all_settings()
        self._display_world_summary()

        # 步骤5：确认
        self._confirm_and_start()

        return {
            'world_settings': self.world_settings,
            'user_character': self.user_character,
            'ai_characters': self.ai_characters
        }

    def _create_world_settings(self) -> Dict:
        """创建世界设定"""
        settings = {}

        print("\n基本信息")
        settings['world_name'] = input("1. 世界名称: ").strip() or "默认世界"

        print("\n2. 世界类型:")
        print("   [1] 修仙世界")
        print("   [2] 魔法世界")
        print("   [3] 科幻世界")
        print("   [4] 武侠世界")
        print("   [5] 末世世界")
        print("   [6] 现代都市")
        print("   [7] 历史虚构")
        print("   [8] 自定义")
        type_choice = input("   选择: ").strip()

        type_map = {
            '1': ('修仙世界', 'xiuxian'),
            '2': ('魔法世界', 'magic'),
            '3': ('科幻世界', 'scifi'),
            '4': ('武侠世界', 'wuxia'),
            '5': ('末世世界', 'apocalypse'),
            '6': ('现代都市', 'modern'),
            '7': ('历史虚构', 'historical'),
            '8': ('自定义世界', 'custom')
        }

        settings['world_type'], settings['world_type_key'] = type_map.get(type_choice, ('自定义世界', 'custom'))

        print(f"\n3. 详细描述您的世界观（至少100字）:")
        desc = input("   > ").strip()
        while len(desc) < 20:
            print("   描述太短，请至少输入20字")
            desc = input("   > ").strip()
        settings['world_description'] = desc

        # 力量体系
        print("\n是否需要设定力量体系？（修仙、魔法等）")
        power_choice = input("[Y] 是  [N] 否: ").strip().upper()

        if power_choice == 'Y':
            settings['power_system'] = {'enabled': True}

            print("\n请输入力量等级（用逗号分隔）:")
            print("例如: 练气期, 筑基期, 金丹期")
            levels_input = input("   > ").strip()
            if levels_input:
                settings['power_system']['levels'] = [l.strip() for l in levels_input.split(',')]
            else:
                settings['power_system']['levels'] = ['1级', '2级', '3级']
        else:
            settings['power_system'] = {'enabled': False}

        # 地理设定
        print("\n是否要设定主要地区？（可选）")
        geo_choice = input("[Y] 是  [N] 否: ").strip().upper()
        if geo_choice == 'Y':
            print("请输入主要地区（用逗号分隔）:")
            regions_input = input("   > ").strip()
            if regions_input:
                settings['geography'] = {
                    'major_regions': [r.strip() for r in regions_input.split(',')]
                }

        # 势力
        print("\n是否要设定主要势力？（可选）")
        faction_choice = input("[Y] 是  [N] 否: ").strip().upper()
        if faction_choice == 'Y':
            settings['factions'] = {}
            print("请输入势力名称（输入 done 结束）:")
            while True:
                faction = input("   > ").strip()
                if faction.lower() == 'done':
                    break
                if faction:
                    settings['factions'][faction] = {'type': 'organization'}

        return settings

    def _create_user_character(self) -> Character:
        """创建用户角色"""
        print("\n创建您的主角角色")

        name = input("\n1. 角色名称: ").strip() or "主角"
        age = input("2. 年龄: ").strip() or "18岁"
        gender = input("3. 性别: ").strip() or "男"
        appearance = input("4. 外貌描述（可选）: ").strip()

        print("\n5. 性格特征（1-10分）:")
        try:
            openness = int(input("   开放性（创造性）: ").strip() or "5")
            conscientiousness = int(input("   尽责性（条理性）: ").strip() or "5")
            extraversion = int(input("   外向性（社交性）: ").strip() or "5")
            agreeableness = int(input("   宜人性（友善度）: ").strip() or "5")
            neuroticism = int(input("   神经质（情绪性）: ").strip() or "5")
        except ValueError:
            print("   输入无效，使用默认值5")
            openness = conscientiousness = extraversion = agreeableness = neuroticism = 5

        personality = PersonalityTraits(
            openness=openness,
            conscientiousness=conscientiousness,
            extraversion=extraversion,
            agreeableness=agreeableness,
            neuroticism=neuroticism
        )

        print("\n6. 背景故事（至少50字）:")
        background = input("   > ").strip()
        while len(background) < 20:
            print("   背景太短，请至少输入20字")
            background = input("   > ").strip()

        role = input("\n7. 职业/身份: ").strip() or "冒险者"

        # 如果是修仙世界，询问修为
        cultivation = {}
        if self.world_settings.get('world_type_key') == 'xiuxian':
            levels = self.world_settings.get('power_system', {}).get('levels', [])
            if levels:
                print(f"\n8. 当前修为: {', '.join(levels)}")
                cultivation_level = input("   选择: ").strip() or levels[0]
                cultivation = {'level': cultivation_level}

        character = Character(
            name=name,
            personality=personality,
            background=background,
            role=role,
            age=age,
            gender=gender,
            appearance=appearance
        )

        # 设置修为（如果有）
        if cultivation:
            character.__dict__.update(cultivation)

        return character

    def _create_ai_characters(self) -> List[Character]:
        """创建AI角色"""
        characters = []

        while True:
            print("\n创建新的 AI 角色")
            print("[1] 创建  [2] 跳过")
            choice = input("   选择: ").strip()

            if choice == '2':
                break

            name = input("\n1. 角色名称: ").strip()
            if not name:
                print("名称不能为空，跳过")
                continue

            age = input("2. 年龄: ").strip() or "18岁"
            gender = input("3. 性别: ").strip() or "未知"
            appearance = input("4. 外貌描述（可选）: ").strip()

            print("\n5. 性格特征（1-10分）:")
            try:
                openness = int(input("   开放性: ").strip() or "5")
                conscientiousness = int(input("   尽责性: ").strip() or "5")
                extraversion = int(input("   外向性: ").strip() or "5")
                agreeableness = int(input("   宜人性: ").strip() or "5")
                neuroticism = int(input("   神经质: ").strip() or "5")
            except ValueError:
                openness = conscientiousness = extraversion = agreeableness = neuroticism = 5

            personality = PersonalityTraits(
                openness=openness,
                conscientiousness=conscientiousness,
                extraversion=extraversion,
                agreeableness=agreeableness,
                neuroticism=neuroticism
            )

            print("\n6. 背景故事（至少50字）:")
            background = input("   > ").strip()
            while len(background) < 20:
                print("   背景太短，请至少输入20字")
                background = input("   > ").strip()

            role = input("\n7. 职业/身份: ").strip() or "NPC"

            # 与用户的关系
            if self.user_character:
                relation = input(f"\n8. 与{self.user_character.name}的关系: ").strip() or "陌生人"

            character = Character(
                name=name,
                personality=personality,
                background=background,
                role=role,
                age=age,
                gender=gender,
                appearance=appearance
            )

            characters.append(character)

            # 是否继续
            continue_choice = input("\n继续创建？[Y/N]: ").strip().upper()
            if continue_choice != 'Y':
                break

        return characters

    def _save_all_settings(self):
        """保存所有设定"""
        # 保存世界设定
        world_file = os.path.join(self.config_dir, "world_settings.yaml")
        with open(world_file, 'w', encoding='utf-8') as f:
            yaml.dump(self.world_settings, f, allow_unicode=True)
        print(f"\n✓ 世界设定已保存: {world_file}")

        # 保存用户角色
        user_file = os.path.join(self.data_dir, "characters", "user_character.yaml")
        with open(user_file, 'w', encoding='utf-8') as f:
            yaml.dump(self.user_character.to_dict(), f, allow_unicode=True)
        print(f"✓ 用户角色已保存: {user_file}")

        # 保存AI角色
        for i, char in enumerate(self.ai_characters):
            ai_file = os.path.join(self.data_dir, "characters", f"ai_character_{i+1}.yaml")
            with open(ai_file, 'w', encoding='utf-8') as f:
                yaml.dump(char.to_dict(), f, allow_unicode=True)
            print(f"✓ AI角色已保存: {ai_file}")

    def _display_world_summary(self):
        """显示世界概述"""
        print("\n" + "="*50)
        print("【世界设定】")
        print("="*50)
        print(f"世界名称: {self.world_settings.get('world_name', '')}")
        print(f"世界类型: {self.world_settings.get('world_type', '')}")

        power_system = self.world_settings.get('power_system', {})
        if power_system.get('enabled'):
            levels = power_system.get('levels', [])
            print(f"力量体系: {' → '.join(levels)}")

        print("\n【角色总览】")
        print(f"\n您的主角:")
        print(f"  • 姓名: {self.user_character.name}")
        print(f"  • 年龄: {self.user_character.age}")
        print(f"  • 性别: {self.user_character.gender}")
        print(f"  • 职业: {self.user_character.role}")

        if self.ai_characters:
            print(f"\nAI角色:")
            for char in self.ai_characters:
                print(f"  • {char.name}: {char.role}")

        print("\n" + "="*50)

    def _confirm_and_start(self):
        """确认并开始"""
        print("\n一切准备就绪！")
        input("按 Enter 键开始故事...")

    def load_existing_world(self) -> Dict:
        """加载已有世界"""
        # 加载世界设定
        world_file = os.path.join(self.config_dir, "world_settings.yaml")
        with open(world_file, 'r', encoding='utf-8') as f:
            self.world_settings = yaml.safe_load(f)

        # 加载用户角色
        user_file = os.path.join(self.data_dir, "characters", "user_character.yaml")
        if os.path.exists(user_file):
            with open(user_file, 'r', encoding='utf-8') as f:
                self.user_character = Character.from_dict(yaml.safe_load(f))

        # 加载AI角色
        self.ai_characters = []
        char_files = os.listdir(os.path.join(self.data_dir, "characters"))
        for filename in char_files:
            if filename.startswith("ai_character_") and filename.endswith(".yaml"):
                filepath = os.path.join(self.data_dir, "characters", filename)
                with open(filepath, 'r', encoding='utf-8') as f:
                    char = Character.from_dict(yaml.safe_load(f))
                    self.ai_characters.append(char)

        print(f"✓ 已加载世界: {self.world_settings.get('world_name', '')}")
        print(f"✓ 已加载用户角色: {self.user_character.name if self.user_character else '无'}")
        print(f"✓ 已加载 {len(self.ai_characters)} 个AI角色")

        return {
            'world_settings': self.world_settings,
            'user_character': self.user_character,
            'ai_characters': self.ai_characters
        }
