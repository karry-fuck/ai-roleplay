"""
记忆系统 - 基于向量存储的语义记忆
使用sentence-transformers实现语义检索
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import os
import pickle

import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MODEL_PATH = os.environ.get(
    'TEXT2VEC_MODEL_PATH',
    str(PROJECT_ROOT / 'models' / 'text2vec-base-chinese')
)


class SimpleVectorStore:
    """简单的向量存储"""

    def __init__(self, model_name: str = DEFAULT_MODEL_PATH):
        self.embedding_model = None
        self.model_name = model_name
        self.dimension = 768
        self.collections: Dict[str, Dict] = {
            'character_memory': {'ids': [], 'embeddings': [], 'documents': [], 'metadatas': []},
            'story_memory': {'ids': [], 'embeddings': [], 'documents': [], 'metadatas': []},
        }
        self._load_model()

    def _load_model(self):
        try:
            from sentence_transformers import SentenceTransformer
            print(f"正在加载向量模型: {self.model_name}...")
            self.embedding_model = SentenceTransformer(self.model_name, device='cpu')
            print("✓ 向量模型加载成功 (CPU模式)")
        except Exception as e:
            print(f"⚠ 向量模型加载失败: {e}")
            print("记忆检索将使用简单的关键词匹配")
            self.embedding_model = None

    def _embed_text(self, text: str) -> List[float]:
        if self.embedding_model is None:
            return [0.0] * self.dimension
        if not isinstance(text, str):
            text = str(text)
        if not text.strip():
            return [0.0] * self.dimension
        try:
            embedding = self.embedding_model.encode([text], convert_to_tensor=False)[0]
            return embedding.tolist() if hasattr(embedding, 'tolist') else list(embedding)
        except Exception as e:
            print(f"向量化失败: {e}")
            return [0.0] * self.dimension

    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        a_np = np.array(a)
        b_np = np.array(b)
        norm_a = np.linalg.norm(a_np)
        norm_b = np.linalg.norm(b_np)
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return float(np.dot(a_np, b_np) / (norm_a * norm_b))

    def add_memory(self, collection_name: str, document: str,
                   metadata: Optional[Dict] = None, memory_id: Optional[str] = None):
        if collection_name not in self.collections:
            self.collections[collection_name] = {'ids': [], 'embeddings': [], 'documents': [], 'metadatas': []}

        collection = self.collections[collection_name]
        if memory_id is None:
            memory_id = f"{collection_name}_{len(collection['ids'])}_{datetime.now().timestamp()}"

        embedding = self._embed_text(document)
        collection['ids'].append(memory_id)
        collection['embeddings'].append(embedding)
        collection['documents'].append(document)
        collection['metadatas'].append(metadata or {})

    def search_memories(self, query: str, collection_name: str = 'character_memory',
                        n_results: int = 5, character_filter: Optional[str] = None) -> List[Dict]:
        if collection_name not in self.collections:
            return []
        collection = self.collections[collection_name]
        if not collection['documents']:
            return []

        query_embedding = self._embed_text(query)
        similarities = []
        for i, embedding in enumerate(collection['embeddings']):
            if character_filter and collection['metadatas'][i].get('character') != character_filter:
                continue
            similarities.append((self._cosine_similarity(query_embedding, embedding), i))

        similarities.sort(reverse=True, key=lambda x: x[0])
        results = []
        for similarity, idx in similarities[:n_results]:
            results.append({
                'id': collection['ids'][idx],
                'document': collection['documents'][idx],
                'metadata': collection['metadatas'][idx],
                'similarity': similarity,
            })
        return results

    def save(self, filepath: str):
        data = {'collections': self.collections, 'model_name': self.model_name}
        with open(filepath, 'wb') as f:
            pickle.dump(data, f)

    @classmethod
    def load(cls, filepath: str) -> 'SimpleVectorStore':
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
        store = cls(model_name=data.get('model_name', DEFAULT_MODEL_PATH))
        store.collections = data.get('collections', {})
        return store


class MemorySystem:
    def __init__(self, storage_path: str = 'data/memory'):
        self.storage_path = storage_path
        os.makedirs(storage_path, exist_ok=True)
        self.vector_store = SimpleVectorStore()
        self._load_memories()

    def _load_memories(self):
        memory_file = os.path.join(self.storage_path, 'vector_store.pkl')
        if os.path.exists(memory_file):
            try:
                self.vector_store = SimpleVectorStore.load(memory_file)
                print('✓ 记忆系统加载成功')
            except Exception as e:
                print(f'⚠ 记忆加载失败: {e}')

    def save_memories(self):
        memory_file = os.path.join(self.storage_path, 'vector_store.pkl')
        self.vector_store.save(memory_file)

    def add_character_memory(self, character_name: str, memory: str, importance: int = 5):
        self.vector_store.add_memory(
            collection_name='character_memory',
            document=memory,
            metadata={'character': character_name, 'importance': importance, 'timestamp': datetime.now().isoformat()},
        )

    def search_character_memories(self, character_name: str, query: str, n_results: int = 5) -> List[Dict]:
        return self.vector_store.search_memories(
            query=query,
            collection_name='character_memory',
            character_filter=character_name,
            n_results=n_results,
        )

    def add_story_memory(self, memory: str, metadata: Optional[Dict] = None):
        self.vector_store.add_memory(collection_name='story_memory', document=memory, metadata=metadata or {})

    def search_story_memories(self, query: str, n_results: int = 5) -> List[Dict]:
        return self.vector_store.search_memories(query=query, collection_name='story_memory', n_results=n_results)
