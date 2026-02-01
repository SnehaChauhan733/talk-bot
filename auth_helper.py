import os
import pyrebase
from dotenv import load_dotenv

load_dotenv()

# Firebase configuration from environment variables
firebase_config = {
    "apiKey": os.getenv("FIREBASE_API_KEY"),
    "authDomain": os.getenv("FIREBASE_AUTH_DOMAIN"),
    "projectId": os.getenv("FIREBASE_PROJECT_ID"),
    "storageBucket": f"{os.getenv('FIREBASE_PROJECT_ID')}.appspot.com",
    "messagingSenderId": os.getenv("FIREBASE_SENDER_ID", ""),
    "appId": os.getenv("FIREBASE_APP_ID", ""),
    "databaseURL": "" # Not using Realtime DB
}

# Initialize Firebase
firebase = pyrebase.initialize_app(firebase_config)
auth = firebase.auth()

def sign_up(email, password):
    """Register a new user with Firebase."""
    try:
        user = auth.create_user_with_email_and_password(email, password)
        return {"success": True, "user": user}
    except Exception as e:
        error_msg = str(e)
        if "EMAIL_EXISTS" in error_msg:
            return {"success": False, "error": "This email is already registered."}
        elif "WEAK_PASSWORD" in error_msg:
            return {"success": False, "error": "Password should be at least 6 characters."}
        else:
            return {"success": False, "error": f"Signup failed: {str(e)}"}

def sign_in(email, password):
    """Authenticate a user with Firebase."""
    try:
        user = auth.sign_in_with_email_and_password(email, password)
        return {"success": True, "user": user}
    except Exception as e:
        error_msg = str(e)
        if "INVALID_LOGIN_CREDENTIALS" in error_msg or "EMAIL_NOT_FOUND" in error_msg or "INVALID_PASSWORD" in error_msg:
            return {"success": False, "error": "Invalid email or password."}
        else:
            return {"success": False, "error": f"Login failed: {str(e)}"}

def reset_password(email):
    """Send a password reset email."""
    try:
        auth.send_password_reset_email(email)
        return {"success": True}
    except Exception as e:
        return {"success": False, "error": f"Error: {str(e)}"}

def sign_in_with_google():
    """
    Placeholder for Google Authentication.
    In a production Streamlit app, this usually requires a specific OAuth2 flow.
    For this implementation, we assume the frontend handles the token exchange 
    or we provide a simulation if pyrebase supports the provider flow.
    """
    try:
        # Pyrebase4 doesn't support the full browser-based Google OAuth flow easily 
        # without additional frontend integration. 
        # Typically, you'd use a library like streamlit-google-oauth or similar.
        # For now, we'll document that this is a placeholder or requires a token.
        return {"success": False, "error": "Google Auth requires additional configuration for Streamlit."}
    except Exception as e:
        return {"success": False, "error": str(e)}
