# Jarvis

FastAPI backend for AI stories: generate copy, an illustration, and spoken audio.

Pipeline: **story → media → voice**, queued with TaskIQ + Redis. Models are SpaceXAI (xAI).

```
backend/
├── app/
│   ├── main.py                 # FastAPI entry point
│   ├── core/
│   │   ├── config.py
│   │   └── database.py
│   ├── api/
│   ├── models/
│   ├── schemas/
│   ├── services/
│   └── websockets/
├── workers/
│   ├── broker.py               # TaskIQ + Redis setup
│   ├── worker.py               # Worker entry point
│   └── tasks/
│       ├── story.py
│       ├── media.py
│       └── voice.py
├── alembic/
└── requirements.txt
```

## Prerequisites

- Conda (Miniforge) with the `storyteller` env — **Python 3.14**
- Docker (Postgres + Redis)
- `XAI_API_KEY` from [console.x.ai](https://console.x.ai)

## Setup

```bash
cd /git/storyteller
cp .env.example .env
# edit .env and set XAI_API_KEY

docker compose up -d

# Miniforge is at ~/miniforge3 (already on this VPS).
# Run `storyteller` in a shell to activate the env and cd here.
# first-time / other machines:
# conda env create -f environment.yml

pip install -r backend/requirements.txt
cd backend
alembic upgrade head
```

## Run

Nginx is the public side (`https://jarvis.knoxxa.io`). Next.js and FastAPI bind **127.0.0.1 only**.

Frontend (already a systemd service):

```bash
sudo systemctl status jarvis-next
# Next.js listens on 127.0.0.1:3000
```

Backend, from `backend/`:

```bash
cd /git/jarvis/backend

# API — localhost only; nginx proxies /api /media /ws
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# Worker
taskiq worker workers.worker:broker
```

Login uses `TEST_USER` / `TEST_PASSWORD` from `.env`. The Next.js app redirects to `/login`; the API sets an httpOnly `jarvis_session` cookie.

```bash
curl -c /tmp/jarvis.cj -X POST http://127.0.0.1:8000/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"YOUR_TEST_USER","password":"YOUR_TEST_PASSWORD"}'

curl -b /tmp/jarvis.cj http://127.0.0.1:8000/api/stories
```

- Public site: https://jarvis.knoxxa.io
- Direct Next.js (local only): http://127.0.0.1:3000
- Direct API (local only): http://127.0.0.1:8000/api/health

## API

Create a story (kicks the worker pipeline):

```bash
curl -X POST http://localhost:8000/api/stories \
  -H 'Content-Type: application/json' \
  -d '{"prompt": "A fox who learns to sail", "voice_id": "eve"}'
```

Progress over websocket: `ws://localhost:8000/ws/stories/{id}`

Statuses: `pending` → `generating_story` → `generating_media` → `generating_voice` → `complete` (or `failed`).
