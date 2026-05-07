"""
故事系统核心模块
包含故事类和剧情事件类
"""
from datetime import datetime
from typing import List, Dict, Optional
import uuid
import json


class PlotEvent:
    """剧情事件类"""

    def __init__(self):
        self.id = str(uuid.uuid4())
        self.name = ""  # 事件名称
        self.chapter = ""  # 所属章节
        self.timestamp = datetime.now().isoformat()  # 发生时间
        self.location = ""  # 地点

        # 参与者
        self.characters: List[str] = []  # 参与角色
        self.npcs: List[str] = []  # NPC

        # 剧情内容
        self.summary = ""  # 简短摘要
        self.content = ""  # 详细内容
        self.scenes: List[Dict] = []  # 分场描述

        # 对话记录
        self.original_dialogues: List[Dict] = []  # 原始对话
        self.dialogue_range: Dict = {}  # 对话范围

        # 影响
        self.character_impacts: Dict[str, Dict] = {}  # 角色影响
        self.story_impacts: Dict = {}  # 故事影响

        # 元数据
        self.created_at = datetime.now().isoformat()
        self.modified_count = 0  # 修改次数
        self.status = "draft"  # draft | confirmed

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'chapter': self.chapter,
            'timestamp': self.timestamp,
            'location': self.location,
            'characters': self.characters,
            'npcs': self.npcs,
            'summary': self.summary,
            'content': self.content,
            'scenes': self.scenes,
            'original_dialogues': self.original_dialogues,
            'dialogue_range': self.dialogue_range,
            'character_impacts': self.character_impacts,
            'story_impacts': self.story_impacts,
            'created_at': self.created_at,
            'modified_count': self.modified_count,
            'status': self.status
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'PlotEvent':
        """从字典创建"""
        event = cls()
        event.id = data.get('id', event.id)
        event.name = data.get('name', '')
        event.chapter = data.get('chapter', '')
        event.timestamp = data.get('timestamp', event.timestamp)
        event.location = data.get('location', '')
        event.characters = data.get('characters', [])
        event.npcs = data.get('npcs', [])
        event.summary = data.get('summary', '')
        event.content = data.get('content', '')
        event.scenes = data.get('scenes', [])
        event.original_dialogues = data.get('original_dialogues', [])
        event.dialogue_range = data.get('dialogue_range', {})
        event.character_impacts = data.get('character_impacts', {})
        event.story_impacts = data.get('story_impacts', {})
        event.created_at = data.get('created_at', event.created_at)
        event.modified_count = data.get('modified_count', 0)
        event.status = data.get('status', 'draft')
        return event


class Story:
    """故事类"""

    def __init__(self, name: str, genre: str = "冒险"):
        """
        初始化故事

        参数:
            name: 故事名称
            genre: 类型
        """
        self.id = str(uuid.uuid4())
        self.name = name
        self.genre = genre

        # 世界设定
        self.world_settings: Dict = {}

        # 角色列表
        self.main_character: Optional[str] = None  # 主角
        self.characters: List[str] = []  # 所有角色

        # 剧情时间线
        self.current_chapter = "序章"
        self.progress_percentage = 0  # 进度百分比
        self.plot_events: List[PlotEvent] = []  # 剧情事件列表

        # 剧情线索
        self.story_clues: List[Dict] = []  # [{'name': '', 'status': 'pending|ongoing|resolved', 'description': ''}]

        # 故事分支
        self.branches: Dict[str, List[str]] = {}  # {分支名: [事件ID列表]}

        # 当前状态
        self.current_location = ""
        self.current_situation = ""

        # 元数据
        self.created_at = datetime.now().isoformat()
        self.last_updated = datetime.now().isoformat()

    def add_character(self, character_name: str, is_main: bool = False):
        """添加角色"""
        if character_name not in self.characters:
            self.characters.append(character_name)

        if is_main and not self.main_character:
            self.main_character = character_name

    def add_plot_event(self, event: PlotEvent):
        """添加剧情事件"""
        self.plot_events.append(event)
        self.last_updated = datetime.now().isoformat()

        # 更新进度
        self._update_progress()

    def add_story_clue(self, name: str, description: str = ""):
        """添加剧情线索"""
        clue = {
            'name': name,
            'status': 'pending',
            'description': description,
            'created_at': datetime.now().isoformat()
        }

        # 检查是否已存在
        for existing in self.story_clues:
            if existing['name'] == name:
                return

        self.story_clues.append(clue)

    def update_clue_status(self, clue_name: str, status: str):
        """更新线索状态"""
        for clue in self.story_clues:
            if clue['name'] == clue_name:
                clue['status'] = status
                clue['updated_at'] = datetime.now().isoformat()
                break

    def _update_progress(self):
        """更新故事进度"""
        # 简单的进度计算：基于事件数量
        base_progress = min(100, len(self.plot_events) * 5)
        self.progress_percentage = base_progress

    def get_timeline(self) -> List[Dict]:
        """获取时间线"""
        timeline = []
        for event in self.plot_events:
            timeline.append({
                'id': event.id,
                'name': event.name,
                'chapter': event.chapter,
                'timestamp': event.timestamp,
                'location': event.location,
                'summary': event.summary,
                'status': event.status
            })

        # 按时间排序
        timeline.sort(key=lambda x: x['timestamp'])

        return timeline

    def get_character_events(self, character_name: str) -> List[PlotEvent]:
        """获取角色相关的事件"""
        events = []
        for event in self.plot_events:
            if character_name in event.characters:
                events.append(event)

        return events

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'genre': self.genre,
            'world_settings': self.world_settings,
            'main_character': self.main_character,
            'characters': self.characters,
            'current_chapter': self.current_chapter,
            'progress_percentage': self.progress_percentage,
            'plot_events': [e.to_dict() for e in self.plot_events],
            'story_clues': self.story_clues,
            'branches': self.branches,
            'current_location': self.current_location,
            'current_situation': self.current_situation,
            'created_at': self.created_at,
            'last_updated': self.last_updated
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Story':
        """从字典创建"""
        story = cls(
            name=data.get('name', ''),
            genre=data.get('genre', '冒险')
        )

        story.id = data.get('id', story.id)
        story.world_settings = data.get('world_settings', {})
        story.main_character = data.get('main_character')
        story.characters = data.get('characters', [])
        story.current_chapter = data.get('current_chapter', '序章')
        story.progress_percentage = data.get('progress_percentage', 0)
        story.story_clues = data.get('story_clues', [])
        story.branches = data.get('branches', {})
        story.current_location = data.get('current_location', '')
        story.current_situation = data.get('current_situation', '')
        story.created_at = data.get('created_at', datetime.now().isoformat())
        story.last_updated = data.get('last_updated', datetime.now().isoformat())

        # 恢复剧情事件
        for event_data in data.get('plot_events', []):
            event = PlotEvent.from_dict(event_data)
            story.plot_events.append(event)

        return story
