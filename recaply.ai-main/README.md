  # Recaply.AI

A polished meeting insight platform with a rich frontend and a FastAPI backend. Recaply.AI ingests audio, transcribes meetings, summarizes notes, and suggests follow-up responses using Groq AI.

## Project Overview

This repository includes:

- `index.html`: A modern static web interface for recording, uploading, and managing meeting transcripts.
- `Backend2-main/app.py`: A FastAPI backend with endpoints for transcription, summarization, response suggestion, and health checks.
- `Backend2-main/requirements.txt`: The Python dependency list required to run the backend.
- `Backend2-main/Procfile`: Deployment configuration for platforms such as Heroku.

## Key Features

- Audio transcription via Groq AI.
- Summarization of meeting text into summary, key points, and action items.
- Response suggestion generation based on meeting content.
- Health endpoint for status checks.
- In-memory transcription caching for repeated audio uploads.
- Middleware enhancements including CORS and gzip compression.
- Structured Pydantic models for request validation and typed responses.
- Logging to both console and file (`nova_ai.log`).

## Architecture

The project is split into two main parts:

1. Frontend
   - Single-page static UI in `index.html`.
   - Uses native browser JavaScript and CSS to provide a polished control panel, status indicators, waveform visualization, and result cards.

2. Backend
   - FastAPI application in `Backend2-main/app.py`.
   - Connects to the Groq API for chat completions, audio transcription, and response generation.
   - Uses `httpx`, `python-dotenv`, `pydub`, and `soundfile`.

## Requirements

- Python 3.10+ (recommended 3.11)
- `pip`
- A valid `GROQ_API_KEY`
- Optional: `ffmpeg` or `avlib` to support `pydub` audio conversion.

## Installation

1. Clone the repository:

```bash
git clone https://github.com/your-org/recaply.ai-main.git
cd recaply.ai-main/Backend2-main
```

2. Create and activate a Python virtual environment:

```bash
python -m venv venv
venv\Scripts\activate
```

3. Install the backend dependencies:

```bash
pip install -r requirements.txt
```

4. Create a `.env` file in `Backend2-main` with your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key_here
PORT=8000
LOG_LEVEL=info
ENVIRONMENT=development
```

## Running Locally

From the `Backend2-main` folder, start the backend:

```bash
uvicorn app:app --host 0.0.0.0 --port 8000
```

Then open `index.html` in your browser or serve it with a local static file server.

### Alternative static server

From the repository root you can run a simple Python server:

```bash
python -m http.server 8080
```

Then open `http://localhost:8080/index.html`.

## API Endpoints

### `GET /`

Returns the root JSON or may be used for a simple health check on the backend.

### `GET /health`

Returns service health information and startup status.

Response model includes:
- `status`
- `message`
- `models_loaded`
- `uptime`
- `version`

### `POST /transcribe`

Uploads audio and returns a transcription.

Request:
- `audio`: file upload supported by `multipart/form-data`

Response model includes:
- `text`
- `duration`
- `language`
- `confidence`
- `processing_time`
- `cached`

### `POST /summarize`

Generates a structured summary from meeting text.

Request JSON:

```json
{
  "text": "...meeting transcript...",
  "language": "en"
}
```

Response model includes:
- `summary`
- `key_points`
- `action_items`
- `processing_time`

### `POST /suggest_response`

Returns a suggested follow-up reply based on provided meeting text.

Request JSON:

```json
{
  "text": "...conversation excerpt...",
  "language": "en"
}
```

Response model includes:
- `suggestion`
- `context_identified`
- `confidence`
- `processing_time`

## Deployment

The backend includes a `Procfile` for deployment on Heroku-compatible services:

```text
web: uvicorn app:app --host=0.0.0.0 --port=${PORT:-8000}
```

Ensure the `GROQ_API_KEY` environment variable is configured in your deployment environment.

## Logging

The backend logs events to `nova_ai.log` and the console. Example log entries include:

- startup and shutdown lifecycle events
- Groq API initialization success/failure
- transcription timing
- response suggestion timing
- cache cleanup operations

## Troubleshooting

- If startup fails with `GROQ_API_KEY not found in environment`, verify `.env` exists and contains `GROQ_API_KEY`.
- If audio conversion fails with `No module named 'pyaudioop'`, install `ffmpeg` or the correct audio codec support for `pydub`.
- If CORS issues occur, the backend allows all origins for development by default.

## Project Structure

```text
recaply.ai-main/
├── index.html
├── README.md
├── script.js
├── styles.css
└── Backend2-main/
    ├── app.py
    ├── Procfile
    ├── README.md
    ├── requirements.txt
    └── nova_ai.log
```

## Notes

- The frontend experience is primarily driven by `index.html`.
- `script.js` is present but currently contains no active logic.
- The backend is designed to be extensible, with thread-safe audio processing, caching, and structured AI-backed responses.

## License

Add your preferred license here, for example MIT.
