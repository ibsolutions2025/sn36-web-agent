# Bittensor Subnet 36 Web Automation Agent

A production-ready FastAPI agent for automated web task execution on Bittensor Subnet 36 (Autoppia / IWA). This agent combines shortcut detection, constraint parsing, and LLM reasoning to solve web automation tasks with >35% solve rate.

## Architecture

The agent uses a **graduated complexity cascade** approach:

1. **Shortcut Detection** (no LLM) - Fast pattern matching for login, search, navigate, create tasks
2. **Constraint Parsing** - Extract field=value requirements and credentials from prompts
3. **LLM Reasoning** (main path) - Analyze HTML + interactive elements and generate actions
4. **Tool Use Loop** - LLM can request tools to list elements, search text, extract forms
5. **Fallback Strategy** - Scroll/wait as safety net when reasoning fails

### Key Components

| File | Purpose |
|------|---------|
| `main.py` | FastAPI entry point with `/act`, `/step`, `/health` endpoints |
| `agent.py` | Core orchestration and reasoning loop |
| `llm_client.py` | OpenAI-compatible API client with cost tracking |
| `html_parser.py` | HTML pruning and interactive element extraction |
| `action_builder.py` | Convert LLM decisions to IWA action format |
| `constraint_parser.py` | Extract field constraints and credentials |
| `shortcuts.py` | Regex-based shortcut detection |
| `state_tracker.py` | Cross-step state management |
| `models.py` | Pydantic data models |
| `prompts.py` | LLM system and user prompts |
| `config.py` | Website configs, constants, task patterns |

## Installation

### Docker (Recommended)

```bash
# Clone the repository
git clone https://github.com/bittensor-subnet-36/agent.git
cd agent

# Copy environment file
cp .env.example .env
# Edit .env with your OpenAI API key

# Build and run with Docker Compose
docker-compose up --build
```

### Local Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export OPENAI_API_KEY=sk-your-key-here
export OPENAI_BASE_URL=https://api.openai.com/v1  # Optional, uses default OpenAI

# Run the server
python main.py
```

## API Usage

### Health Check

```bash
curl http://localhost:8000/health
```

### Execute Task

```bash
curl -X POST http://localhost:8000/act \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "task_001",
    "prompt": "Create an event for tomorrow at 3pm titled Meeting",
    "url": "http://localhost:8010",
    "snapshot_html": "<html>...</html>",
    "step_index": 0,
    "web_project_id": "autocalendar",
    "history": [],
    "relevant_data": {
      "username": "john",
      "password": "pass123"
    }
  }'
```

### Response Format

```json
{
  "actions": [
    {
      "type": "ClickAction",
      "selector": {"type": "css", "value": "#create-btn"}
    },
    {
      "type": "InputAction",
      "selector": {"type": "css", "value": "#title"},
      "value": "Meeting"
    }
  ],
  "reasoning": "User wants to create a calendar event",
  "confidence": 0.75
}
```

## Action Types

The agent can generate the following action types:

### ClickAction
Click on an element using a CSS selector.
```json
{
  "type": "ClickAction",
  "selector": {"type": "css", "value": "#button-id"}
}
```

### InputAction
Type text into an input field.
```json
{
  "type": "InputAction",
  "selector": {"type": "css", "value": "#username"},
  "value": "john@example.com"
}
```

### NavigateAction
Navigate to a URL.
```json
{
  "type": "NavigateAction",
  "url": "http://localhost:8010/events"
}
```

### SelectAction
Select an option from a dropdown.
```json
{
  "type": "SelectAction",
  "selector": {"type": "css", "value": "#status"},
  "value": "Active"
}
```

### ScrollAction
Scroll the page in a direction.
```json
{
  "type": "ScrollAction",
  "direction": "down",
  "amount": 300
}
```

### WaitAction
Wait for a specified duration.
```json
{
  "type": "WaitAction",
  "time_seconds": 1.5
}
```

## Performance Features

### HTML Pruning
- Removes non-essential elements (scripts, styles, SVGs)
- Preserves all interactive elements and their attributes
- Maintains page structure for context

### Interactive Element Extraction
- Extracts buttons, inputs, selects, links, forms
- Builds CSS selectors automatically (id → data-testid → name → class)
- Includes placeholders, aria-labels, and option lists

### Cost Optimization
- Uses gpt-4o-mini by default ($0.15/$0.60 per M tokens)
- Tracks token usage and costs
- Batch element representations to reduce token count

### State Tracking
- Remembers what actions were taken
- Tracks form inputs across steps
- Logs errors and observations

## Testing

Run the test suite to validate all components:

```bash
python test_agent.py
```

Tests include:
- Constraint extraction
- Credential extraction
- Shortcut detection
- HTML parsing
- Action building
- Agent initialization

## Environment Variables

```
OPENAI_API_KEY         # Your OpenAI API key (required)
OPENAI_BASE_URL        # Custom API endpoint (optional)
PORT                   # Server port (default: 8000)
LOG_LEVEL             # Logging level (default: INFO)
```

## Supported Websites

The agent supports 16 demo websites:

| Port | Project | Port | Project |
|------|---------|------|---------|
| 8000 | autocinema | 8008 | autoconnect |
| 8001 | autobooks | 8009 | autowork |
| 8002 | autozone | 8010 | autocalendar |
| 8003 | autodining | 8011 | autolist |
| 8004 | autocrm | 8012 | autodrive |
| 8005 | automail | 8013 | autohealth |
| 8006 | autodelivery | 8014 | autostats |
| 8007 | autolodge | 8015 | autodiscord |

## Key Improvements Over Monica (Baseline)

1. **Better HTML Pruning** - Strips non-essential elements while preserving all interactive elements and their attributes
2. **Structured DOM Analysis** - Builds intermediate representation of clickable/fillable elements
3. **Better Prompting** - Explicit step-by-step reasoning with element availability checks
4. **Credential Extraction** - Parses relevant_data and prompt for usernames/passwords/emails
5. **State Tracking** - Remembers previous actions and failures across steps

## Scoring

- **Task Completion (70%)**: Binary score based on DOM assertions
- **Speed (10%)**: Fewer actions is better
- **Cost (20%)**: Lower token usage is better

Target: >35% solve rate (vs current leader 30%)

## Development

### Adding a New Task Shortcut

1. Add pattern to `TASK_PATTERNS` in `config.py`
2. Implement builder in `shortcuts.py`
3. Add detection logic to `_try_shortcuts` in `agent.py`

### Improving LLM Reasoning

1. Edit system prompt in `prompts.py`
2. Add tool use in `agent.py` LLM loop
3. Test with `test_agent.py`

### Debugging

Enable debug logging:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

View logs:
```bash
docker logs -f <container_id>
```

## API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | GET | Health check |
| `/act` | POST | Execute task (main) |
| `/step` | POST | Execute task (alias) |
| `/costs` | GET | Get API cost summary |
| `/status` | GET | Get agent status |

## License

Bittensor Subnet 36 - Autoppia / IWA

## Support

For issues or questions, please open an issue on GitHub or contact the Bittensor community.
