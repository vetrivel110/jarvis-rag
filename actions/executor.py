"""
Legacy desktop utilities for trusted local callers only.
Not connected to the RAG pipeline; action names do not sandbox file paths or apps.
"""
import os, subprocess, webbrowser
from utils.logger import get_logger

logger = get_logger("Actions")
ALLOWED_ACTIONS = {"open_browser","search_web","open_app","create_file","read_file","list_files","get_time"}

def execute_action(action: str, parameters: dict) -> str:
    if action not in ALLOWED_ACTIONS:
        logger.warning(f"Blocked action: {action}")
        return f"Action '{action}' is not allowed."
    try:
        if action == "open_browser":
            url = parameters.get("url", "https://google.com")
            webbrowser.open(url)
            return f"Opened browser: {url}"
        elif action == "search_web":
            query = parameters.get("query", "")
            webbrowser.open(f"https://www.google.com/search?q={query.replace(' ', '+')}")
            return f"Searched for: {query}"
        elif action == "open_app":
            app = parameters.get("app_name", "")
            os.startfile(app) if os.name == "nt" else subprocess.Popen([app])
            return f"Opened: {app}"
        elif action == "create_file":
            path = parameters.get("path", "output.txt")
            with open(path, "w") as f:
                f.write(parameters.get("content", ""))
            return f"Created file: {path}"
        elif action == "read_file":
            path = parameters.get("path", "")
            if not os.path.exists(path):
                return f"File not found: {path}"
            with open(path) as f:
                return f.read()[:2000]
        elif action == "list_files":
            return "\n".join(os.listdir(parameters.get("path", ".")))
        elif action == "get_time":
            from datetime import datetime
            return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    except Exception as e:
        logger.error(f"Action '{action}' failed: {e}")
        return f"Action failed: {e}"
    return "Unknown error."
