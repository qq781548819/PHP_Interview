#!/usr/bin/env python3
"""
简单的RAG（检索增强生成）示例
演示如何构建文档问答系统
"""

import os
import numpy as np
from openai import OpenAI

class SimpleRAG:
    def __init__(self, api_key):
        self.client = OpenAI(api_key=api_key)
        self.documents = []
        self.embeddings = []
    
    def add_document(self, text):
        """添加文档到知识库"""
        print(f"📄 添加文档: {text[:50]}...")
        
        # 生成向量
        embedding = self._get_embedding(text)
        
        self.documents.append(text)
        self.embeddings.append(embedding)
        
        print(f"✅ 已添加，当前知识库有 {len(self.documents)} 个文档\n")
    
    def _get_embedding(self, text):
        """获取文本的向量表示"""
        response = self.client.embeddings.create(
            model="text-embedding-3-small",
            input=text
        )
        return response.data[0].embedding
    
    def _cosine_similarity(self, vec1, vec2):
        """计算余弦相似度"""
        return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))
    
    def search(self, query, top_k=3):
        """检索最相关的文档"""
        if not self.documents:
            return []
        
        # 查询向量化
        query_embedding = self._get_embedding(query)
        
        # 计算相似度
        similarities = []
        for i, doc_embedding in enumerate(self.embeddings):
            similarity = self._cosine_similarity(query_embedding, doc_embedding)
            similarities.append((similarity, i))
        
        # 排序并返回top-k
        similarities.sort(reverse=True)
        results = [self.documents[i] for _, i in similarities[:top_k]]
        
        return results
    
    def query(self, question):
        """RAG查询：检索 + 生成"""
        print(f"🔍 问题: {question}\n")
        
        # 1. 检索相关文档
        relevant_docs = self.search(question, top_k=2)
        
        if not relevant_docs:
            return "知识库为空，请先添加文档。"
        
        print("📚 找到相关文档:")
        for i, doc in enumerate(relevant_docs, 1):
            print(f"  {i}. {doc[:60]}...")
        print()
        
        # 2. 构建Prompt
        context = "\n\n".join(relevant_docs)
        prompt = f"""请基于以下文档回答问题。如果文档中没有相关信息，请说"文档中没有找到相关信息"。

文档内容：
{context}

问题：{question}

回答："""
        
        # 3. 调用LLM生成答案
        print("🤖 AI回答: ", end="", flush=True)
        
        response = self.client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,  # 降低随机性，更准确
            stream=True
        )
        
        full_answer = ""
        for chunk in response:
            content = chunk.choices[0].delta.content or ""
            print(content, end="", flush=True)
            full_answer += content
        
        print("\n")
        return full_answer

def main():
    # 检查API Key
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("❌ 请先设置环境变量: export OPENAI_API_KEY='sk-your-key'")
        return
    
    print("🚀 RAG文档问答系统启动\n")
    print("=" * 60)
    
    # 创建RAG系统
    rag = SimpleRAG(api_key)
    
    # 添加知识库文档
    documents = [
        "Python是一种高级编程语言，由Guido van Rossum于1991年创建。它以简洁的语法和强大的功能而闻名，广泛应用于Web开发、数据分析、人工智能等领域。",
        
        "JavaScript是一种脚本语言，主要用于Web前端开发。它可以在浏览器中运行，实现网页的动态交互效果。Node.js的出现让JavaScript也能用于后端开发。",
        
        "PHP是一种服务器端脚本语言，特别适合Web开发。它可以嵌入HTML中，与MySQL等数据库配合使用。WordPress、Laravel等流行框架都基于PHP构建。",
        
        "Go语言（Golang）是Google开发的编程语言，以高性能和并发处理能力著称。它编译速度快，适合构建微服务和云原生应用。",
        
        "Rust是一种系统编程语言，注重安全性和性能。它通过所有权系统在编译时防止内存错误，适合开发操作系统、浏览器引擎等底层软件。"
    ]
    
    for doc in documents:
        rag.add_document(doc)
    
    print("=" * 60)
    print()
    
    # 示例查询
    questions = [
        "什么语言适合Web开发？",
        "Python有什么特点？",
        "哪种语言注重安全性？",
        "Java的特点是什么？"  # 知识库中没有的
    ]
    
    for question in questions:
        rag.query(question)
        print("-" * 60)
        print()

if __name__ == "__main__":
    main()
