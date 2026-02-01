import streamlit as st
import uuid
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from chatbot_backend import manager
from auth_helper import sign_up, sign_in, reset_password
import extra_streamlit_components as stx
import json
import time

# =================================================================
# 1. Page Config & Custom Styling
# =================================================================
st.set_page_config(page_title="Talk Bot", page_icon="🤖", layout="wide")

# Custom CSS for better aesthetics
st.markdown("""
    <style>
    .stChatFloatingInputContainer {
        padding-bottom: 20px;
    }
    .stChatMessage {
        border-radius: 15px;
        margin-bottom: 10px;
    }
    .auth-container {
        max-width: 400px;
        margin: auto;
        padding: 20px;
        border: 1px solid #ddd;
        border-radius: 10px;
        background-color: #f9f9f9;
        box-shadow: 2px 2px 12px rgba(0,0,0,0.1);
    }
    </style>
""", unsafe_allow_html=True)

# =================================================================
# 2. Session Initialization
# =================================================================

if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

if "show_auth" not in st.session_state:
    st.session_state["show_auth"] = False

if "user_id" not in st.session_state:
    st.session_state["user_id"] = "guest"

if "user_email" not in st.session_state:
    st.session_state["user_email"] = None

if "user_display_name" not in st.session_state:
    st.session_state["user_display_name"] = "Guest"

if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = str(uuid.uuid4())

if "message_history" not in st.session_state:
    st.session_state["message_history"] = []

if "auth_error" not in st.session_state:
    st.session_state["auth_error"] = None

# =================================================================
# 2.5 Session Persistence (Cookies)
# =================================================================

# Initialize CookieManager with a static key for stability
cookie_manager = stx.CookieManager(key="talk_bot_cookie_mgr")

# Attempt to restore session from cookies on first load
if not st.session_state.get("authenticated"):
    try:
        user_data_str = cookie_manager.get("talk_bot_user")
        
        if user_data_str and user_data_str != "undefined":
            user_data = json.loads(user_data_str)
            st.session_state["authenticated"] = True
            st.session_state["user_id"] = user_data.get("user_id")
            st.session_state["user_email"] = user_data.get("user_email")
            st.session_state["user_display_name"] = user_data.get("user_display_name")
            st.session_state["show_auth"] = False
    except Exception as e:
        # Silently fail on cookie parse errors, but log to console if needed
        pass

# =================================================================
# 3. Helper Functions & UI
# =================================================================

def get_display_name(email, name=None):
    """
    Returns a clean, human-readable name. 
    If name is not provided, derives it from email.
    Example: sneha.chauhan@gmail.com -> Sneha Chauhan
    """
    if name:
        return name
    if not email:
        return "Guest"
    
    # Extract part before @
    local_part = email.split('@')[0]
    # Replace dots, underscores, hyphens with spaces
    display_name = local_part.replace('.', ' ').replace('_', ' ').replace('-', ' ')
    # Title case the result
    return display_name.title()

def login_page():
    st.title("Login to TalkBot AI")
    
    if st.button("← Back to Chat", key="auth_back_btn"):
        st.session_state["show_auth"] = False
        st.rerun()

    if st.session_state["auth_error"]:
        st.error(st.session_state["auth_error"])

    choice = st.radio(
        "Select Action", 
        ["Login", "Sign Up", "Forgot Password?"], 
        horizontal=True,
        key="auth_mode_selector"
    )
    
    # Reset error if mode switches
    if "last_choice" not in st.session_state or st.session_state["last_choice"] != choice:
        st.session_state["auth_error"] = None
        st.session_state["last_choice"] = choice

    with st.container():
        email = st.text_input("Email Address", key="auth_email_input")
        password = st.text_input("Password", type="password", key="auth_password_input") if choice != "Forgot Password?" else None
        
        col1, col2 = st.columns(2)
        
        with col1:
            if choice == "Login":
                if st.button("Log In", use_container_width=True, type="primary", key="auth_login_btn"):
                    st.session_state["auth_error"] = None  # Clear previous
                    res = sign_in(email, password)
                    if res["success"]:
                        st.session_state["authenticated"] = True
                        st.session_state["user_id"] = res["user"]["localId"]
                        st.session_state["user_email"] = email
                        st.session_state["user_display_name"] = get_display_name(email)
                        
                        # Set single consolidated cookie
                        user_data = {
                            "user_id": st.session_state["user_id"],
                            "user_email": st.session_state["user_email"],
                            "user_display_name": st.session_state["user_display_name"]
                        }
                        cookie_manager.set("talk_bot_user", json.dumps(user_data))
                        
                        st.session_state["show_auth"] = False
                        st.success("Login successful! Redirecting...")
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.session_state["auth_error"] = res["error"]
                        print(f"DEBUG: Auth Error -> {res['error']}")
                        st.rerun()
            
            elif choice == "Sign Up":
                if st.button("Create Account", use_container_width=True, type="primary", key="auth_signup_btn"):
                    st.session_state["auth_error"] = None
                    res = sign_up(email, password)
                    if res["success"]:
                        st.session_state["authenticated"] = True
                        st.session_state["user_id"] = res["user"]["localId"]
                        st.session_state["user_email"] = email
                        st.session_state["user_display_name"] = get_display_name(email)
                        
                        user_data = {
                            "user_id": st.session_state["user_id"],
                            "user_email": st.session_state["user_email"],
                            "user_display_name": st.session_state["user_display_name"]
                        }
                        cookie_manager.set("talk_bot_user", json.dumps(user_data))
                        
                        st.session_state["show_auth"] = False
                        st.success("Account created successfully! Redirecting...")
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.session_state["auth_error"] = res["error"]
                        print(f"DEBUG: Signup Error -> {res['error']}")
                        st.rerun()
                        
            elif choice == "Forgot Password?":
                if st.button("Send Reset Link", use_container_width=True, type="primary"):
                    res = reset_password(email)
                    if res["success"]:
                        st.success("Password reset email sent!")
                    else:
                        st.error(res["error"])
        
        with col2:
            if choice in ["Login", "Sign Up"]:
                from auth_helper import sign_in_with_google
                if st.button("Continue with Google", use_container_width=True):
                    res = sign_in_with_google()
                    if res["success"]:
                        # Implementation would handle successful Google login here
                        pass
                    else:
                        st.info("Google Auth: " + res["error"])

def main_chat_page():
    # Load session state shortcuts
    user_id = st.session_state["user_id"]

    # ================= Sidebar Layout (ChatGPT Style) =================
    with st.sidebar:
        # --- 1. TOP SECTION: Header & Actions ---
        st.title("🤖 Talk Bot Workspace")
        
        if st.button("➕ New Chat", use_container_width=True, type="primary"):
            st.session_state["thread_id"] = str(uuid.uuid4())
            st.session_state["message_history"] = []
            st.rerun()

        st.divider()
        
        # --- 2. MIDDLE SECTION: Conversations (Scrollable) ---
        st.subheader("📚 Conversations")
        
        if not st.session_state["authenticated"]:
            st.info("Login to see your chat history.")
        else:
            # Load threads from backend (filtered by user_id)
            threads = manager.list_all_threads(user_id)
            
            if not threads:
                st.info("No previous chats found.")
            else:
                for chat in threads:
                    col1, col2 = st.columns([0.85, 0.15])
                    is_active = chat["id"] == st.session_state["thread_id"]
                    
                    with col1:
                        if st.button(
                            f"💬 {chat['title']}", 
                            key=f"thread_{chat['id']}", 
                            use_container_width=True,
                            type="secondary" if not is_active else "primary"
                        ):
                            st.session_state["thread_id"] = chat["id"]
                            raw_messages = manager.get_session_history(chat["id"], user_id)
                            processed_history = []
                            for msg in raw_messages:
                                if isinstance(msg, HumanMessage):
                                    processed_history.append({"role": "user", "content": msg.content})
                                elif isinstance(msg, AIMessage) and msg.content:
                                    processed_history.append({"role": "assistant", "content": msg.content})
                            st.session_state["message_history"] = processed_history
                            st.rerun()
                    
                    with col2:
                        # Delete confirmation using a small button that toggles a state
                        if st.button("🗑️", key=f"delete_btn_{chat['id']}", help="Delete Conversation"):
                            st.session_state["confirm_delete"] = chat["id"]

                # Global confirmation dialog (if a thread is marked for deletion)
                if "confirm_delete" in st.session_state and st.session_state["confirm_delete"]:
                    target_id = st.session_state["confirm_delete"]
                    st.warning(f"Delete this conversation?")
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("OK ✅", key="confirm_ok", use_container_width=True):
                            if manager.delete_thread(user_id, target_id):
                                if st.session_state["thread_id"] == target_id:
                                    st.session_state["thread_id"] = str(uuid.uuid4())
                                    st.session_state["message_history"] = []
                                st.session_state["confirm_delete"] = None
                                st.rerun()
                    with c2:
                        if st.button("Cancel ❌", key="confirm_cancel", use_container_width=True):
                            st.session_state["confirm_delete"] = None
                            st.rerun()

        # --- 3. BOTTOM SECTION: User Context ---
        # Fixed at the bottom of the sidebar
        st.divider() 
        
        if st.session_state["authenticated"]:
            cols = st.columns([1, 4])
            with cols[0]:
                st.markdown("👤")
            with cols[1]:
                st.markdown(f"**{st.session_state['user_display_name']}**")
            
            if st.button("Logout", use_container_width=True, type="secondary"):
                st.session_state["authenticated"] = False
                st.session_state["user_id"] = "guest"
                st.session_state["user_email"] = None
                st.session_state["user_display_name"] = "Guest"
                st.session_state["message_history"] = []
                
                # Clear cookies
                cookie_manager.delete("talk_bot_user")
                
                st.rerun()
        else:
            cols = st.columns([1, 4])
            with cols[0]:
                st.markdown("👤")
            with cols[1]:
                st.markdown("**Guest**")
            
            if st.button("Login", use_container_width=True, type="primary"):
                st.session_state["show_auth"] = True
                st.rerun()

    # ================= Main UI =================
    st.title("💬 Talk Bot")
    st.caption("Your AI Assistant | Powered by LangGraph")

    # Display historical messages
    for message in st.session_state["message_history"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # User Input
    user_input = st.chat_input("Ask me anything...")

    if user_input:
        if not st.session_state["authenticated"]:
            st.warning("🔒 Please login to continue the chat")
            # Optionally preserve the input in session state to resubmit after login
            # But per requirements: "Do NOT process the message"
        else:
            # 1. Update UI with User Message
            st.session_state["message_history"].append({"role": "user", "content": user_input})
            with st.chat_message("user"):
                st.markdown(user_input)

        # 2. Generate and Stream Assistant Response
        with st.chat_message("assistant"):
            full_response_text = ""
            response_placeholder = st.empty()
            status_placeholder = st.empty()
            
            try:
                # Thread isolation logic
                # Namespacing thread_id with user_id
                namespaced_thread = f"{user_id}_{st.session_state['thread_id']}"
                config = {"configurable": {"thread_id": namespaced_thread}}
                input_data = {"messages": [HumanMessage(content=user_input)]}

                for chunk, metadata in manager.graph.stream(
                    input_data, 
                    config=config, 
                    stream_mode="messages"
                ):
                    if isinstance(chunk, ToolMessage):
                        tool_name = getattr(chunk, "name", "a tool")
                        status_placeholder.success(f"✅ Finished using {tool_name}")
                    
                    if isinstance(chunk, AIMessage):
                        if chunk.tool_calls:
                            for tool_call in chunk.tool_calls:
                                tool_name = tool_call.get("name")
                                status_placeholder.status(f"⚙️ Running `{tool_name}`...", expanded=False)
                        
                        if chunk.content:
                            full_response_text += chunk.content
                            response_placeholder.markdown(full_response_text + "▌")

                # Finalize
                response_placeholder.markdown(full_response_text)
                status_placeholder.empty()

                if full_response_text:
                    st.session_state["message_history"].append(
                        {"role": "assistant", "content": full_response_text}
                    )
                
                # Refresh sidebar for new titles
                if len(st.session_state["message_history"]) <= 2:
                    st.rerun()

            except Exception as e:
                st.error(f"⚠️ An error occurred: {str(e)}")

# =================================================================
# 4. Routing
# =================================================================

if st.session_state["show_auth"]:
    login_page()
else:
    main_chat_page()

