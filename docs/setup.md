# Setup Guide

## Prerequisites

- Python 3.11+
- OpenAI API Key (or compatible LLM provider)

## Installation

### Quick Start (Recommended)

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/ataha24/VirtualSP.git
    cd VirtualSP
    ```

2.  **Run the startup script**:
    ```bash
    ./run.sh
    ```
    This script automatically creates a virtual environment, installs dependencies, sets up your `.env` file, and starts the server.

---

### Manual Setup (Advanced)

If you prefer to set everything up manually:

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/ataha24/VirtualSP.git
    cd VirtualSP
    ```

2.  **Create a virtual environment**:
    ```bash
    python3 -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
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

5.  **Free Local Whisper (Optional)**:
    If you want to use the free, local version of Whisper instead of the paid API:
    - **Do NOT** set `OPENAI_API_KEY` in your `.env`.
    - Install the local whisper package:
    ```bash
    pip install openai-whisper
    ```
    - *Note: This will download the model (~500MB) on first run.*

## Running the Application

Start the development server:

```bash
# Using the startup script
./run.sh

# OR manual command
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
