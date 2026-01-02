import asyncio
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

# Load environment variables (OPENAI_API_KEY should be in .env)
load_dotenv()

# Server configurations
SERVERS = {
    "math": {
        "transport": "stdio",
        "command": r"C:\Users\AhmedKhan\AppData\Local\Programs\Python\Python311\Scripts\uv.exe",
        "args": [
            "run",
            "fastmcp",
            "run",
            r"F:\MCP-MATH-SERVER\main.py"
        ]
    },
    "expense": {
        "transport": "streamable_http",
        "url": "https://ahmed-khanzada.fastmcp.app/mcp"
    },
    "manim-server": {
        "transport": "stdio",
        "command": "C:/Users/AhmedKhan/AppData/Local/Programs/Python/Python311/python.exe",
      "args": [
        "C:/Users/AhmedKhan/OneDrive/Desktop/manim-mcp-server/src/manim_server.py"
      ],
      "env": {
        "MANIM_EXECUTABLE": "C:/Users/AhmedKhan/AppData/Local/Programs/Python/Python311/Scripts/manim.exe"
      },
    },
    
}


async def main():
    # 1. Create client & get all available tools from both servers
    client = MultiServerMCPClient(SERVERS)
    tools = await client.get_tools()

    # Optional: Print available tools for debugging
    print("\nAvailable tools:")
    for tool in tools:
        print(f"  - {tool.name}")

    # Create a name → tool lookup dictionary
    named_tools = {tool.name: tool for tool in tools}

    # 2. Initialize LLM with tool binding
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.0)
    llm_with_tools = llm.bind_tools(tools)

    # 3. The question you want to ask
    prompt = "Draw a triangle rotating in place using the manim "

    # You can also try more guiding versions:
    # prompt = "Using the expense tools, calculate my total expenses for today"
    # prompt = "Please use the expense related tool to get my today's total expenses"

    # 4. First LLM call - let it decide whether to use tools
    response = await llm_with_tools.ainvoke(prompt)

    # Case 1: LLM decided not to use any tool
    if not response.tool_calls:
        print("\nLLM response (no tool calls):")
        print(response.content)
        return

    # Case 2: LLM wants to call tool(s)
    print("\nTool call(s) detected:")
    for tc in response.tool_calls:
        print(f"  • {tc['name']}  {tc['args']}")

    # 5. Execute all requested tools
    tool_messages = []
    for tool_call in response.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        tool_id = tool_call["id"]

        if tool_name not in named_tools:
            print(f"Warning: Tool {tool_name} not found!")
            continue

        try:
            tool_result = await named_tools[tool_name].ainvoke(tool_args)
            tool_msg = ToolMessage(
                content=str(tool_result),
                tool_call_id=tool_id,
                name=tool_name
            )
            tool_messages.append(tool_msg)
        except Exception as e:
            print(f"Error executing {tool_name}: {e}")
            tool_messages.append(ToolMessage(
                content=f"Error: {str(e)}",
                tool_call_id=tool_id,
                name=tool_name
            ))

    # 6. Final LLM call with all context
    messages = [
        HumanMessage(content=prompt),
        response,           # contains tool_calls
        *tool_messages      # tool execution results
    ]

    final_response = await llm_with_tools.ainvoke(messages)

    print("\nFinal answer:")
    print("=" * 50)
    print(final_response.content)
    print("=" * 50)


if __name__ == "__main__":
    asyncio.run(main())