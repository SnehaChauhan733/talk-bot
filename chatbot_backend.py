# chatbot_backend.py

import os
import sqlite3
import requests
import yfinance as yf
from typing import TypedDict, Annotated, List, Optional
from dotenv import load_dotenv

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_openai import ChatOpenAI
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.tools import tool
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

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
    Example symbols: 'AAPL', 'GOOGL', 'TSLA', 'MSFT', 'AMZN'
    """
    try:
        ticker = yf.Ticker(symbol.upper())
        # Use fast_info or info (fast_info is safer for some attributes)
        info = ticker.info
        
        # Check if we got valid data
        if not info or 'regularMarketPrice' not in info and 'currentPrice' not in info:
            # Fallback check
            hist = ticker.history(period="1d")
            if hist.empty:
                return f"Error: Stock data not found for symbol '{symbol.upper()}'. Please ensure it is a valid ticker."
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
    def __init__(self, db_path: str = "chatbot.db"):
        self.db_path = db_path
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

        # Define nodes
        def call_model(state: ChatState):
            return {"messages": [self.llm_with_tools.invoke(state["messages"])]}

        tool_node = ToolNode(self.tools)

        workflow.add_node("agent", call_model)
        workflow.add_node("tools", tool_node)

        # Set entry point
        workflow.add_edge(START, "agent")

        # Conditional edges for tool calling
        workflow.add_conditional_edges("agent", tools_condition)

        # Add loop back to agent after tool execution
        workflow.add_edge("tools", "agent")

        # Persistence
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.checkpointer = SqliteSaver(self.conn)
        self.graph = workflow.compile(checkpointer=self.checkpointer)

    def get_session_history(self, thread_id: str, user_id: str) -> List[BaseMessage]:
        """Retrieve full message history for a specific thread, scoped to a user."""
        try:
            # Ensure thread_id is correctly namespaced if not already
            namespaced_thread = f"{user_id}_{thread_id}" if not thread_id.startswith(f"{user_id}_") else thread_id
            state = self.graph.get_state({"configurable": {"thread_id": namespaced_thread}})
            return state.values.get("messages", [])
        except Exception:
            return []

    def list_all_threads(self, user_id: str) -> List[dict]:
        """
        Retrieves valid thread IDs for a specific user.
        Threads are expected to be prefixed with '{user_id}_'.
        """
        threads = []
        try:
            cursor = self.conn.cursor()
            # Find threads that start with the user_id prefix
            # Note: Underscore is a wildcard in SQL LIKE, so we escape it
            query = "SELECT DISTINCT thread_id FROM checkpoints WHERE thread_id LIKE ? ESCAPE '\\' ORDER BY thread_id DESC"
            cursor.execute(query, (f"{user_id}\\_%",))
            thread_ids = [row[0] for row in cursor.fetchall()]

            for tid in thread_ids:
                msgs = self.get_session_history(tid, user_id)
                if msgs:
                    # Strip user_id prefix for the UI internal ID
                    display_id = tid.replace(f"{user_id}_", "", 1)
                    
                    # Find first human message for the title
                    title = "New Chat"
                    for m in msgs:
                        if isinstance(m, HumanMessage):
                            title = m.content[:40] + ("..." if len(m.content) > 40 else "")
                            break
                    threads.append({"id": display_id, "title": title})
        except Exception as e:
            print(f"Error listing threads for user {user_id}: {e}")
        
        return threads

    def delete_thread(self, user_id: str, display_id: str) -> bool:
        """
        Permanently delete a conversation thread and its history.
        """
        try:
            # Reconstruct the namespaced thread_id
            namespaced_thread = f"{user_id}_{display_id}"
            cursor = self.conn.cursor()
            
            # Delete from all relevant LangGraph tables
            cursor.execute("DELETE FROM checkpoints WHERE thread_id = ?", (namespaced_thread,))
            cursor.execute("DELETE FROM checkpoint_blobs WHERE thread_id = ?", (namespaced_thread,))
            cursor.execute("DELETE FROM checkpoint_writes WHERE thread_id = ?", (namespaced_thread,))
            
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error deleting thread {display_id} for user {user_id}: {e}")
            return False

# Initialize singleton instance for the app
manager = ChatManager()
chatbot = manager.graph

