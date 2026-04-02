"""
FastAPI entry point for the Bittensor Subnet 36 web automation agent.
"""
import os
import logging
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from models import AgentRequest, AgentResponse
from agent import WebAutomationAgent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Bittensor Subnet 36 Web Automation Agent",
    description="FastAPI agent for web automation tasks",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize agent
agent = None


@app.on_event("startup")
async def startup_event():
    """Initialize the agent on startup."""
    global agent

    api_key = os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("OPENAI_BASE_URL")

    if not api_key:
        logger.warning("OPENAI_API_KEY not set, agent will not be functional")

    agent = WebAutomationAgent(api_key=api_key, base_url=base_url)
    logger.info("Web Automation Agent initialized")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "bittensor-sn36-agent",
        "agent_ready": agent is not None,
    }


@app.post("/act")
async def act(request: AgentRequest) -> AgentResponse:
    """
    Main entry point for task execution.

    Takes a task request with:
    - task_id: Unique identifier for the task
    - prompt: Natural language instruction
    - url: Current page URL
    - snapshot_html: Full page HTML
    - screenshot: Optional base64 screenshot
    - step_index: Current step in the task
    - web_project_id: Website project identifier
    - history: Previous actions taken
    - relevant_data: Credentials and context data

    Returns a list of actions to execute.
    """
    if not agent:
        logger.error("Agent not initialized")
        raise HTTPException(status_code=500, detail="Agent not initialized")

    try:
        logger.info(f"Received task: {request.task_id}")
        logger.info(f"Prompt: {request.prompt[:100]}...")

        # Call agent
        response = agent.act(request)

        logger.info(f"Generated {len(response.actions)} actions")

        return response

    except Exception as e:
        logger.exception(f"Error processing task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/step")
async def step(request: AgentRequest) -> AgentResponse:
    """
    Alias for /act endpoint (same interface).
    Some validators may use this endpoint name.
    """
    return await act(request)


@app.get("/costs")
async def get_costs():
    """Get cost summary of API calls."""
    if not agent:
        raise HTTPException(status_code=500, detail="Agent not initialized")

    return agent.get_cost_summary()


@app.get("/status")
async def get_status():
    """Get agent status and statistics."""
    return {
        "status": "ready",
        "agent_initialized": agent is not None,
        "api_key_set": bool(os.getenv("OPENAI_API_KEY")),
        "base_url_set": bool(os.getenv("OPENAI_BASE_URL")),
    }


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.exception(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": str(exc)},
    )


if __name__ == "__main__":
    import uvicorn

    # Get port from environment or default to 8000
    port = int(os.getenv("PORT", 8000))

    logger.info(f"Starting server on port {port}")
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        log_level="info",
    )
