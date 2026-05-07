"""
完整 BaseExtractor 模块 - 支持 JSON 保存 + RAG Document 输出 (新版 LangChain)
"""
import os
import sys
import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
from collections import Counter

from langchain_core.documents import Document

# 添加 src 目录以导入 EnhancedOllamaClient
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "src"))
from core.enhanced_ollama_client import EnhancedOllamaClient

class BaseExtractor:
    """提取器基类 - 支持 JSON 保存、RAG Document 输出"""

    MODEL_NAME = "goekdenizguelmez/JOSIEFIED-Qwen2.5"
    PROJECT_ROOT = Path(__file__).resolve().parents[3]
    NOVEL_DIR = str(PROJECT_ROOT / "novel_knowledge_base" / "00_raw_sources")
    OUTPUT_BASE_DIR = str(PROJECT_ROOT / "novel_knowledge_base")
    CHUNK_SIZE = 1500
    WINDOW_SIZE = 1500
    STEP_SIZE = 750

    SYSTEM_PROMPT = ""
    OUTPUT_SUBDIR = ""
    EXTRACTOR_NAME = ""

    DEDUPLICATION_STRATEGY = "similarity"
    SIMILARITY_THRESHOLD = 0.8
    SIMILARITY_FIELDS = ["引用的原文", "总结", "描述", "特征"]

    def __init__(self, model_name=None, novel_dir=None, output_base_dir=None, chunk_size=None, window_size=None, step_size=None):
        self.model_name = model_name or self.MODEL_NAME
        self.novel_dir = novel_dir or self.NOVEL_DIR
        self.output_base_dir = Path(output_base_dir or self.OUTPUT_BASE_DIR)
        self.kb_path = self.output_base_dir
        self.chunk_size = chunk_size or self.CHUNK_SIZE
        self.window_size = window_size or self.WINDOW_SIZE
        self.step_size = step_size or self.STEP_SIZE

        self.temp_dir = Path("temp_chunks")
        self.temp_output_dir = Path("temp_output")

        print(f"[INFO] 初始化 Ollama 客户端（模型：{self.model_name}）...")
        self.ollama_client = EnhancedOllamaClient(config_path=None, knowledge_base_path=str(self.output_base_dir), use_vector_search=False)
        self.ollama_client.model_name = self.model_name
        self.ollama_client.temperature = 0.7
        self.ollama_client.max_tokens = 4000

        if not self.ollama_client.is_available():
            print("[ERROR] Ollama 服务不可用")
            exit(1)

        self.context = None
        self.accumulated_summary = ""

    # ----------------- 核心方法 -----------------

    def reset_session(self):
        self.context = None
        self.accumulated_summary = ""
        print("[INFO] 会话上下文已重置")

    def clean_ollama_output(self, output: str) -> str:
        output = output.strip()
        if output.startswith("```") and output.endswith("```"):
            output = "\n".join(output.split("\n")[1:-1])
        return output

    def parse_ai_response(self, output: str) -> dict:
        try:
            return json.loads(output)
        except json.JSONDecodeError:
            return self.get_empty_data_structure()

    def get_empty_data_structure(self) -> dict:
        return {"entries": []}

    # ----------------- 分块方法 -----------------

    def sliding_window_split(self, text: str, window_size: int = None, step_size: int = None) -> list:
        window_size = window_size or self.window_size
        step_size = step_size or self.step_size
        chunks = []
        start = 0
        text_len = len(text)
        while start < text_len:
            end = min(start + window_size, text_len)
            chunks.append(text[start:end])
            if end >= text_len:
                break
            start += step_size
        return chunks

    def simple_size_split(self, text: str, chunk_size: int = None) -> list:
        chunk_size = chunk_size or self.window_size
        chunks = []
        start = 0
        text_len = len(text)
        while start < text_len:
            end = min(start + chunk_size, text_len)
            chunks.append(text[start:end])
            if end >= text_len:
                break
            start = end
        return chunks

    def prepare_chunks(self, novel_text: str, split_mode: str = None) -> List[str]:
        if split_mode is None:
            split_mode = self.select_split_mode()
        if split_mode == "simple":
            print(f"[INFO] 使用简单分块模式，每块 {self.window_size} 字")
            chunks = self.simple_size_split(novel_text, self.window_size)
        else:
            print(f"[INFO] 使用滑动窗口模式，窗口 {self.window_size} 字，步长 {self.step_size} 字")
            chunks = self.sliding_window_split(novel_text, self.window_size, self.step_size)
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
        self.temp_dir.mkdir(exist_ok=True)
        for idx, chunk in enumerate(chunks, 1):
            chunk_file = self.temp_dir / f"chunk_{idx:03d}.txt"
            with open(chunk_file, "w", encoding="utf-8") as f:
                f.write(chunk)
        print(f"[INFO] 小说已拆分为 {len(chunks)} 份，存放在 {self.temp_dir}/")
        return chunks

    # ----------------- 提取 & RAG -----------------

    def process_chunk(self, chunk_text: str, chunk_index: int = 0, total_chunks: int = 0) -> dict:
        system_prompt = self.SYSTEM_PROMPT
        if chunk_index == 1:
            system_prompt += "\n\n重要：保持对角色、情节、场景一致性理解。"
        progress_info = f"\n\n[进度：第 {chunk_index}/{total_chunks} 个片段]"
        summary_context = f"\n\n【前面片段摘要】\n{self.accumulated_summary}\n" if self.accumulated_summary else ""
        prompt = f"小说文本片段：\n{chunk_text}{progress_info}{summary_context}\n\n请按照系统提示词的要求提取信息，并以JSON格式返回。"
        try:
            result = self.ollama_client.generate(prompt=prompt, system_prompt=system_prompt, context=self.context, return_context=True, temperature=0.7)
            output = result.get("response") if isinstance(result, dict) else result
            new_context = result.get("context") if isinstance(result, dict) else None
            if new_context is not None:
                self.context = new_context
            cleaned_output = self.clean_ollama_output(output)
            extracted_result = self.parse_ai_response(cleaned_output)
            if chunk_index % 3 == 0 or chunk_index == total_chunks:
                self.accumulated_summary = self._update_summary(chunk_text, extracted_result, chunk_index, total_chunks)
            return extracted_result
        except Exception as e:
            print(f"[ERROR] 处理出错: {e}")
            return self.get_empty_data_structure()

    def _update_summary(self, chunk_text, extracted_result, chunk_index, total_chunks) -> str:
        new_summary = f"[片段 {chunk_index}/{total_chunks}] "
        if isinstance(extracted_result, dict):
            for key, value in extracted_result.items():
                if isinstance(value, list) and value:
                    new_summary += f"{key}: 发现{len(value)}条; "
        return new_summary

    def merge_results(self, results: List[dict]) -> dict:
        all_entries = []
        for r in results:
            if isinstance(r, dict) and "entries" in r:
                all_entries.extend(r["entries"])
            elif isinstance(r, dict):
                for v in r.values():
                    if isinstance(v, list):
                        all_entries.extend(v)
        return {"entries": all_entries}

    def extract_documents(self, novel_text: str, split_mode: str = None) -> List[Document]:
        chunks = self.prepare_chunks(novel_text, split_mode)
        total_chunks = len(chunks)
        all_results = []
        for idx, chunk in enumerate(chunks, 1):
            result = self.process_chunk(chunk, chunk_index=idx, total_chunks=total_chunks)
            all_results.append(result)
        merged = self.merge_results(all_results)
        documents = []
        for i, entry in enumerate(merged.get("entries", []), 1):
            text = entry.get("text", entry.get("description", ""))
            metadata = {"category": self.EXTRACTOR_NAME, "subfolder": self.OUTPUT_SUBDIR, "source": getattr(self, '_current_novel_name', 'unknown'), "page": i}
            documents.append(Document(page_content=text, metadata=metadata))
        return documents

    # ----------------- 保存 & 清理 -----------------

    def save_results(self, data: dict, novel_name: str = None):
        if novel_name:
            self._current_novel_file = str(self.kb_path / "00_raw_sources" / f"{novel_name}.txt")
            output_filename = f"{novel_name}_extracted.json"
        else:
            novel_name = getattr(self, '_current_novel_name', 'unknown')
            output_filename = f"{novel_name}_extracted.json"
        output_dir = self.output_base_dir / self.OUTPUT_SUBDIR
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / output_filename
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"[SUCCESS] 已保存到: {output_file}")
        self._current_novel_name = Path(output_filename).stem.replace("_extracted", "")
        return output_file

    def cleanup(self):
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
        if self.temp_output_dir.exists():
            shutil.rmtree(self.temp_output_dir)

    # ----------------- 交互辅助 -----------------

    def select_split_mode(self) -> str:
        print("\n请选择文本分块模式：")
        print("1. 滑动窗口模式")
        print("2. 简单分块模式")
        choice = input("输入选项（1/2，默认1）: ").strip()
        return "simple" if choice == "2" else "window"
