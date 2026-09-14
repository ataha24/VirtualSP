"""Shared text-generation adapter; credentials stay inside session clients."""

class LLMError(RuntimeError):
    pass


async def complete(client, provider, model, prompt, max_tokens=4000):
    if client is None:
        raise LLMError("Case generation requires a running local model or a configured cloud provider.")
    try:
        messages = [{"role": "user", "content": prompt}]
        if provider == "openai":
            response = await client.responses.create(
                model=model, input=messages, max_output_tokens=max_tokens, store=False,
            )
            text = response.output_text
        elif provider == "anthropic":
            response = await client.messages.create(model=model, messages=messages, max_tokens=max_tokens)
            text = "".join(block.text for block in response.content if block.type == "text")
        elif provider in {"ollama", "huggingface"}:
            response = await client.chat_completions_create(
                model=model, messages=messages, max_tokens=max_tokens, temperature=0.5,
            )
            text = response["message"]["content"]
        else:
            response = await client.chat.completions.create(
                model=model, messages=messages, max_tokens=max_tokens,
            )
            text = response.choices[0].message.content
        if not text or not text.strip():
            raise ValueError("Empty output")
        return text.strip()
    except Exception:
        # Provider exception bodies may contain credentials or submitted material.
        raise LLMError("Model request failed. Check the provider, model, API key, quota, and connection.") from None
