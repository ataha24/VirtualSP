"""
Stateless, tamper-evident session tokens.

Serverless functions are ephemeral, so encounter state cannot live in a
server-side dict. Instead the browser holds the state between turns and sends
it back, and the server signs it so a trainee cannot edit their own trust score
or mark symptoms as disclosed.

Token format:  <base64url(payload_json)>.<base64url(hmac_sha256)>

Only the *mutable* part of the encounter is carried. Everything static
(symptom text, persona, available studies) is rebuilt from the case, so tokens
stay small.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
from typing import Any, Dict, Optional


class InvalidSessionToken(Exception):
    """Raised when a token is malformed, truncated, or fails signature check."""


_EPHEMERAL_SECRET: Optional[bytes] = None


def _secret() -> bytes:
    """
    Signing key. Set SESSION_SECRET in production so tokens survive across
    deployments and across concurrent function instances.
    """
    global _EPHEMERAL_SECRET

    configured = os.getenv("SESSION_SECRET")
    if configured:
        return configured.encode("utf-8")

    if _EPHEMERAL_SECRET is None:
        _EPHEMERAL_SECRET = secrets.token_bytes(32)
        print(
            "⚠️  SESSION_SECRET is not set — using a random per-process key. "
            "Sessions will not survive a restart. Set SESSION_SECRET before deploying."
        )
    return _EPHEMERAL_SECRET


def _b64encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _b64decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    try:
        return base64.urlsafe_b64decode(text + padding)
    except Exception as exc:
        raise InvalidSessionToken("Malformed token encoding") from exc


def sign(payload: Dict[str, Any]) -> str:
    """Serialize and sign a session payload."""
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    signature = hmac.new(_secret(), body, hashlib.sha256).digest()
    return f"{_b64encode(body)}.{_b64encode(signature)}"


def verify(token: str) -> Dict[str, Any]:
    """Check a token's signature and return its payload."""
    if not token or not isinstance(token, str):
        raise InvalidSessionToken("Missing session token")

    parts = token.split(".")
    if len(parts) != 2:
        raise InvalidSessionToken("Malformed token")

    body = _b64decode(parts[0])
    provided = _b64decode(parts[1])
    expected = hmac.new(_secret(), body, hashlib.sha256).digest()

    if not hmac.compare_digest(provided, expected):
        raise InvalidSessionToken("Session token failed signature check")

    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise InvalidSessionToken("Malformed token payload") from exc

    if not isinstance(payload, dict):
        raise InvalidSessionToken("Malformed token payload")

    return payload


# ── State (de)serialization ───────────────────────────────────────────────────

_INTERPERSONAL_FLOATS = (
    "trust",
    "emotional_volatility",
    "defensiveness",
    "frustration",
    "health_literacy",
    "anxiety_baseline",
)

_INTERPERSONAL_BOOLS = ("rapport_established", "emotional_escalation")


def state_to_delta(state) -> Dict[str, Any]:
    """Capture everything about a PatientState that changes during an encounter."""
    interpersonal = {k: getattr(state.interpersonal, k) for k in _INTERPERSONAL_FLOATS}
    interpersonal.update({k: getattr(state.interpersonal, k) for k in _INTERPERSONAL_BOOLS})

    return {
        "turn_count": state.turn_count,
        "interpersonal": interpersonal,
        "disclosed": sorted(state.clinical.disclosed_symptoms),
        "studies": sorted(state.clinical.discovered_studies),
        "history": state.conversation_history,
    }


def apply_delta(state, delta: Dict[str, Any]) -> None:
    """
    Replay a delta onto a freshly initialized PatientState.

    The state must already have been built by DialogueEngine.initialize_session
    with the same case, so the symptom list and persona already match.
    """
    interpersonal = delta.get("interpersonal") or {}
    for key in _INTERPERSONAL_FLOATS:
        if key in interpersonal:
            setattr(state.interpersonal, key, float(interpersonal[key]))
    for key in _INTERPERSONAL_BOOLS:
        if key in interpersonal:
            setattr(state.interpersonal, key, bool(interpersonal[key]))
    state.interpersonal.clamp()

    disclosed = set(delta.get("disclosed") or [])
    state.clinical.disclosed_symptoms = set(disclosed)
    for symptom in state.clinical.symptom_timeline:
        symptom.disclosed = symptom.name in disclosed

    state.clinical.discovered_studies = set(delta.get("studies") or [])
    state.turn_count = int(delta.get("turn_count") or 0)
    state.conversation_history = list(delta.get("history") or [])


def restore_classifier(classifier, state) -> None:
    """
    Rebuild the classifier's repeated-question memory from the transcript.

    UtteranceClassifier tracks previously asked questions to detect repetition;
    that memory is derivable from conversation_history, so it is not carried in
    the token.
    """
    classifier._previous_questions = [
        entry.get("content", "")
        for entry in state.conversation_history
        if entry.get("role") == "trainee"
    ]
