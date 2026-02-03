import requests
import streamlit as st

# ---------------------------
# Firebase Web API Key
# ---------------------------

# IMPORTANT: tumhari key ka naam FIREBASE_API_KEY hi hai
FIREBASE_API_KEY = st.secrets.get("FIREBASE_API_KEY")

if not FIREBASE_API_KEY:
    raise RuntimeError(
        "FIREBASE_API_KEY not found in Streamlit secrets. "
        "Please add it in Manage App → Settings → Secrets."
    )

BASE_URL = "https://identitytoolkit.googleapis.com/v1"


# ---------------------------
# Auth Functions
# ---------------------------

def sign_up(email, password):
    """Register a new user via Firebase Auth REST API."""
    url = f"{BASE_URL}/accounts:signUp?key={FIREBASE_API_KEY}"
    payload = {
        "email": email,
        "password": password,
        "returnSecureToken": True
    }

    response = requests.post(url, json=payload)
    data = response.json()

    if response.status_code == 200:
        return {
            "success": True,
            "user": {
                "localId": data.get("localId"),
                "email": data.get("email")
            }
        }
    else:
        error_msg = data.get("error", {}).get("message", "Signup failed")
        clean_error = error_msg.replace("_", " ").capitalize()
        return {"success": False, "error": clean_error}


def sign_in(email, password):
    """Authenticate a user via Firebase Auth REST API."""
    url = f"{BASE_URL}/accounts:signInWithPassword?key={FIREBASE_API_KEY}"
    payload = {
        "email": email,
        "password": password,
        "returnSecureToken": True
    }

    response = requests.post(url, json=payload)
    data = response.json()

    if response.status_code == 200:
        return {
            "success": True,
            "user": {
                "localId": data.get("localId"),
                "email": data.get("email")
            }
        }
    else:
        error_msg = data.get("error", {}).get("message", "Login failed")

        if error_msg in [
            "INVALID_PASSWORD",
            "EMAIL_NOT_FOUND",
            "INVALID_LOGIN_CREDENTIALS"
        ]:
            clean_error = "Invalid email or password"
        else:
            clean_error = error_msg.replace("_", " ").capitalize()

        return {"success": False, "error": clean_error}


def reset_password(email):
    """Send a password reset email via Firebase Auth REST API."""
    url = f"{BASE_URL}/accounts:sendOobCode?key={FIREBASE_API_KEY}"
    payload = {
        "requestType": "PASSWORD_RESET",
        "email": email
    }

    response = requests.post(url, json=payload)
    data = response.json()

    if response.status_code == 200:
        return {"success": True}
    else:
        error_msg = data.get("error", {}).get("message", "Reset failed")
        clean_error = error_msg.replace("_", " ").capitalize()
        return {"success": False, "error": clean_error}


def sign_in_with_google():
    """Placeholder for Google Auth."""
    return {
        "success": False,
        "error": "Google Auth not configured yet."
    }
