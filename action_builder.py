"""
Convert LLM decisions to IWA action format.
Validates and structures actions for the Bittensor validator.
"""
import json
import logging
from typing import Dict, Any, List, Optional
from models import (
    Action,
    ClickAction,
    InputAction,
    NavigateAction,
    WaitAction,
    ScrollAction,
    SelectAction,
    Selector,
    AgentResponse,
)

logger = logging.getLogger(__name__)


class ActionBuilder:
    """Build and validate actions from LLM output."""

    @staticmethod
    def _normalize_selector(raw) -> Optional[Dict[str, Any]]:
        """Accept selector as dict or plain string; always return a dict."""
        if isinstance(raw, dict):
            return raw
        if isinstance(raw, str) and raw.strip():
            sel_type = "css"
            val = raw.strip()
            if val.startswith("//") or val.startswith("("):
                sel_type = "xpath"
            return {"type": sel_type, "value": val}
        return None

    @staticmethod
    def parse_llm_response(response_json: Dict[str, Any]) -> Optional[AgentResponse]:
        """
        Parse LLM response JSON and build AgentResponse.

        The LLM returns:
        {
            "actions": [
                {"type": "ClickAction", "selector": {"type": "css", "value": "..."}},
                ...
            ],
            "reasoning": "..."
        }
        """
        try:
            actions_data = response_json.get("actions", [])
            reasoning = response_json.get("reasoning")

            actions = []
            for action_data in actions_data:
                action = ActionBuilder._build_action(action_data)
                if action:
                    actions.append(action)
                else:
                    logger.warning(f"Failed to build action from: {action_data}")

            if not actions:
                logger.error("No valid actions parsed from LLM response")
                return None

            return AgentResponse(
                actions=actions,
                reasoning=reasoning,
                confidence=len(actions) / max(len(actions_data), 1),
            )

        except Exception as e:
            logger.error(f"Error parsing LLM response: {e}")
            return None

    @staticmethod
    def _build_action(action_data: Dict[str, Any]) -> Optional[Action]:
        """Build a single action from data."""
        action_type = action_data.get("type")

        try:
            if action_type == "ClickAction":
                return ActionBuilder._build_click_action(action_data)
            elif action_type == "InputAction":
                return ActionBuilder._build_input_action(action_data)
            elif action_type == "NavigateAction":
                return ActionBuilder._build_navigate_action(action_data)
            elif action_type == "WaitAction":
                return ActionBuilder._build_wait_action(action_data)
            elif action_type == "ScrollAction":
                return ActionBuilder._build_scroll_action(action_data)
            elif action_type == "SelectAction":
                return ActionBuilder._build_select_action(action_data)
            else:
                logger.warning(f"Unknown action type: {action_type}")
                return None

        except Exception as e:
            logger.error(f"Error building {action_type}: {e}")
            return None

    @staticmethod
    def _build_click_action(data: Dict[str, Any]) -> Optional[ClickAction]:
        """Build a ClickAction."""
        selector_data = ActionBuilder._normalize_selector(data.get("selector"))
        if not selector_data:
            return None

        selector = Selector(
            type=selector_data.get("type", "css"),
            value=selector_data.get("value"),
        )

        if not selector.value:
            return None

        return ClickAction(selector=selector)

    @staticmethod
    def _build_input_action(data: Dict[str, Any]) -> Optional[InputAction]:
        """Build an InputAction."""
        selector_data = ActionBuilder._normalize_selector(data.get("selector"))
        value = data.get("value")

        if not selector_data or not value:
            return None

        selector = Selector(
            type=selector_data.get("type", "css"),
            value=selector_data.get("value"),
        )

        if not selector.value:
            return None

        return InputAction(selector=selector, value=value)

    @staticmethod
    def _build_navigate_action(data: Dict[str, Any]) -> Optional[NavigateAction]:
        """Build a NavigateAction."""
        url = data.get("url")

        if not url:
            return None

        return NavigateAction(url=url)

    @staticmethod
    def _build_wait_action(data: Dict[str, Any]) -> Optional[WaitAction]:
        """Build a WaitAction."""
        time_seconds = data.get("time_seconds", 1)

        if not isinstance(time_seconds, (int, float)) or time_seconds < 0:
            return None

        return WaitAction(time_seconds=float(time_seconds))

    @staticmethod
    def _build_scroll_action(data: Dict[str, Any]) -> Optional[ScrollAction]:
        """Build a ScrollAction."""
        direction = data.get("direction")
        amount = data.get("amount", 300)

        if direction not in ["up", "down", "left", "right"]:
            return None

        if not isinstance(amount, int) or amount < 0:
            return None

        return ScrollAction(direction=direction, amount=amount)

    @staticmethod
    def _build_select_action(data: Dict[str, Any]) -> Optional[SelectAction]:
        """Build a SelectAction."""
        selector_data = ActionBuilder._normalize_selector(data.get("selector"))
        value = data.get("value")

        if not selector_data or not value:
            return None

        selector = Selector(
            type=selector_data.get("type", "css"),
            value=selector_data.get("value"),
        )

        if not selector.value:
            return None

        return SelectAction(selector=selector, value=value)

    @staticmethod
    def validate_actions(actions: List[Action]) -> bool:
        """Validate a list of actions."""
        if not actions:
            return False

        # Check for reasonable action counts (1-20)
        if len(actions) > 20:
            logger.warning(f"Action sequence too long: {len(actions)}")
            return False

        # Check for at least one meaningful action
        meaningful = [a for a in actions if not isinstance(a, WaitAction)]
        if not meaningful:
            logger.warning("No meaningful actions in sequence")
            return False

        return True

    @staticmethod
    def add_safety_waits(actions: List[Action]) -> List[Action]:
        """
        Minimal safety waits — only after NavigateAction.
        Speed is 15% of our score, so avoid unnecessary waits.
        The validator sandbox handles page load timing.
        """
        enhanced = []

        for i, action in enumerate(actions):
            enhanced.append(action)

            # Only add a short wait after explicit URL navigation
            if isinstance(action, NavigateAction):
                if i + 1 >= len(actions) or not isinstance(actions[i + 1], WaitAction):
                    enhanced.append(WaitAction(time_seconds=0.5))

        return enhanced

    @staticmethod
    def serialize_actions(actions: List[Action]) -> str:
        """Serialize actions to JSON string."""
        action_dicts = [json.loads(a.model_dump_json()) for a in actions]
        return json.dumps({"actions": action_dicts}, indent=2)
