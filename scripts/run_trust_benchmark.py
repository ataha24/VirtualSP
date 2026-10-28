"""CLI entry point for the controlled trust behavior pilot."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.evaluation.trust_benchmark import cli

if __name__ == "__main__":
    cli()
