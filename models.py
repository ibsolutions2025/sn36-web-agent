"""
Pydantic data models for the IWA agent.
"""
from typing import Any, Dict, List, Optional, Literal
from pydantic import BaseModel, Field


class Selector(BaseModel):
    """A CSS or XPath selector for an element."""
    type: Literal["css", "xpath"]
    value: str


class InteractiveElement(BaseModel):
    """An element that can be clicked, typed into, or selected."""
    element_id: str
    tag: str
    selector: Selector
    text: Optional[str] = None
    placeholder: Optional[str] = None
    value: Optional[str] = None
    aria_label: Optional[str] = None
    type: Optional[str] = None  # for inputs
    options: Optional[List[str]] = None  # for selects
    visible: bool = True


class Constraint(BaseModel):
    """A constraint extracted from the task prompt (field=value)."""
    field: str
    value: str
    required: bool = True


class PageIR(BaseModel):
    """Intermediate representation of a page's structure."""
    url: str
    title: Optional[str] = None
    interactive_elements: List[InteractiveElement]
    text_content: str
    forms: List[Dict[str, Any]] = []
    buttons: List[InteractiveElement] = []
    inputs: List[InteractiveElement] = []
    selects: List[InteractiveElement] = []
    links: List[InteractiveElement] = []


class ClickAction(BaseModel):
    """Click on an element."""
    type: Literal["ClickAction"] = "ClickAction"
    selector: Selector


class InputAction(BaseModel):
    """Type text into an element."""
    type: Literal["InputAction"] = "InputAction"
    selector: Selector
    value: str


class NavigateAction(BaseModel):
    """Navigate to a URL."""
    type: Literal["NavigateAction"] = "NavigateAction"
    url: str


class WaitAction(BaseModel):
    """Wait for a duration."""
    type: Literal["WaitAction"] = "WaitAction"
    time_seconds: float


class ScrollAction(BaseModel):
    """Scroll the page."""
    type: Literal["ScrollAction"] = "ScrollAction"
    direction: Literal["up", "down", "left", "right"]
    amount: int


class SelectAction(BaseModel):
    """Select an option from a dropdown."""
    type: Literal["SelectAction"] = "SelectAction"
    selector: Selector
    value: str


class AssertAction(BaseModel):
    """Assert that an element exists or contains text (for validation)."""
    type: Literal["AssertAction"] = "AssertAction"
    selector: Selector
    expected_text: Optional[str] = None


# Union of all action types
Action = ClickAction | InputAction | NavigateAction | WaitAction | ScrollAction | SelectAction | AssertAction


class AgentResponse(BaseModel):
    """Response from the agent."""
    actions: List[Action]
    reasoning: Optional[str] = None
    confidence: Optional[float] = None


class AgentRequest(BaseModel):
    """Incoming request to the agent."""
    task_id: str
    prompt: str
    url: str
    snapshot_html: str
    screenshot: Optional[str] = None
    step_index: int = 0
    web_project_id: str
    history: List[Dict[str, Any]] = Field(default_factory=list)
    relevant_data: Dict[str, str] = Field(default_factory=dict)


class StepResult(BaseModel):
    """Result of a single step."""
    action: Action
    success: bool
    observation: Optional[str] = None
    error: Optional[str] = None
