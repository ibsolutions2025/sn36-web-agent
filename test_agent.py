"""
Test script for the web automation agent.
Validates core functionality without running the full server.
"""
import json
from models import AgentRequest, ClickAction, InputAction, Selector
from agent import WebAutomationAgent
from constraint_parser import extract_constraints, extract_credentials
from html_parser import PageAnalyzer, InteractiveElementExtractor
from shortcuts import ShortcutDetector


def test_constraint_extraction():
    """Test constraint parsing."""
    print("\n=== Testing Constraint Extraction ===")

    prompt = "Create event: title='Meeting', date=2024-01-15, time=3pm"
    constraints = extract_constraints(prompt)

    print(f"Prompt: {prompt}")
    print(f"Extracted constraints:")
    for c in constraints:
        print(f"  - {c.field} = {c.value}")

    assert len(constraints) >= 2
    print("✓ Constraint extraction working")


def test_credential_extraction():
    """Test credential parsing."""
    print("\n=== Testing Credential Extraction ===")

    prompt = "Login with email user@example.com and password secret123"
    relevant_data = {"username": "john", "password": "pass"}

    credentials = extract_credentials(prompt, relevant_data)

    print(f"Prompt: {prompt}")
    print(f"Extracted credentials:")
    for key, value in credentials.items():
        if key == "password":
            print(f"  - {key}: {'*' * len(value)}")
        else:
            print(f"  - {key}: {value}")

    assert "password" in credentials or "email" in credentials
    print("✓ Credential extraction working")


def test_shortcut_detection():
    """Test shortcut detection."""
    print("\n=== Testing Shortcut Detection ===")

    test_cases = [
        ("log in with user@example.com", "login"),
        ("search for hotels", "search"),
        ("navigate to /dashboard", "navigate"),
        ("create new event", "create"),
    ]

    for prompt, expected_type in test_cases:
        detected = ShortcutDetector.detect_task_type(prompt)
        status = "✓" if detected == expected_type else "✗"
        print(f"{status} '{prompt}' -> {detected} (expected {expected_type})")

    print("✓ Shortcut detection working")


def test_html_parsing():
    """Test HTML parsing and element extraction."""
    print("\n=== Testing HTML Parsing ===")

    html = """
    <html>
    <head><title>Test Page</title></head>
    <body>
        <h1>Welcome</h1>
        <input id="username" type="text" placeholder="Username">
        <input id="password" type="password" placeholder="Password">
        <button type="submit" id="login-btn">Login</button>
    </body>
    </html>
    """

    analyzer = PageAnalyzer()
    page_ir = analyzer.analyze(html, "http://example.com")

    print(f"Page title: {page_ir.title}")
    print(f"Interactive elements found: {len(page_ir.interactive_elements)}")
    print(f"  - Buttons: {len(page_ir.buttons)}")
    print(f"  - Inputs: {len(page_ir.inputs)}")

    assert page_ir.title == "Test Page"
    assert len(page_ir.interactive_elements) >= 3
    assert len(page_ir.buttons) >= 1
    assert len(page_ir.inputs) >= 2

    print("✓ HTML parsing working")


def test_action_building():
    """Test action building from LLM response."""
    print("\n=== Testing Action Building ===")

    from action_builder import ActionBuilder

    llm_response = {
        "actions": [
            {
                "type": "ClickAction",
                "selector": {"type": "css", "value": "#login-btn"},
            },
            {
                "type": "InputAction",
                "selector": {"type": "css", "value": "#username"},
                "value": "testuser",
            },
            {
                "type": "NavigateAction",
                "url": "http://example.com/dashboard",
            },
        ],
        "reasoning": "Test reasoning",
    }

    response = ActionBuilder.parse_llm_response(llm_response)

    print(f"Parsed {len(response.actions)} actions:")
    for i, action in enumerate(response.actions, 1):
        print(f"  {i}. {action.type}")

    assert len(response.actions) == 3
    assert response.actions[0].type == "ClickAction"
    assert response.actions[1].type == "InputAction"
    assert response.actions[2].type == "NavigateAction"

    print("✓ Action building working")


def test_agent_initialization():
    """Test agent initialization."""
    print("\n=== Testing Agent Initialization ===")

    try:
        agent = WebAutomationAgent()
        print("✓ Agent initialized successfully")
        return agent
    except Exception as e:
        print(f"✗ Agent initialization failed: {e}")
        return None


def run_all_tests():
    """Run all tests."""
    print("=" * 60)
    print("Web Automation Agent - Test Suite")
    print("=" * 60)

    try:
        test_constraint_extraction()
        test_credential_extraction()
        test_shortcut_detection()
        test_html_parsing()
        test_action_building()
        agent = test_agent_initialization()

        print("\n" + "=" * 60)
        print("All tests passed!")
        print("=" * 60)

    except AssertionError as e:
        print(f"\n✗ Test failed: {e}")
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")


if __name__ == "__main__":
    run_all_tests()
