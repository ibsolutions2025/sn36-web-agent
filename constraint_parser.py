"""
Parse constraints from task prompts.
Extracts field=value requirements and credentials.
"""
import re
from typing import Dict, List, Tuple
from models import Constraint


def extract_constraints(prompt: str) -> List[Constraint]:
    """
    Extract field=value constraints from the prompt.

    Examples:
    - "email=user@example.com" -> Constraint(field="email", value="user@example.com")
    - "Create event: title='Meeting', date=2024-01-15 -> Two constraints
    """
    constraints = []

    # Pattern: field=value or field='value' or field="value"
    pattern = r'(\w+)\s*=\s*["\']?([^",\s]+)["\']?'
    matches = re.finditer(pattern, prompt)

    for match in matches:
        field, value = match.groups()
        constraints.append(Constraint(field=field, value=value))

    return constraints


def extract_credentials(prompt: str, relevant_data: Dict[str, str]) -> Dict[str, str]:
    """
    Extract credentials from the prompt and relevant_data.

    Searches for username, email, and password patterns in:
    1. The prompt text itself
    2. The relevant_data dictionary

    Returns a dict of credential_type -> value
    """
    credentials = {}

    # Check relevant_data first (has highest priority)
    for key, value in relevant_data.items():
        key_lower = key.lower()
        if "username" in key_lower or "user" in key_lower:
            credentials["username"] = value
        elif "email" in key_lower:
            credentials["email"] = value
        elif "password" in key_lower or "pwd" in key_lower:
            credentials["password"] = value

    # Extract from prompt if not already found
    # Email pattern
    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    email_match = re.search(email_pattern, prompt)
    if email_match and "email" not in credentials:
        credentials["email"] = email_match.group()

    # Username pattern (look for phrases like "username: xyz" or "user: xyz")
    username_pattern = r'(?:username|user)\s*:?\s*(["\']?)(\w+)\1'
    username_match = re.search(username_pattern, prompt, re.IGNORECASE)
    if username_match and "username" not in credentials:
        credentials["username"] = username_match.group(2)

    # Password pattern (look for phrases like "password: xyz")
    password_pattern = r'(?:password|pwd)\s*:?\s*(["\']?)([^\s"\']+)\1'
    password_match = re.search(password_pattern, prompt, re.IGNORECASE)
    if password_match and "password" not in credentials:
        credentials["password"] = password_match.group(2)

    return credentials


def extract_target_element(prompt: str) -> Tuple[str, str]:
    """
    Extract target element type and identifier from the prompt.

    Returns: (element_type, identifier)
    Examples:
    - "Click the login button" -> ("button", "login")
    - "Enter email in the email field" -> ("input", "email")
    - "Select 'Active' from status dropdown" -> ("select", "status")
    """
    element_types = {
        "button": ["button", "click", "submit"],
        "input": ["enter", "type", "input", "field"],
        "select": ["select", "dropdown", "choose", "pick"],
        "link": ["link", "navigate", "go", "visit"],
        "checkbox": ["check", "uncheck", "toggle"],
        "radio": ["radio", "choose"],
    }

    # Try to identify element type
    for elem_type, keywords in element_types.items():
        for keyword in keywords:
            if keyword in prompt.lower():
                # Try to extract identifier after the keyword
                pattern = rf'{keyword}.*?(?:the|on|in)?\s+(["\']?)(\w+)\1'
                match = re.search(pattern, prompt, re.IGNORECASE)
                if match:
                    identifier = match.group(2)
                    return elem_type, identifier

    return "unknown", ""


def parse_task_intent(prompt: str) -> str:
    """
    Determine the high-level intent of the task.

    Returns one of: login, register, search, navigate, create, delete, edit, submit, filter
    """
    prompt_lower = prompt.lower()

    intents = {
        "login": ["log in", "sign in", "authenticate"],
        "register": ["sign up", "register", "create account"],
        "search": ["search", "find", "look for", "query"],
        "navigate": ["navigate to", "go to", "visit", "open"],
        "create": ["create", "add", "make", "new"],
        "delete": ["delete", "remove", "clear"],
        "edit": ["edit", "change", "modify", "update"],
        "submit": ["submit", "save", "send", "post"],
        "filter": ["filter", "sort", "order"],
    }

    for intent, keywords in intents.items():
        for keyword in keywords:
            if keyword in prompt_lower:
                return intent

    return "unknown"


def format_constraints_for_prompt(constraints: List[Constraint]) -> str:
    """Format constraints for inclusion in the LLM prompt."""
    if not constraints:
        return "None"

    lines = []
    for c in constraints:
        lines.append(f"- {c.field} = {c.value}")

    return "\n".join(lines)


def format_credentials_for_prompt(credentials: Dict[str, str]) -> str:
    """Format credentials for inclusion in the LLM prompt.
    NOTE: We do NOT mask passwords — the LLM needs the actual values
    to type them into form fields. This runs in a sandboxed evaluation.
    """
    if not credentials:
        return "None available"

    lines = []
    for key, value in credentials.items():
        lines.append(f"- {key}: {value}")

    return "\n".join(lines)
