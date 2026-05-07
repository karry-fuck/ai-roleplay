# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an **AI Narrative Assistant** - a local AI-powered narrative system built in Python that provides two main modes:
- **Roleplay Mode**: Real-time dialogue interaction with AI characters
- **Story Mode**: God-perspective analysis of story progression

## Essential Commands

### Development Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Build knowledge base vector indexes (first time or after changes)
python3 build_knowledge_index.py

# Run the main application
python3 main.py

# Test retrieval (integrated into build_knowledge_index.py)
python3 build_knowledge_index.py --test
```

### Knowledge Index Management
```bash
# Build all indexes (完成后可测试)
python3 build_knowledge_index.py --all

# Force rebuild all indexes
python3 build_knowledge_index.py --force

# Build single category
python3 build_knowledge_index.py --category=01_角色系统

# Check index status
python3 build_knowledge_index.py --status

# List all categories
python3 build_knowledge_index.py --list

# Test retrieval
python3 build_knowledge_index.py --test
```

## Core Architecture

### Knowledge Retrieval System

**Key Implementation**: Entry-level indexing (not field-level)

The knowledge retrieval system uses a **3-tier architecture**:

1. **`KnowledgeRetriever`** (`src/core/knowledge_retriever.py`)
   - Unified retrieval interface
   - Conversation history enhancement for short queries
   - Automatic category detection
   - Subfolder matching within categories

2. **`KnowledgeManager`** (`src/core/knowledge_manager.py`)
   - **New**: `_extract_entries_from_json()` - Entry-level extraction (不拆散字段)
   - **New**: `_build_document_from_entry()` - Dynamic document building
   - Vector index building and management
   - Category definitions and keyword matching

3. **`SimpleVectorStore`** (`src/core/memory_system.py`)
   - Vector storage using `text2vec-base-chinese` (local model)
   - Cosine similarity calculation
   - Pickle-based persistence

### JSON Structure (Fixed)

All knowledge entries follow this structure:
```json
{
  "entries": [
    {
      "id": "xxx",
      ... 用户自定义字段（动态） ...,
      "metadata": {
        "category": "角色系统",        // From BaseExtractor
        "subfolder": "弱点档案",
        "type": ["角色系统", "弱点档案"],
        "knowledge_hierarchy": [...],
        "source_novel": "...",
        "extraction_date": "..."
      },
      "vector": []
    }
  ]
}
```

**Important**: Only `entries`, `id`, `metadata`, `vector` are fixed. All other fields are user-defined and dynamically processed.

### Data Flow

```
User Query → KnowledgeRetriever → KnowledgeManager → SimpleVectorStore → Results
```

1. **Query Enhancement**: Short queries enhanced with conversation history
2. **Category Detection**: Keyword → Context → Vector semantic matching
3. **Knowledge Search**: Vector search in matched categories
4. **Result Formatting**: Grouped by category, formatted for LLM prompt

### Storage Structure

```
data/
├── knowledge_vectors/     # Pickle vector indexes (entry-level)
│   ├── 01_角色系统_vector.pkl
│   ├── 02_外貌与服装_vector.pkl
│   └── ...

novel_knowledge_base/
├── 01_角色系统/
├── 02_外貌与服装/
├── 03_语言与语气/
├── 04_心理系统/
├── 05_场景模板/
└── 06_剧情模板系统/
```

## Important Implementation Details

### Knowledge Indexing (Updated)

**Key Change**: Entry-level indexing (not field-level)

- Each JSON `entry` becomes ONE vector record (not 20+)
- Document text dynamically built from all user fields
- Classification from `metadata.type` (no hardcoding)
- Index size reduced by ~95% (2.6MB → 0.11MB for 角色系统)

### Local Model Path

Vector model: `/home/killer_root/Ai/Role-play/models/text2vec-base-chinese`

### Character Psychology

- Big Five traits are central to character behavior
- Memory system uses semantic search, not exact matching
- Characters track location, emotion, health, and goals
- State persists across sessions

### Prompt Engineering

- System prompts are modular and scenario-specific
- Roleplay mode uses higher temperature (0.98) for creativity
- Story mode uses balanced temperature (0.95) for coherence
- All prompts include detailed context and character state

### Error Handling

- Graceful degradation when Ollama is unavailable
- User-friendly error messages for common issues
- Automatic retry for transient failures
- Fallback to simpler models if advanced ones fail

## Development Notes

### Adding New Knowledge

1. Use extractors in `novel_knowledge_base/scripts/` to create JSON files
2. Place in appropriate category folder
3. Rebuild indexes: `python3 build_knowledge_index.py --all`
4. System automatically detects `metadata.type` for classification

### Testing

- Interactive testing: `python3 build_knowledge_index.py --test`
- Supports cross-category search or single-category search
- Dynamic field display (no hardcoded field names)

### Performance Considerations

- Entry-level indexing reduces vector count by ~95%
- Local model loading (CPU mode to avoid CUDA issues)
- Vector store caching for subfolder matching
- Lazy loading of indexes

## Common Issues

### Vector Index Problems
```bash
# Rebuild indexes
python3 build_knowledge_index.py --force

# Check status
python3 build_knowledge_index.py --status
```

### No Search Results
- Check if index file has content (not 0.00 KB)
- Verify query is relevant to indexed content
- Try cross-category search with `--test`

### Model Loading Issues
- Ensure local model exists: `/home/killer_root/Ai/Role-play/models/text2vec-base-chinese`
- Model uses CPU mode (no CUDA required)
