# AI大模型示例代码

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install openai numpy python-dotenv
```

### 2. 设置API Key

```bash
export OPENAI_API_KEY="sk-your-api-key-here"
```

或创建 `.env` 文件：
```
OPENAI_API_KEY=sk-your-api-key-here
```

### 3. 运行示例

#### 简单聊天
```bash
python simple_chat.py
```

功能：
- 流式输出（实时显示AI回复）
- 保持对话历史
- 支持多轮对话

#### RAG文档问答
```bash
python simple_rag.py
```

功能：
- 向量化文档
- 语义搜索
- 基于检索结果生成答案
- 演示如何处理私有知识

## 📝 示例说明

### simple_chat.py
最基础的AI对话示例，展示：
- OpenAI API基本调用
- 流式输出实现
- 对话历史管理

### simple_rag.py
检索增强生成（RAG）示例，展示：
- 文档向量化
- 余弦相似度计算
- 检索+生成的完整流程

## 🎯 学习路径

1. **先运行 simple_chat.py**
   - 理解基本API调用
   - 体验流式输出
   - 学习对话管理

2. **再运行 simple_rag.py**
   - 理解向量检索
   - 学习RAG架构
   - 掌握知识库构建

3. **修改代码实验**
   - 调整temperature参数
   - 添加自己的文档
   - 尝试不同的Prompt

## 💡 常见问题

### Q: API Key从哪里获取？
A: 访问 https://platform.openai.com/api-keys 注册并创建

### Q: 如何降低成本？
A: 
- 使用 `gpt-3.5-turbo` 而不是 `gpt-4`
- 设置合理的 `max_tokens`
- 缓存常见问题的答案

### Q: 如何处理中文？
A: OpenAI模型原生支持中文，无需特殊处理

### Q: 如何提高回答准确性？
A:
- 使用RAG提供上下文
- 降低temperature（0.1-0.3）
- 在Prompt中明确要求"基于文档回答"

## 🔗 相关资源

- [OpenAI官方文档](https://platform.openai.com/docs)
- [API参考](https://platform.openai.com/docs/api-reference)
- [最佳实践](https://platform.openai.com/docs/guides/prompt-engineering)
