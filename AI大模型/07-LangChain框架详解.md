# LangChain框架完全指南

> 构建LLM应用的瑞士军刀

## 🎯 LangChain是什么？

**类比**：
```
LLM = 发动机
LangChain = 整车制造工具包

包含：
- 底盘（基础组件）
- 方向盘（Prompt管理）
- 油箱（记忆系统）
- 导航（Agent）
- 工具箱（外部集成）
```

---

## 🧩 核心组件

### 1. Models（模型）

```python
from langchain.llms import OpenAI
from langchain.chat_models import ChatOpenAI

# LLM（文本补全）
llm = OpenAI(
    model_name="gpt-3.5-turbo-instruct",
    temperature=0.7,
    max_tokens=1000
)

result = llm("写一首诗")

# Chat Model（对话）
chat = ChatOpenAI(
    model_name="gpt-4",
    temperature=0.7
)

from langchain.schema import HumanMessage, SystemMessage

messages = [
    SystemMessage(content="你是诗人"),
    HumanMessage(content="写一首诗")
]

result = chat(messages)
```

### 2. Prompts（提示词模板）

```python
from langchain.prompts import PromptTemplate, ChatPromptTemplate

# 简单模板
template = PromptTemplate(
    input_variables=["product", "language"],
    template="为{product}写一个{language}广告语"
)

prompt = template.format(product="AI助手", language="中文")
# 输出："为AI助手写一个中文广告语"

# 聊天模板
chat_template = ChatPromptTemplate.from_messages([
    ("system", "你是{role}"),
    ("human", "{input}")
])

messages = chat_template.format_messages(
    role="Python专家",
    input="解释装饰器"
)

# Few-shot模板
from langchain.prompts import FewShotPromptTemplate

examples = [
    {"input": "happy", "output": "sad"},
    {"input": "tall", "output": "short"}
]

example_template = PromptTemplate(
    input_variables=["input", "output"],
    template="Input: {input}\nOutput: {output}"
)

few_shot_prompt = FewShotPromptTemplate(
    examples=examples,
    example_prompt=example_template,
    prefix="给出反义词：",
    suffix="Input: {word}\nOutput:",
    input_variables=["word"]
)

print(few_shot_prompt.format(word="big"))
```

### 3. Chains（链）

```python
from langchain.chains import LLMChain, SimpleSequentialChain

# 基础链
llm = OpenAI()
prompt = PromptTemplate(
    input_variables=["product"],
    template="为{product}写广告语"
)

chain = LLMChain(llm=llm, prompt=prompt)
result = chain.run("AI助手")

# 顺序链
# 链1：生成剧本
chain1 = LLMChain(
    llm=llm,
    prompt=PromptTemplate(
        input_variables=["topic"],
        template="为{topic}写一个剧本大纲"
    )
)

# 链2：写评论
chain2 = LLMChain(
    llm=llm,
    prompt=PromptTemplate(
        input_variables=["script"],
        template="评论这个剧本：{script}"
    )
)

# 组合
overall_chain = SimpleSequentialChain(
    chains=[chain1, chain2],
    verbose=True
)

review = overall_chain.run("科幻电影")

# 路由链
from langchain.chains.router import MultiPromptChain

# 定义不同的子链
physics_template = """你是物理专家。{input}"""
math_template = """你是数学专家。{input}"""

prompt_infos = [
    {
        "name": "physics",
        "description": "回答物理问题",
        "prompt_template": physics_template
    },
    {
        "name": "math",
        "description": "回答数学问题",
        "prompt_template": math_template
    }
]

# 路由链会自动选择合适的子链
router_chain = MultiPromptChain.from_prompts(
    llm=llm,
    prompt_infos=prompt_infos
)

result = router_chain.run("什么是牛顿第一定律？")  # 自动路由到physics
```

### 4. Memory（记忆）

```python
from langchain.memory import ConversationBufferMemory, ConversationSummaryMemory

# 缓冲记忆（保存所有对话）
memory = ConversationBufferMemory()

memory.save_context(
    {"input": "你好"},
    {"output": "你好！有什么可以帮你的？"}
)

memory.save_context(
    {"input": "我叫张三"},
    {"output": "很高兴认识你，张三！"}
)

print(memory.load_memory_variables({}))
# 输出：完整对话历史

# 摘要记忆（总结历史对话）
summary_memory = ConversationSummaryMemory(llm=llm)

# 对话窗口记忆（只保留最近k轮）
from langchain.memory import ConversationBufferWindowMemory

window_memory = ConversationBufferWindowMemory(k=5)  # 只保留5轮

# 实体记忆（记住重要信息）
from langchain.memory import ConversationEntityMemory

entity_memory = ConversationEntityMemory(llm=llm)
```

### 5. Indexes（索引）

```python
from langchain.document_loaders import TextLoader
from langchain.text_splitter import CharacterTextSplitter
from langchain.embeddings import OpenAIEmbeddings
from langchain.vectorstores import FAISS

# 1. 加载文档
loader = TextLoader('document.txt')
documents = loader.load()

# 2. 分割文档
text_splitter = CharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200
)
docs = text_splitter.split_documents(documents)

# 3. 创建向量库
embeddings = OpenAIEmbeddings()
db = FAISS.from_documents(docs, embeddings)

# 4. 检索
query = "主要内容是什么？"
results = db.similarity_search(query, k=3)

# 5. 问答
from langchain.chains import RetrievalQA

qa = RetrievalQA.from_chain_type(
    llm=llm,
    chain_type="stuff",
    retriever=db.as_retriever()
)

answer = qa.run("总结文档")
```

---

## 🤖 Agent（智能体）

### 1. 基础Agent

```python
from langchain.agents import load_tools, initialize_agent, AgentType

# 加载工具
tools = load_tools(
    ["serpapi", "llm-math"],  # 搜索 + 计算器
    llm=llm
)

# 初始化Agent
agent = initialize_agent(
    tools=tools,
    llm=llm,
    agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
    verbose=True
)

# 运行
result = agent.run("2024年世界杯冠军是谁？他们赢了多少场比赛？")

# Agent会：
# 1. 思考：需要搜索2024世界杯信息
# 2. 行动：使用serpapi搜索
# 3. 观察：获取结果
# 4. 思考：需要计算比赛场次
# 5. 行动：使用计算器
# 6. 回答：最终答案
```

### 2. 自定义工具

```python
from langchain.tools import Tool
from langchain.agents import AgentExecutor

# 定义工具
def get_weather(city: str) -> str:
    """获取城市天气"""
    # 实际调用天气API
    return f"{city}今天晴天，25度"

def search_database(query: str) -> str:
    """搜索数据库"""
    # 实际执行SQL
    return f"找到{query}的10条记录"

tools = [
    Tool(
        name="Weather",
        func=get_weather,
        description="获取城市天气，输入城市名"
    ),
    Tool(
        name="Database",
        func=search_database,
        description="搜索数据库，输入查询条件"
    )
]

# 创建Agent
agent = initialize_agent(
    tools=tools,
    llm=llm,
    agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
    verbose=True
)

# 使用
result = agent.run("北京天气怎么样？数据库里有多少用户？")
```

### 3. 对话Agent

```python
from langchain.agents import ConversationalChatAgent

# 带记忆的Agent
memory = ConversationBufferMemory(
    memory_key="chat_history",
    return_messages=True
)

agent = ConversationalChatAgent.from_llm_and_tools(
    llm=chat,
    tools=tools,
    memory=memory
)

agent_executor = AgentExecutor.from_agent_and_tools(
    agent=agent,
    tools=tools,
    memory=memory,
    verbose=True
)

# 多轮对话
agent_executor.run("我叫张三")
agent_executor.run("我叫什么名字？")  # 会记得"张三"
```

---

## 🔧 实战案例

### 案例1：文档问答系统

```python
from langchain.chains import ConversationalRetrievalChain

class DocumentQA:
    def __init__(self, documents_path):
        # 加载文档
        loader = TextLoader(documents_path)
        documents = loader.load()
        
        # 分割
        text_splitter = CharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200
        )
        docs = text_splitter.split_documents(documents)
        
        # 向量化
        embeddings = OpenAIEmbeddings()
        self.vectorstore = FAISS.from_documents(docs, embeddings)
        
        # 创建链
        self.qa_chain = ConversationalRetrievalChain.from_llm(
            llm=ChatOpenAI(temperature=0),
            retriever=self.vectorstore.as_retriever(),
            return_source_documents=True
        )
        
        self.chat_history = []
    
    def ask(self, question):
        result = self.qa_chain({
            "question": question,
            "chat_history": self.chat_history
        })
        
        self.chat_history.append((question, result["answer"]))
        
        return {
            "answer": result["answer"],
            "sources": result["source_documents"]
        }

# 使用
qa = DocumentQA("company_docs.txt")
response = qa.ask("公司的假期政策是什么？")
print(response["answer"])
```

### 案例2：代码助手

```python
from langchain.chains import LLMChain

class CodeAssistant:
    def __init__(self):
        self.llm = ChatOpenAI(model="gpt-4", temperature=0)
        
        # 代码审查链
        self.review_chain = LLMChain(
            llm=self.llm,
            prompt=PromptTemplate(
                input_variables=["code", "language"],
                template="""
审查以下{language}代码：

```{language}
{code}
```

输出：
1. 功能说明
2. 潜在问题
3. 优化建议
4. 重构代码
"""
            )
        )
        
        # 代码生成链
        self.generate_chain = LLMChain(
            llm=self.llm,
            prompt=PromptTemplate(
                input_variables=["requirement", "language"],
                template="""
用{language}实现以下需求：

{requirement}

要求：
- 代码规范
- 添加注释
- 包含错误处理
"""
            )
        )
    
    def review(self, code, language="Python"):
        return self.review_chain.run(code=code, language=language)
    
    def generate(self, requirement, language="Python"):
        return self.generate_chain.run(
            requirement=requirement,
            language=language
        )

# 使用
assistant = CodeAssistant()

# 代码审查
review = assistant.review("""
def add(a, b):
    return a + b
""")

# 代码生成
code = assistant.generate("实现一个快速排序算法")
```

### 案例3：数据分析Agent

```python
from langchain.agents import create_pandas_dataframe_agent
import pandas as pd

# 加载数据
df = pd.read_csv("sales_data.csv")

# 创建Agent
agent = create_pandas_dataframe_agent(
    llm=ChatOpenAI(temperature=0, model="gpt-4"),
    df=df,
    verbose=True,
    agent_type=AgentType.OPENAI_FUNCTIONS
)

# 自然语言查询
questions = [
    "总销售额是多少？",
    "哪个产品卖得最好？",
    "画一个销售趋势图",
    "找出异常值"
]

for q in questions:
    answer = agent.run(q)
    print(f"Q: {q}\nA: {answer}\n")
```

---

## 🎨 高级特性

### 1. 回调（Callbacks）

```python
from langchain.callbacks import StdOutCallbackHandler

class CustomCallback(StdOutCallbackHandler):
    def on_llm_start(self, serialized, prompts, **kwargs):
        print(f"🚀 开始调用LLM")
        print(f"📝 Prompt: {prompts[0][:100]}...")
    
    def on_llm_end(self, response, **kwargs):
        print(f"✅ LLM调用完成")
        print(f"💰 Token使用: {response.llm_output['token_usage']}")

# 使用
chain = LLMChain(
    llm=llm,
    prompt=prompt,
    callbacks=[CustomCallback()]
)
```

### 2. 输出解析

```python
from langchain.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field

# 定义输出结构
class MovieReview(BaseModel):
    title: str = Field(description="电影名称")
    rating: int = Field(description="评分1-10")
    summary: str = Field(description="一句话总结")

# 创建解析器
parser = PydanticOutputParser(pydantic_object=MovieReview)

# 构建Prompt
prompt = PromptTemplate(
    template="评论这部电影：{movie}\n{format_instructions}",
    input_variables=["movie"],
    partial_variables={
        "format_instructions": parser.get_format_instructions()
    }
)

# 使用
chain = LLMChain(llm=llm, prompt=prompt)
output = chain.run("泰坦尼克号")
review = parser.parse(output)

print(review.title)   # "泰坦尼克号"
print(review.rating)  # 9
```

### 3. 流式输出

```python
from langchain.callbacks.streaming_stdout import StreamingStdOutCallbackHandler

# 流式LLM
streaming_llm = ChatOpenAI(
    streaming=True,
    callbacks=[StreamingStdOutCallbackHandler()],
    temperature=0
)

# 实时输出
response = streaming_llm("写一首诗")
# 输出会逐字显示
```

---

## 💡 最佳实践

### 1. 错误处理

```python
from langchain.chains import LLMChain
from tenacity import retry, stop_after_attempt, wait_exponential

class RobustChain:
    def __init__(self):
        self.chain = LLMChain(llm=llm, prompt=prompt)
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    def run(self, input_text):
        try:
            return self.chain.run(input_text)
        except Exception as e:
            print(f"错误：{e}，重试中...")
            raise
```

### 2. 缓存

```python
from langchain.cache import InMemoryCache, SQLiteCache
import langchain

# 内存缓存
langchain.llm_cache = InMemoryCache()

# 持久化缓存
langchain.llm_cache = SQLiteCache(database_path=".langchain.db")

# 相同问题不会重复调用API
result1 = llm("你好")  # 调用API
result2 = llm("你好")  # 从缓存读取
```

### 3. 成本控制

```python
from langchain.callbacks import get_openai_callback

with get_openai_callback() as cb:
    result = chain.run("写一篇文章")
    
    print(f"总Token: {cb.total_tokens}")
    print(f"总成本: ${cb.total_cost}")
    print(f"成功请求: {cb.successful_requests}")
```

---

## 🚀 完整项目示例

```python
# 智能客服系统
from langchain.chains import ConversationChain
from langchain.memory import ConversationSummaryBufferMemory
from langchain.prompts import PromptTemplate

class SmartCustomerService:
    def __init__(self):
        # 初始化LLM
        self.llm = ChatOpenAI(temperature=0.7, model="gpt-4")
        
        # 记忆（摘要+缓冲）
        self.memory = ConversationSummaryBufferMemory(
            llm=self.llm,
            max_token_limit=1000
        )
        
        # Prompt模板
        template = """
你是专业客服，友好且高效。

当前对话摘要：
{history}

客户：{input}
客服：
"""
        
        prompt = PromptTemplate(
            input_variables=["history", "input"],
            template=template
        )
        
        # 创建对话链
        self.conversation = ConversationChain(
            llm=self.llm,
            memory=self.memory,
            prompt=prompt,
            verbose=True
        )
    
    def chat(self, user_input):
        response = self.conversation.predict(input=user_input)
        return response

# 使用
service = SmartCustomerService()

print(service.chat("我想退货"))
print(service.chat("订单号是12345"))
print(service.chat("为什么要退？"))  # 记得之前的对话
```

---

*LangChain让LLM应用开发变得简单！*
