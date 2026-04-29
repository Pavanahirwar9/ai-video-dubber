# AI Auto Dubbing Dashboard

Full-stack AI dubbing application built with React + FastAPI + Celery + Redis + AWS S3.

## Folder Structure

```text
ai video dubber/
  backend/
    app/
      api/
        routes.py
      core/
        config.py
        logging.py
      schemas/
        job.py
      services/
        ai_services.py
        dubbing_pipeline.py
        s3_service.py
      workers/
        celery_app.py
        tasks.py
        worker.py
      __init__.py
    .env.example
    Dockerfile
    requirements.txt
  frontend/
    src/
      components/
        JobStatusCard.jsx
        UploadCard.jsx
      api.js
      App.jsx
      index.css
      main.jsx
    .env.example
    index.html
    package.json
    postcss.config.js
    tailwind.config.js
    vite.config.js
  docker-compose.yml
  .gitignore
  README.md
```

## Pipeline Flow

1. Frontend uploads video to `POST /api/upload`.
2. FastAPI uploads to S3 and schedules Celery task.
3. Worker pipeline:
   - Download source video from S3
   - Extract audio with FFmpeg
   - Transcribe with Groq Whisper API
   - Translate with Google Translate API
   - Generate TTS chunks with Google Cloud Text-to-Speech (Wavenet + SSML)
   - Concatenate audio chunks
   - Replace source audio in video
   - Upload dubbed output + SRT subtitle file to S3
4. Frontend polls `/api/status/{job_id}` and `/api/result/{job_id}`.

## Setup Instructions

### 1) Prerequisites

- Docker + Docker Compose
- AWS S3 bucket and IAM credentials with `s3:GetObject`, `s3:PutObject`, `s3:ListBucket`
- Google Cloud project with:
  - Cloud Translation API enabled
  - Cloud Text-to-Speech API enabled
  - Service account JSON key
- Groq API key (Whisper endpoint compatible with OpenAI API format)

### 2) Environment Setup

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Update `backend/.env`:

- `AWS_S3_BUCKET`
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `GROQ_API_KEY`
- `GOOGLE_TRANSLATE_API_KEY`
- `GOOGLE_TTS_CREDENTIALS_JSON=/app/credentials/google-tts.json`

Place Google credentials file at:

```text
./credentials/google-tts.json
```

### 3) Run with Docker

```bash
docker compose up --build
```

Apps:

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`
- API docs: `http://localhost:8000/docs`

## API Endpoints

- `POST /api/upload` (multipart):
  - `file` (video file)
  - `target_language` (e.g. `es`)
  - `language_code` (e.g. `es-ES`)
  - `voice_name` (e.g. `es-ES-Wavenet-B`)
  - `speaking_rate` (e.g. `1.0`)
  - `pitch` (e.g. `0.0`)
- `GET /api/status/{job_id}`
- `GET /api/result/{job_id}`

## cURL Testing Examples

```bash
curl -X POST http://localhost:8000/api/upload \
  -F "file=@/absolute/path/video.mp4" \
  -F "target_language=es" \
  -F "language_code=es-ES" \
  -F "voice_name=es-ES-Wavenet-B" \
  -F "speaking_rate=1.0" \
  -F "pitch=0.0"
```

```bash
curl http://localhost:8000/api/status/<job_id>
```

```bash
curl http://localhost:8000/api/result/<job_id>
```

## Notes for Scalability

- Celery retries are enabled with backoff.
- Worker queue is isolated (`dubbing`) for horizontal scaling.
- S3 presigned URLs avoid proxying large files through backend.
- Pipeline steps publish progress and logs for observability.
