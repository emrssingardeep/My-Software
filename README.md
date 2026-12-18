# English Lab

A self-hosted English-learning platform for schools. Runs on **one Windows PC** via Docker Desktop and is reachable by every student on the school LAN. Works with **no internet and no AI key** — the rules engine always grades.

---

## Quick Start (School PC)

### 1. Prerequisites
- [Docker Desktop for Windows](https://docs.docker.com/desktop/install/windows-install/) — install and start it
- Git (optional — only needed to clone)

### 2. Clone & configure
```powershell
git clone https://github.com/shuchauha-netizen/english-lab.git
cd english-lab
copy .env.example .env
notepad .env        # set strong passwords before first run
```

> **Minimum changes in `.env`:** set `DB_PASSWORD`, `REDIS_PASSWORD`, `MINIO_PASSWORD`, `JWT_SECRET_KEY`

### 3. Start
```powershell
.\scripts\start.ps1
```

First run takes ~5 minutes (downloads Docker images + builds). After that it's under 30 seconds.

### 4. Open firewall so students can connect
```powershell
# Run as Administrator
.\scripts\firewall.ps1
```

### 5. Share the URL with students
The script prints the URL, e.g. `http://192.168.1.10`

---

## Default Logins (seeded on first boot)

| Role    | Username  | Password     |
|---------|-----------|--------------|
| Admin   | admin     | Admin@123    |
| Teacher | teacher1  | Teacher@123  |
| Teacher | teacher2  | Teacher@123  |
| Student | student1  | Student@123  |
| Student | student2  | Student@123  |
| Student | student3  | Student@123  |
| Student | student4  | Student@123  |
| Student | student5  | Student@123  |

> Change all passwords after first login via Admin → Users.

---

## Management Scripts (run from project root)

| Script | What it does |
|--------|--------------|
| `.\scripts\start.ps1` | Build & start all services |
| `.\scripts\stop.ps1` | Stop all services |
| `.\scripts\status.ps1` | Show running containers + LAN URL + API health |
| `.\scripts\backup.ps1` | Backup database + audio files to `backups/` |
| `.\scripts\restore.ps1 -BackupDir backups\backup_2026-11-27_...` | Restore from backup |
| `.\scripts\firewall.ps1` | Open port 80 inbound (run as Administrator) |

---

## AI Grading Modes

Set `AI_MODE` in `.env` **or** change it live via Admin → Settings (no restart needed).

| Mode | Chain | Needs internet? |
|------|-------|-----------------|
| `rules` | Deterministic rules only | No |
| `online` | Claude API → rules fallback | Yes (Claude API key) |
| `offline` | Local Ollama → rules fallback | No (but needs GPU/RAM) |
| `hybrid` | Ollama → Claude → rules | Optional |

**Default is `rules` — always works, never needs a key.**

To use Ollama (offline AI):
```powershell
# Start with Ollama profile
docker compose -f docker-compose.yml -f docker-compose.ollama.yml up -d
```

---

## GitHub Codespaces (for development / demo)

1. Go to `https://github.com/shuchauha-netizen/english-lab`
2. Click **Code → Codespaces → New codespace on dev**
3. In the terminal:
```bash
cp .env.example .env
docker compose up --build -d
```
4. Wait ~5 min for first build. Port 80 auto-forwards — click **Open in Browser**.

---

## Architecture

```
Browser → nginx:80 → frontend:3000 (React + Chakra UI)
                   → api:8000     (FastAPI / gunicorn)
                   → /docs        (OpenAPI)

api → PostgreSQL:5432  (data)
    → Redis:6379       (sessions, Celery broker)
    → MinIO:9000       (audio recordings)
    → languagetool:8010 (grammar checking)
    → whisper:9000     (speech-to-text)

Celery worker+beat → grades writing/speaking async
                   → nightly analytics job
```

**All data lives in named Docker volumes** — `pgdata`, `redisdata`, `miniodata`, `whisperdata`. Data survives restarts; only `docker compose down -v` deletes it.

---

## Offline Provisioning (no internet on school PC)

On a machine WITH internet:
```bash
docker compose pull
docker save $(docker compose config --images | tr '\n' ' ') | gzip > english-lab-images.tar.gz
```

On the school PC (copy the tar.gz + this repo):
```bash
docker load < english-lab-images.tar.gz
docker compose up -d
```

---

## Backup & Restore

```powershell
# Backup (creates timestamped folder in backups/)
.\scripts\backup.ps1

# Restore
.\scripts\restore.ps1 -BackupDir "backups\backup_2026-11-27_20-00-00"
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `.\scripts\start.ps1` says "edit .env first" | Run `copy .env.example .env` then edit passwords |
| Port 80 already in use | Change `HTTP_PORT=8080` in `.env` |
| Students can't connect | Run `.\scripts\firewall.ps1` as Administrator |
| API health fails | Run `.\scripts\status.ps1` — it names which service is down |
| Grading stuck on pending | Celery worker may have crashed: `docker compose restart celery` |
| Forgot admin password | `docker compose exec api python -m app.reset_password admin NewPass@123` |

---

## Development

```bash
# Backend tests (rules engine + migration)
cd backend
pip install -r requirements.txt
pytest tests/ -v

# Frontend dev server
cd frontend
npm install
npm run dev        # http://localhost:3000
```
