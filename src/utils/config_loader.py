"""
配置和系统提示词加载工具
统一管理模型配置和系统提示词
"""
import yaml
from pathlib import Path
from typing import Dict, Optional


class ConfigLoader:
    """配置加载器"""

    def __init__(self, config_dir: Optional[Path] = None):
        """
        初始化配置加载器

        参数:
            config_dir: 配置目录路径，默认为项目根目录的 configs/
        """
        if config_dir is None:
            # 默认配置目录
            project_root = Path(__file__).parent.parent.parent
            config_dir = project_root / "configs"

        self.config_dir = Path(config_dir)
        self.multi_model_config = None
        self.prompts_cache = {}

    def load_multi_model_config(self) -> dict:
        """加载多模型配置"""
        if self.multi_model_config is not None:
            return self.multi_model_config

        config_path = self.config_dir / "multi_model.yaml"
        if not config_path.exists():
            # 返回默认配置
            return {
                'base_url': 'http://localhost:11434',
                'models': {}
            }

        with open(config_path, 'r', encoding='utf-8') as f:
            self.multi_model_config = yaml.safe_load(f)

        return self.multi_model_config

    def get_model_config(self, mode: str) -> Dict:
        """
        获取指定模式的模型配置

        参数:
            mode: 模式名称 (roleplay, story, learning, dramatizer)

        返回:
            模型配置字典，包含 model_name, temperature, max_tokens 等
        """
        config = self.load_multi_model_config()
        return config.get('models', {}).get(mode, {})

    def get_base_url(self) -> str:
        """获取 Ollama 服务地址"""
        config = self.load_multi_model_config()
        return config.get('base_url', 'http://localhost:11434')

    def load_system_prompt(self, prompt_name: str) -> str:
        """
        加载系统提示词

        参数:
            prompt_name: 提示词文件名（不含.yaml扩展名）
                         如: roleplay, story, learning, dramatizer, knowledge_extraction

        返回:
            系统提示词字符串
        """
        # 检查缓存
        if prompt_name in self.prompts_cache:
            return self.prompts_cache[prompt_name]

        prompt_path = self.config_dir / "system_prompts" / f"{prompt_name}_prompt.yaml"
        if not prompt_path.exists():
            return ""

        with open(prompt_path, 'r', encoding='utf-8') as f:
            content = yaml.safe_load(f)
            prompt = content.get('system_prompt', '').strip()
            self.prompts_cache[prompt_name] = prompt
            return prompt

    def format_system_prompt(self, prompt_name: str, **kwargs) -> str:
        """
        加载并格式化系统提示词

        参数:
            prompt_name: 提示词名称
            **kwargs: 格式化参数

        返回:
            格式化后的系统提示词
        """
        prompt_template = self.load_system_prompt(prompt_name)
        if not prompt_template:
            return ""

        try:
            return prompt_template.format(**kwargs)
        except KeyError as e:
            print(f"⚠ 提示词格式化失败，缺少参数: {e}")
            return prompt_template
