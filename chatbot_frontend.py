import streamlit as st
import uuid
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from chatbot_backend import manager
from auth_helper import sign_up, sign_in, reset_password
import extra_streamlit_components as stx
import json
import time

# Firebase integration via backend
from firebase_init import db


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
    # Give the cookie manager a heartbeat to initialize (Crucial for Streamlit)
    time.sleep(0.1) 
    try:
        user_data_str = cookie_manager.get("talk_bot_user")
        
        if user_data_str and user_data_str != "undefined":
            user_data = json.loads(user_data_str)
            st.session_state["authenticated"] = True
            st.session_state["user_id"] = user_data.get("user_id")
            st.session_state["user_email"] = user_data.get("user_email")
            st.session_state["user_display_name"] = user_data.get("user_display_name")
            st.session_state["show_auth"] = False
            st.rerun()
    except Exception:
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
        full_name = None
        if choice == "Sign Up":
            full_name = st.text_input("Full Name (e.g. Sneha Chauhan)", key="auth_name_input")
        
        email = st.text_input("Email Address", key="auth_email_input")
        password = st.text_input("Password", type="password", key="auth_password_input") if choice != "Forgot Password?" else None
        
        col1, col2 = st.columns(2)
        
        with col1:
            if choice == "Login":
                if st.button("Log In", use_container_width=True, type="primary", key="auth_login_btn"):
                    st.session_state["auth_error"] = None
                    res = sign_in(email, password)
                    if res["success"]:
                        st.session_state["authenticated"] = True
                        st.session_state["user_id"] = res["user"]["localId"]
                        st.session_state["user_email"] = email
                        
                        # Load profile from Firestore
                        doc = db.collection("users").document(st.session_state["user_id"]).get()
                        profile = doc.to_dict() if doc.exists else {}
                        st.session_state["user_display_name"] = profile.get("display_name", get_display_name(email))
                        
                        user_data = {
                            "user_id": st.session_state["user_id"],
                            "user_email": st.session_state["user_email"],
                            "user_display_name": st.session_state["user_display_name"]
                        }
                        cookie_manager.set("talk_bot_user", json.dumps(user_data))
                        st.session_state["show_auth"] = False
                        st.rerun()
                    else:
                        st.session_state["auth_error"] = res["error"]
                        st.rerun()
            
            elif choice == "Sign Up":
                if st.button("Create Account", use_container_width=True, type="primary", key="auth_signup_btn"):
                    st.session_state["auth_error"] = None
                    res = sign_up(email, password)
                    if res["success"]:
                        st.session_state["authenticated"] = True
                        st.session_state["user_id"] = res["user"]["localId"]
                        st.session_state["user_email"] = email
                        st.session_state["user_display_name"] = full_name if full_name else get_display_name(email)
                        
                        # Save profile to Firestore
                        manager.create_user(st.session_state["user_id"], email)
                        
                        user_data = {
                            "user_id": st.session_state["user_id"],
                            "user_email": st.session_state["user_email"],
                            "user_display_name": st.session_state["user_display_name"]
                        }
                        cookie_manager.set("talk_bot_user", json.dumps(user_data))
                        st.session_state["show_auth"] = False
                        st.rerun()
                    else:
                        st.session_state["auth_error"] = res["error"]
                        st.rerun()
            
            elif choice == "Forgot Password?":
                if st.button("Send Reset Link", use_container_width=True, type="primary", key="auth_reset_btn"):
                    res = reset_password(email)
                    if res["success"]:
                        st.success("Password reset email sent!")
                    else:
                        st.error(res["error"])
        
        with col2:
            pass # Reserved for future auth methods

def main_chat_page():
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
            st.info("Log in to save and see your chat history.")
        else:
            # Load threads from Firestore
            threads = manager.list_chats(user_id)
            
            if not threads:
                st.info("No previous chats found.")
            else:
                for chat in threads:
                    col1, col2 = st.columns([0.85, 0.15])
                    is_active = chat["id"] == st.session_state["thread_id"]
                    
                    with col1:
                        if st.button(
                            f"💬 {chat.get('title', 'New Chat')}", 
                            key=f"thread_{chat['id']}", 
                            use_container_width=True,
                            type="secondary" if not is_active else "primary"
                        ):
                            st.session_state["thread_id"] = chat["id"]
                            st.session_state["message_history"] = [
                                {"role": "user" if isinstance(m, HumanMessage) else "assistant", "content": m.content}
                                for m in manager.get_messages(user_id, chat["id"])
                            ]
                            st.rerun()
                    
                    with col2:
                        if st.button("🗑️", key=f"delete_btn_{chat['id']}", help="Delete Conversation"):
                            st.session_state["confirm_delete"] = chat["id"]

                if "confirm_delete" in st.session_state and st.session_state["confirm_delete"]:
                    target_id = st.session_state["confirm_delete"]
                    st.warning(f"Delete this conversation?")
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("OK ✅", key="confirm_ok", use_container_width=True):
                            # Delete Firestore document and subcollections
                            chat_ref = db.collection("users").document(user_id).collection("chats").document(target_id)
                            # Delete messages subcollection
                            msgs = chat_ref.collection("messages").stream()
                            for m in msgs:
                                m.reference.delete()
                            chat_ref.delete()
                            
                            if st.session_state["thread_id"] == target_id:
                                st.session_state["thread_id"] = str(uuid.uuid4())
                                st.session_state["message_history"] = []
                            st.session_state["confirm_delete"] = None
                            st.rerun()
                    with c2:
                        if st.button("Cancel ❌", key="confirm_cancel", use_container_width=True):
                            st.session_state["confirm_delete"] = None
                            st.rerun()

        # --- 3. BOTTOM SECTION: User Profile (ChatGPT Style) ---
        # Fixed-ish at bottom using vertical space strategy
        st.write("") # Spacer
        st.write("") 
        
        st.divider() 
        if st.session_state["authenticated"]:
            st.markdown(f"👤 **{st.session_state['user_display_name']}**")
            if st.button("Logout", use_container_width=True, type="secondary", key="logout_btn_sidebar"):
                st.session_state["authenticated"] = False
                st.session_state["user_id"] = "guest"
                st.session_state["user_display_name"] = "Guest"
                st.session_state["message_history"] = []
                cookies = cookie_manager.get_all()

                if cookies and "talk_bot_user" in cookies:
                    cookie_manager.delete("talk_bot_user")

                st.rerun()
        else:
            st.markdown("👤 **Guest User**")
            if st.button("Login / Sign Up", use_container_width=True, type="primary", key="login_btn_sidebar"):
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
            # Create a new chat document in Firestore if this is the first message
            if not st.session_state["message_history"]:
                new_chat_id = manager.new_chat(user_id)
                st.session_state["thread_id"] = new_chat_id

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
                # 0. Fetch history for conversational memory
                history = manager.get_messages(user_id, st.session_state["thread_id"])
                
                # Thread isolation logic
                # Namespacing thread_id with user_id
                namespaced_thread = f"{user_id}_{st.session_state['thread_id']}"
                config = {"configurable": {"thread_id": namespaced_thread}}
                
                # Pass full history + current message to LangGraph
                input_data = {"messages": history + [HumanMessage(content=user_input)]}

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
                    # Manually save to Firestore
                    manager.add_message(user_id, st.session_state["thread_id"], "user", user_input)
                    manager.add_message(user_id, st.session_state["thread_id"], "assistant", full_response_text)
                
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

