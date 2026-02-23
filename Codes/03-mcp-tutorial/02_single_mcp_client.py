from openai import OpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import sys
import json

#定义一个函数,转换tools工具中的json数据
def transform_json(tools):
    s = "mcp服务器提供的工具如下:"
    for tool in tools:
        # 根据实际的tool对象结构访问属性
        input_schema = tool.inputSchema
        title = input_schema.get('title', 'No Title') if isinstance(input_schema, dict) else getattr(input_schema, 'title', 'No Title')
        properties = input_schema.get('properties', {}) if isinstance(input_schema, dict) else getattr(input_schema, 'properties', {})
        
        s += f"""
        tool_name:{tool.name}
        tool_description:{tool.description}
        - input title :{title}
        - input properties:{properties}
        """
    return s

def ask_llm(question, tools_list):
    #实现与llm的逻辑交互
    system_prompt = tools_list + f"""
    你是一个智能助手,你可以使用mcp服务器提供的工具来回答用户的问题.
    用户问题:{question},要求以json格式输出{{"tool":工具名,"tool_input":参数字典}},只输出json格式，不要求其它内容
    """
    client = OpenAI(
        api_key="sk-776631abd1574b3281b127388cce6e72",
        base_url="https://api.deepseek.com/v1"
    )
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": 'Hello'}
        ],
        max_tokens=1024,
        temperature=0.99,
        stream=False
    )
    generated_text = response.choices[0].message.content
    return generated_text, client
def llm_deepseek(question, client):
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
          
            {"role": "user", "content": question}
        ],
        max_tokens=1024,
        temperature=0.99,
        stream=False
    )
    generated_text = response.choices[0].message.content
    return generated_text
import os
server_script_path = os.path.join(os.path.dirname(__file__), "01_single_mcp_server.py")
#定义服务器参数
server_params = StdioServerParameters(
    command='python',
    args=[server_script_path],
    env=None
)
async def run(question="你是谁"):
    #建立连接
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
          #初始化连接
          await session.initialize()
          #列出可以用的工具
          tools = await session.list_tools()
        #   print("可以用的工具:", tools.tools)
          s = transform_json(tools.tools) + "\n"
          response, client = ask_llm(question, s)
          #清理markdown格式
          response = response.replace("```json", "").replace("```", "").strip()
          print("llm回复:", response)
          mtools= json.loads(response)
        #   print("mtools:", mtools)
          if 'tool' in mtools:
            tool_name = mtools['tool']
            tool_input = mtools['tool_input']
            print("tool_name:", tool_name)
            print("tool_input:", tool_input)
            #调用工具
            result = await session.call_tool(tool_name, tool_input)
            if result:
                try:
                    r = json.loads(result.content[0].text)
                except:
                    # 如果result是MCP响应对象，则尝试获取其内容
                        r = result.content[0].text
                print("工具调用结果:", r)
            questions = f"用户的问题是{question},根据{tool_name}返回的结果是:{r}, 请根以上信息回答问题"
            r = llm_deepseek(questions, client)
            print("llm回复:", r)
          else:
            questions = f"用户的问题是{question},直接回答该问题"
            r = llm_deepseek(questions, client)
            print("llm回复:", r)

if __name__ == "__main__":
    questions = ["计算一下365*125", "25+38是多少","现在是什么时候", "shanghai天气如何", '将讲一个笑话']
    import asyncio
    for question in questions:
        asyncio.run(run(question))
