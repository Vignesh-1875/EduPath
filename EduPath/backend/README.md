# EduPath AI Backend

FastAPI backend for an AI-assisted learning planner. It provides JWT authentication, private learner profiles, evidence-bounded skill gap analysis, LangGraph learning and adaptive-progress workflows, assessments, progress tracking, and a contextual mentor endpoint.

## Features and architecture

- **API:** FastAPI with Pydantic request/response validation and `/docs`.
- **Authentication:** Argon2 password hashes and expiring JWT access tokens.
- **Persistence:** MongoDB Atlas through Motor. If `MONGODB_URI` is unset, local development and tests use an in-process memory store; production startup requires MongoDB.
- **Agent orchestration:** `app/agents/graph.py` defines a LangGraph plan graph with Profile Analyzer → Skill Gap Analyzer → Learning Planner → Practice Generator → Save Learning Plan nodes. The assessment graph analyzes results and conditionally routes below 50% to remedial work, 50–80% to more practice, and above 80% to next-level planning. Completed tasks are retained.
- **Career evidence:** Skill requirements come from the versioned, curated role rubric in `app/agents/skill_gap_agent.py`. Unsupported roles return no inferred skill gaps and explicitly say why. The planner uses a career-exploration task rather than making up requirements.
- **LLM:** `app/services/ai_service.py` can call a configured OpenAI-compatible chat-completions endpoint for validated planner and mentor JSON. On missing credentials, provider errors, rate limits, timeouts, or invalid output, planning uses a transparent rubric-based fallback and the mentor explains its limitations. Resource URLs only come from the curated official/reference URL map; generated URLs are not trusted.
- **Ownership:** Protected route lookups and updates are scoped by authenticated `user_id`.
- **Collections/indexes:** `users`, `learner_profiles`, `learning_plans`, `skill_gap_analyses`, `assessments`, `progress_records`, and `chat_history`. The app creates indexes on user email and user/date lookup fields at startup.

## Requirements and local setup

Python 3.12+ is the deployment target. Source syntax is compatible with the Python 3.10 interpreter available in the authoring environment.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set a unique `SECRET_KEY` in `.env`. For a local in-memory run, leave `MONGODB_URI` empty. For persistent local data, set it to a MongoDB URI and configure `MONGODB_DATABASE`.

```powershell
uvicorn app.main:app --reload
```

API docs: <http://127.0.0.1:8000/docs>. Health check: <http://127.0.0.1:8000/health>.

Run tests from `backend`:

```powershell
pytest -q
```

## Environment variables

| Variable | Required | Description |
|---|---:|---|
| `APP_ENV` | No | `development` by default. `production` requires MongoDB and a 32+ character secret. |
| `SECRET_KEY` | Yes for deployment | JWT signing secret; never commit it. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | JWT lifetime; default 60. |
| `MONGODB_URI` | Yes in production | MongoDB Atlas connection string. |
| `MONGODB_DATABASE` | No | Database name; default `edupath`. |
| `FRONTEND_ORIGINS` | No | Comma-separated CORS origins, e.g. `https://app.example.com`. |
| `LLM_PROVIDER` | No | `openai-compatible` or disabled/other value to use fallback behavior. |
| `LLM_API_KEY` | No | Secret key for the configured compatible provider. |
| `LLM_BASE_URL` | No | API base URL; defaults to `https://api.openai.com/v1`. |
| `LLM_MODEL` | No | Provider model name; defaults to `gpt-4o-mini`. |
| `LLM_TIMEOUT_SECONDS` | No | LLM request timeout; default 20. |

Never expose provider credentials to the React client.

## API endpoints

All `/api/...` endpoints except registration and login require `Authorization: Bearer <access_token>`.

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/register` | Register, hash the password, and return a token. |
| POST | `/api/auth/login` | Authenticate and return a token. |
| GET | `/api/auth/me` | Return the authenticated user's public identity. |
| POST | `/api/profile` | Create or replace the authenticated learner profile. |
| GET | `/api/profile` | Read the authenticated learner profile. |
| PUT | `/api/profile` | Update the authenticated learner profile. |
| POST | `/api/roadmap/generate` | Run and persist the LangGraph planning workflow. |
| GET | `/api/roadmap` | List the authenticated user's roadmaps. |
| GET | `/api/roadmap/{roadmap_id}` | Get an owned roadmap. |
| PUT | `/api/roadmap/task/{task_id}/complete` | Mark an owned task complete or reopen it. |
| POST | `/api/skills/analyze` | Run and persist rubric-based skill gap analysis. |
| GET | `/api/skills/gaps` | Return the latest analysis. |
| POST | `/api/assessment/generate` | Generate an assessment for selected skill categories. |
| POST | `/api/assessment/submit` | Submit answers, score, persist progress, and adapt the roadmap. |
| GET | `/api/assessment/history` | List assessment history without answer keys. |
| GET | `/api/progress/dashboard` | Task totals, assessment summary, learning days, and recent activity. |
| GET | `/api/progress/history` | List progress events. |
| POST | `/api/chat` | Ask the contextual mentor and save the exchange. |
| GET | `/api/chat/history` | List the authenticated user's chat history. |
| GET | `/` | API name, version, and docs link. |
| GET | `/health` | Process/database readiness summary. |

Responses use JSON. Missing owned resources return 404; duplicate registration returns 409; invalid or expired credentials return 401; request validation returns 422.

## Example requests

Register:

```http
POST /api/auth/register
Content-Type: application/json

{"name":"Sam Learner","email":"sam@example.com","password":"long-password"}
```

Create a profile with the returned access token:

```json
{
  "name": "Sam Learner",
  "email": "sam@example.com",
  "current_skills": ["Python"],
  "experience_level": "beginner",
  "education_background": "Self-taught",
  "target_career": "Backend Developer",
  "learning_goals": ["Build and deploy APIs"],
  "study_hours_per_day": 1.5,
  "preferred_learning_style": "hands-on"
}
```

Generate a roadmap:

```http
POST /api/roadmap/generate
Authorization: Bearer <access_token>
```

Assessment requests accept `{"skill_categories":["python","sql"],"question_count":5}`. The response includes question IDs and evaluation criteria, but not expected answers. Submit with:

```json
{"assessment_id":"<id>","answers":{"<question-id>":"Your answer"}}
```

The submit response contains the score, weak concepts, and the updated roadmap (or `null` if no roadmap exists). Scores below 50% create remedial tasks; 50–80% preserves the roadmap and recommends more practice; scores above 80% move pending tasks forward and unlock next-level tasks when no pending tasks remain.

## Connect a React + Vite frontend

1. Deploy or run the API and set `FRONTEND_ORIGINS` to the exact Vite origin (local default `http://localhost:5173`).
2. Set a frontend environment variable such as `VITE_API_BASE_URL=http://localhost:8000`.
3. Call `${VITE_API_BASE_URL}/api/auth/login` with JSON credentials. Keep the returned bearer token in the frontend's auth state and attach `Authorization: Bearer <token>` to protected requests.
4. On login, call `/api/auth/me`; on logout, discard the token. Never put MongoDB or LLM credentials in Vite environment variables.
5. Create/update `/api/profile`, then call `/api/roadmap/generate`. Use returned task IDs for completion updates, and refresh progress/roadmap after assessment submission.

For production, use HTTPS and a narrowly scoped `FRONTEND_ORIGINS` allow-list.

## Render deployment

The included `render.yaml` installs `requirements.txt` and starts:

```text
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Create a MongoDB Atlas database/user and allow the Render service's outbound connectivity, then set `MONGODB_URI`, `MONGODB_DATABASE`, and `FRONTEND_ORIGINS` in Render. Set `LLM_API_KEY` only when using a provider and verify its base URL/model. Render's `SECRET_KEY` is generated by the blueprint. The service refuses production startup without MongoDB and validates production secret length.

## Operational notes

- In-memory persistence is process-local and intended only for demos/tests; it is lost on restart and not shared across instances.
- Assessment scoring uses stored expected-answer matching for the built-in objective question templates; it is not a substitute for human grading of arbitrary code submissions.
- Extend the role rubric only after reviewing and versioning its requirements and resource references.
- See [POSTMAN_TESTING.md](./POSTMAN_TESTING.md) for the importable Postman collection/environment, endpoint contract, and QA results.
