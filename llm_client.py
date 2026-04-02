"""
OpenAI-compatible LLM client with retry logic and cost tracking.
"""
import os
import json
import logging
from typing import Optional, Dict, Any
import httpx
from openai import OpenAI, APIError, RateLimitError
from config import DEFAULT_MODEL, LLM_TEMPERATURE, LLM_MAX_TOKENS, MAX_RETRIES, RETRY_DELAY

logger = logging.getLogger(__name__)


class CostTracker:
    """Track API costs for cost-aware optimization."""

    # Approximate costs per million tokens
    COSTS = {
        "gpt-4o": {
            "input": 2.50,
            "output": 10.00,
        },
        "gpt-4o-mini": {
            "input": 0.15,
            "output": 0.60,
        },
        "gpt-4": {
            "input": 3.00,
            "output": 6.00,
        },
        "gpt-3.5-turbo": {
            "input": 0.50,
            "output": 1.50,
        },
    }

    def __init__(self):
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_cost = 0.0

    def add_usage(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """Record token usage and return cost."""
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens

        costs = self.COSTS.get(model, self.COSTS["gpt-4o-mini"])

        input_cost = (input_tokens / 1_000_000) * costs["input"]
        output_cost = (output_tokens / 1_000_000) * costs["output"]
        step_cost = input_cost + output_cost

        self.total_cost += step_cost

        logger.info(
            f"Token usage - Input: {input_tokens}, Output: {output_tokens}, Cost: ${step_cost:.4f}"
        )

        return step_cost

    def get_summary(self) -> Dict[str, Any]:
        """Get cost summary."""
        return {
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_cost": f"${self.total_cost:.4f}",
        }


class LLMClient:
    """Client for calling OpenAI-compatible APIs."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: str = DEFAULT_MODEL,
    ):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL")
        self.model = model
        self.cost_tracker = CostTracker()

        # Initialize OpenAI client
        if self.base_url:
            self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        else:
            self.client = OpenAI(api_key=self.api_key)

    def call(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = LLM_MAX_TOKENS,
        temperature: float = LLM_TEMPERATURE,
        retries: int = MAX_RETRIES,
    ) -> Optional[Dict[str, Any]]:
        """
        Call the LLM and return parsed JSON response.

        Returns the parsed JSON object or None on failure.
        """
        for attempt in range(retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=temperature,
                    max_tokens=max_tokens,
                    response_format={"type": "json_object"},
                )

                # Track costs
                if response.usage:
                    self.cost_tracker.add_usage(
                        self.model,
                        response.usage.prompt_tokens,
                        response.usage.completion_tokens,
                    )

                # Parse response
                content = response.choices[0].message.content
                result = json.loads(content)

                logger.info(f"LLM call successful: {self.model}")
                return result

            except RateLimitError as e:
                logger.warning(f"Rate limited, attempt {attempt + 1}/{retries}: {e}")
                if attempt < retries - 1:
                    import time
                    time.sleep(RETRY_DELAY * (attempt + 1))
                    continue
                else:
                    logger.error(f"Max retries exceeded for rate limit")
                    return None

            except APIError as e:
                logger.error(f"API error on attempt {attempt + 1}/{retries}: {e}")
                if attempt < retries - 1:
                    import time
                    time.sleep(RETRY_DELAY)
                    continue
                else:
                    logger.error(f"Max retries exceeded")
                    return None

            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON response: {e}")
                return None

            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                if attempt < retries - 1:
                    import time
                    time.sleep(RETRY_DELAY)
                    continue
                else:
                    return None

        return None

    def call_raw(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = LLM_MAX_TOKENS,
        temperature: float = LLM_TEMPERATURE,
    ) -> Optional[str]:
        """Call the LLM and return raw text response."""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )

            # Track costs
            if response.usage:
                self.cost_tracker.add_usage(
                    self.model,
                    response.usage.prompt_tokens,
                    response.usage.completion_tokens,
                )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"Error calling LLM: {e}")
            return None

    def get_cost_summary(self) -> Dict[str, Any]:
        """Get cost summary."""
        return self.cost_tracker.get_summary()
