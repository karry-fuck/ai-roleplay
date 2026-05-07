# 快速指南 - 小说知识库提取工具

## 🚀 快速开始

### 1. 环境要求
- Python 3.8+
- Ollama 服务运行中
- 知识库项目结构完整

### 2. 启动工具
```bash
cd /home/killer_root/Ai/Role-play/novel_knowledge_base/scripts
python learn_from_novel.py
```

### 3. 使用流程
1. **选择小说** - 从 `00_raw_sources` 目录选择要分析的文本文件
2. **选择学习目标** - 选择要提取的知识类别
3. **选择具体提取任务** - 选择子文件夹和提取器
4. **执行提取** - 系统自动处理并保存结果
5. **确认保存** - 选择是否合并到知识库

---

## 📂 知识库结构

```
novel_knowledge_base/
├── 00_raw_sources/          # 原始小说文件
├── 01_角色系统/            # 角色相关知识
│   └── 弱点档案/          # 角色弱点提取结果
├── 02_外貌与服装/          # 外观和服装知识
│   └── 服装配置/          # 服装提取结果
├── 03_语言与语气/          # 语言风格知识
├── 04_心理系统/            # 心理描写知识
├── 05_场景模板/            # 场景模板知识
└── 06_剧情模板系统/        # 剧情标签知识
```

---

## 🎯 学习目标说明

| 编号 | 类别 | 描述 | 子任务 |
|------|------|------|--------|
| 1 | 角色系统 | 性格、身份、弱点 | 角色类型、角色身份、弱点档案 |
| 2 | 外貌与服装描写 | 女性外貌、服装描写 | 外貌描写、服装配置 |
| 3 | 语言风格与语气 | 语言习惯、语气态度 | 语气态度、词语偏好 |
| 4 | 心理描写与情感 | 心理活动、情感变化 | 心理分析 |
| 5 | 场景模板 | 场景条件、流程 | 场景条件、场景流程 |
| 6 | 小说标签 | 各类标签系统 | 标签分类 |

---

## 📊 Metadata 格式

所有提取的知识都包含标准metadata：

```json
{
  "metadata": {
    "category": "角色系统",
    "subfolder": "弱点档案",
    "type": ["角色系统", "弱点档案"],
    "knowledge_hierarchy": ["角色系统", "弱点档案"],
    "source_novel": "小说名称",
    "source_file": "小说文件名.txt",
    "extracted_from": "相对/路径/小说文件名.txt",
    "extraction_date": "2026-01-29"
  }
}
```

---

## 🔧 故障排除

### 常见问题

1. **Ollama 服务不可用**
   ```
   [ERROR] Ollama服务不可用
   ```
   - 检查 Ollama 是否启动：`ollama list`
   - 确认模型已下载：`ollama pull goekdenizguelmez/JOSIEFIED-Qwen2.5`

2. **文件权限错误**
   ```
   [ERROR] 权限被拒绝
   ```
   - 检查输出目录写入权限
   - 确保目录存在且可写

3. **编码问题**
   ```
   [ERROR] UnicodeDecodeError
   ```
   - 确保小说文件为 UTF-8 编码
   - 转换文件编码：`iconv -f gbk -t utf-8 input.txt > output_utf8.txt`

4. **模型响应超时**
   ```
   [ERROR] 请求超时
   ```
   - 减小文本分块大小
   - 检查网络连接

### 调试技巧

1. **查看详细日志**
   ```bash
   python -u learn_from_novel.py  # 显示详细输出
   ```

2. **测试单个提取器**
   ```bash
   python -c "
   from extractors.character_weakness_extractor import CharacterWeaknessExtractor
   extractor = CharacterWeaknessExtractor()
   print(extractor.metadata_config)
   "
   ```

3. **检查提取结果**
   ```bash
   ls -la /home/killer_root/Ai/Role-play/novel_knowledge_base/01_角色系统/弱点档案/
   ```

---

## 📝 提示与最佳实践

### 1. 文本预处理
- 确保小说文件格式一致
- 移除不必要的空白和特殊字符
- 文件大小建议不超过 50MB

### 2. 提取策略
- 同一小说可多次提取不同类型知识
- 先提取主要角色，再提取场景模板
- 定期合并和清理重复数据

### 3. 结果优化
- 检查提取结果的完整性
- 手动调整边缘案例
- 保存提取前的原始文本备份

### 4. 性能优化
- 使用合适的分块大小（默认1500字符）
- 监控内存使用情况
- 批量处理时避免频繁文件操作

---

## 🔄 更新日志

最新更新：**2026-01-29**
- ✅ 重构提取逻辑，消除重复代码
- ✅ 增强metadata功能，支持数组格式
- ✅ 修复运行时错误
- ✅ 添加完整测试验证

详细信息请查看：`SCRIPTS_UPDATE_LOG.md`

---

## 📞 获取帮助

如遇到问题：
1. 检查本指南的故障排除部分
2. 查看 `SCRIPTS_UPDATE_LOG.md` 了解详细更改
3. 确保所有依赖项已正确安装
4. 检查项目结构是否符合要求

**版本**：v2.0.0
**最后更新**：2026-01-29