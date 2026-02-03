import os
import requests
import yfinance as yf
from typing import TypedDict, Annotated, List, Optional
from datetime import datetime
from dotenv import load_dotenv

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_openai import ChatOpenAI
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

# Import clean Firebase integration
from firebase_init import db, create_user_if_not_exists, create_new_chat, save_message, fetch_user_chats, fetch_chat_messages

# -------------------
# Configuration
# -------------------
load_dotenv()

class ChatState(TypedDict):
    """Simple state for LangGraph, holding message history."""
    messages: Annotated[List[BaseMessage], add_messages]

# -------------------
# 1. Specialized Tools
# -------------------

@tool
def calculator(first_num: float, second_num: float, operation: str) -> str:
    """
    Perform a basic arithmetic operation.
    Supported operations: add, sub, mul, div
    """
    try:
        if operation == "add":
            result = first_num + second_num
        elif operation == "sub":
            result = first_num - second_num
        elif operation == "mul":
            result = first_num * second_num
        elif operation == "div":
            if second_num == 0:
                return "Error: Division by zero is not allowed"
            result = first_num / second_num
        else:
            return f"Error: Unsupported operation '{operation}'"

        return f"Result: {first_num} {operation} {second_num} = {result:.4f}"
    except Exception as e:
        return f"Error in calculation: {str(e)}"

@tool
def get_stock_price(symbol: str) -> str:
    """
    Fetch the latest stock price, currency, and company name for a given ticker symbol.
    """
    try:
        ticker = yf.Ticker(symbol.upper())
        info = ticker.info
        
        if not info or ('regularMarketPrice' not in info and 'currentPrice' not in info):
            hist = ticker.history(period="1d")
            if hist.empty:
                return f"Error: Stock data not found for symbol '{symbol.upper()}'."
            price = hist['Close'].iloc[-1]
            currency = info.get('currency', 'USD')
            name = info.get('longName', symbol.upper())
        else:
            price = info.get('currentPrice') or info.get('regularMarketPrice')
            currency = info.get('currency', 'USD')
            name = info.get('longName', symbol.upper())

        return f"The current stock price of {name} ({symbol.upper()}) is {price:.2f} {currency}."
    except Exception as e:
        return f"Error fetching stock price for '{symbol}': {str(e)}"

# -------------------
# 2. ChatManager Class
# -------------------

class ChatManager:
    def __init__(self):
        self._init_llm()
        self._init_graph()

    def _init_llm(self):
        """Initialize LLM with tools."""
        self.llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0,
            streaming=True
        )
        self.search_tool = DuckDuckGoSearchRun()
        self.tools = [self.search_tool, calculator, get_stock_price]
        self.llm_with_tools = self.llm.bind_tools(self.tools)

    def _init_graph(self):
        """Build the LangGraph conversation orchestration."""
        workflow = StateGraph(ChatState)

        def call_model(state: ChatState):
            return {"messages": [self.llm_with_tools.invoke(state["messages"])]}

        tool_node = ToolNode(self.tools)

        workflow.add_node("agent", call_model)
        workflow.add_node("tools", tool_node)

        workflow.add_edge(START, "agent")
        workflow.add_conditional_edges("agent", tools_condition)
        workflow.add_edge("tools", "agent")

        self.graph = workflow.compile()

    # Wrap Firestore functions for ChatManager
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
        formatted = []
        for m in raw_msgs:
            if m["role"] == "user":
                formatted.append(HumanMessage(content=m["content"]))
            elif m["role"] == "assistant":
                formatted.append(AIMessage(content=m["content"]))
        return formatted

# Initialize singleton
manager = ChatManager()
chatbot = manager.graph
