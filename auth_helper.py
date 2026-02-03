import os
import requests
from dotenv import load_dotenv

load_dotenv()

# Firebase API Key is required for REST API calls
API_KEY = os.getenv("FIREBASE_API_KEY")

def sign_up(email, password):
    """Register a new user via Firebase Auth REST API."""
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:signUp?key={API_KEY}"
    payload = {
        "email": email,
        "password": password,
        "returnSecureToken": True
    }
    response = requests.post(url, json=payload)
    data = response.json()
    
    if response.status_code == 200:
        return {"success": True, "user": {"localId": data["localId"]}}
    else:
        error_msg = data.get("error", {}).get("message", "Signup failed")
        clean_error = error_msg.replace("_", " ").capitalize()
        return {"success": False, "error": clean_error}

def sign_in(email, password):
    """Authenticate a user via Firebase Auth REST API."""
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={API_KEY}"
    payload = {
        "email": email,
        "password": password,
        "returnSecureToken": True
    }
    response = requests.post(url, json=payload)
    data = response.json()
    
    if response.status_code == 200:
        return {"success": True, "user": {"localId": data["localId"]}}
    else:
        error_msg = data.get("error", {}).get("message", "Login failed")
        clean_error = "Invalid email or password" if error_msg in ["INVALID_PASSWORD", "EMAIL_NOT_FOUND", "INVALID_LOGIN_CREDENTIALS"] else error_msg.replace("_", " ").capitalize()
        return {"success": False, "error": clean_error}

def reset_password(email):
    """Send a password reset email via Firebase Auth REST API."""
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:sendOobCode?key={API_KEY}"
    payload = {
        "requestType": "PASSWORD_RESET",
        "email": email
    }
    response = requests.post(url, json=payload)
    if response.status_code == 200:
        return {"success": True}
    else:
        error_msg = response.json().get("error", {}).get("message", "Reset failed")
        return {"success": False, "error": error_msg.replace("_", " ").capitalize()}

def sign_in_with_google():
    """Placeholder for Google Auth."""
    return {"success": False, "error": "Google Auth is not configured for this environment."}
