"""
Authentication & Access Control
Each team has isolated documents — no cross-team data access
"""

import streamlit as st
import hashlib
import json
import os
from datetime import datetime

# ── Default teams (add more in .env or Streamlit secrets) ────────────────────
DEFAULT_TEAMS = {
    "admin": {
        "password": "admin123",
        "role": "admin",
        "display_name": "Administrator",
        "color": "#FF9900"
    },
    "engineering": {
        "password": "eng123",
        "role": "user",
        "display_name": "Engineering Team",
        "color": "#3b82f6"
    },
    "marketing": {
        "password": "mkt123",
        "role": "user",
        "display_name": "Marketing Team",
        "color": "#22c55e"
    },
    "hr": {
        "password": "hr123",
        "role": "user",
        "display_name": "HR Team",
        "color": "#a855f7"
    },
    "finance": {
        "password": "fin123",
        "role": "user",
        "display_name": "Finance Team",
        "color": "#f59e0b"
    }
}

AUDIT_LOG_PATH = "./audit_log.json"


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def get_teams() -> dict:
    """Get all teams — can be extended to load from DB"""
    try:
        if hasattr(st, 'secrets') and "TEAMS" in st.secrets:
            return json.loads(st.secrets["TEAMS"])
    except Exception:
        pass
    return DEFAULT_TEAMS


def authenticate(username: str, password: str) -> dict:
    """Authenticate a user and return their profile"""
    teams = get_teams()
    username = username.lower().strip()
    if username in teams:
        team = teams[username]
        if password == team["password"]:
            return {
                "username": username,
                "role": team["role"],
                "display_name": team["display_name"],
                "color": team["color"],
                "authenticated": True
            }
    return {"authenticated": False}


def get_current_user() -> dict:
    """Get currently logged in user from session"""
    return st.session_state.get("user", {"authenticated": False})


def require_auth():
    """Redirect to login if not authenticated"""
    user = get_current_user()
    if not user.get("authenticated"):
        st.session_state["redirect_after_login"] = True
        st.rerun()
    return user


def is_admin() -> bool:
    user = get_current_user()
    return user.get("role") == "admin"


def logout():
    st.session_state["user"] = {"authenticated": False}
    st.session_state["messages"] = []


# ── Audit logging ─────────────────────────────────────────────────────────────

def log_event(event_type: str, username: str, details: str = ""):
    """Log user actions for audit trail"""
    try:
        logs = []
        if os.path.exists(AUDIT_LOG_PATH):
            with open(AUDIT_LOG_PATH, "r") as f:
                logs = json.load(f)

        logs.append({
            "timestamp": datetime.now().isoformat(),
            "event": event_type,
            "user": username,
            "details": details
        })

        # Keep last 500 events
        logs = logs[-500:]
        with open(AUDIT_LOG_PATH, "w") as f:
            json.dump(logs, f, indent=2)
    except Exception:
        pass


def get_audit_log(limit: int = 50) -> list:
    """Get recent audit log entries"""
    try:
        if os.path.exists(AUDIT_LOG_PATH):
            with open(AUDIT_LOG_PATH, "r") as f:
                logs = json.load(f)
            return list(reversed(logs[-limit:]))
    except Exception:
        pass
    return []
