"""
角色系统核心模块
包含Big Five人格模型和角色类
"""
from datetime import datetime
from typing import List, Dict, Optional
import json


class PersonalityTraits:
    """Big Five 人格特质模型"""

    def __init__(self, openness: int = 5, conscientiousness: int = 5,
                 extraversion: int = 5, agreeableness: int = 5,
                 neuroticism: int = 5):
        """
        初始化人格特质

        参数:
            openness: 开放性 (1-10) - 创造性、好奇心
            conscientiousness: 尽责性 (1-10) - 条理性、可靠性
            extraversion: 外向性 (1-10) - 社交能量
            agreeableness: 宜人性 (1-10) - 友善度
            neuroticism: 神经质 (1-10) - 情绪稳定性(反向)
        """
        self.openness = max(1, min(10, openness))
        self.conscientiousness = max(1, min(10, conscientiousness))
        self.extraversion = max(1, min(10, extraversion))
        self.agreeableness = max(1, min(10, agreeableness))
        self.neuroticism = max(1, min(10, neuroticism))

    def get_description(self) -> str:
        """将人格分数转换为自然语言描述"""
        traits = []

        # 开放性
        if self.openness >= 8:
            traits.append("高度创造性、富有想象力、热爱探索新事物")
        elif self.openness >= 6:
            traits.append("适度开放、愿意尝试新想法")
        else:
            traits.append("偏好传统和熟悉的方式")

        # 尽责性
        if self.conscientiousness >= 8:
            traits.append("极其有条理、目标导向、高度可靠")
        elif self.conscientiousness >= 6:
            traits.append("普遍可靠、负责任")
        else:
            traits.append("灵活随性、不喜欢严格计划")

        # 外向性
        if self.extraversion >= 8:
            traits.append("非常外向、充满活力、喜欢社交")
        elif self.extraversion >= 6:
            traits.append("社交舒适度良好")
        else:
            traits.append("内向、深思、独立")

        # 宜人性
        if self.agreeableness >= 8:
            traits.append("高度合作、值得信赖、友善")
        elif self.agreeableness >= 6:
            traits.append("普遍友善、乐于助人")
        else:
            traits.append("独立、怀疑、更关注自我")

        # 神经质
        if self.neuroticism >= 8:
            traits.append("情绪敏感、容易焦虑")
        elif self.neuroticism >= 6:
            traits.append("适度情绪化")
        else:
            traits.append("情绪稳定、冷静")

        return "、".join(traits)

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'openness': self.openness,
            'conscientiousness': self.conscientiousness,
            'extraversion': self.extraversion,
            'agreeableness': self.agreeableness,
            'neuroticism': self.neuroticism
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'PersonalityTraits':
        """从字典创建"""
        return cls(
            openness=data.get('openness', 5),
            conscientiousness=data.get('conscientiousness', 5),
            extraversion=data.get('extraversion', 5),
            agreeableness=data.get('agreeableness', 5),
            neuroticism=data.get('neuroticism', 5)
        )


class Character:
    """角色类"""

    def __init__(self, name: str, personality: PersonalityTraits,
                 background: str = "", role: str = "",
                 age: str = "", gender: str = "",
                 appearance: str = ""):
        """
        初始化角色

        参数:
            name: 角色名称
            personality: 人格特质
            background: 背景故事
            role: 角色/职业
            age: 年龄
            gender: 性别
            appearance: 外貌描述
        """
        self.name = name
        self.personality = personality
        self.background = background
        self.role = role
        self.age = age
        self.gender = gender
        self.appearance = appearance

        # 当前状态
        self.location = ""  # 当前位置
        self.current_emotional_state = "平静"  # 当前情绪
        self.health_status = "健康"  # 健康状态
        self.current_goal = ""  # 当前目标

        # 关系网络 {角色名: {'type': 类型, 'strength': 1-10}}
        self.relationships: Dict[str, Dict[str, any]] = {}

        # 记忆系统
        self.memories: List[Dict] = []  # [{'content': str, 'importance': 1-10, 'timestamp': str}]

        # 对话历史 (短期记忆，最近20条)
        self.dialogue_history: List[Dict] = []

        # 元数据
        self.created_at = datetime.now().isoformat()
        self.last_updated = datetime.now().isoformat()

    def add_memory(self, content: str, importance: int = 5):
        """添加记忆"""
        memory = {
            'content': content,
            'importance': max(1, min(10, importance)),
            'timestamp': datetime.now().isoformat()
        }
        self.memories.append(memory)

        # 记忆容量管理 - 最多50条
        if len(self.memories) > 50:
            # 按重要性和时间排序，保留前50条
            self.memories.sort(key=lambda x: (x['importance'], x['timestamp']), reverse=True)
            self.memories = self.memories[:50]

    def get_recent_memories(self, limit: int = 5) -> List[Dict]:
        """获取最近的重要记忆"""
        sorted_memories = sorted(
            self.memories,
            key=lambda x: (x['importance'], x['timestamp']),
            reverse=True
        )
        return sorted_memories[:limit]

    def add_relationship(self, character_name: str, relation_type: str, strength: int = 5):
        """添加或更新关系"""
        self.relationships[character_name] = {
            'type': relation_type,
            'strength': max(1, min(10, strength)),
            'updated_at': datetime.now().isoformat()
        }

    def get_relationship(self, character_name: str) -> Optional[Dict]:
        """获取与某个角色的关系"""
        return self.relationships.get(character_name)

    def add_dialogue(self, speaker: str, content: str):
        """添加对话记录"""
        dialogue = {
            'speaker': speaker,
            'content': content,
            'timestamp': datetime.now().isoformat()
        }
        self.dialogue_history.append(dialogue)

        # 对话历史容量 - 最多20条
        if len(self.dialogue_history) > 20:
            self.dialogue_history = self.dialogue_history[-20:]

        self.last_updated = datetime.now().isoformat()

    def get_personality_prompt(self) -> str:
        """生成包含人格和记忆的提示词"""
        personality_desc = self.personality.get_description()

        prompt = f"""角色: {self.name}
职业: {self.role}
年龄: {self.age}
性别: {self.gender}
外貌: {self.appearance}

背景故事: {self.background}

【Big Five人格特质】
- 开放性: {self.personality.openness}/10
- 尽责性: {self.personality.conscientiousness}/10
- 外向性: {self.personality.extraversion}/10
- 宜人性: {self.personality.agreeableness}/10
- 神经质: {self.personality.neuroticism}/10

人格描述: {personality_desc}

【当前状态】
- 位置: {self.location or '未知'}
- 情绪: {self.current_emotional_state}
- 健康: {self.health_status}
- 当前目标: {self.current_goal or '无'}"""

        # 添加关系网络
        if self.relationships:
            prompt += "\n\n【关系网络】"
            for name, rel in self.relationships.items():
                prompt += f"\n- {name}: {rel['type']} (强度: {rel['strength']}/10)"

        # 添加最近记忆
        if self.memories:
            recent = self.get_recent_memories(3)
            prompt += "\n\n【重要记忆】"
            for mem in recent:
                prompt += f"\n- {mem['content']} (重要度: {mem['importance']}/10)"

        return prompt

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'name': self.name,
            'personality': self.personality.to_dict(),
            'background': self.background,
            'role': self.role,
            'age': self.age,
            'gender': self.gender,
            'appearance': self.appearance,
            'location': self.location,
            'current_emotional_state': self.current_emotional_state,
            'health_status': self.health_status,
            'current_goal': self.current_goal,
            'relationships': self.relationships,
            'memories': self.memories,
            'dialogue_history': self.dialogue_history,
            'created_at': self.created_at,
            'last_updated': self.last_updated
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Character':
        """从字典创建角色"""
        personality = PersonalityTraits.from_dict(data.get('personality', {}))

        char = cls(
            name=data.get('name', ''),
            personality=personality,
            background=data.get('background', ''),
            role=data.get('role', ''),
            age=data.get('age', ''),
            gender=data.get('gender', ''),
            appearance=data.get('appearance', '')
        )

        char.location = data.get('location', '')
        char.current_emotional_state = data.get('current_emotional_state', '平静')
        char.health_status = data.get('health_status', '健康')
        char.current_goal = data.get('current_goal', '')
        char.relationships = data.get('relationships', {})
        char.memories = data.get('memories', [])
        char.dialogue_history = data.get('dialogue_history', [])
        char.created_at = data.get('created_at', datetime.now().isoformat())
        char.last_updated = data.get('last_updated', datetime.now().isoformat())

        return char


class NPC:
    """简单NPC类 - 用于不重要的配角"""

    def __init__(self, name: str, description: str = ""):
        """
        初始化NPC

        参数:
            name: 名字
            description: 简短描述
        """
        self.name = name
        self.description = description
        self.created_at = datetime.now().isoformat()

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'name': self.name,
            'description': self.description,
            'created_at': self.created_at,
            'type': 'npc'
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'NPC':
        """从字典创建"""
        return cls(
            name=data.get('name', ''),
            description=data.get('description', '')
        )
