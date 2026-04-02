"""
State tracking across multiple steps in a task.
Maintains context about what has been done and what failed.
"""
from typing import Dict, List, Any, Optional
from models import Action, StepResult


class StateTracker:
    """Tracks the state of a task across multiple steps."""

    def __init__(self, task_id: str):
        self.task_id = task_id
        self.steps: List[StepResult] = []
        self.current_url: Optional[str] = None
        self.page_title: Optional[str] = None
        self.form_data: Dict[str, str] = {}
        self.clicked_elements: List[str] = []
        self.last_error: Optional[str] = None
        self.step_count = 0

    def add_step(self, action: Action, success: bool, observation: str = None, error: str = None) -> None:
        """Record a completed step."""
        step = StepResult(
            action=action,
            success=success,
            observation=observation,
            error=error,
        )
        self.steps.append(step)
        self.step_count += 1

        if error:
            self.last_error = error

    def record_form_input(self, selector: str, value: str) -> None:
        """Record that a form field was filled."""
        self.form_data[selector] = value

    def record_click(self, selector: str) -> None:
        """Record that an element was clicked."""
        self.clicked_elements.append(selector)

    def get_last_error(self) -> Optional[str]:
        """Get the most recent error."""
        return self.last_error

    def get_successful_steps(self) -> List[StepResult]:
        """Get only successful steps."""
        return [s for s in self.steps if s.success]

    def get_failed_steps(self) -> List[StepResult]:
        """Get only failed steps."""
        return [s for s in self.steps if not s.success]

    def format_history(self) -> str:
        """Format step history for inclusion in LLM prompt."""
        if not self.steps:
            return "No previous actions taken."

        lines = []
        for i, step in enumerate(self.steps, 1):
            action = step.action
            status = "SUCCESS" if step.success else "FAILED"

            if action.type == "ClickAction":
                lines.append(f"{i}. [{status}] Clicked: {action.selector.value}")
            elif action.type == "InputAction":
                lines.append(f"{i}. [{status}] Entered text in: {action.selector.value}")
            elif action.type == "NavigateAction":
                lines.append(f"{i}. [{status}] Navigated to: {action.url}")
            elif action.type == "WaitAction":
                lines.append(f"{i}. [{status}] Waited {action.time_seconds}s")
            elif action.type == "ScrollAction":
                lines.append(f"{i}. [{status}] Scrolled {action.direction} {action.amount}px")
            elif action.type == "SelectAction":
                lines.append(f"{i}. [{status}] Selected '{action.value}' in: {action.selector.value}")
            else:
                lines.append(f"{i}. [{status}] {action.type}")

            if step.observation:
                lines.append(f"   Observation: {step.observation}")
            if step.error:
                lines.append(f"   Error: {step.error}")

        return "\n".join(lines)

    def should_continue(self, max_steps: int = 10) -> bool:
        """Check if we should continue taking steps."""
        if self.step_count >= max_steps:
            return False
        if self.last_error and "fatal" in self.last_error.lower():
            return False
        return True

    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the task progress."""
        successful = len(self.get_successful_steps())
        failed = len(self.get_failed_steps())
        total = len(self.steps)

        return {
            "task_id": self.task_id,
            "total_steps": total,
            "successful_steps": successful,
            "failed_steps": failed,
            "success_rate": successful / total if total > 0 else 0.0,
            "current_url": self.current_url,
            "page_title": self.page_title,
            "last_error": self.last_error,
        }
