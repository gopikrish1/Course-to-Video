# 🎬 Tech Content Creator — Course-to-Video Engine

Automated system that transforms structured course outlines into narrated 1080p MP4 videos using AI.

## Architecture

```
POST /generate → Brain Agent (GPT-5) → Performer Agent (TTS) → Designer Agent → Editor Agent (Remotion) → MP4
```

## Prerequisites

- **Python 3.10+**
- **Node.js 18+** & npm
- **FFmpeg** (optional, for merged audio+video output)

## Setup

### 1. Clone & install Python deps
```bash
python -m venv .venv

# Windows
.\.venv\Scripts\Activate.ps1
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Install Node deps
```bash
cd video-engine
npm install
cd ..
```

### 3. Configure API key
Create a `.env` file in the project root:
```
OPENAI_API_KEY=sk-your-key-here
```

## Usage

### Start the server
```bash
uvicorn backend.main:app --reload
```

### Generate a video
```bash
curl -X POST http://localhost:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"topic":"Your Topic","learning_objectives":["obj1","obj2"],"subtopics":["sub1","sub2"]}'
```

### Check status
```bash
curl http://localhost:8000/status/{job_id}
```

Output: `storage/final/{job_id}_video.mp4`

## API Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/generate` | Start video generation |
| GET | `/status/{job_id}` | Check job status |
| GET | `/health` | Health check |
| GET | `/docs` | Swagger UI |
