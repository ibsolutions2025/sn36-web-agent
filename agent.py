"""
Core agent orchestration with graduated complexity cascade.
Optimized for IWA benchmark: accuracy first, speed second.
"""
import logging
from typing import Optional, List, Dict, Any
from html_parser import PageAnalyzer, format_elements_for_prompt
from constraint_parser import (
    extract_constraints,
    extract_credentials,
    format_constraints_for_prompt,
    format_credentials_for_prompt,
)
from shortcuts import ShortcutDetector
from llm_client import LLMClient
from action_builder import ActionBuilder
from state_tracker import StateTracker
from models import AgentRequest, AgentResponse, Action, WaitAction, ScrollAction, ClickAction
from prompts import SYSTEM_PROMPT, format_user_prompt

logger = logging.getLogger(__name__)


class WebAutomationAgent:
    """Main orchestration agent optimized for IWA benchmark performance."""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.llm_client = LLMClient(api_key=api_key, base_url=base_url)
        self.state_tracker: Optional[StateTracker] = None

    def act(self, request: AgentRequest) -> AgentResponse:
        """
        Main entry point. Routes through:
        1. Login shortcut (high-confidence pattern match)
        2. LLM reasoning (primary path for all other tasks)
        3. Smart fallback (if LLM fails)
        """
        logger.info(f"Processing task: {request.task_id} step={request.step_index}")

        # Initialize state tracking
        self.state_tracker = StateTracker(request.task_id)

        # Step 1: Login shortcut only (the one pattern we know works reliably)
        shortcut_actions = self._try_login_shortcut(request)
        if shortcut_actions:
            logger.info(f"Login shortcut matched, returning {len(shortcut_actions)} actions")
            return AgentResponse(
                actions=shortcut_actions,
                reasoning="Login detected — using optimized credential fill sequence",
                confidence=0.9,
            )

        # Step 2: Full LLM reasoning (primary path)
        logger.info("Using LLM reasoning")
        constraints = extract_constraints(request.prompt)
        credentials = extract_credentials(request.prompt, request.relevant_data)
        page_ir = self._analyze_page(request.snapshot_html, request.url)

        actions = self._llm_reason(
            request=request,
            page_ir=page_ir,
            constraints=constraints,
            credentials=credentials,
        )

        if actions:
            # Validate actions use real selectors from the page
            valid_actions = self._validate_selectors(actions, page_ir)
            if valid_actions:
                return AgentResponse(
                    actions=valid_actions,
                    reasoning=f"Generated {len(valid_actions)} actions via LLM",
                    confidence=0.8,
                )

        # Step 3: Smart fallback — click the most relevant element
        logger.info("Falling back to smart element selection")
        fallback = self._smart_fallback(page_ir, request.prompt)
        return AgentResponse(
            actions=fallback,
            reasoning="Fallback: selected most relevant interactive element",
            confidence=0.3,
        )

    def _try_login_shortcut(self, request: AgentRequest) -> Optional[List[Action]]:
        """Only handle login — the one pattern where shortcuts beat LLM."""
        task_type = ShortcutDetector.detect_task_type(request.prompt)
        if task_type != "login":
            return None

        credentials = extract_credentials(request.prompt, request.relevant_data)
        username = credentials.get("username", "")
        password = credentials.get("password", "")

        if username and password:
            # Analyze page to find actual input selectors
            page_ir = self._analyze_page(request.snapshot_html, request.url)
            username_sel = None
            password_sel = None
            submit_sel = None

            for elem in page_ir.inputs:
                etype = (elem.type or "").lower()
                name = (elem.placeholder or "").lower() + (elem.aria_label or "").lower()
                sel = elem.selector.value

                if etype == "password" or "password" in name:
                    password_sel = sel
                elif etype in ("email", "text") or any(k in name for k in ["email", "user", "login"]):
                    username_sel = sel

            for elem in page_ir.buttons:
                text = (elem.text or "").lower()
                if any(k in text for k in ["log in", "login", "sign in", "submit"]):
                    submit_sel = elem.selector.value
                    break

            if username_sel and password_sel:
                return ShortcutDetector.build_login_actions(
                    username, password,
                    username_selector=username_sel,
                    password_selector=password_sel,
                )

        return None

    def _analyze_page(self, html: str, url: str):
        """Analyze HTML and build page intermediate representation."""
        analyzer = PageAnalyzer()
        return analyzer.analyze(html, url)

    def _llm_reason(
        self,
        request: AgentRequest,
        page_ir,
        constraints,
        credentials,
    ) -> Optional[List[Action]]:
        """Call LLM with rich context to decide actions."""

        elements_str = format_elements_for_prompt(page_ir.interactive_elements)
        constraints_str = format_constraints_for_prompt(constraints)
        credentials_str = format_credentials_for_prompt(credentials)
        history_str = self.state_tracker.format_history() if self.state_tracker else "None"

        user_prompt = format_user_prompt(
            task=request.prompt,
            url=request.url,
            title=page_ir.title or "Unknown",
            elements=elements_str,
            text_content=page_ir.text_content[:3000],  # Keep context manageable
            history=history_str,
            constraints=constraints_str,
            credentials=credentials_str,
            step_index=request.step_index,
        )

        logger.info(f"LLM call with {len(page_ir.interactive_elements)} elements, prompt ~{len(user_prompt)} chars")

        response_json = self.llm_client.call(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        if not response_json:
            logger.error("LLM call failed or returned empty")
            return None

        agent_response = ActionBuilder.parse_llm_response(response_json)
        if not agent_response:
            logger.error("Failed to parse LLM response")
            return None

        logger.info(f"LLM generated {len(agent_response.actions)} actions: {agent_response.reasoning}")
        return agent_response.actions

    def _validate_selectors(self, actions: List[Action], page_ir) -> Optional[List[Action]]:
        """Keep actions but warn about selectors not found on page."""
        # For now, pass through — the LLM is instructed to only use provided selectors
        # In future: cross-reference selectors with page_ir elements
        valid = []
        for action in actions:
            if isinstance(action, WaitAction):
                # Cap wait times to avoid wasting speed score
                if action.time_seconds > 2:
                    action = WaitAction(time_seconds=1.0)
                valid.append(action)
            else:
                valid.append(action)
        return valid if valid else None

    def _smart_fallback(self, page_ir, prompt: str) -> List[Action]:
        """
        Smart fallback: try to find the most relevant element to interact with.
        Better than blindly clicking the first button.
        """
        prompt_lower = prompt.lower()
        actions = []

        # Score each button/link by keyword overlap with the prompt
        best_score = -1
        best_element = None

        for elem in page_ir.buttons + page_ir.links:
            text = (elem.text or "").lower()
            label = (elem.aria_label or "").lower()
            score = 0

            # Check for keyword matches
            for word in prompt_lower.split():
                if len(word) > 3:  # Skip short words
                    if word in text or word in label:
                        score += 2
            # Bonus for action-like buttons
            for action_word in ["submit", "save", "create", "add", "new", "book", "send", "search", "next", "confirm"]:
                if action_word in text:
                    score += 1

            if score > best_score:
                best_score = score
                best_element = elem

        if best_element:
            actions.append(ClickAction(selector=best_element.selector))
        elif page_ir.buttons:
            # Just click the first visible button
            actions.append(ClickAction(selector=page_ir.buttons[0].selector))
        else:
            # Absolute last resort: scroll
            actions.append(ScrollAction(direction="down", amount=300))

        return actions

    def get_cost_summary(self) -> Dict[str, Any]:
        """Get cost summary from LLM client."""
        return self.llm_client.get_cost_summary()
