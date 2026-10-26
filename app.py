"""
Production entrypoint (see Dockerfile).

The real application lives in src/api/main.py; this module only re-exports it
so that local development (`uvicorn src.api.main:app`) and the deployment run
exactly the same code.
"""

from src.api.main import app

__all__ = ["app"]
