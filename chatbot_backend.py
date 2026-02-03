import os
import requests
import yfinance as yf
from typing import TypedDict, Annotated, List
from datetime import datetime
from dotenv import load_dotenv

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

# DuckDuckGo OPTIONAL import (DEPLOY SAFE)
try:
    from langchain_community.tools import DuckDuckGoSearchRun
except Exception:
    DuckDuckGoSearchRun = None

# Firebase integration
from firebase_init import (
    db,
    create_user_if_not_exists,
    create_new_chat,
    save_message,
    fetch_user_chats,
    fetch_chat_messages,
)

# -------------------
# Configuration
# -------------------
load_dotenv()

class ChatState(TypedDict):
    """State for LangGraph, holding message history."""
    messages: Annotated[List[BaseMessage], add_messages]

# -------------------
# Tools
# -------------------

@tool
def calculator(first_num: float, second_num: float, operation: str) -> str:
    """Perform basic arithmetic."""
    try:
        if operation == "add":
            result = first_num + second_num
        elif operation == "sub":
            result = first_num - second_num
        elif operation == "mul":
            result = first_num * second_num
        elif operation == "div":
            if second_num == 0:
                return "Error: Division by zero"
            result = first_num / second_num
        else:
            return "Error: Unsupported operation"

        return f"Result: {result:.4f}"
    except Exception as e:
        return f"Error: {str(e)}"


@tool
def get_stock_price(symbol: str) -> str:
    """Fetch latest stock price."""
    try:
        ticker = yf.Ticker(symbol.upper())
        info = ticker.info

        if not info:
            return f"Stock data not found for {symbol}"

        price = info.get("currentPrice") or info.get("regularMarketPrice")
        currency = info.get("currency", "USD")
        name = info.get("longName", symbol.upper())

        return f"{name} ({symbol.upper()}): {price} {currency}"
    except Exception as e:
        return f"Error fetching stock price: {str(e)}"

# -------------------
# ChatManager
# -------------------

class ChatManager:
    def __init__(self):
        self._init_llm()
        self._init_graph()

    def _init_llm(self):
        """Initialize LLM and tools safely."""
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0,
            streaming=True
        )

        tools = [calculator, get_stock_price]

        # DuckDuckGo OPTIONAL (will not crash deploy)
        self.search_tool = None
        if DuckDuckGoSearchRun is not None:
            try:
                self.search_tool = DuckDuckGoSearchRun()
                tools.insert(0, self.search_tool)
            except Exception as e:
                print("DuckDuckGo disabled:", e)

        self.tools = tools
        self.llm_with_tools = self.llm.bind_tools(self.tools)

    def _init_graph(self):
        """Build LangGraph workflow."""
        workflow = StateGraph(ChatState)

        def call_model(state: ChatState):
            response = self.llm_with_tools.invoke(state["messages"])
            return {"messages": [response]}

        tool_node = ToolNode(self.tools)

        workflow.add_node("agent", call_model)
        workflow.add_node("tools", tool_node)

        workflow.add_edge(START, "agent")
        workflow.add_conditional_edges("agent", tools_condition)
        workflow.add_edge("tools", "agent")

        self.graph = workflow.compile()

    # -------------------
    # Firebase wrappers
    # -------------------

    def create_user(self, user_id, email):
        create_user_if_not_exists(user_id, email)

    def new_chat(self, user_id):
        return create_new_chat(user_id)

    def add_message(self, user_id, chat_id, role, content):
        save_message(user_id, chat_id, role, content)

    def list_chats(self, user_id):
        return fetch_user_chats(user_id)

    def get_messages(self, user_id, chat_id):
        raw_msgs = fetch_chat_messages(user_id, chat_id)
        messages = []
        for m in raw_msgs:
            if m["role"] == "user":
                messages.append(HumanMessage(content=m["content"]))
            elif m["role"] == "assistant":
                messages.append(AIMessage(content=m["content"]))
        return messages

# -------------------
# Singleton
# -------------------

manager = ChatManager()
chatbot = manager.graph
