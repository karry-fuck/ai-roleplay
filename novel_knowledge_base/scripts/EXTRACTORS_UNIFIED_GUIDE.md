# 提取器统一化指南

## 概述

基于base.py和learn_from_novel.py的统一提取器框架，实现极简开发：**只需要3个常量**即可创建新的提取器。

## 核心理念

1. **固定部分**：通过base.py统一处理文本分块、AI调用、结果合并、metadata添加
2. **自定义部分**：只需要定义提取器名称、输出目录、提示词模板
3. **统一输出**：所有提取器都使用 `{"entries": [...]}` 格式

## 快速开始

### 1. 创建新提取器

```python
# 1. 复制模板文件
cp extractors/simple_extractor.py extractors/my_new_extractor.py

# 2. 修改类名和常量
from extractors.simple_extractor import SimpleExtractor

class MyNewExtractor(SimpleExtractor):
    EXTRACTOR_NAME = "我的新提取器"
    OUTPUT_SUBDIR = "01_分类/子分类"  # 使用中文
    SYSTEM_PROMPT = '''
    你的提示词，重点说明：
    1. 要提取什么内容
    2. 分类标准
    3. 输出格式：{"entries": [{"字段名": "值"}]}
    '''
```

### 2. 提示词模板结构

```python
SYSTEM_PROMPT = '''
=== 任务目标 ===
[明确说明提取什么内容]

=== 分类标准 ===
[提供分类依据和参考]

=== 输出格式 ===
必须返回JSON：
{
  "entries": [
    {
      "id": "唯一标识",
      "自定义字段1": "值1",
      "自定义字段2": ["值2", "值3"]
    }
  ]
}

=== 注意事项 ===
[提取要求和限制]
'''
```

### 3. 使用新提取器

```python
# 在 learn_from_novel.py 中添加
SUBDIR_TO_EXTRACTOR = {
    "子文件夹名": ("子文件夹名", MyNewExtractor, "子文件夹描述"),
}

# 或者在统一化工具中注册
```

## 实际示例

### 角色弱点提取器

```python
class CharacterWeaknessExtractor(SimpleExtractor):
    EXTRACTOR_NAME = "角色弱点提取器"
    OUTPUT_SUBDIR = "01_角色系统/弱点档案"
    SYSTEM_PROMPT = '''
你是角色弱点提取器，从小说文本中提取角色弱点。

=== 弱点类型分类 ===
心理类：权威崩塌、依赖性强、自我怀疑
生理类：身体背叛、疼痛敏感
关系类：信任危机、情感依赖

=== 输出格式 ===
必须返回JSON：
{
  "entries": [
    {
      "id": "001",
      "具体弱点": "弱点名称",
      "弱点类型": ["心理类", "权威相关"],
      "引用的原文": "原文引用",
      "角色名": "角色名称",
      "触发条件": ["条件1", "条件2"],
      "典型反应": ["反应1", "反应2"]
    }
  ]
}
'''
```

## 优势

### 1. 开发效率
- **3行代码**：只需要定义3个常量
- **5分钟**：创建新提取器只需要5分钟
- **零错误**：继承base.py所有功能，避免重复劳动

### 2. 统一性
- **固定输出格式**：所有提取器都使用 `{"entries": [...]}`
- **统一metadata**：自动添加来源、日期等信息
- **统一合并逻辑**：自动去重、重新分配ID

### 3. 可维护性
- **基类升级**：base.py升级自动影响所有提取器
- **错误处理**：统一的错误处理和日志
- **配置统一**：所有配置都在一个地方

## 文件结构

```
extractors/
├── simple_extractor.py      # 简化提取器基类
├── test_weakness_extractor.py  # 测试示例
├── base.py                 # 基础提取器（已有）
├── character_weakness_extractor.py  # 原有实现
└── learn_from_novel.py     # 主程序（已更新）
```

## 迁移指南

### 1. 现有提取器迁移
现有提取器可以通过继承SimpleExtractor来简化：

```python
# 原有代码
class CharacterWeaknessExtractor(BaseExtractor):
    # 大量重复代码...

# 简化后
class CharacterWeaknessExtractor(SimpleExtractor):
    EXTRACTOR_NAME = "角色弱点提取器"
    OUTPUT_SUBDIR = "01_角色系统/弱点档案"
    SYSTEM_PROMPT = '''...'''
```

### 2. 统一输出格式
所有提取器都应该使用 `{"entries": [...]}` 格式：

```python
# 不推荐
def get_empty_data_structure(self):
    return {"psychology": []}

# 推荐
def get_empty_data_structure(self):
    return {"entries": []}
```

## 最佳实践

### 1. 提示词设计
- 明确输出格式要求
- 提供分类标准参考
- 包含输入输出示例

### 2. 字段命名
- 使用中文字段名
- 保持字段名一致性
- 必须包含id字段

### 3. 测试验证
```python
# 测试新提取器
extractor = MyNewExtractor()
print(extractor.EXTRACTOR_NAME)
print(extractor.OUTPUT_SUBDIR)
print(extractor.get_chinese_type())
```

## 常见问题

### Q: 如何处理特殊的输出格式？
A: 重写 `get_empty_data_structure()` 和 `merge_results()` 方法

### Q: 如何自定义去重逻辑？
A: 重写 `_is_duplicate_entry()` 方法

### Q: 如何更新learn_from_novel.py支持新提取器？
A: 在 `SUBDIR_TO_EXTRACTOR` 中添加新映射

## 总结

统一提取器框架实现了：
- **开发简化**：3个常量 = 1个提取器
- **格式统一**：固定输出结构和metadata
- **维护便捷**：基类升级自动继承
- **扩展性强**：支持自定义重写

这样创建新提取器只需要：
1. 继承SimpleExtractor
2. 定义3个常量
3. 编写提示词模板

**总计不超过20行代码！**