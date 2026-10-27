"""
Calls to hosted OpenAI-compatible providers (Gemini, Groq), tuned for free tiers.

Free tiers cap tokens and requests per minute and per day. Two things keep an
encounter going within them:

- Reasoning models (Groq's gpt-oss, Gemini) are asked for low reasoning effort,
  which cuts the hidden tokens each turn spends without noticeably changing a
  short in-character reply.
- When a provider says "try again in N seconds", the call waits and retries
  itself, so a brief per-minute limit only looks like the patient taking a
  moment longer. Waits beyond the budget (a used-up daily limit, say) raise
  LLMRateLimitedError so the client can tell the trainee how long to wait.
"""

import asyncio
import re
from typing import Optional

import openai

# Longest a single call will wait out rate limits before giving up and letting
# the client show a countdown instead.
RATE_LIMIT_WAIT_BUDGET_SECONDS = 20.0

_UNIT_SECONDS = {"h": 3600.0, "m": 60.0, "s": 1.0, "ms": 0.001}

# Waits to try when the provider doesn't say how long (Gemini sometimes doesn't)
_UNKNOWN_WAIT_BACKOFF = (5.0, 10.0)


class LLMRateLimitedError(Exception):
    """The provider's rate limit needs a longer wait than we will hold a request for."""

    def __init__(self, retry_after: Optional[float], message: str):
        super().__init__(message)
        self.retry_after = retry_after


def retry_after_seconds(error: Exception) -> Optional[float]:
    """How long the provider asked us to wait, from the header or the message."""
    response = getattr(error, "response", None)
    header = response.headers.get("retry-after") if response is not None else None
    if header:
        try:
            return float(header)
        except ValueError:
            pass
    # Gemini's structured RetryInfo: 'retryDelay': '33s'
    delay = re.search(r"retryDelay['\"]?\s*:\s*['\"]([\d.]+)s", str(error))
    if delay:
        return float(delay.group(1))
    # Groq: "Please try again in 1m23.5s." Gemini: "Please retry in 37.4s."
    match = re.search(r"(?:try again|retry) in\s+((?:[\d.]+(?:h|ms|m|s))+)", str(error))
    if not match:
        return None
    total = sum(float(n) * _UNIT_SECONDS[u] for n, u in re.findall(r"([\d.]+)(h|ms|m|s)", match.group(1)))
    return total or None


def reasoning_kwargs(model: str) -> dict:
    """Low reasoning effort for the reasoning models we offer; nothing for others."""
    name = (model or "").lower()
    if "gpt-oss" in name or name.startswith("gemini"):
        return {"reasoning_effort": "low"}
    return {}


async def create_chat_completion(client, **params):
    """chat.completions.create with free-tier rate-limit handling (see module docstring)."""
    params = {**reasoning_kwargs(params.get("model", "")), **params}
    waited = 0.0
    unknown_waits = iter(_UNKNOWN_WAIT_BACKOFF)
    retried_transient = False
    while True:
        try:
            return await client.chat.completions.create(**params)
        except openai.RateLimitError as e:
            stated = retry_after_seconds(e)
            delay = stated if stated is not None else next(unknown_waits, None)
            if delay is None or waited + delay > RATE_LIMIT_WAIT_BUDGET_SECONDS:
                raise LLMRateLimitedError(stated, str(e)) from e
            await asyncio.sleep(delay + 0.25)
            waited += delay
        except openai.BadRequestError as e:
            # A model overridden in Settings may not accept reasoning_effort
            if "reasoning_effort" in params and "reasoning" in str(e).lower():
                params.pop("reasoning_effort")
                continue
            raise
        except (openai.APIConnectionError, openai.InternalServerError):
            if retried_transient:
                raise
            retried_transient = True
