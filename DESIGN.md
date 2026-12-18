# DESIGN.md — English Lab

## Language & Framework
**Backend:** Python 3.11 + FastAPI. Chosen for async support, auto-generated OpenAPI docs, and minimal boilerplate.  
**Frontend:** React 18 + Vite + TailwindCSS. SPA with role-based routing; Vite for fast builds.  
**Database:** PostgreSQL 16. Relational model fits class/exercise/submission relationships well.  
**Queue:** Redis + ARQ (async job queue). Lightweight; no Celery overhead for this scale.

## Schema
Migrations via Alembic. Schema must build cleanly on an EMPTY database — no manual steps.

## AI Provider Architecture
Single `GradingProvider` interface with `grade_writing`, `score_answer`, `generate_questions`, `analyze_speaking`, `tutor_chat`. Four modes:
- `rules` — deterministic engine only (LanguageTool + heuristics)
- `online` — Claude API → fallback rules
- `offline` — Ollama → fallback rules  
- `hybrid` — Ollama → Claude → fallback rules

Mode is a runtime setting stored in DB (admin can change without redeploy). Workers read it per-job.

## Scoring Weights (Writing)
Grammar: 30% (LanguageTool), Vocabulary: 25% (type/token ratio), Structure: 25% (paragraph/sentence count), Ideas: 20% (rubric keyword coverage)

## Badge Catalogue (~15 badges)
first_submit, streak_3, streak_7, streak_30, score_100, perfect_week, top_class, skill_listening, skill_reading, skill_writing, skill_speaking, early_bird, night_owl, speed_demon, all_rounder

## API Shape
REST, versioned at `/api/`. JSON everywhere. Auth: short-lived JWT access token + rotating refresh token (httpOnly cookie). Refresh token logout invalidates server-side via Redis.

## Storage
MinIO bucket `english-lab`. Audio files for speaking exercises stored as `submissions/{id}/audio.webm`. Transcripts cached alongside.

## Security Decisions
- bcrypt cost factor 12
- Refresh tokens are single-use (rotation on every use)
- No answer key in any API response (hash-compared server-side only)
- Input sanitised at router boundary; prompt injection blocked by stripping special sequences before LLM calls
- Password hashes never appear in any response

## Deployment
Single `docker compose up` starts everything. `init` service runs migrations + seed on first boot, then exits. All secrets via `.env` only.
