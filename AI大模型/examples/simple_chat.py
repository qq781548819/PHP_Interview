#!/usr/bin/env python3
"""
简单的AI聊天示例
运行前请设置环境变量: export OPENAI_API_KEY="sk-your-key"
"""

import os
from openai import OpenAI

def main():
    # 初始化客户端
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("❌ 请先设置环境变量: export OPENAI_API_KEY='sk-your-key'")
        return
    
    client = OpenAI(api_key=api_key)
    
    print("🤖 AI助手已启动！输入 'quit' 退出\n")
    
    # 对话历史
    messages = [
        {"role": "system", "content": "你是一个专业的编程助手，擅长解释技术概念"}
    ]
    
    while True:
        # 用户输入
        user_input = input("👤 你: ").strip()
        
        if user_input.lower() in ['quit', 'exit', 'q']:
            print("👋 再见！")
            break
        
        if not user_input:
            continue
        
        # 添加到历史
        messages.append({"role": "user", "content": user_input})
        
        try:
            # 调用API
            print("🤖 AI: ", end="", flush=True)
            
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",  # 使用性价比高的模型
                messages=messages,
                temperature=0.7,
                stream=True  # 流式输出
            )
            
            # 收集完整回复
            full_response = ""
            for chunk in response:
                content = chunk.choices[0].delta.content or ""
                print(content, end="", flush=True)
                full_response += content
            
            print("\n")
            
            # 添加到历史
            messages.append({"role": "assistant", "content": full_response})
            
        except Exception as e:
            print(f"\n❌ 错误: {e}\n")

if __name__ == "__main__":
    main()
