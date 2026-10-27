import openai
import pytest

from src import hosted_llm
from src.hosted_llm import LLMRateLimitedError, create_chat_completion, retry_after_seconds

try:
    import httpx2 as httpx
except ImportError:  # older openai SDKs are built on httpx
    import httpx


def _error(cls, status, message, headers=None):
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    response = httpx.Response(status, request=request, headers=headers or {})
    return cls(message, response=response, body=None)


class FakeClient:
    """Raises the queued errors in order, then returns 'ok'."""

    def __init__(self, *errors):
        self.errors = list(errors)
        self.calls = []
        self.chat = self
        self.completions = self

    async def create(self, **params):
        self.calls.append(params)
        if self.errors:
            raise self.errors.pop(0)
        return "ok"


@pytest.fixture(autouse=True)
def no_real_sleep(monkeypatch):
    async def instant(_seconds):
        return None
    monkeypatch.setattr(hosted_llm.asyncio, "sleep", instant)


@pytest.mark.parametrize("message, expected", [
    ("Rate limit reached for model. Please try again in 7.66s. Need more tokens?", 7.66),
    ("Please try again in 1m23.5s.", 83.5),
    ("Please try again in 450ms.", 0.45),
    ("Resource exhausted. Please retry in 37.4s.", 37.4),
    ("Too many requests.", None),
])
def test_retry_after_parsed_from_provider_messages(message, expected):
    error = _error(openai.RateLimitError, 429, message)
    assert retry_after_seconds(error) == pytest.approx(expected) if expected else retry_after_seconds(error) is None


def test_retry_after_header_wins():
    error = _error(openai.RateLimitError, 429, "Please try again in 9s.", headers={"retry-after": "3"})
    assert retry_after_seconds(error) == 3.0


@pytest.mark.asyncio
async def test_short_rate_limit_is_waited_out():
    client = FakeClient(_error(openai.RateLimitError, 429, "Please try again in 4s."))
    assert await create_chat_completion(client, model="openai/gpt-oss-120b", messages=[]) == "ok"
    assert len(client.calls) == 2


@pytest.mark.asyncio
async def test_long_rate_limit_is_handed_back():
    client = FakeClient(_error(openai.RateLimitError, 429, "Please try again in 12m30s."))
    with pytest.raises(LLMRateLimitedError) as info:
        await create_chat_completion(client, model="openai/gpt-oss-120b", messages=[])
    assert info.value.retry_after == pytest.approx(750)


@pytest.mark.asyncio
async def test_low_reasoning_effort_requested_and_dropped_if_rejected():
    client = FakeClient(_error(openai.BadRequestError, 400, "reasoning_effort is not supported for this model"))
    assert await create_chat_completion(client, model="gemini-flash-lite-latest", messages=[]) == "ok"
    assert client.calls[0]["reasoning_effort"] == "low"
    assert "reasoning_effort" not in client.calls[1]


@pytest.mark.asyncio
async def test_non_reasoning_models_get_no_effort_setting():
    client = FakeClient()
    await create_chat_completion(client, model="some-other-model", messages=[])
    assert "reasoning_effort" not in client.calls[0]


def test_retry_after_from_gemini_retry_info():
    message = "Error code: 429 - [{'error': {'code': 429, 'status': 'RESOURCE_EXHAUSTED', 'details': [{'@type': 'type.googleapis.com/google.rpc.RetryInfo', 'retryDelay': '33s'}]}}]"
    assert retry_after_seconds(_error(openai.RateLimitError, 429, message)) == 33.0


@pytest.mark.asyncio
async def test_rate_limit_without_stated_wait_backs_off_then_hands_back():
    client = FakeClient(*[_error(openai.RateLimitError, 429, "Resource has been exhausted.") for _ in range(3)])
    with pytest.raises(LLMRateLimitedError) as info:
        await create_chat_completion(client, model="gemini-flash-lite-latest", messages=[])
    assert len(client.calls) == 3  # two backoff retries (5s, 10s), then give up
    assert info.value.retry_after is None
