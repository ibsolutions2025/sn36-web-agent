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
DEFAULT_MODEL = "gpt-4o"  # gpt-4o for strong reasoning on web tasks
LLM_TEMPERATURE = 0.0  # Zero temperature for maximum determinism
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

# Scoring weights (IWA actual: 85% completion, 15% speed)
SCORE_WEIGHTS = {
    "task_completion": 0.85,
    "speed": 0.15,
}

# Common task patterns for shortcut detection
# ONLY login is handled by shortcuts — everything else goes to LLM for better accuracy
TASK_PATTERNS = {
    "login": r"^(log\s*in|sign\s*in)\b",
}

# Credential field patterns
CREDENTIAL_PATTERNS = {
    "username": r"(username|user|email|login)",
    "password": r"(password|pwd|pass)",
    "email": r"(email|e-mail|mail)",
}
