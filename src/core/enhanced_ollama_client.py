"""
增强版Ollama客户端
支持多模型和知识库自动检索
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional, Dict, Any

import requests
import yaml

from .knowledge_manager import KnowledgeManager


class EnhancedOllamaClient:
    """增强版Ollama客户端"""

    def __init__(
        self,
        config_path: str | None = "configs/multi_model.yaml",
        knowledge_base_path: str = "novel_knowledge_base",
        use_vector_search: bool = True,
        config_loader=None,
    ):
        """
        初始化客户端

        参数:
            config_path: 多模型配置文件路径；传入 None 时使用默认配置
            knowledge_base_path: 知识库路径
            use_vector_search: 是否使用向量检索（默认True）
            config_loader: 配置加载器（兼容旧代码）
        """
        self.config = self._load_config(config_path)
        self.base_url = self.config.get('base_url', 'http://localhost:11434')
        self.model_name = None
        self.temperature = None
        self.max_tokens = None

        self.knowledge_manager = KnowledgeManager(
            knowledge_base_path=knowledge_base_path,
            use_vector_search=use_vector_search,
        )
        self.kb_enabled = self.config.get('writing_library', {}).get('enabled', True)
        self.available = self._check_availability()

    def _load_config(self, config_path: str | None) -> Dict[str, Any]:
        """加载配置文件，缺省时回落到内置默认值。"""
        default_config: Dict[str, Any] = {
            'base_url': 'http://localhost:11434',
            'models': {
                'roleplay': {
                    'model_name': 'llama3.1:8b',
                    'temperature': 0.7,
                    'max_tokens': 1500,
                    'top_p': 0.9,
                    'top_k': 40,
                    'repeat_penalty': 1.1,
                },
                'story': {
                    'model_name': 'llama3.1:8b',
                    'temperature': 0.6,
                    'max_tokens': 2000,
                    'top_p': 0.9,
                    'top_k': 40,
                    'repeat_penalty': 1.1,
                },
            },
            'writing_library': {'enabled': True},
        }

        if not config_path:
            return default_config

        config_file = Path(config_path)
        if not config_file.exists():
            return default_config

        with open(config_file, 'r', encoding='utf-8') as f:
            loaded = yaml.safe_load(f) or {}

        merged = default_config.copy()
        merged.update({k: v for k, v in loaded.items() if k != 'models'})
        merged_models = default_config['models'].copy()
        merged_models.update(loaded.get('models', {}))
        merged['models'] = merged_models
        merged.setdefault('writing_library', {}).update(loaded.get('writing_library', {}))
        return merged

    def _check_availability(self) -> bool:
        """检查Ollama服务是否可用"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if response.status_code == 200:
                print("✓ Ollama服务已连接")
                return True
            return False
        except Exception:
            print(f"⚠ 无法连接到Ollama服务 ({self.base_url})")
            return False

    def _get_model_config(self, mode: str = 'roleplay') -> Dict[str, Any]:
        """获取指定模式的模型配置"""
        models = self.config.get('models', {})
        base = models.get('roleplay', {})
        mode_config = models.get(mode, base)
        merged = base.copy()
        merged.update(mode_config)
        return merged

    def _effective_model_name(self, mode: str) -> str:
        config = self._get_model_config(mode)
        return self.model_name or config.get('model_name', 'llama3.1:8b')

    def _build_options(self, mode: str, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        config = self._get_model_config(mode)
        return {
            'temperature': kwargs.get('temperature', self.temperature if self.temperature is not None else config.get('temperature', 0.7)),
            'num_predict': kwargs.get('max_tokens', self.max_tokens if self.max_tokens is not None else config.get('max_tokens', 1500)),
            'top_p': kwargs.get('top_p', config.get('top_p', 0.9)),
            'top_k': kwargs.get('top_k', config.get('top_k', 40)),
            'repeat_penalty': kwargs.get('repeat_penalty', config.get('repeat_penalty', 1.1)),
            'num_ctx': kwargs.get('num_ctx', 16384),
        }

    def _inject_knowledge(self, query: str, context: Optional[Dict] = None) -> str:
        knowledge = self.knowledge_manager.get_contextual_knowledge(
            query,
            context=context or {},
            use_vector=self.knowledge_manager.use_vector_search,
        )
        return knowledge or ''

    def generate(
        self,
        prompt: str,
        mode: str = 'roleplay',
        system_prompt: Optional[str] = None,
        context: Optional[Dict] = None,
        use_knowledge: bool = True,
        query_for_knowledge: Optional[str] = None,
        return_context: bool = False,
        **kwargs,
    ):
        """生成文本（带知识库增强）"""
        if not self.available:
            error = '[错误] Ollama服务不可用'
            return {'response': error, 'context': None} if return_context else error

        final_prompt = prompt
        if use_knowledge and self.kb_enabled:
            search_query = query_for_knowledge if query_for_knowledge is not None else prompt
            knowledge = self._inject_knowledge(search_query, context=context)
            if knowledge:
                final_prompt = knowledge + "\n\n" + prompt

        payload = {
            'model': self._effective_model_name(mode),
            'prompt': final_prompt,
            'stream': False,
            'options': self._build_options(mode, kwargs),
        }
        if system_prompt:
            payload['system'] = system_prompt

        try:
            response = requests.post(f"{self.base_url}/api/generate", json=payload, timeout=120)
            if response.status_code != 200:
                error = f"[错误] HTTP {response.status_code}"
                return {'response': error, 'context': None} if return_context else error

            result = response.json() or {}
            generated_text = (result.get('response') or '').strip() or '[错误] 空响应'
            if return_context:
                return {'response': generated_text, 'context': result.get('context')}
            return generated_text

        except requests.exceptions.Timeout:
            error = '[错误] 请求超时'
            return {'response': error, 'context': None} if return_context else error
        except Exception as e:
            error = f'[错误] {e}'
            return {'response': error, 'context': None} if return_context else error

    def chat(
        self,
        messages: list,
        mode: str = 'roleplay',
        context: Optional[Dict] = None,
        use_knowledge: bool = True,
        return_context: bool = False,
        **kwargs,
    ):
        """对话模式（带知识库增强）"""
        if not self.available:
            error = '[错误] Ollama服务不可用'
            return {'response': error, 'context': None} if return_context else error

        if use_knowledge and self.kb_enabled and messages:
            last_message = messages[-1]
            if last_message.get('role') == 'user':
                knowledge = self._inject_knowledge(last_message.get('content', ''), context=context)
                if knowledge:
                    messages = list(messages)
                    messages[-1] = dict(last_message)
                    messages[-1]['content'] = knowledge + "\n\n" + last_message.get('content', '')

        model_config = self._get_model_config(mode)
        payload = {
            'model': self._effective_model_name(mode),
            'messages': messages,
            'stream': False,
            'options': {
                'temperature': kwargs.get('temperature', self.temperature if self.temperature is not None else model_config.get('temperature', 0.7)),
                'num_predict': kwargs.get('max_tokens', self.max_tokens if self.max_tokens is not None else model_config.get('max_tokens', 1500)),
            },
        }

        try:
            response = requests.post(f"{self.base_url}/api/chat", json=payload, timeout=120)
            if response.status_code != 200:
                error = f"[错误] HTTP {response.status_code}"
                return {'response': error, 'context': None} if return_context else error

            result = response.json() or {}
            content = (result.get('message', {}) or {}).get('content', '').strip()
            if return_context:
                return {'response': content, 'context': result.get('context')}
            return content
        except Exception as e:
            error = f'[错误] {e}'
            return {'response': error, 'context': None} if return_context else error

    def is_available(self) -> bool:
        return self.available

    def switch_model(self, mode: str, model_name: str):
        """切换指定模式的模型"""
        if mode in self.config.get('models', {}):
            self.config['models'][mode]['model_name'] = model_name
            print(f"✓ {mode}模式已切换到模型: {model_name}")
        else:
            print(f"⚠ 未知的模式: {mode}")


if __name__ == "__main__":
    print("测试增强版Ollama客户端...")
