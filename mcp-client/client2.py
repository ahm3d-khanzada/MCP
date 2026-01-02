# file: client_chatbot.py

import asyncio
import streamlit as st
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, ToolMessage

# Load environment variables (OPENAI_API_KEY)
load_dotenv()

# ---------------- MCP Servers ----------------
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
        "command": r"C:/Users/AhmedKhan/AppData/Local/Programs/Python/Python311/python.exe",
        "args": [
            r"C:/Users/AhmedKhan/OneDrive/Desktop/manim-mcp-server/src/manim_server.py"
        ],
        "env": {
            "MANIM_EXECUTABLE": r"C:/Users/AhmedKhan/AppData/Local/Programs/Python/Python311/Scripts/manim.exe"
        },
    },
}

# ---------------- Async wrapper to call LLM & tools ----------------
async def process_prompt(prompt: str, conversation_history: list):
    client = MultiServerMCPClient(SERVERS)
    tools = await client.get_tools()
    named_tools = {tool.name: tool for tool in tools}

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.0)
    llm_with_tools = llm.bind_tools(tools)

    # Include conversation history
    messages = [HumanMessage(content=prompt)] + conversation_history

    # First LLM response
    response = await llm_with_tools.ainvoke(messages)

    tool_messages = []
    if response.tool_calls:
        for tool_call in response.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]
            tool_id = tool_call["id"]

            if tool_name not in named_tools:
                tool_messages.append(ToolMessage(
                    content=f"Tool {tool_name} not found!",
                    tool_call_id=tool_id,
                    name=tool_name
                ))
                continue

            try:
                tool_result = await named_tools[tool_name].ainvoke(tool_args)
                tool_messages.append(ToolMessage(
                    content=str(tool_result),
                    tool_call_id=tool_id,
                    name=tool_name
                ))
            except Exception as e:
                tool_messages.append(ToolMessage(
                    content=f"Error executing {tool_name}: {str(e)}",
                    tool_call_id=tool_id,
                    name=tool_name
                ))

    # Final LLM call including tool messages
    final_messages = messages + [response] + tool_messages
    final_response = await llm_with_tools.ainvoke(final_messages)

    return response, tool_messages, final_response

# ---------------- Streamlit Chat UI ----------------
st.set_page_config(page_title="Multi-MCP Chatbot", layout="wide")
st.title("🛠 Multi-MCP Chatbot")

# Session state for conversation
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# User input
user_input = st.text_input("Type your message here...")

if st.button("Send") and user_input.strip():
    with st.spinner("Processing..."):
        # Run asyncio call in Streamlit
        response, tool_msgs, final_response = asyncio.run(
            process_prompt(user_input, st.session_state.chat_history)
        )

    # Update conversation history
    st.session_state.chat_history.append({
        "role": "user",
        "content": user_input
    })
    st.session_state.chat_history.append({
        "role": "assistant",
        "content": final_response.content
    })

# ---------------- Display chat ----------------
for msg in st.session_state.chat_history:
    if msg["role"] == "user":
        st.markdown(f"**You:** {msg['content']}")
    else:
        st.markdown(f"**Bot:** {msg['content']}")
