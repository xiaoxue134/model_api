'''
mcp服务端程序
提供stdio 协议与Mcp客户端通信
'''
import datetime
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("DemoServer") #create server instance
@mcp.tool()
def add(a: int, b: int) -> int:
    return a + b
@mcp.tool()
def multiply_numners(a: int, b: int) -> int:
    return a * b
@mcp.tool()
def get_date_time() -> str:
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
@mcp.tool()
def get_weather(city: str) -> str:
    return f"天气信息: {city}, 温度：25摄氏度"

if __name__ == "__main__":
    mcp.run(transport="stdio") #run server with stdio transport

