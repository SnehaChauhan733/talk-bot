import firebase_admin
from firebase_admin import credentials, firestore
import streamlit as st
import json
import os
import ast

# ---------------------------
# Firebase Initialization
# ---------------------------

if not firebase_admin._apps:

# ✅ OPTION 1: Streamlit Cloud (secrets.toml)
    if "FIREBASE_SERVICE_ACCOUNT" in st.secrets:
        secret_value = st.secrets["FIREBASE_SERVICE_ACCOUNT"]
        
        # Streamlit secrets can be either a dictionary (if parsed from TOML) or a string
        if isinstance(secret_value, dict):
            # If it's already a dict (parsed from secrets.toml table)
            service_account_info = dict(secret_value)
        else:
            # If it's a string, handle various formatting pitfalls (JSON vs Python dict, escaped vs literal newlines)
            try:
                # 1. Try standard JSON (strict=False allows literal newlines in strings)
                service_account_info = json.loads(secret_value, strict=False)
            except (json.JSONDecodeError, TypeError):
                try:
                    # 2. Try as a Python dictionary string (handles single quotes)
                    # We strip to remove any leading/trailing whitespace
                    service_account_info = ast.literal_eval(secret_value.strip())
                except (SyntaxError, ValueError, TypeError):
                    # 3. Handle Python dict with literal newlines inside strings
                    try:
                        cleaned = secret_value.replace('\n', '\\n').replace('\r', '')
                        service_account_info = ast.literal_eval(cleaned.strip())
                    except (SyntaxError, ValueError, TypeError):
                        # 4. Final attempt: literal replacement for mangled JSON
                        cleaned = secret_value.replace('\n', '\\n').replace('\r', '')
                        service_account_info = json.loads(cleaned, strict=False)

        # 🔧 CRITICAL: Firebase SDK requires actual newline characters (\n) in the private_key.
        # This fix is required for both local JSON files and Streamlit Cloud secrets.
        if "private_key" in service_account_info:
            # Ensure literal "\\n" strings are converted to real newlines.
            service_account_info["private_key"] = service_account_info["private_key"].replace("\\n", "\n")
        
        cred = credentials.Certificate(service_account_info)
        firebase_admin.initialize_app(cred)

    # ✅ OPTION 2: Local development (firebase_key.json)
    elif os.path.exists("firebase_key.json"):
        # We read it manually to apply the same private_key fix for consistency
        with open("firebase_key.json") as f:
            service_account_info = json.load(f)
        
        if "private_key" in service_account_info:
            service_account_info["private_key"] = service_account_info["private_key"].replace("\\n", "\n")
            
        cred = credentials.Certificate(service_account_info)
        firebase_admin.initialize_app(cred)


# Firestore client
db = firestore.client()

# ---------------------------
# Core Firestore Functions
# ---------------------------

def create_user_if_not_exists(user_id, email):
    user_ref = db.collection("users").document(user_id)
    doc = user_ref.get()
    if not doc.exists:
        user_ref.set({
            "email": email,
            "createdAt": firestore.SERVER_TIMESTAMP
        })


def create_new_chat(user_id):
    chat_ref = (
        db.collection("users")
        .document(user_id)
        .collection("chats")
        .document()
    )
    chat_ref.set({
        "title": "New Chat",
        "createdAt": firestore.SERVER_TIMESTAMP
    })
    return chat_ref.id


def save_message(user_id, chat_id, role, content):
    chat_ref = (
        db.collection("users")
        .document(user_id)
        .collection("chats")
        .document(chat_id)
    )

    chat_doc = chat_ref.get()
    if chat_doc.exists and chat_doc.to_dict().get("title") == "New Chat":
        title = content[:30] + ("..." if len(content) > 30 else "")
        chat_ref.update({"title": title})

    message_ref = chat_ref.collection("messages").document()
    message_ref.set({
        "role": role,
        "content": content,
        "timestamp": firestore.SERVER_TIMESTAMP
    })


def fetch_user_chats(user_id):
    chats_ref = (
        db.collection("users")
        .document(user_id)
        .collection("chats")
        .order_by("createdAt", direction=firestore.Query.DESCENDING)
    )
    return [{"id": d.id, **d.to_dict()} for d in chats_ref.stream()]


def fetch_chat_messages(user_id, chat_id):
    messages_ref = (
        db.collection("users")
        .document(user_id)
        .collection("chats")
        .document(chat_id)
        .collection("messages")
        .order_by("timestamp")
    )
    return [d.to_dict() for d in messages_ref.stream()]
