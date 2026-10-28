"""Compare Gemini endpoints/settings without SDK retries or printing credentials."""
import argparse
import asyncio
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
from dotenv import dotenv_values
from openai import AsyncOpenAI

ROOT = Path(__file__).resolve().parents[1]
API = "https://generativelanguage.googleapis.com/v1beta"


def sanitize(value, key):
    text = json.dumps(value, ensure_ascii=False).replace(key, "[REDACTED]")
    text = re.sub(r"AIza[\w-]+", "[REDACTED]", text)
    return json.loads(text)


async def main(args):
    key = dotenv_values(ROOT / ".env").get("GEMINI_API_KEY")
    if not key:
        raise SystemExit("GEMINI_API_KEY is not configured; no requests made.")
    args.output.parent.mkdir(parents=True, exist_ok=True)

    async with AsyncOpenAI(api_key=key, base_url=API + "/openai/", max_retries=0, timeout=args.timeout) as sdk, httpx.AsyncClient(timeout=args.timeout) as native:
        probes = [
            ("original_short_256", "openai", {"max_tokens": 256, "reasoning_effort": "low"}),
            ("short_2048", "openai", {"max_tokens": 2048, "reasoning_effort": "low"}),
            ("short_pilot_settings", "openai", {"max_tokens": 2048, "reasoning_effort": "low", "temperature": 0.7}),
            ("native_short_pilot_settings", "native", {"maxOutputTokens": 2048, "temperature": 0.7, "thinkingConfig": {"thinkingLevel": "low"}}),
            ("native_minimal", "native", {"maxOutputTokens": 256}),
        ]
        for name, endpoint, settings in probes:
            record = {"probe": name, "endpoint": endpoint, "model": args.model,
                      "settings": settings, "started_at": datetime.now(timezone.utc).isoformat()}
            start = time.monotonic()
            try:
                if endpoint == "openai":
                    result = await sdk.chat.completions.create(model=args.model,
                        messages=[{"role": "user", "content": "Reply with only OK."}], **settings)
                    record.update(ok=True, text=result.choices[0].message.content,
                                  finish_reason=result.choices[0].finish_reason, returned_model=result.model)
                else:
                    response = await native.post(API + f"/models/{args.model}:generateContent",
                        headers={"x-goog-api-key": key},
                        json={"contents": [{"parts": [{"text": "Reply with only OK."}]}], "generationConfig": settings})
                    response.raise_for_status()
                    obj = response.json()
                    record.update(ok=True, candidates=obj.get("candidates"), returned_model=obj.get("modelVersion"))
            except Exception as error:
                response = getattr(error, "response", None)
                record.update(ok=False, error_type=type(error).__name__,
                              http_status=getattr(error, "status_code", None) or (response.status_code if response is not None else None))
                if response is not None:
                    try:
                        body = response.json()
                        record["provider_error"] = body.get("error", body) if isinstance(body, dict) else body
                    except (ValueError, TypeError):
                        record["non_json_error"] = True
                    record["response_headers"] = {k: v for k, v in response.headers.items()
                        if k.lower() in ("retry-after", "server", "x-request-id", "request-id", "x-goog-request-id", "x-guploader-uploadid")}
            record["elapsed_seconds"] = round(time.monotonic() - start, 2)
            record = sanitize(record, key)
            with args.output.open("a") as log:
                log.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(json.dumps(record, ensure_ascii=False), flush=True)
            if record.get("http_status") == 429:
                print("Quota error: skipping remaining probes to conserve the free allowance.", flush=True)
                break
            await asyncio.sleep(13)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="gemini-3.5-flash-lite")
    parser.add_argument("--timeout", type=float, default=45)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/gemini-diagnostics.jsonl")
    try:
        asyncio.run(main(parser.parse_args()))
    except KeyboardInterrupt:
        parser.exit(130, "Diagnostics interrupted.\n")
