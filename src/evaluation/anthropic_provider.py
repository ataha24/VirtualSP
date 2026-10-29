"""Claude as a study patient model, behind the chat-completions shape the studies use.

The study harness (LoggedClient, replay, request logs) speaks the OpenAI SDK's
chat.completions interface. This adapter calls Claude through the Anthropic SDK
and returns an equivalent ChatCompletion, so logging and replay are unchanged.

Current Claude models reject temperature, so the requested temperature is not
sent; the model runs at its default sampling.
"""
import time

import anthropic
import httpx
import openai
from openai.types.chat import ChatCompletion

# Low effort, like the low reasoning effort the Gemini runs request.
EFFORT = "low"

_FINISH_REASONS = {"end_turn": "stop", "stop_sequence": "stop", "max_tokens": "length", "refusal": "content_filter"}


class _Completions:
    def __init__(self, client):
        self.client = client

    async def create(self, model, messages, max_tokens, **_unsupported):
        system = [m["content"] for m in messages if m["role"] == "system"]
        rest = [{"role": m["role"], "content": m["content"]} for m in messages if m["role"] != "system"]
        if any(m["role"] == "system" for m in messages[len(system):]):
            raise ValueError("Only leading system messages are supported.")
        try:
            response = await self.client.messages.create(
                model=model, max_tokens=max_tokens, system="\n\n".join(system),
                messages=rest, output_config={"effort": EFFORT})
        except anthropic.APIConnectionError as error:
            # The studies' retry policy recognizes the OpenAI SDK's connection errors.
            raise openai.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com/v1/messages")) from error
        text = "".join(block.text for block in response.content if block.type == "text")
        return ChatCompletion.model_validate({
            "id": response.id, "created": int(time.time()), "model": response.model, "object": "chat.completion",
            "choices": [{"index": 0, "finish_reason": _FINISH_REASONS.get(response.stop_reason, response.stop_reason),
                         "message": {"role": "assistant", "content": text}}],
            "usage": {"prompt_tokens": response.usage.input_tokens, "completion_tokens": response.usage.output_tokens,
                      "total_tokens": response.usage.input_tokens + response.usage.output_tokens}})


class AnthropicChat:
    """Minimal AsyncOpenAI stand-in: chat.completions.create and async close."""
    def __init__(self, api_key, timeout):
        self.client = anthropic.AsyncAnthropic(api_key=api_key, max_retries=0, timeout=timeout)
        self.api_key = api_key
        self.chat = type("Chat", (), {"completions": _Completions(self.client)})()

    async def close(self):
        await self.client.close()
