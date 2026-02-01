# 👔 Talk Bot AI

**Talk Bot AI** is a production-ready, intelligent chatbot platform built with **Streamlit**, **LangGraph**, and **OpenAI**. It features a robust authentication system, real-time tool integration, and full conversation persistence.

---

## 🌟 Key Features

### 🔐 Secure Authentication
- **Firebase Auth**: Secure email/password login and sign-up.
- **Session Persistence**: Stay logged in across browser refreshes thanks to a smart cookie-based session strategy.
- **User Isolation**: Every user has their own secure workspace and chat history.

### 🤖 Intelligent Conversational Agent
- **LangGraph Orchestration**: Advanced state-management for complex, multi-turn conversations.
- **Tool Integration**:
  - **📈 Real-time Stocks**: Fetch current stock prices (AAPL, TSLA, etc.) via `yfinance`.
  - **🧮 Calculator**: Precise arithmetic operations.
  - **🔍 Web Search**: Live searching via DuckDuckGo.
- **Streaming Responses**: Smooth, real-time message delivery.

### 📚 Conversation Management
- **Persistent History**: Conversations are saved in a local SQLite database and accessible from the sidebar.
- **New/Delete Chats**: Easily start new threads or permanently delete old ones with a safe confirmation flow.
- **Dynamic Titles**: Chat names are automatically generated based on the user's first message.

---

## 🛠️ Technology Stack

- **Frontend**: Streamlit
- **Agent Framework**: LangGraph + LangChain
- **LLM**: OpenAI GPT-4o-mini
- **Authentication**: Firebase Auth
- **Database**: SQLite (Checkpoints & Thread History)
- **Persistence**: `extra-streamlit-components` (Browser Cookies)

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.9+
- An [OpenAI API Key](https://platform.openai.com/)
- A [Firebase Project](https://console.firebase.google.com/) with Authentication (Email/Password) enabled.

### 2. Installation
Clone the repository and install dependencies:
```bash
# Create a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install requirements
pip install -r requirements.txt
```

### 3. Configuration
Create a `.env` file in the root directory and fill in your credentials:
```env
# OpenAI Environment
OPENAI_API_KEY=your_openai_api_key

# Firebase Configuration
FIREBASE_API_KEY=your_api_key
FIREBASE_AUTH_DOMAIN=your_project.firebaseapp.com
FIREBASE_PROJECT_ID=your_project_id
FIREBASE_SENDER_ID=your_sender_id
FIREBASE_APP_ID=your_app_id
```

### 4. Run the App
```bash
streamlit run chatbot_frontend.py
```

---

## 📂 Project Structure

- `chatbot_frontend.py`: The Main UI and application routing.
- `chatbot_backend.py`: LangGraph logic, `ChatManager`, and custom tool definitions.
- `auth_helper.py`: Firebase Authentication wrappers.
- `requirements.txt`: Project dependencies.
- `chatbot.db`: Local database for conversation persistence (created on first run).

---

## 🛡️ License
This project is licensed under the MIT License.
