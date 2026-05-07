"""
角色扮演模式
与AI角色进行实时对话互动
"""
from typing import Optional, Dict, List
from pathlib import Path

# 添加父目录到路径
src_path = Path(__file__).resolve().parent.parent

from utils.config_loader import ConfigLoader
from core.knowledge_retriever import KnowledgeRetriever


class RoleplayMode:
    """角色扮演模式"""

    def __init__(self, character, ollama_client, story=None):
        """
        初始化角色扮演模式

        参数:
            character: Character对象
            ollama_client: OllamaClient对象
            story: Story对象（可选）
        """
        self.character = character
        self.ollama_client = ollama_client
        self.story = story

        # 加载配置
        self.config_loader = ConfigLoader()
        self.model_config = self.config_loader.get_model_config('roleplay')

        # 加载用户消息模板
        self.user_message_template = self._load_user_message_template()

        # 创建知识检索器
        self.knowledge_retriever = KnowledgeRetriever()

        # 对话缓存（用于显示对话历史）
        self.dialogue_buffer: List[Dict] = []

        # 查询历史（用于知识检索上下文增强）
        self.conversation_history = []  # [{'user': '...', 'ai': '...'}, ...]

        # 运行状态
        self.running = False

    def _load_user_message_template(self) -> str:
        """加载用户消息模板"""
        import yaml
        from pathlib import Path

        template_file = Path("configs/system_prompts/roleplay_user_message.yaml")
        if template_file.exists():
            try:
                with open(template_file, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                    return data.get('user_message_template',
                        '{conversation_context}\n\n你说: {user_input}\n\n{character_name}的回应:')
            except Exception as e:
                print(f"⚠ 加载用户消息模板失败: {e}")
        # 默认模板
        return '{conversation_context}\n\n你说: {user_input}\n\n{character_name}的回应:'

    def _build_system_prompt(self) -> str:
        """构建系统提示词"""
        # 获取角色的人格信息
        personality = self.character.personality
        memories = self.character.get_recent_memories(3)
        memories_text = "\n".join([f"- {m['content']}" for m in memories]) if memories else "暂无"

        # 获取关系网络
        relationships = self.character.relationships
        relationships_text = ""
        if relationships:
            for name, rel in list(relationships.items())[:3]:
                relationships_text += f"- {name}: {rel}\n"

        # 世界设定（如果有故事）
        world_settings = ""
        if self.story:
            ws = self.story.world_settings
            if ws:
                world_settings += f"世界名称: {ws.get('world_name', '')}\n"
                world_settings += f"世界描述: {ws.get('world_description', '')}\n"
                power_system = ws.get('power_system', {})
                if power_system.get('enabled'):
                    levels = power_system.get('levels', [])
                    if levels:
                        world_settings += f"力量等级: {' → '.join(levels)}\n"

        # 使用配置加载器加载系统提示词模板
        system_prompt = self.config_loader.format_system_prompt(
            'roleplay',
            character_name=self.character.name,
            role=self.character.role or "未知",
            openness=personality.openness,
            conscientiousness=personality.conscientiousness,
            extraversion=personality.extraversion,
            agreeableness=personality.agreeableness,
            neuroticism=personality.neuroticism,
            location=self.character.location or "未知",
            emotion=self.character.current_emotional_state or "平静",
            goal=self.character.current_goal or "无",
            memories=memories_text,
            relationships=relationships_text if relationships_text else "暂无"
        )

        # 添加世界设定
        if world_settings:
            system_prompt += f"\n【世界设定】\n{world_settings}"

        return system_prompt

    def _build_conversation_context(self) -> str:
        """构建对话上下文"""
        if not self.dialogue_buffer:
            return "这是我们对话的开始。"

        # 获取最近5轮对话
        recent_dialogues = self.dialogue_buffer[-10:]  # 10条 = 5轮

        context = "\n【最近对话】\n"
        for d in recent_dialogues:
            speaker = d['speaker']
            content = d['content']
            if speaker == 'user':
                context += f"你: {content}\n"
            else:
                context += f"{self.character.name}: {content}\n"

        return context

    def generate_response(self, user_input: str) -> str:
        """生成AI回应"""
        # 添加用户输入到缓存
        self.dialogue_buffer.append({
            'speaker': 'user',
            'content': user_input
        })

        # 构建提示词
        system_prompt = self._build_system_prompt()
        conversation_context = self._build_conversation_context()

        # 使用配置中的用户消息模板
        prompt = self.user_message_template.format(
            conversation_context=conversation_context,
            user_input=user_input,
            character_name=self.character.name
        )

        # 使用统一知识检索器获取知识
        knowledge_text = ""
        retrieval_result = self.knowledge_retriever.retrieve(user_input)
        if retrieval_result:
            knowledge_text = self.knowledge_retriever.format_for_prompt(retrieval_result)

        # 构建完整提示词
        full_prompt = prompt
        if knowledge_text:
            full_prompt = f"{prompt}\n{knowledge_text}"

        # 调用LLM生成
        response = self.ollama_client.generate(
            prompt=full_prompt,
            system_prompt=system_prompt,
            mode='roleplay',
            context={},  # 不再使用 enhanced_context 进行检索
            use_knowledge=False,  # 已经通过 retriever 检索了
            temperature=self.model_config.get('temperature', 0.98),
            max_tokens=self.model_config.get('max_tokens', 2000),
            top_p=self.model_config.get('top_p', 0.98),
            top_k=self.model_config.get('top_k', 50),
            repeat_penalty=self.model_config.get('repeat_penalty', 1.0)
        )

        # 清理响应
        response = response.strip()

        # 移除可能的标签
        if response.startswith(f"{self.character.name}:"):
            response = response[len(f"{self.character.name}:"):].strip()
        if response.startswith(f"{self.character.name}"):
            response = response[len(self.character.name):].strip()

        # 添加到缓存
        self.dialogue_buffer.append({
            'speaker': self.character.name,
            'content': response
        })

        # 更新角色对话历史
        self.character.add_dialogue(self.character.name, response)

        # 保存到对话历史
        self.conversation_history.append({'user': user_input, 'ai': response})
        # 保留最近5轮对话
        if len(self.conversation_history) > 5:
            self.conversation_history = self.conversation_history[-5:]

        return response

    def _infer_power_dynamic(self) -> str:
        """
        推断权力动态关系
        根据角色角色和情绪判断当前是主导/顺从/平等

        返回: 'dominant' | 'submissive' | 'equal'
        """
        role = (self.character.role or '').lower()
        emotion = (self.character.current_emotional_state or '').lower()

        # 主导型角色
        dominant_roles = ['母亲', '师尊', '女帝', '女王', '夫人', '主母', '公主']
        if any(r in role for r in dominant_roles):
            # 如果情绪是强势的
            if any(e in emotion for e in ['愤怒', '傲慢', '冷酷', '轻蔑', '威严']):
                return 'dominant'
            # 如果情绪是弱势的（即使是高地位角色）
            elif any(e in emotion for e in ['羞耻', '恐惧', '恳求', '顺从']):
                return 'submissive'

        # 顺从型角色
        submissive_roles = ['丫鬟', '女仆', '侍女', '女儿', '妹妹', '徒弟', '弟子']
        if any(r in role for r in submissive_roles):
            return 'submissive'

        # 根据情绪判断
        if any(e in emotion for e in ['羞耻', '恐惧', '恳求', '顺从', '颤抖']):
            return 'submissive'
        elif any(e in emotion for e in ['愤怒', '傲慢', '冷酷', '轻蔑']):
            return 'dominant'

        return 'equal'

    def get_status_display(self) -> str:
        """获取状态显示"""
        display = f"""
╔════════════════════════════════════════╗
║ 🎭 {self.character.name}（{self.character.role}）
═════════════════════════════════════════
║ 当前位置: {self.character.location or '未知'}
║ 当前情绪: {self.character.current_emotional_state}
║ 健康状态: {self.character.health_status}
║ 当前目标: {self.character.current_goal or '无'}
╚════════════════════════════════════════╝
"""
        return display

    def _show_relationships(self):
        """显示角色关系网络"""
        if not self.character.relationships:
            print(f"\n{self.character.name} 暂无关系记录\n")
            return
        print(f"\n【{self.character.name} 的关系网络】")
        for name, rel in self.character.relationships.items():
            relation_type = rel.get('type', '未知')
            strength = rel.get('strength', 0)
            print(f"- {name}: {relation_type}（强度 {strength}/10）")
        print()

    def _show_emotion(self):
        """显示当前情绪状态"""
        emotion = self.character.current_emotional_state or '平静'
        stance = self._infer_stance_from_emotion(emotion)
        print(f"\n【{self.character.name} 的情绪】")
        print(f"当前情绪: {emotion}")
        print(f"互动倾向: {stance}\n")

    def _export_character_profile(self):
        """导出角色档案到 YAML 文件"""
        import yaml
        export_dir = Path('data/characters')
        export_dir.mkdir(parents=True, exist_ok=True)
        safe_name = ''.join(ch for ch in self.character.name if ch.isalnum() or ch in ('_', '-', ' ')).strip().replace(' ', '_')
        export_file = export_dir / f'{safe_name}_profile.yaml'
        with open(export_file, 'w', encoding='utf-8') as f:
            yaml.dump(self.character.to_dict(), f, allow_unicode=True, sort_keys=False)
        print(f"\n✓ 角色档案已导出: {export_file}\n")

    def start(self):
        """启动角色扮演模式"""
        self.running = True

        print(f"\n{'='*50}")
        print(f"🎭 角色扮演模式: {self.character.name}")
        print(f"{'='*50}")
        print(self.get_status_display())
        print("\n可用命令:")
        print("  /help    - 查看所有命令")
        print("  /status  - 查看角色状态")
        print("  /memory  - 查看角色记忆")
        print("  /plot    - 将对话整理为剧情事件")
        print("  /save    - 保存会话")
        print("  /exit    - 退出")
        print("\n开始对话吧！\n")

        while self.running:
            try:
                # 获取用户输入
                user_input = input("你: ").strip()

                if not user_input:
                    continue

                # 处理命令
                if user_input.startswith('/'):
                    self._handle_command(user_input)
                    continue

                # 生成回应
                response = self.generate_response(user_input)
                print(f"\n{self.character.name}: {response}\n")

            except KeyboardInterrupt:
                print("\n\n按 /exit 退出")
            except EOFError:
                print("\n")
                break

    def _handle_command(self, command: str):
        """处理命令"""
        parts = command.split()
        cmd = parts[0].lower()

        if cmd == '/help':
            self._show_help()
        elif cmd == '/status':
            print(self.get_status_display())
        elif cmd == '/memory':
            self._show_memories()
        elif cmd == '/relationship':
            self._show_relationships()
        elif cmd == '/emotion':
            self._show_emotion()
        elif cmd == '/plot':
            self._create_plot_event()
        elif cmd == '/save':
            self._save_session()
        elif cmd == '/export':
            self._export_character_profile()
        elif cmd == '/exit':
            self.running = False
            print(f"再见！感谢与{self.character.name}的互动。")
        else:
            print(f"未知命令: {cmd}")
            print("输入 /help 查看所有命令")

    def _show_help(self):
        """显示帮助"""
        print("\n可用命令:")
        print("  /help           - 查看所有命令")
        print("  /status         - 查看角色状态")
        print("  /memory [数量]  - 查看角色记忆（默认5条）")
        print("  /relationship   - 查看角色关系网络")
        print("  /emotion        - 查看当前情绪状态")
        print("  /plot           - 将对话整理为剧情事件")
        print("  /save           - 保存当前会话")
        print("  /export         - 导出角色档案")
        print("  /exit           - 退出\n")

    def _show_memories(self, limit: int = 5):
        """显示角色记忆"""
        memories = self.character.get_recent_memories(limit)

        if not memories:
            print(f"\n{self.character.name} 暂无记忆\n")
            return

        print(f"\n【{self.character.name}的重要记忆】")
        for i, mem in enumerate(memories, 1):
            print(f"{i}. {mem['content']} (重要度: {mem['importance']}/10)")
        print()

    def _create_plot_event(self):
        """创建剧情事件"""
        print("\n将对话整理为剧情事件...")
        print("（此功能需要配合故事管理器使用）")
        print("当前对话缓存中的对话数量:", len(self.dialogue_buffer))
        print()

    def _save_session(self):
        """保存会话"""
        print("\n保存会话...")
        print("对话缓存:", len(self.dialogue_buffer), "条")
        print("（实际保存功能需要配合数据存储模块）")
        print()
