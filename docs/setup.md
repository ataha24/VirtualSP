# Setup Guide

## Prerequisites

- Python 3.9+
- OpenAI API Key (or compatible LLM provider)

## Installation

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/yourusername/BMDS2026.git
    cd BMDS2026
    ```

2.  **Create a virtual environment**:
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\\Scripts\\activate
    ```

3.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure Environment**:
    Copy the example environment file:
    ```bash
    cp .env.example .env
    ```
    Edit `.env` and add your OpenAI API key:
    ```ini
    OPENAI_API_KEY=sk-your-key-here
    ```

## Running the Application

Start the development server:

```bash
python -m uvicorn src.api.main:app --reload
```

The application will be available at:
- **Web Interface**: [http://localhost:8000](http://localhost:8000)
- **API Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)

## Running Tests

We use `pytest` for testing.

```bash
# Run all tests
pytest tests/

# Run with verbose output
pytest tests/ -v
```
