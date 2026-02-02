# Contributing Guide

Thank you for your interest in contributing to VirtualSP!

## Development Workflow

1.  **Fork and Clone**: Fork the repo and clone it locally.
2.  **Branching**: Create a new branch for your feature or fix.
    ```bash
    git checkout -b feature/amazing-feature
    ```
3.  **Coding Standards**:
    - Follow PEP 8 style guidelines.
    - Add type hints to all functions.
    - Write docstrings for all public modules, classes, and functions (Google style).
4.  **Testing**:
    - Add unit tests for new logic.
    - Ensure all tests pass before submitting.
    ```bash
    pytest
    ```

## Documentation

We use **MkDocs** with the Material theme.

### Building Docs Locally

1.  Install documentation dependencies:
    ```bash
    pip install -r requirements-docs.txt
    ```
2.  Serve the documentation:
    ```bash
    mkdocs serve
    ```
    Open [http://127.0.0.1:8000](http://127.0.0.1:8000) to view changes live.

## Project Structure

- `src/api/`: FastAPI endpoints and entry point.
- `src/engine/`: Core dialogue logic and state machine.
- `src/models/`: Pydantic models for state and cases.
- `data/cases/`: JSON definitions for clinical cases.
- `web/`: Simple frontend for testing.
