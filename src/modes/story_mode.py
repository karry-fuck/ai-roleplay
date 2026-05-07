"""
剧情推理模式
上帝视角分析故事走向
"""
from typing import Optional, Dict, List
from pathlib import Path

# 添加父目录到路径
src_path = Path(__file__).resolve().parent.parent

from utils.config_loader import ConfigLoader
from core.knowledge_retriever import KnowledgeRetriever


class StoryMode:
    """剧情推理模式"""

    def __init__(self, story, characters: Dict[str, 'Character'], ollama_client):
        """
        初始化剧情推理模式

        参数:
            story: Story对象
            characters: 角色字典 {name: Character}
            ollama_client: OllamaClient对象
        """
        self.story = story
        self.characters = characters
        self.ollama_client = ollama_client

        # 加载配置
        self.config_loader = ConfigLoader()
        self.model_config = self.config_loader.get_model_config('story')

        # 加载分析模板
        self.analysis_templates = self._load_analysis_templates()

        # 创建知识检索器
        self.knowledge_retriever = KnowledgeRetriever()

        # 运行状态
        self.running = False

    def _load_analysis_templates(self) -> dict:
        """加载分析提示词模板（从独立文件加载）"""
        import yaml
        from pathlib import Path

        templates = {}
        template_dir = Path("configs/system_prompts")

        # 定义要加载的模板文件
        template_files = {
            'analyze_character': 'analyze_character.yaml',
            'analyze_plot': 'analyze_plot.yaml',
            'what_if': 'what_if.yaml',
            'foreshadow': 'foreshadow.yaml'
        }

        for key, filename in template_files.items():
            file_path = template_dir / filename
            if file_path.exists():
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = yaml.safe_load(f)
                        templates[key] = data.get('prompt_template', '')
                        print(f"✓ 加载模板: {filename}")
                except Exception as e:
                    print(f"⚠ 加载 {filename} 失败: {e}")
            else:
                print(f"⚠ 模板文件不存在: {filename}")

        return templates

    def _build_system_prompt(self) -> str:
        """构建系统提示词"""
        # 构建角色状态
        characters_status = ""
        for char_name in self.story.characters:
            if char_name in self.characters:
                char = self.characters[char_name]
                characters_status += f"\n{char_name}:\n"
                characters_status += f"  - 位置: {char.location or '未知'}\n"
                characters_status += f"  - 情绪: {char.current_emotional_state}\n"
                characters_status += f"  - 目标: {char.current_goal or '无'}\n"

                personality = char.personality
                if personality:
                    characters_status += f"  - 人格: O:{personality.openness}/10 C:{personality.conscientiousness}/10 E:{personality.extraversion}/10 A:{personality.agreeableness}/10 N:{personality.neuroticism}/10\n"

        # 构建世界设定
        world_settings = ""
        ws = self.story.world_settings
        if ws:
            world_settings += f"世界: {ws.get('world_name', '')}\n"
            world_settings += f"描述: {ws.get('world_description', '')}\n"
            power_system = ws.get('power_system', {})
            if power_system.get('enabled'):
                levels = power_system.get('levels', [])
                if levels:
                    world_settings += f"力量等级: {' → '.join(levels)}\n"

        # 构建剧情线索
        story_clues = ""
        for clue in self.story.story_clues:
            status_symbol = {'pending': '[ ]', 'ongoing': '[-]', 'resolved': '[✓]'}
            story_clues += f"{status_symbol.get(clue['status'], '[? ]')} {clue['name']}\n"
            if clue.get('description'):
                story_clues += f"    {clue['description']}\n"

        # 构建关系网络
        relationship_network = ""
        for char_name in self.story.characters:
            if char_name in self.characters:
                char = self.characters[char_name]
                if char.relationships:
                    relationship_network += f"\n{char_name}:\n"
                    for other_name, rel in list(char.relationships.items())[:3]:
                        relationship_network += f"  - {other_name}: {rel}\n"

        # 构建最近事件
        recent_events = ""
        if self.story.plot_events:
            events = self.story.plot_events[-3:]
            for event in events:
                recent_events += f"- {event.name}: {event.summary}\n"

        # 使用配置加载器加载系统提示词模板
        system_prompt = self.config_loader.format_system_prompt(
            'story',
            story_name=self.story.name,
            chapter=self.story.current_chapter,
            genre=self.story.genre,
            theme=getattr(self.story, 'theme', '未设定'),
            world_settings=world_settings if world_settings else "暂无",
            characters_status=characters_status if characters_status else "暂无",
            story_clues=story_clues if story_clues else "暂无",
            relationship_network=relationship_network if relationship_network else "暂无",
            recent_events=recent_events if recent_events else "暂无"
        )

        return system_prompt

    def _call_llm(self, prompt: str, max_tokens: int = 800, user_query: Optional[str] = None) -> str:
        """
        调用LLM的辅助方法

        参数:
            prompt: 完整提示词（可能包含故事上下文）
            max_tokens: 最大token数
            user_query: 用户原始输入，用于知识检索

        返回:
            LLM响应
        """
        # 使用统一知识检索器获取知识
        knowledge_text = ""
        if user_query:
            retrieval_result = self.knowledge_retriever.retrieve(user_query)
            knowledge_text = self.knowledge_retriever.format_for_prompt(retrieval_result)

        # 构建完整提示词
        full_prompt = prompt
        if knowledge_text:
            full_prompt = f"{prompt}\n{knowledge_text}"

        # 调用LLM
        response = self.ollama_client.generate(
            prompt=full_prompt,
            system_prompt=self._build_system_prompt(),
            mode='story',
            context={},
            use_knowledge=False,  # 已经通过 retriever 检索了
            temperature=self.model_config.get('temperature', 0.95),
            max_tokens=max_tokens,
            top_p=self.model_config.get('top_p', 0.95),
            top_k=self.model_config.get('top_k', 50),
            repeat_penalty=self.model_config.get('repeat_penalty', 1.0)
        )

        return response

    def _build_story_context(self) -> str:
        """构建故事上下文"""
        context = f"""【故事信息】
故事名称: {self.story.name}
类型: {self.story.genre}
当前章节: {self.story.current_chapter}
进度: {self.story.progress_percentage}%

【世界设定】
"""

        # 世界设定
        world_settings = self.story.world_settings
        if world_settings:
            context += f"世界: {world_settings.get('world_name', '')}\n"
            context += f"描述: {world_settings.get('world_description', '')}\n"

            # 力量体系
            power_system = world_settings.get('power_system', {})
            if power_system.get('enabled'):
                levels = power_system.get('levels', [])
                if levels:
                    context += f"力量等级: {' → '.join(levels)}\n"

        # 角色状态
        context += "\n【角色状态】\n"
        for char_name in self.story.characters:
            if char_name in self.characters:
                char = self.characters[char_name]
                context += f"\n{char_name}:\n"
                context += f"  - 位置: {char.location or '未知'}\n"
                context += f"  - 情绪: {char.current_emotional_state}\n"
                context += f"  - 目标: {char.current_goal or '无'}\n"

                # 人格摘要
                personality_desc = char.personality.get_description()
                context += f"  - 人格: {personality_desc}\n"

        # 剧情线索
        if self.story.story_clues:
            context += "\n【剧情线索】\n"
            for clue in self.story.story_clues:
                status_symbol = {'pending': '[ ]', 'ongoing': '[-]', 'resolved': '[✓]'}
                context += f"{status_symbol.get(clue['status'], '[? ]')} {clue['name']}\n"
                if clue.get('description'):
                    context += f"    {clue['description']}\n"

        # 最近事件
        if self.story.plot_events:
            context += "\n【最近剧情事件】\n"
            recent_events = self.story.plot_events[-3:]  # 最近3个事件
            for event in recent_events:
                context += f"- {event.name}: {event.summary}\n"

        return context

    def analyze_character(self, character_name: str) -> str:
        """分析角色"""
        if character_name not in self.characters:
            return f"错误: 角色 {character_name} 不存在"

        character = self.characters[character_name]

        # 使用配置中的模板
        template = self.analysis_templates.get('analyze_character',
            '请深度分析角色 {character_name}：\n\n请提供详细的分析和建议。')

        prompt = f"""{self._build_story_context()}

{template.format(character_name=character_name)}"""

        # 传递用户原始输入用于知识检索
        response = self._call_llm(prompt, max_tokens=800, user_query=f"分析角色 {character_name}")

        return response

    def analyze_plot(self) -> str:
        """分析当前剧情走向"""
        # 使用配置中的模板
        template = self.analysis_templates.get('analyze_plot',
            '请分析当前剧情走向：\n\n请提供详细的分析和建议。')

        prompt = f"""{self._build_story_context()}

{template}"""

        response = self._call_llm(prompt, max_tokens=800, user_query="分析剧情走向")

        return response

    def what_if(self, scenario: str) -> str:
        """探讨'如果...会怎样'的假设场景"""
        # 从配置文件读取模板
        template = self.analysis_templates.get('what_if',
            '用户问题：{scenario}\n\n请直接回答，不要使用任何固定的格式或模板。')

        prompt = f"""{self._build_story_context()}

{template.format(scenario=scenario)}"""

        # scenario 是用户原始输入，传递给 _call_llm 用于知识检索
        response = self._call_llm(prompt, max_tokens=1500, user_query=scenario)

        return response

    def foreshadow(self) -> str:
        """识别伏笔"""
        # 使用配置中的模板
        template = self.analysis_templates.get('foreshadow',
            '请识别当前故事中的潜在伏笔：\n\n请列出所有可能的伏笔，并说明理由。')

        prompt = f"""{self._build_story_context()}

{template}"""

        response = self._call_llm(prompt, max_tokens=800, user_query="识别伏笔")

        return response

    def query_knowledge(self, query: str) -> str:
        """
        查询知识库（直接显示检索结果，不经过LLM处理）
        """
        # 只进行知识检索，不调用LLM
        # 直接访问 knowledge_manager（它是 public 属性）
        knowledge = self.ollama_client.knowledge_manager.get_contextual_knowledge(
            query,
            context={},  # 不使用上下文限制
            use_vector=True
        )

        if knowledge:
            return knowledge
        else:
            return "未找到相关知识。请尝试其他关键词。"

    def get_status_display(self) -> str:
        """获取状态显示"""
        display = f"""
╔════════════════════════════════════════╗
║ 📚 故事: {self.story.name}
║ 类型: {self.story.genre}
║ 章节: {self.story.current_chapter}
║ 进度: {self.story.progress_percentage}%
╠════════════════════════════════════════╣
║ 【角色状态】
"""

        for char_name in self.story.characters:
            if char_name in self.characters:
                char = self.characters[char_name]
                display += f"║ • {char_name}: {char.location or '未知'}, {char.current_emotional_state}\n"

        display += f"╠════════════════════════════════════════╣\n"
        display += f"║ 【剧情线索】\n"

        for clue in self.story.story_clues[:5]:  # 只显示前5个
            status_symbol = {'pending': '[ ]', 'ongoing': '[-]', 'resolved': '[✓]'}
            display += f"║ {status_symbol.get(clue['status'], '[? ]')} {clue['name']}\n"

        display += f"╚════════════════════════════════════════╝"

        return display

    def _show_characters_status(self) -> str:
        """显示所有角色状态"""
        lines = ["\n【角色状态】"]
        for char_name in self.story.characters:
            if char_name in self.characters:
                char = self.characters[char_name]
                lines.append(f"- {char_name}: 位置={char.location or '未知'} | 情绪={char.current_emotional_state} | 目标={char.current_goal or '无'}")
        if len(lines) == 1:
            lines.append("- 暂无角色信息")
        return "\n".join(lines) + "\n"

    def _analyze_conflict(self) -> str:
        """基于当前剧情给出冲突概览"""
        clues = [clue for clue in self.story.story_clues if clue.get('status') != 'resolved']
        if clues:
            text = "当前未解决的剧情线索/冲突：\n"
            for clue in clues[:5]:
                text += f"- {clue.get('name', '未知')}：{clue.get('description', '')}\n"
            return text.rstrip()
        return "当前没有明显未解决的冲突点。"

    def _check_consistency(self) -> str:
        """给出一个简单的一致性检查"""
        issues = []
        if not self.story.characters:
            issues.append('故事里还没有登记角色。')
        if not self.story.plot_events:
            issues.append('还没有剧情事件，无法检查时间线一致性。')
        if not self.story.story_clues:
            issues.append('没有剧情线索，建议补充。')
        return "一致性检查：\n- " + "\n- ".join(issues) if issues else "一致性检查通过：当前没有发现明显问题。"

    def start(self):
        """启动剧情推理模式"""
        self.running = True

        print(f"\n{'='*50}")
        print(f"📚 剧情推理模式: {self.story.name}")
        print(f"{'='*50}")
        print(self.get_status_display())
        print("\n可用命令:")
        print("  /help           - 查看所有命令")
        print("  /analyze [角色]  - 深度分析某个角色")
        print("  /plot           - 分析当前剧情走向")
        print("  /whatif [场景]  - 探讨假设场景")
        print("  /kb [查询]      - 查询知识库（服装、角色等）")
        print("  /foreshadow     - 识别伏笔")
        print("  /timeline       - 查看故事时间线")
        print("  /exit           - 退出")
        print("\n提示: 直接输入会当作假设场景分析，查询知识请用 /kb")
        print("\n开始分析吧！\n")

        while self.running:
            try:
                # 获取用户输入
                user_input = input("你: ").strip()

                if not user_input:
                    continue

                # 处理命令
                if user_input.startswith('/'):
                    self._handle_command(user_input)
                else:
                    # 默认当作 /whatif
                    print("\n[分析中...]\n")
                    response = self.what_if(user_input)
                    print(f"{response}\n")

            except KeyboardInterrupt:
                print("\n\n按 /exit 退出")
            except EOFError:
                print("\n")
                break

    def _handle_command(self, command: str):
        """处理命令"""
        # 清理命令（处理特殊空格）
        command_clean = command.strip().replace('\t', ' ').replace('\u3000', ' ')
        # 用正则表达式分割（处理多个连续空格）
        import re
        parts = re.split(r'\s+', command_clean)
        cmd = parts[0].lower() if parts else ''

        if not cmd:
            print("\n命令为空，请输入 /help 查看帮助\n")
            return

        # 调试信息
        if cmd not in ['/help', '/status', '/exit']:
            print(f"  [调试] 解析命令: cmd='{cmd}', parts={parts[:3]}")

        if cmd == '/help':
            self._show_help()
        elif cmd == '/status':
            print(self.get_status_display())
        elif cmd == '/analyze':
            if len(parts) > 1:
                char_name = ' '.join(parts[1:])
                print("\n[分析中...]\n")
                response = self.analyze_character(char_name)
                print(f"{response}\n")
            else:
                print("\n用法: /analyze [角色名]\n")
        elif cmd == '/plot':
            print("\n[分析中...]\n")
            response = self.analyze_plot()
            print(f"{response}\n")
        elif cmd == '/kb':
            if len(parts) > 1:
                query = ' '.join(parts[1:])
                response = self.query_knowledge(query)
                print(f"{response}\n")
            else:
                print("\n用法: /kb [查询内容]\n  示例: /kb 服装有哪些\n")
        elif cmd == '/whatif':
            if len(parts) > 1:
                scenario = ' '.join(parts[1:])
                print("\n[分析中...]\n")
                response = self.what_if(scenario)
                print(f"{response}\n")
            else:
                print("\n用法: /whatif [假设场景]\n")
        elif cmd == '/foreshadow':
            print("\n[分析中...]\n")
            response = self.foreshadow()
            print(f"{response}\n")
        elif cmd == '/conflict':
            print("\n[分析中...]\n")
            print(self._analyze_conflict() + "\n")
        elif cmd == '/consistency':
            print("\n[分析中...]\n")
            print(self._check_consistency() + "\n")
        elif cmd == '/characters':
            print(self._show_characters_status())
        elif cmd == '/timeline':
            self._show_timeline()
        elif cmd == '/exit':
            self.running = False
            print(f"再见！感谢分析 {self.story.name}。")
        else:
            print(f"未知命令: {cmd}")
            print("输入 /help 查看所有命令")

    def _show_help(self):
        """显示帮助"""
        print("\n可用命令:")
        print("  /help              - 查看所有命令")
        print("  /status            - 查看故事状态")
        print("  /analyze [角色]    - 深度分析某个角色")
        print("  /plot              - 分析当前剧情走向")
        print("  /whatif [场景]     - 探讨假设场景")
        print("  /foreshadow        - 识别伏笔")
        print("  /conflict          - 分析当前冲突点")
        print("  /consistency       - 检查剧情一致性")
        print("  /timeline          - 查看故事时间线")
        print("  /characters        - 查看所有角色状态")
        print("  /exit              - 退出\n")

    def _show_timeline(self):
        """显示时间线"""
        timeline = self.story.get_timeline()

        if not timeline:
            print("\n暂无剧情事件\n")
            return

        print(f"\n【{self.story.name} 时间线】")
        for i, event in enumerate(timeline, 1):
            status_symbol = {'draft': '[草稿]', 'confirmed': '[✓]'}
            status = status_symbol.get(event['status'], '[?]')
            print(f"{status} {i}. {event['name']} ({event['chapter']})")
            print(f"   {event['summary']}\n")
