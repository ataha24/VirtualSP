"""
FastAPI Application for SP Simulation

Provides REST endpoints for:
- Session management
- Turn processing
- State inspection (debug)
- Transcript export
"""

from fastapi import Depends, FastAPI, Header, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dataclasses import dataclass
from typing import Optional, List, Dict
from pathlib import Path
import os
import json
import tempfile
import shutil
import time
from dotenv import load_dotenv

from .session_token import (
    InvalidSessionToken,
    apply_delta,
    restore_classifier,
    sign,
    state_to_delta,
    verify,
)

load_dotenv()

# Initialize FastAPI
app = FastAPI(
    title="Stateful SP Simulation",
    description="Standardized Patient Simulation with Consequence Modeling",
    version="0.1.0",
)

# CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic models for API
class StartSessionRequest(BaseModel):
    case_id: str
    trainee_id: Optional[str] = "anonymous"
    provider: Optional[str] = None
    model: Optional[str] = None
    difficulty: Optional[int] = None


class StartSessionResponse(BaseModel):
    session: str            # signed, tamper-evident encounter state
    session_id: str         # short opaque id, for transcript labelling only
    patient_name: str
    opening_statement: str


class SessionRequest(BaseModel):
    """Any request that just needs to resume an existing encounter."""
    session: str


class StartRAGSessionRequest(BaseModel):
    case_query: str
    difficulty: Optional[int] = 6
    persona_preset: Optional[str] = "guarded"  # cooperative | guarded | anxious
    corpus_file_paths: Optional[List[str]] = None
    corpus_id: Optional[str] = None
    trainee_id: Optional[str] = "anonymous"
    provider: Optional[str] = None
    model: Optional[str] = None


class RAGCasePreviewRequest(BaseModel):
    case_query: str
    difficulty: Optional[int] = 6
    persona_preset: Optional[str] = "guarded"
    corpus_file_paths: Optional[List[str]] = None
    corpus_id: Optional[str] = None


class TurnRequest(BaseModel):
    session: str
    trainee_utterance: str


class TurnResponse(BaseModel):
    session: str            # refreshed token; the client must store this
    patient_response: str
    turn_number: int
    classification: Optional[dict] = None
    state_changes: Optional[dict] = None
    emotional_event: Optional[str] = None
    debug: Optional[dict] = None
    discovered_studies: List[str] = Field(default_factory=list)
    discovered_study: Optional[str] = None
    unspecified_study_request: Optional[str] = None
    rag_sources: Optional[List[dict]] = None


class StateResponse(BaseModel):
    session_id: str
    turn_count: int
    clinical: dict
    interpersonal: dict
    social: dict


class TranscriptEntry(BaseModel):
    role: str
    content: str
    classification: Optional[dict] = None


class TranscriptionResponse(BaseModel):
    text: str
    success: bool
    error: Optional[str] = None


# Initialize components (lazy loading)
_cases = {}
_retriever = None
_vector_store = None          # shared VectorStore instance used by ResponseGenerator
_uploaded_corpora: Dict[str, dict] = {}

# RAG is disabled on read-only/serverless deployments, where the knowledge index
# is not bundled. It stays on by default for local use.
RAG_ENABLED = os.getenv("RAG_ENABLED", "true").lower() == "true"

RAG_CORPUS_TTL_SECONDS = int(os.getenv("RAG_CORPUS_TTL_SECONDS", "3600"))
RAG_CORPUS_MAX_FILES = int(os.getenv("RAG_CORPUS_MAX_FILES", "12"))
RAG_CORPUS_MAX_FILE_BYTES = int(os.getenv("RAG_CORPUS_MAX_FILE_BYTES", str(8 * 1024 * 1024)))


# Hosted providers sometimes hold a request open instead of failing (seen with
# overloaded Gemini models), so each attempt is bounded. Retries for the
# OpenAI-compatible providers, including waiting out rate limits, are done by
# src/hosted_llm.py, so the SDK's own retries are off for those clients.
HOSTED_LLM_TIMEOUT_SECONDS = 12
HOSTED_LLM_MAX_RETRIES = 1


def build_llm_client(
    provider: str,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
):
    """
    Build configured LLM client and resolved model identifier.

    api_key/base_url, when supplied, come from the caller's own credentials and
    take precedence over server environment variables. They are never logged or
    persisted.
    """
    llm_client = None
    resolved_model = model

    if provider == "ollama":
        resolved_model = resolved_model or os.getenv("OLLAMA_MODEL", "llama3.2")
        try:
            from ..engine.ollama_client import OllamaClient
            url = base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
            llm_client = OllamaClient(base_url=url)
        except ModuleNotFoundError:
            # Merge-safe fallback: keep provider default but run without an LLM client.
            llm_client = None
    elif provider == "openai":
        try:
            import openai
            resolved_model = resolved_model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
            url = base_url or os.getenv("OPENAI_BASE_URL")
            key = api_key or os.getenv("OPENAI_API_KEY")
            if url:
                llm_client = openai.AsyncOpenAI(
                    api_key=key or "local",
                    base_url=url,
                    timeout=HOSTED_LLM_TIMEOUT_SECONDS,
                    max_retries=0,
                )
            elif key:
                llm_client = openai.AsyncOpenAI(
                    api_key=key,
                    timeout=HOSTED_LLM_TIMEOUT_SECONDS,
                    max_retries=0,
                )
        except Exception:
            llm_client = None
    elif provider == "llama_cpp":
        try:
            import openai
            resolved_model = resolved_model or os.getenv("LLAMA_CPP_MODEL", "tinyllama")
            url = base_url or os.getenv("LLAMA_CPP_BASE_URL", "http://127.0.0.1:8080/v1")
            key = api_key or os.getenv("LLAMA_CPP_API_KEY", "local")
            llm_client = openai.AsyncOpenAI(api_key=key, base_url=url)
        except Exception:
            llm_client = None
    elif provider == "anthropic":
        try:
            import anthropic
            resolved_model = resolved_model or os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5")
            key = api_key or os.getenv("ANTHROPIC_API_KEY")
            if key:
                llm_client = anthropic.AsyncAnthropic(
                    api_key=key,
                    timeout=HOSTED_LLM_TIMEOUT_SECONDS,
                    max_retries=HOSTED_LLM_MAX_RETRIES,
                )
        except Exception:
            llm_client = None
    elif provider == "huggingface":
        try:
            from ..engine.huggingface_client import HuggingFaceClient
            resolved_model = resolved_model or os.getenv("HUGGINGFACE_MODEL", "meta-llama/Llama-3.1-8B-Instruct:fastest")
            llm_client = HuggingFaceClient(model_name=resolved_model, api_key=api_key)
        except Exception:
            llm_client = None

    return llm_client, resolved_model


@dataclass
class LLMCredentials:
    """Per-request LLM credentials supplied by the caller's browser."""
    provider: Optional[str] = None
    model: Optional[str] = None
    api_key: Optional[str] = None
    base_url: Optional[str] = None


# Base URLs a caller may route their key to. The server makes the outbound
# request, so accepting arbitrary URLs would let any visitor use a public
# deployment to reach internal or third-party hosts (SSRF). These match the
# provider presets in web/app.js.
ALLOWED_LLM_BASE_URLS = {
    "https://generativelanguage.googleapis.com/v1beta/openai/",  # Google Gemini
    "https://api.groq.com/openai/v1",                            # Groq
}


def credentials_from_headers(
    x_llm_provider: Optional[str] = Header(default=None),
    x_llm_model: Optional[str] = Header(default=None),
    x_llm_api_key: Optional[str] = Header(default=None),
    x_llm_base_url: Optional[str] = Header(default=None),
) -> LLMCredentials:
    """
    Read bring-your-own-key credentials from request headers.

    Headers are used rather than the JSON body so keys never land in request
    logs that record bodies, and so they are easy to strip at a proxy.
    """
    # Browsers may only use the tested providers (Gemini and Groq, both via
    # their OpenAI-compatible endpoints). Requests without these headers use
    # the server's own configuration, which is how local backends still work.
    if x_llm_provider and (x_llm_provider != "openai" or x_llm_base_url not in ALLOWED_LLM_BASE_URLS):
        raise HTTPException(status_code=400, detail="Only Google Gemini and Groq are supported")
    if x_llm_base_url and x_llm_base_url not in ALLOWED_LLM_BASE_URLS:
        raise HTTPException(status_code=400, detail="Unsupported LLM base URL")
    return LLMCredentials(
        provider=x_llm_provider or None,
        model=x_llm_model or None,
        api_key=x_llm_api_key or None,
        base_url=x_llm_base_url or None,
    )


def create_engine(
    provider: Optional[str] = None,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
):
    """
    Build a DialogueEngine for a single request.

    Engines are never cached across requests: each caller brings their own API
    key, so a shared instance would leak one caller's credentials into another
    caller's turn.
    """
    from ..classifiers.classifier import UtteranceClassifier
    from ..engine.engine import DialogueEngine
    from ..engine.generator import ResponseGenerator

    provider = provider or os.getenv("DEFAULT_LLM_PROVIDER", "ollama")
    llm_client, resolved_model = build_llm_client(
        provider=provider, model=model, api_key=api_key, base_url=base_url
    )

    if not llm_client:
        # Fall back to no-client (heuristic behaviour)
        resolved_model = None

    classifier = UtteranceClassifier(llm_client=llm_client, provider=provider, model=resolved_model)
    generator = ResponseGenerator(
        llm_client=llm_client, provider=provider, model=resolved_model,
        retriever=get_vector_store(),
    )
    return DialogueEngine(
        classifier=classifier,
        generator=generator,
        retriever=get_retriever() if RAG_ENABLED else None,
        rag_enabled=RAG_ENABLED,
    )


def engine_for(creds: "LLMCredentials", provider: Optional[str] = None, model: Optional[str] = None):
    """Build an engine from caller credentials, falling back to request fields."""
    return create_engine(
        provider=creds.provider or provider,
        model=creds.model or model,
        api_key=creds.api_key,
        base_url=creds.base_url,
    )


def issue_session(
    case,
    state,
    trainee_id: Optional[str],
    difficulty: Optional[int],
    embed_case: bool = False,
    extra: Optional[dict] = None,
    session_id: Optional[str] = None,
) -> str:
    """
    Mint a signed token carrying everything needed to resume this encounter.

    Predefined cases are referenced by id and reloaded from disk. Dynamically
    generated (RAG) cases have no file on disk, so they travel inside the token.
    """
    import uuid

    payload = {
        "v": 1,
        "sid": session_id or str(uuid.uuid4())[:8],
        "trainee_id": trainee_id or "anonymous",
        "difficulty": difficulty,
        "state": state_to_delta(state),
    }
    if embed_case:
        payload["case"] = case.to_full_dict()
    else:
        payload["case_id"] = case.case_id
    if extra:
        payload["extra"] = extra
    return sign(payload)


def resume_session(token: str, creds: "LLMCredentials"):
    """
    Rebuild the engine, case, and patient state from a signed token.

    Returns (engine, case, payload). Raises 401 if the token was tampered with.
    """
    try:
        payload = verify(token)
    except InvalidSessionToken as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    embedded = payload.get("case")
    if embedded:
        from ..models.case import Case
        case = Case.from_dict(embedded)
    else:
        case = load_case(payload.get("case_id") or "")

    if not case:
        raise HTTPException(status_code=404, detail="Case for this session is no longer available")

    engine = engine_for(creds)
    engine.initialize_session(case, difficulty_override=payload.get("difficulty"))
    apply_delta(engine.state, payload.get("state") or {})
    restore_classifier(engine.classifier, engine.state)
    return engine, case, payload


def reissue_session(engine, case, payload: dict) -> str:
    """Re-sign a session after a turn has mutated its state."""
    return issue_session(
        case=case,
        state=engine.state,
        trainee_id=payload.get("trainee_id"),
        difficulty=payload.get("difficulty"),
        embed_case="case" in payload,
        extra=payload.get("extra"),
        session_id=payload.get("sid"),
    )


def get_retriever():
    global _retriever
    if _retriever is None:
        from ..rag.retriever import create_default_retriever
        _retriever = create_default_retriever()
    return _retriever


def get_vector_store():
    """Return the singleton VectorStore, initialising the backend on first call."""
    global _vector_store
    if not RAG_ENABLED:
        return None
    if _vector_store is None:
        from ..rag.vector_store import VectorStore
        _vector_store = VectorStore()
        _vector_store.initialize()
    return _vector_store


@app.on_event("startup")
async def startup_rag():
    """On server start: initialise the VectorStore and ingest all web sources if empty."""
    if os.getenv("RAG_ENABLED", "true").lower() != "true":
        print("[RAG] RAG disabled via RAG_ENABLED – skipping startup ingestion.")
        return

    print("[RAG] Initialising vector store…")
    store = get_vector_store()   # creates + initialises ChromaDB / TF-IDF backend

    if store.is_populated():
        counts = store.get_collection_counts()
        print(f"[RAG] Vector store already populated: {counts}")
        return

    print("[RAG] Vector store empty – ingesting configured web sources…")
    try:
        from ..rag.ingestion import ingest_all_sources
        chunks = await ingest_all_sources()
        added = store.add_chunks(chunks)
        print(f"[RAG] Startup ingestion complete: {added} chunks added from {len(chunks)} raw chunks.")
    except Exception as exc:
        print(f"[RAG] Startup ingestion failed: {exc}")


def build_rag_case(
    case_query: str,
    difficulty: int = 6,
    persona_preset: str = "guarded",
    corpus_file_paths: Optional[List[str]] = None,
    corpus_id: Optional[str] = None,
):
    from ..rag.case_builder import RAGCaseBuilder
    from ..rag.corpus import build_ephemeral_retriever

    corpus_paths = _resolve_request_corpus_paths(
        corpus_id=corpus_id,
        corpus_file_paths=corpus_file_paths,
    )

    if not corpus_paths:
        builder = RAGCaseBuilder(retriever=get_retriever())
        return builder.build_case(
            query=case_query,
            difficulty=difficulty,
            persona_preset=persona_preset,
        )

    # Build a request-scoped retriever from user-provided corpus files.
    with tempfile.TemporaryDirectory(prefix="virtualsp_user_corpus_") as temp_dir:
        retriever = build_ephemeral_retriever(
            corpus_paths=corpus_paths,
            base_dir=Path(temp_dir),
            top_k=int(os.getenv("RAG_TOP_K", "4")),
            min_score=float(os.getenv("RAG_MIN_SCORE", "0.15")),
        )
        builder = RAGCaseBuilder(retriever=retriever)
        return builder.build_case(
            query=case_query,
            difficulty=difficulty,
            persona_preset=persona_preset,
        )


def _purge_expired_uploaded_corpora() -> None:
    now = time.time()
    expired = []
    for corpus_id, payload in _uploaded_corpora.items():
        created_at = float(payload.get("created_at", 0.0))
        if now - created_at > RAG_CORPUS_TTL_SECONDS:
            expired.append(corpus_id)

    for corpus_id in expired:
        payload = _uploaded_corpora.pop(corpus_id, None)
        if not payload:
            continue
        temp_dir = payload.get("temp_dir")
        if temp_dir:
            shutil.rmtree(temp_dir, ignore_errors=True)


def _resolve_request_corpus_paths(
    corpus_id: Optional[str],
    corpus_file_paths: Optional[List[str]],
) -> List[str]:
    _purge_expired_uploaded_corpora()
    direct_paths = [p.strip() for p in (corpus_file_paths or []) if p and p.strip()]

    if not corpus_id:
        return direct_paths

    payload = _uploaded_corpora.get(corpus_id)
    if not payload:
        raise ValueError("Invalid or expired corpus_id. Re-upload the corpus files and try again.")

    merged = direct_paths + [str(p) for p in payload.get("paths", [])]
    deduped: List[str] = []
    seen = set()
    for path in merged:
        if path in seen:
            continue
        seen.add(path)
        deduped.append(path)
    return deduped


def load_case(case_id: str):
    """Load case from file"""
    global _cases
    if case_id in _cases:
        return _cases[case_id]
    
    from ..models.case import Case
    
    cases_dir = Path(__file__).parent.parent.parent / "data" / "cases"
    
    # Search all JSON files for matching case_id
    for f in cases_dir.glob("*.json"):
        try:
            with open(f) as fp:
                data = json.load(fp)
                # Match by case_id in file OR by filename stem
                if data.get("case_id") == case_id or f.stem == case_id or case_id in f.stem or case_id in data.get("case_id", ""):
                    case = Case.from_json(str(f))
                    _cases[case_id] = case
                    return case
        except:
            continue
    
    return None



# Routes

@app.get("/")
async def root():
    """Serve the web interface"""
    web_dir = Path(__file__).parent.parent.parent / "web"
    return FileResponse(web_dir / "index.html")


@app.get("/how-it-works")
async def how_it_works():
    """Serve the interactive walkthrough of an encounter"""
    web_dir = Path(__file__).parent.parent.parent / "web"
    return FileResponse(web_dir / "how-it-works.html")


@app.get("/api/cases")
async def list_cases():
    """List available cases with full metadata for frontend"""
    cases_dir = Path(__file__).parent.parent.parent / "data" / "cases"
    cases = []
    
    for f in cases_dir.glob("*.json"):
        try:
            with open(f) as fp:
                data = json.load(fp)
                
                # Build briefing/OSCE-style info
                persona = data.get("persona", {})
                briefing = data.get("briefing", {})
                
                cases.append({
                    "case_id": f.stem,
                    "diagnosis": data.get("diagnosis", "Unknown"),
                    "difficulty": data.get("difficulty", 5),
                    # Display fields (vague descriptions for case selection)
                    "display_category": data.get("display_category", "Clinical Case"),
                    "display_presentation": data.get("display_presentation", "Standardized patient encounter"),
                    # Hints for the hint button
                    "hints": data.get("hints", []),
                    # OSCE-style briefing data
                    "briefing": {
                        "patient_name": persona.get("name", "Unknown Patient"),
                        "age": persona.get("age", 0),
                        "gender": persona.get("gender", "Unknown"),
                        "occupation": persona.get("occupation", ""),
                        "chief_complaint_preview": data.get("chief_complaint", "")[:100],
                        "vitals": briefing.get("vitals", {
                            "bp": "138/88 mmHg",
                            "hr": "82 bpm",
                            "rr": "16/min",
                            "temp": "36.8°C",
                            "o2_sat": "98% RA"
                        }),
                        "setting": briefing.get("setting", "Outpatient Neurology Clinic"),
                        "instructions": briefing.get("instructions", [
                            "Take a focused history",
                            "Establish rapport with the patient",
                            "Identify key neurological symptoms"
                        ])
                    }
                })
        except Exception as e:
            print(f"Error loading case {f}: {e}")
            continue
    
    return {"cases": cases}


@app.post("/api/transcribe", response_model=TranscriptionResponse)
async def transcribe_audio(audio: UploadFile = File(...)):
    """
    Transcribe audio using Whisper.
    
    Accepts audio files (webm, wav, mp3, m4a, ogg).
    Returns transcribed text.
    """
    # Transcription still reads its key from the server environment, so it is
    # unavailable on the bring-your-own-key deployment. Say so plainly rather
    # than surfacing a backend error to a trainee.
    if not os.getenv("OPENAI_API_KEY"):
        return TranscriptionResponse(
            text="",
            success=False,
            error="Voice input isn't available on the hosted version. Type your question instead, "
                  "or run VirtualSP locally with an OpenAI key to enable it.",
        )

    try:
        from ..speech.transcriber import get_transcriber

        # Read audio data
        audio_data = await audio.read()
        
        # Get file format from filename or content type
        filename = audio.filename or "audio.webm"
        format = filename.split(".")[-1] if "." in filename else "webm"
        
        # Transcribe
        transcriber = get_transcriber()
        text = await transcriber.transcribe(audio_data, format=format)
        
        return TranscriptionResponse(text=text, success=True)
        
    except Exception as e:
        return TranscriptionResponse(text="", success=False, error=str(e))


@app.post("/api/session/start", response_model=StartSessionResponse)
async def start_session(
    request: StartSessionRequest,
    creds: LLMCredentials = Depends(credentials_from_headers),
):
    """Start a new simulation session"""
    case = load_case(request.case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case not found: {request.case_id}")

    import uuid

    engine = engine_for(creds, provider=request.provider, model=request.model)
    state = engine.initialize_session(case, difficulty_override=request.difficulty)

    session_id = str(uuid.uuid4())[:8]
    token = issue_session(
        case=case,
        state=state,
        trainee_id=request.trainee_id,
        difficulty=request.difficulty,
        session_id=session_id,
    )

    return StartSessionResponse(
        session=token,
        session_id=session_id,
        patient_name=case.persona.name if case.persona else "Patient",
        opening_statement=case.chief_complaint,
    )


@app.post("/api/cases/rag/preview")
async def preview_rag_case(request: RAGCasePreviewRequest):
    """
    Build a dynamic case packet from RAG without starting a session.
    """
    try:
        packet = build_rag_case(
            case_query=request.case_query,
            difficulty=request.difficulty or 6,
            persona_preset=request.persona_preset or "guarded",
            corpus_file_paths=request.corpus_file_paths,
            corpus_id=request.corpus_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    case = packet.case
    return {
        "case_id": case.case_id,
        "query": packet.query,
        "diagnosis": case.diagnosis,
        "localization": case.localization,
        "difficulty": case.difficulty,
        "chief_complaint": case.chief_complaint,
        "symptoms": [
            {
                "name": s.name,
                "description": s.layperson_description,
                "onset": s.onset,
                "requires_trust": s.requires_trust,
                "requires_specific_question": s.requires_specific_question,
            }
            for s in case.symptoms
        ],
        "retrieved_sources": packet.retrieved_sources,
    }


@app.post("/api/session/start_rag", response_model=StartSessionResponse)
async def start_rag_session(
    request: StartRAGSessionRequest,
    creds: LLMCredentials = Depends(credentials_from_headers),
):
    """
    Start a session from a dynamically generated RAG case packet.
    """
    import uuid

    try:
        packet = build_rag_case(
            case_query=request.case_query,
            difficulty=request.difficulty or 6,
            persona_preset=request.persona_preset or "guarded",
            corpus_file_paths=request.corpus_file_paths,
            corpus_id=request.corpus_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    case = packet.case
    session_id = str(uuid.uuid4())[:8]

    engine = engine_for(creds, provider=request.provider, model=request.model)
    state = engine.initialize_session(case, difficulty_override=case.difficulty)

    token = issue_session(
        case=case,
        state=state,
        trainee_id=request.trainee_id,
        difficulty=case.difficulty,
        embed_case=True,          # generated case has no file on disk to reload
        session_id=session_id,
        extra={
            "rag_case_query": request.case_query,
            "rag_retrieved_sources": packet.retrieved_sources,
            "rag_corpus_file_paths": request.corpus_file_paths or [],
            "rag_corpus_id": request.corpus_id,
        },
    )

    return StartSessionResponse(
        session=token,
        session_id=session_id,
        patient_name=case.persona.name if case.persona else "Patient",
        opening_statement=case.chief_complaint,
    )


@app.post("/api/session/turn", response_model=TurnResponse)
async def process_turn(
    request: TurnRequest,
    creds: LLMCredentials = Depends(credentials_from_headers),
):
    """Process a single conversational turn"""
    engine, case, payload = resume_session(request.session, creds)

    from ..engine.generator import LLMUnavailableError
    from ..hosted_llm import LLMRateLimitedError

    try:
        result = await engine.process_turn(request.trainee_utterance)
    except LLMRateLimitedError as e:
        # Longer than we'll hold the request. No new token is issued, so the
        # client can resend the same message once the limit resets. With no
        # stated wait, suggest 30s: per-minute windows reset within a minute.
        retry_after = round(e.retry_after) if e.retry_after else 30
        raise HTTPException(
            status_code=429,
            detail={"message": "The model provider's free-tier limit was reached.", "retry_after": retry_after},
            headers={"Retry-After": str(retry_after)} if retry_after else None,
        )
    except LLMUnavailableError as e:
        # No new session token is issued, so the encounter is unchanged and the
        # trainee can simply resend. 502: the upstream model provider failed.
        raise HTTPException(status_code=502, detail=f"The model provider didn't respond: {str(e)[:300]}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    include_debug = os.getenv("RAG_DEBUG_SOURCES", "true").lower() == "true"
    debug_payload = None
    if include_debug:
        debug_payload = {
            "retrieval_used": getattr(result, 'retrieval_used', False),
            "retrieved_sources": getattr(result, 'retrieved_sources', []) or [],
            "guardrail_actions": getattr(result, 'guardrail_actions', []) or [],
        }

    return TurnResponse(
        session=reissue_session(engine, case, payload),
        patient_response=result.patient_response,
        turn_number=engine.state.turn_count,
        classification=result.classification.to_dict(),
        state_changes=result.state_changes,
        emotional_event=result.emotional_event,
        debug=debug_payload,
        discovered_study=getattr(result, 'discovered_study', None),
        discovered_studies=getattr(result, 'discovered_studies', []),
        unspecified_study_request=getattr(result, 'unspecified_study_request', None),
        rag_sources=getattr(result, 'rag_sources', None),
    )


@app.post("/api/session/state", response_model=StateResponse)
async def get_session_state(
    request: SessionRequest,
    creds: LLMCredentials = Depends(credentials_from_headers),
):
    """Get current session state (for debugging/evaluation)"""
    engine, _case, payload = resume_session(request.session, creds)
    state = engine.state

    return StateResponse(
        session_id=payload.get("sid", ""),
        turn_count=state.turn_count,
        clinical={
            "diagnosis": state.clinical.diagnosis,
            "disclosed_symptoms": list(state.clinical.disclosed_symptoms),
            "total_symptoms": len(state.clinical.symptom_timeline),
            "undisclosed": [s.name for s in state.clinical.get_undisclosed_symptoms()],
        },
        interpersonal={
            "trust": state.interpersonal.trust,
            "frustration": state.interpersonal.frustration,
            "disclosure_level": state.interpersonal.get_disclosure_level().value,
            "emotional_escalation": state.interpersonal.emotional_escalation,
            "rapport_established": state.interpersonal.rapport_established,
        },
        social={
            "stressors": state.social.sdoh_stressors,
        },
    )


@app.post("/api/session/transcript")
async def get_transcript(
    request: SessionRequest,
    creds: LLMCredentials = Depends(credentials_from_headers),
):
    """Export conversation transcript"""
    engine, case, payload = resume_session(request.session, creds)
    extra = payload.get("extra") or {}

    return {
        "session_id": payload.get("sid", ""),
        "case_id": case.case_id,
        "diagnosis": case.diagnosis,
        "rag_case_query": extra.get("rag_case_query"),
        "rag_retrieved_sources": extra.get("rag_retrieved_sources", []),
        "rag_corpus_file_paths": extra.get("rag_corpus_file_paths", []),
        "rag_corpus_id": extra.get("rag_corpus_id"),
        "transcript": engine.state.conversation_history,
        "final_state": engine.state.to_dict(),
    }


@app.post("/api/session/studies")
async def get_studies(
    request: SessionRequest,
    creds: LLMCredentials = Depends(credentials_from_headers),
):
    """Return available labs and imaging discovered so far in this encounter"""
    engine, case, _payload = resume_session(request.session, creds)

    studies = getattr(case, 'available_studies', {})
    discovered = engine.state.clinical.discovered_studies

    return {
        "imaging": [s for s in studies.get("imaging", []) if s.get("name") in discovered],
        "labs": [s for s in studies.get("labs", []) if s.get("name") in discovered],
    }


@app.get("/api/admin/rag/status")
async def rag_status():
    """RAG index and retriever health status."""
    if not RAG_ENABLED:
        return {"enabled": False, "chunks_loaded": 0, "reason": "RAG_ENABLED=false"}
    retriever = get_retriever()
    return retriever.get_status()


@app.post("/api/cases/rag/upload_corpus")
async def upload_rag_corpus(files: List[UploadFile] = File(...)):
    """
    Upload user corpus files for drag-and-drop RAG case generation.
    """
    from ..rag.corpus import SUPPORTED_CORPUS_EXTENSIONS
    import uuid

    _purge_expired_uploaded_corpora()

    if not files:
        raise HTTPException(status_code=400, detail="No files were uploaded.")
    if len(files) > RAG_CORPUS_MAX_FILES:
        raise HTTPException(
            status_code=400,
            detail=f"Too many files. Max allowed is {RAG_CORPUS_MAX_FILES}.",
        )

    temp_dir = Path(tempfile.mkdtemp(prefix="virtualsp_uploaded_corpus_"))
    uploaded_files = []
    stored_paths: List[str] = []

    try:
        for idx, upload in enumerate(files):
            original_name = Path(upload.filename or f"file_{idx}.txt").name
            extension = Path(original_name).suffix.lower()
            if extension not in SUPPORTED_CORPUS_EXTENSIONS:
                raise ValueError(
                    f"Unsupported file type '{extension or '(none)'}' for {original_name}. "
                    f"Supported: {', '.join(sorted(SUPPORTED_CORPUS_EXTENSIONS))}"
                )

            payload = await upload.read()
            if not payload:
                continue
            if len(payload) > RAG_CORPUS_MAX_FILE_BYTES:
                raise ValueError(
                    f"File too large: {original_name}. "
                    f"Max size is {RAG_CORPUS_MAX_FILE_BYTES // (1024 * 1024)} MB."
                )

            stored_name = f"{idx}_{original_name}"
            stored_path = temp_dir / stored_name
            stored_path.write_bytes(payload)
            stored_paths.append(str(stored_path))
            uploaded_files.append(
                {
                    "name": original_name,
                    "size_bytes": len(payload),
                }
            )
    except ValueError as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail="Failed to store uploaded corpus files.") from exc

    if not stored_paths:
        shutil.rmtree(temp_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail="All uploaded files were empty.")

    corpus_id = uuid.uuid4().hex[:12]
    _uploaded_corpora[corpus_id] = {
        "paths": stored_paths,
        "files": uploaded_files,
        "created_at": time.time(),
        "temp_dir": str(temp_dir),
    }

    return {
        "corpus_id": corpus_id,
        "files": uploaded_files,
        "expires_in_seconds": RAG_CORPUS_TTL_SECONDS,
    }


# Mount static files for web interface
web_dir = Path(__file__).parent.parent.parent / "web"
if web_dir.exists():
    app.mount("/static", StaticFiles(directory=str(web_dir)), name="static")


# Entry point
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", 8000)),
        reload=os.getenv("DEBUG", "true").lower() == "true",
    )
