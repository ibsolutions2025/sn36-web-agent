"""
Core agent orchestration with graduated complexity cascade.
Implements the main reasoning loop: shortcuts -> constraints -> LLM -> tools -> fallback.
"""
import logging
from typing import Optional, List, Dict, Any
from html_parser import PageAnalyzer, format_elements_for_prompt
from constraint_parser import (
    extract_constraints,
    extract_credentials,
    extract_target_element,
    parse_task_intent,
    format_constraints_for_prompt,
    format_credentials_for_prompt,
)
from shortcuts import ShortcutDetector
from llm_client import LLMClient
from action_builder import ActionBuilder
from state_tracker import StateTracker
from models import AgentRequest, AgentResponse, Action, WaitAction, ScrollAction
from prompts import SYSTEM_PROMPT, format_user_prompt
import json

logger = logging.getLogger(__name__)


class WebAutomationAgent:
    """Main orchestration agent with graduated complexity."""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.llm_client = LLMClient(api_key=api_key, base_url=base_url)
        self.state_tracker: Optional[StateTracker] = None

    def act(self, request: AgentRequest) -> AgentResponse:
        """
        Main entry point for the agent.
        Takes a task request and returns a sequence of actions.
        """
        logger.info(f"Processing task: {request.task_id}")

        # Initialize state tracking
        self.state_tracker = StateTracker(request.task_id)

        # Step 1: Shortcut detection
        logger.info("Step 1: Shortcut detection")
        shortcut_actions = self._try_shortcuts(request)
        if shortcut_actions:
            logger.info(f"Shortcut matched, returning {len(shortcut_actions)} actions")
            return AgentResponse(
                actions=shortcut_actions,
                reasoning="Matched by shortcut detection",
                confidence=0.8,
            )

        # Step 2: Constraint parsing
        logger.info("Step 2: Constraint parsing")
        constraints = extract_constraints(request.prompt)
        credentials = extract_credentials(request.prompt, request.relevant_data)

        # Step 3: Page analysis
        logger.info("Step 3: Page analysis")
        page_ir = self._analyze_page(request.snapshot_html, request.url)

        # Step 4: LLM reasoning loop
        logger.info("Step 4: LLM reasoning")
        actions = self._llm_reasoning_loop(
            request=request,
            page_ir=page_ir,
            constraints=constraints,
            credentials=credentials,
        )

        if not actions:
            # Step 5: Fallback strategy
            logger.info("Step 5: Fallback strategy")
            actions = self._fallback_strategy(page_ir, request.prompt)

        if not actions:
            logger.error("Failed to generate any actions")
            return AgentResponse(
                actions=[],
                reasoning="Failed to generate valid actions",
                confidence=0.0,
            )

        # Validate and enhance actions
        if ActionBuilder.validate_actions(actions):
            actions = ActionBuilder.add_safety_waits(actions)

        return AgentResponse(
            actions=actions,
            reasoning=f"Generated {len(actions)} actions using LLM reasoning",
            confidence=0.7,
        )

    def _try_shortcuts(self, request: AgentRequest) -> Optional[List[Action]]:
        """Try to match shortcuts for common patterns."""
        task_type = ShortcutDetector.detect_task_type(request.prompt)

        if not task_type:
            return None

        logger.info(f"Detected task type: {task_type}")

        # Extract credentials
        credentials = extract_credentials(request.prompt, request.relevant_data)

        if task_type == "login":
            username = credentials.get("username", "")
            password = credentials.get("password", "")
            if username and password:
                return ShortcutDetector.build_login_actions(username, password)

        elif task_type == "search":
            query = ShortcutDetector.extract_search_query(request.prompt)
            if query:
                return ShortcutDetector.build_search_actions(query)

        elif task_type == "navigate":
            url = ShortcutDetector.extract_navigation_url(request.prompt, request.url)
            if url:
                return ShortcutDetector.build_navigate_actions(url)

        return None

    def _analyze_page(self, html: str, url: str):
        """Analyze HTML and build page intermediate representation."""
        analyzer = PageAnalyzer()
        return analyzer.analyze(html, url)

    def _llm_reasoning_loop(
        self,
        request: AgentRequest,
        page_ir,
        constraints,
        credentials,
        max_iterations: int = 1,
    ) -> Optional[List[Action]]:
        """
        LLM reasoning loop with tool use capability.
        For now, simplified version that calls LLM once.
        Can be extended to support tool use (list elements, search, etc).
        """

        # Build prompt
        elements_str = format_elements_for_prompt(page_ir.interactive_elements)
        constraints_str = format_constraints_for_prompt(constraints)
        credentials_str = format_credentials_for_prompt(credentials)
        history_str = self.state_tracker.format_history() if self.state_tracker else "None"

        user_prompt = format_user_prompt(
            task=request.prompt,
            url=request.url,
            title=page_ir.title or "Unknown",
            elements=elements_str,
            text_content=page_ir.text_content,
            history=history_str,
            constraints=constraints_str,
            credentials=credentials_str,
        )

        logger.info(f"Calling LLM with {len(page_ir.interactive_elements)} elements")

        # Call LLM
        response_json = self.llm_client.call(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        if not response_json:
            logger.error("LLM call failed")
            return None

        # Parse response
        agent_response = ActionBuilder.parse_llm_response(response_json)

        if not agent_response:
            logger.error("Failed to parse LLM response")
            return None

        logger.info(f"LLM generated {len(agent_response.actions)} actions")
        logger.info(f"Reasoning: {agent_response.reasoning}")

        return agent_response.actions

    def _fallback_strategy(self, page_ir, prompt: str) -> Optional[List[Action]]:
        """
        Fallback strategy when LLM reasoning fails.
        Try basic patterns: scroll + wait, or click on obvious buttons.
        """
        actions = []

        # Look for buttons that might be relevant
        if page_ir.buttons:
            # Try clicking the first button (often a submit or next button)
            first_button = page_ir.buttons[0]
            logger.info(f"Fallback: clicking first button {first_button.selector.value}")
            actions.append(
                __import__("models", fromlist=["ClickAction"]).ClickAction(
                    selector=first_button.selector
                )
            )
            actions.append(WaitAction(time_seconds=1))

        # Add scroll as fallback
        if not actions:
            logger.info("Fallback: scrolling page")
            actions.append(ScrollAction(direction="down", amount=300))
            actions.append(WaitAction(time_seconds=1))

        return actions if actions else None

    def get_cost_summary(self) -> Dict[str, Any]:
        """Get cost summary from LLM client."""
        return self.llm_client.get_cost_summary()
