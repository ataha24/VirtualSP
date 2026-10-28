# Getting an API key

VirtualSP generates patient responses with a large language model, and it uses **your** model
account rather than a shared one. That keeps the hosted instance free to run and free to use, and
it means nobody else's usage is billed to you.

VirtualSP supports two providers, both with a free tier. Gemini needs no credit card.

!!! info "Where your key goes"
    The key is stored in your browser tab (`sessionStorage`) and sent with each request as an
    `X-LLM-Api-Key` header. The server passes it straight to the model provider you chose. It is
    never written to a database, never logged, and it disappears when you close the tab.

## Pick a provider

### Google Gemini — recommended

The most generous no-cost option, and it does not ask for a credit card.

1. Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey).
2. Sign in with a Google account.
3. Click **Create API key** and copy the value.
4. In VirtualSP, open **Settings → Model provider**, choose **Google Gemini**, and paste the key.

### Groq — free tier

Noticeably faster responses, which makes the encounter feel more like a real conversation.

1. Sign up at [console.groq.com/keys](https://console.groq.com/keys).
2. Click **Create API Key** and copy it — Groq shows it only once.
3. Select **Groq** in Settings and paste the key.

## Keeping your key safe

- **Prefer a free-tier key.** If the account has no billing attached, a leaked key cannot run up a bill.
- **Do not paste your key** into a shared document, a chat message, or a screenshot of Settings.
- **Use the Clear button** in Settings when you finish on a shared or library computer. Closing the
  tab also clears it.
- **Revoke rather than reuse** if you think a key was exposed. Every provider above lets you delete
  a key and issue a new one in seconds.
- **Create a separate key for VirtualSP** so you can revoke it without disturbing other projects.

## Costs

A typical encounter runs roughly 15–30 model calls, which stays inside both free allowances.

!!! warning "Not for real patient data"
    VirtualSP is a teaching simulator. Do not enter real patient information — anything you type is
    sent to a third-party model provider.

## Advanced: choosing a different model

Each provider has a sensible default model. To use a different one, type its identifier into the
**Model** field in Settings — for example `gemini-pro-latest` for Gemini, or
`openai/gpt-oss-20b` (faster) for Groq. Leave it blank to use the default.

The Gemini default is `gemini-3.5-flash-lite`. If you previously saved a Flash
model override, clear the **Model** field to use the Flash-Lite default.
