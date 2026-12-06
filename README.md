# CODING TASK FACTORY

**AI-Powered Software Engineering Benchmark & Task Generation Platform**

CODING TASK FACTORY transforms existing working software repositories into realistic, achievable, testable feature-development coding tasks suitable for evaluating AI coding systems.

---

## 1. Problem Statement & Objectives

Evaluating AI coding assistants requires authentic software engineering tasks grounded in real repositories rather than contrived toy prompts. CODING TASK FACTORY automates the full lifecycle:

1. **Ingest** existing repositories via secure ZIP upload or Git URL cloning (with a built-in clearly labeled sample repository for demonstration).
2. **Analyze** repository directory trees, languages, frameworks, dependencies, AST/symbol interfaces, build/test commands, and exact starting Git commits.
3. **Generate** realistic coding tasks with problem statements, functional/non-functional requirements, edge cases, and acceptance criteria using a configured LLM provider or a deterministic template fallback.
4. **Synthesize** separated reference implementations (with unified diffs) and automated feature tests.
5. **Validate** changes inside isolated, network-disabled Docker containers, comparing baseline test failures against updated results to isolate newly introduced regressions.
6. **Export** complete task packages (`ZIP`, `JSON`, and `PDF` reports) with authentic validation evidence and sanitized logs.

---

## 2. System Architecture

```mermaid
flowchart LR
    UI["React + TypeScript + Tailwind UI"] -->|REST /api/*| API["FastAPI Backend"]
    API --> Analyzer["Repository Analyzer (AST + GitPython)"]
    API --> Generator["Task Generator (AI + Template Fallback)"]
    Generator --> RefEngine["Reference Implementation Engine"]
    Generator --> FeatEngine["Feature Test Engine"]
    Generator --> RegEngine["Regression Test Engine"]
    API --> ValEngine["Validation Engine"]
    ValEngine --> Docker["Isolated Docker Runner (Network Disabled)"]
    API --> Reports["Report Generator (JSON / ZIP / PDF)"]
    API --> DB[("SQLAlchemy (SQLite / PostgreSQL)")]
```

---

## 3. Technology Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Lucide React, Recharts, React Router
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, ReportLab, HTTPX
- **Database:** SQLite (local development; PostgreSQL-ready via `DATABASE_URL`)
- **Repository Processing:** GitPython, safe ZIP extractor, Python `ast`, multi-language manifest & symbol scanners (Python, JS/TS, React, Node.js, Java/Spring Boot, Rust, Go)
- **Isolated Execution:** Docker containers (`--network none`, CPU/memory limits, no host secrets)

---

## 4. Folder Structure

```text
coding-task-factory/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── types/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── ai_service.py
│   │   │   ├── repository_analyzer.py
│   │   │   ├── task_generator.py
│   │   │   ├── reference_engine.py
│   │   │   ├── feature_test_engine.py
│   │   │   ├── regression_engine.py
│   │   │   ├── validation_engine.py
│   │   │   ├── report_generator.py
│   │   │   └── sample_repo_service.py
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
├── storage/
├── generated_tasks/
├── reports/
├── docker/
├── docs/
├── .env.example
└── README.md
```

---

## 5. Installation & Setup

### Environment Configuration
Copy `.env.example` to `.env` and customize as needed:
```bash
cp .env.example .env
```
- `AI_PROVIDER`: `template` (default offline fallback), `openai`, `gemini`, `anthropic`, or `openai_compatible`
- `AI_API_KEY`: Backend-only secret key (never exposed to frontend or logs)
- `DATABASE_URL`: Defaults to SQLite (`sqlite:///./storage/coding_task_factory.db`). Swap to `postgresql+psycopg2://...` for PostgreSQL.

### Backend Setup & Execution
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend Setup & Execution
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api/*` directly to `http://127.0.0.1:8000`.

### Running Backend Tests
```bash
cd backend
python -m pytest -v
```

---

## 6. REST API Endpoints

| Group | Method & Path | Description |
| :--- | :--- | :--- |
| Repositories | `POST /api/repositories/upload` | Upload & analyze a ZIP archive |
| Repositories | `POST /api/repositories/clone` | Validate URL, clone via GitPython & analyze |
| Repositories | `GET /api/repositories` | List all repositories |
| Repositories | `GET /api/repositories/{id}` | Get repository details |
| Repositories | `POST /api/repositories/{id}/analyze` | Re-run repository analysis |
| Repositories | `GET /api/repositories/{id}/analysis` | Get repository analysis & health report |
| Repositories | `DELETE /api/repositories/{id}` | Remove repository |
| Tasks | `POST /api/tasks/generate` | Run 12-step task generation pipeline |
| Tasks | `GET /api/tasks` | Filter & list generated coding tasks |
| Tasks | `GET /api/tasks/{id}` | Get full task package details |
| Tasks | `PUT /api/tasks/{id}` | Update task specification |
| Tasks | `DELETE /api/tasks/{id}` | Delete task |
| Tasks | `GET /api/tasks/{id}/export` | Download complete ZIP task package |
| Artifacts | `GET /api/tasks/{id}/implementation` | Get reference implementation & diff |
| Artifacts | `GET /api/tasks/{id}/tests` | Get feature & regression test suites |
| Validation | `POST /api/validation/{task_id}/run` | Run isolated Docker build, feature & regression tests |
| Validation | `GET /api/validation/{task_id}` | Get validation status & execution logs |
| Reports | `GET /api/reports/{task_id}?format=json\|zip\|pdf` | Get or export validation report |
| Dashboard | `GET /api/dashboard/stats` | Real database metrics, charts & activity feed |
| Settings | `GET /api/settings`, `PUT /api/settings` | AI provider, Docker status & DB health |

---

## 7. Security & Isolated Execution

- **ZIP Protection:** Rejects path traversal (`..`), absolute paths, symlinks, and oversized archives.
- **URL Validation:** Blocks `file://`, loopback/private IPs, and shell metacharacters.
- **Container Isolation:** Untrusted code runs only inside Docker containers (`--network none`, `--cap-drop ALL`, CPU/memory limits, timeouts). If Docker is unavailable, validation honestly reports `blocked` and refuses host execution.
- **Secret Hygiene:** `AI_API_KEY` is masked in settings and scrubbed from execution logs and exports.

---

## 8. Troubleshooting

- **Validation shows `Blocked`:** Ensure Docker Desktop / Docker Engine is installed and running (`docker info`).
- **Offline / No AI Key:** Keep `AI_PROVIDER=template` in `.env` or Settings to use deterministic AST-grounded task generation.
