"""
RAG Ingestion Pipeline

Fetches and chunks content from medical education sources.
Used to populate the vector store; run once via /api/rag/ingest.
"""

import re
import asyncio
from typing import List, Optional
from dataclasses import dataclass, field

import httpx

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False

try:
    import pypdf
    HAS_PYPDF = True
except ImportError:
    HAS_PYPDF = False


@dataclass
class DocumentChunk:
    text: str
    source_url: str
    category: str        # "clinical" or "ethics"
    chunk_index: int
    metadata: dict = field(default_factory=dict)


# ── Source catalogue ──────────────────────────────────────────────────────────
# "https://practicalneurology.com/case-reports/"
# "https://www.physio-pedia.com/Category:Neurological_-_Case_Studies"
# "https://www.medscape.com/index/section_1729_0"
# "https://www.sciencedirect.com/journal/neurologic-clinics/vol/24/issue/2"
# "https://www.aan.com/globals/axon/assets/5585.pdf"
# "https://jamanetwork.com/journals/jama/article-abstract/1845147"

SOURCES = [
    # {
    #     "path": TODO,
    #     "category": "clinical",
    #     "name": "NBIO206 Course Reader 2025 – Module 1",
    #     "type": "local_pdf",
    # },
    # {
    #     "path": TODO,
    #     "category": "clinical",
    #     "name": "NBIO206 Course Reader 2025 – Module 2",
    #     "type": "local_pdf",
    # },
    # {
    #     "path": TODO,
    #     "category": "clinical",
    #     "name": "NBIO206 Course Reader 2025 – Module 3",
    #     "type": "local_pdf",
    # },
    {
        "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC11835628/",
        "category": "clinical",
        "name": "Bell's Palsy",
        "type": "html",
    },
    {
        "url": "https://www.ncbi.nlm.nih.gov/books/NBK560896/",
        "category": "clinical",
        "name": "Brainstem Stroke",
        "type": "html",
    },
    {
        "url": "https://www.hopkinsmedicine.org/health/conditions-and-diseases/friedreich-ataxia",
        "category": "clinical",
        "name": "Friedrich's Ataxia",
        "type": "html",
    },
    {
        "url": "https://www.ninds.nih.gov/health-information/disorders/guillain-barre-syndrome",
        "category": "clinical",
        "name": "Guillain-Barré Syndrome",
        "type": "html",
    },
    {
        "url": "https://my.clevelandclinic.org/health/diseases/mca-stroke",
        "category": "clinical",
        "name": "MCA Stroke",
        "type": "html",
    },
    {
        "url": "https://my.clevelandclinic.org/health/diseases/11039-bacterial-meningitis",
        "category": "clinical",
        "name": "Bacterial Meningitis",
        "type": "html",
    },
    {
        "url": "https://www.ninds.nih.gov/health-information/disorders/multiple-sclerosis-ms",
        "category": "clinical",
        "name": "Multiple Sclerosis",
        "type": "html",
    },
    {
        "url": "https://www.ninds.nih.gov/health-information/disorders/myasthenia-gravis",
        "category": "clinical",
        "name": "Myasthenia Gravis",
        "type": "html",
    },
    {
        "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC5958567/",
        "category": "clinical",
        "name": "Seizures",
        "type": "html",
    },
    {
        "url": "https://www.ncbi.nlm.nih.gov/books/NBK557891/",
        "category": "clinical",
        "name": "Tabes Dorsalis",
        "type": "html",
    },
    {
        "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC7710193/",
        "category": "clinical",
        "name": "Vertebrobasilar Stroke",
        "type": "html",
    }
]


# ── Text utilities ────────────────────────────────────────────────────────────

def chunk_text(text: str, chunk_size: int = 400, overlap: int = 80) -> List[str]:
    """Split text into overlapping word-count chunks."""
    words = text.split()
    if not words:
        return []
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunk = " ".join(words[start:end])
        if len(chunk.strip()) > 60:
            chunks.append(chunk)
        if end == len(words):
            break
        start += chunk_size - overlap
    return chunks


def clean_html(html: str) -> str:
    """Extract readable text from raw HTML."""
    if not HAS_BS4:
        text = re.sub(r"<[^>]+>", " ", html)
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form", "noscript"]):
        tag.decompose()

    # Prefer semantic content containers
    main = (
        soup.find("main")
        or soup.find("article")
        or soup.find(id=re.compile(r"content|main|article", re.I))
        or soup.find(class_=re.compile(r"content|article|main|body", re.I))
    )
    target = main if main else soup

    text = target.get_text(separator=" ", strip=True)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_pdf_text(pdf_bytes: bytes) -> str:
    """Extract text from PDF bytes using pypdf."""
    if not HAS_PYPDF:
        return ""
    import io
    try:
        reader = pypdf.PdfReader(io.BytesIO(pdf_bytes))
        pages = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                pages.append(page_text)
        return "\n".join(pages)
    except Exception as e:
        print(f"  [RAG] PDF extraction error: {e}")
        return ""


def read_local_pdf(path: str) -> str:
    """Extract text from a local PDF file using pypdf."""
    if not HAS_PYPDF:
        print(f"  [RAG] pypdf not installed — cannot read {path}")
        return ""
    try:
        reader = pypdf.PdfReader(path)
        pages = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                pages.append(page_text)
        return "\n".join(pages)
    except Exception as e:
        print(f"  [RAG] Local PDF read error for {path}: {e}")
        return ""


# ── Network fetching ──────────────────────────────────────────────────────────

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; VirtualSP-RAG/1.0; "
        "medical-education-research)"
    ),
    "Accept": "text/html,application/xhtml+xml,application/pdf,*/*",
}


async def fetch_url(url: str, content_type: str = "html") -> Optional[bytes | str]:
    """
    Fetch a URL.  Returns str for HTML, bytes for PDF, None on failure.
    """
    try:
        async with httpx.AsyncClient(
            timeout=30, follow_redirects=True, headers=_HEADERS
        ) as client:
            response = await client.get(url)
            if response.status_code == 200:
                return response.content if content_type == "pdf" else response.text
            print(f"  [RAG] HTTP {response.status_code} for {url}")
            return None
    except Exception as e:
        print(f"  [RAG] Fetch error for {url}: {e}")
        return None


# ── Per-source ingestion ──────────────────────────────────────────────────────

async def ingest_source(source: dict) -> List[DocumentChunk]:
    """Fetch/read, clean, and chunk one source entry."""
    category = source["category"]
    name = source["name"]
    content_type = source.get("type", "html")

    # ── Local PDF ──────────────────────────────────────────────────────────────
    if content_type == "local_pdf":
        path = source["path"]
        print(f"  [RAG] Reading local PDF: {name}")
        text = read_local_pdf(path)
        source_ref = f"file://{path}"
    else:
        # ── Remote URL ────────────────────────────────────────────────────────
        url = source["url"]
        source_ref = url
        print(f"  [RAG] Fetching: {name}")
        raw = await fetch_url(url, content_type)
        if raw is None:
            print(f"  [RAG] Skipped (fetch failed): {name}")
            return []
        text = extract_pdf_text(raw) if content_type == "pdf" else clean_html(raw)

    if not text or len(text) < 100:
        print(f"  [RAG] Skipped (insufficient content): {name}")
        return []

    raw_chunks = chunk_text(text, chunk_size=400, overlap=80)
    chunks = [
        DocumentChunk(
            text=c,
            source_url=source_ref,
            category=category,
            chunk_index=i,
            metadata={"source_name": name, "content_type": content_type},
        )
        for i, c in enumerate(raw_chunks)
    ]
    print(f"  [RAG] {name}: {len(chunks)} chunks")
    return chunks


async def ingest_all_sources() -> List[DocumentChunk]:
    """Fetch all configured sources in parallel and return all chunks."""
    print("[RAG] Starting ingestion of all sources...")
    results = await asyncio.gather(
        *[ingest_source(src) for src in SOURCES],
        return_exceptions=True,
    )
    all_chunks: List[DocumentChunk] = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            print(f"  [RAG] Error ingesting {SOURCES[i]['name']}: {result}")
        else:
            all_chunks.extend(result)
    print(f"[RAG] Ingestion complete — {len(all_chunks)} total chunks")
    return all_chunks
