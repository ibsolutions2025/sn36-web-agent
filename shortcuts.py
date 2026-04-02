"""
Regex-based shortcut detection for common tasks.
Detects and handles common patterns without LLM reasoning.
"""
import re
from typing import Optional, List
from models import Action, ClickAction, InputAction, Selector, NavigateAction
from config import TASK_PATTERNS


class ShortcutDetector:
    """Detects and handles common task patterns."""

    @staticmethod
    def detect_task_type(prompt: str) -> Optional[str]:
        """
        Detect the type of task from the prompt.

        Returns one of: login, register, search, navigate, create, delete, edit, submit, filter, pagination
        """
        prompt_lower = prompt.lower()

        for task_type, pattern in TASK_PATTERNS.items():
            if re.search(pattern, prompt_lower):
                return task_type

        return None

    @staticmethod
    def build_login_actions(
        username: str, password: str, username_selector: str = None, password_selector: str = None
    ) -> List[Action]:
        """Build actions for a login task."""
        actions = []

        # Default selectors if not provided
        if not username_selector:
            username_selector = "input[type='email'], input[type='text'][name*='user'], input[placeholder*='email'], input[placeholder*='username']"
        if not password_selector:
            password_selector = "input[type='password']"

        # Enter username
        if username:
            actions.append(
                InputAction(
                    selector=Selector(type="css", value=username_selector),
                    value=username,
                )
            )

        # Enter password
        if password:
            actions.append(
                InputAction(
                    selector=Selector(type="css", value=password_selector),
                    value=password,
                )
            )

        # Click login/submit button
        login_selector = "button[type='submit'], button:contains('Login'), button:contains('Sign In'), button:contains('Submit')"
        actions.append(
            ClickAction(
                selector=Selector(type="css", value=login_selector),
            )
        )

        return actions

    @staticmethod
    def build_search_actions(query: str, search_selector: str = None) -> List[Action]:
        """Build actions for a search task."""
        actions = []

        if not search_selector:
            search_selector = "input[type='search'], input[placeholder*='search'], input[placeholder*='Search']"

        actions.append(
            InputAction(
                selector=Selector(type="css", value=search_selector),
                value=query,
            )
        )

        actions.append(
            ClickAction(
                selector=Selector(type="css", value="button[type='submit'], button:contains('Search')"),
            )
        )

        return actions

    @staticmethod
    def build_navigate_actions(url: str) -> List[Action]:
        """Build actions for a navigation task."""
        return [NavigateAction(url=url)]

    @staticmethod
    def extract_search_query(prompt: str) -> Optional[str]:
        """Extract the search query from the prompt."""
        # Patterns: "search for X", "find X", "look for X"
        patterns = [
            r"search\s+(?:for\s+)?[\"']?([^\"'\n]+)[\"']?",
            r"find\s+[\"']?([^\"'\n]+)[\"']?",
            r"look\s+for\s+[\"']?([^\"'\n]+)[\"']?",
        ]

        for pattern in patterns:
            match = re.search(pattern, prompt, re.IGNORECASE)
            if match:
                query = match.group(1).strip()
                # Remove trailing punctuation
                query = re.sub(r'[.!?]$', '', query)
                return query

        return None

    @staticmethod
    def extract_navigation_url(prompt: str, base_url: str = None) -> Optional[str]:
        """Extract the navigation URL from the prompt."""
        # Patterns: "navigate to http://...", "go to /path"
        patterns = [
            r"(?:navigate|go|visit)\s+to\s+(?:http[s]?://)?([^\s]+)",
            r"open\s+(?:http[s]?://)?([^\s]+)",
        ]

        for pattern in patterns:
            match = re.search(pattern, prompt, re.IGNORECASE)
            if match:
                url = match.group(1).strip()
                # Remove trailing punctuation
                url = re.sub(r'[.!?]$', '', url)

                # If relative path and base_url provided, combine
                if base_url and not url.startswith("http"):
                    return f"{base_url}/{url}"
                elif not url.startswith("http"):
                    return f"http://{url}"

                return url

        return None
