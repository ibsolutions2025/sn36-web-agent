"""
Configuration for websites, models, and constants.
"""
from typing import Dict

# Website port mapping
WEBSITE_CONFIG: Dict[str, int] = {
    "autocinema": 8000,
    "autobooks": 8001,
    "autozone": 8002,
    "autodining": 8003,
    "autocrm": 8004,
    "automail": 8005,
    "autodelivery": 8006,
    "autolodge": 8007,
    "autoconnect": 8008,
    "autowork": 8009,
    "autocalendar": 8010,
    "autolist": 8011,
    "autodrive": 8012,
    "autohealth": 8013,
    "autostats": 8014,
    "autodiscord": 8015,
}

# LLM Configuration
DEFAULT_MODEL = "gpt-4o-mini"
LLM_TEMPERATURE = 0.1  # Low temperature for deterministic behavior
LLM_MAX_TOKENS = 4096

# API Configuration
OPENAI_API_KEY = None  # Loaded from env
OPENAI_BASE_URL = None  # Loaded from env

# Agent Configuration
MAX_RETRIES = 3
RETRY_DELAY = 1  # seconds
REQUEST_TIMEOUT = 30  # seconds

# Timeout for task completion
TASK_TIMEOUT = 180  # seconds

# HTML Processing
MAX_HTML_SIZE = 500000  # bytes
HTML_PRUNE_ELEMENTS = {"script", "style", "meta", "noscript", "svg"}
PRESERVE_ATTRS = {
    "id",
    "class",
    "name",
    "type",
    "value",
    "placeholder",
    "aria-label",
    "data-testid",
    "data-qa",
    "href",
    "src",
    "alt",
    "title",
    "disabled",
    "readonly",
    "required",
    "selected",
    "checked",
    "rows",
    "cols",
    "maxlength",
    "minlength",
}

# Scoring weights
SCORE_WEIGHTS = {
    "task_completion": 0.70,
    "speed": 0.10,
    "cost": 0.20,
}

# Common task patterns for shortcut detection
TASK_PATTERNS = {
    "login": r"(log\s*in|sign\s*in|authenticate|enter\s*credentials)",
    "register": r"(sign\s*up|register|create\s*account|new\s*account)",
    "search": r"(search\s+for|find|look\s+for|query)",
    "navigate": r"(navigate\s+to|go\s+to|visit|open)",
    "create": r"(create|add|new|make)",
    "delete": r"(delete|remove|clear)",
    "edit": r"(edit|change|modify|update)",
    "submit": r"(submit|save|send|post)",
    "filter": r"(filter|sort|order)",
    "pagination": r"(next|previous|page)",
}

# Credential field patterns
CREDENTIAL_PATTERNS = {
    "username": r"(username|user|email|login)",
    "password": r"(password|pwd|pass)",
    "email": r"(email|e-mail|mail)",
}
