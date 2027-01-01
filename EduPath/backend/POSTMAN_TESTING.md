# EduPath AI: Postman QA guide and API contract

The collection in [`postman/EduPath_AI.postman_collection.json`](./postman/EduPath_AI.postman_collection.json) covers all 19 API paths implemented by FastAPI (21 method/path operations), plus explicit negative cases. Import the matching [`postman/EduPath_AI.postman_environment.json`](./postman/EduPath_AI.postman_environment.json). Request schemas below are taken from the route handlers and Pydantic request models; outputs describe the code's actual response shapes.

## Import and execute

1. Start the API from `backend`:

   ```powershell
   uvicorn app.main:app --reload
   ```

2. In Postman choose **Import**, select both JSON files from `backend/postman/`, then choose **EduPath AI - Local QA** as the active environment.
3. Keep `base_url` at `http://127.0.0.1:8000` or change it to the API origin. The collection makes no requests to external endpoints.
4. Open the collection's **Run** view and run all requests **in listed order**. Register creates a unique `postman-<timestamp>@example.test` user. Its test script and the login script save `token` and `user_id`. Roadmap/assessment tests save their IDs for subsequent requests.
5. Inspect the Runner's test results. A test failure is a failed response contract, not an instruction to skip later dependent requests. For an isolated request, first create the needed account/profile/roadmap or set the corresponding environment values.
6. To repeat a run, run it again from the beginning. Registration uses a fresh email. The QA account and generated records are persisted when connected to MongoDB; remove demo data using an intentionally scoped admin process if needed. Do not use a production database for exploratory runs.

The collection includes JSON status/body assertions, profile and roadmap rereads for persistence, auth/error checks, task-history preservation after a low assessment score, and assessment-history retention. The chat test checks the endpoint contract and saved exchange; it cannot establish that an external LLM generated the answer.

## Common request headers

- JSON request bodies: `Content-Type: application/json`.
- Protected operations: `Authorization: Bearer <access_token>`. The collection inherits `Bearer {{token}}` except for public auth requests and the explicit missing-token test.
- Bodyless endpoints need no `Content-Type`.
- All normal responses are JSON. FastAPI validation errors generally return `422` with `{"detail":[...]}`; application errors return `{"detail":"..."}`.

## Implemented API contract

### System

| Method and path | Auth/body | Expected response |
|---|---|---|
| `GET /` | Public; no body. | `200 {"name":"EduPath AI API","version":"1.0.0","docs":"/docs"}` |
| `GET /health` | Public; no body. | `200 {"status":"ok"\|"degraded","database":"mongodb"\|"memory"\|"disconnected"}`. This reports the configured runtime mode, not a deep database health query. |

### Authentication

| Method and path | Request | Expected response |
|---|---|---|
| `POST /api/auth/register` | Public JSON `{"name":"string (1-100)","email":"valid email","password":"string (8-128)"}` | `201 {"access_token":"JWT","token_type":"bearer","user":{"id":"string","name":"string","email":"email"}}`; password/hash are not returned. Duplicate email: `409 {"detail":"..."}`. Invalid input: `422`. |
| `POST /api/auth/login` | Public JSON `{"email":"valid email","password":"string (1-128)"}` | `200` with the same token/user shape as registration. Wrong credentials: `401 {"detail":"Incorrect email or password"}`. |
| `GET /api/auth/me` | Bearer; no body. | `200 {"id":"string","name":"string","email":"email"}`. Missing/invalid token: `401 {"detail":"..."}`. |

### Learner profile

`ProfileInput` JSON for create/update:

```json
{
  "name": "Sam Learner",
  "email": "sam@example.com",
  "current_skills": ["Python"],
  "experience_level": "beginner",
  "education_background": "Self-taught",
  "target_career": "Backend Developer",
  "learning_goals": ["Build APIs"],
  "study_hours_per_day": 1.5,
  "preferred_learning_style": "hands-on"
}
```

| Method and path | Auth/body | Expected response |
|---|---|---|
| `POST /api/profile` | Bearer; full `ProfileInput`. Skills max 100; goals max 30; study hours 0.25-16. | `201` profile fields plus `user_id`. Existing profile: `409 {"detail":"Learner profile already exists"}`. |
| `GET /api/profile` | Bearer; no body. | `200` profile fields plus `user_id`. No profile: `404 {"detail":"Learner profile not found"}`. |
| `PUT /api/profile` | Bearer; full `ProfileInput` (not a partial patch). | `200` profile fields plus `user_id`. Profile not created: `404 {"detail":"Learner profile not found"}`. |

### Skills

| Method and path | Auth/body | Expected response |
|---|---|---|
| `POST /api/skills/analyze` | Bearer; no body; requires a profile. | `200 {"target_career":"...","existing_skills":[],"missing_skills":[{"skill":"...","priority":"high\|medium","explanation":"..."}],"skill_proficiency":[{"skill":"...","level":"self-reported","evidence":"..."}],"recommended_learning_order":[],"rubric_source":"... or null","assumption":"... or null","rubric_supported":true\|false}`. Unsupported careers return no inferred gaps and an assumption. Missing profile: `400`. |
| `GET /api/skills/gaps` | Bearer; no body. | `200` latest analysis with the shape above; no prior analysis: `200 {"items":[]}`. |

### Roadmap

| Method and path | Auth/body | Expected response |
|---|---|---|
| `POST /api/roadmap/generate` | Bearer; no body; requires a profile. | `201 {"id":"...","user_id":"...","target_career":"...","estimated_completion_weeks":1,"weekly_roadmap":[],"tasks":[...],"status":"active","generation_note":"...","practice_pack":[...]}`. Task fields include `id,title,description,skill_category,difficulty,estimated_duration_hours,resource_links,completion_status,week,day,objective,practice_exercise,mini_project`. Missing profile: `400`. |
| `GET /api/roadmap` | Bearer; no body. | `200 {"items":[roadmap,...]}`. |
| `GET /api/roadmap/{roadmap_id}` | Bearer; no body. | `200` owned roadmap. Missing or not owned: `404 {"detail":"Roadmap not found"}`. |
| `PUT /api/roadmap/task/{task_id}/complete` | Bearer JSON `{"completed":true,"reflection":"optional, max 1000 chars"}`; `completed` defaults true. | `200` updated containing roadmap. The completion state is persisted and a progress event is added. Unknown/non-owned task: `404 {"detail":"Task not found"}`. |

### Assessments

| Method and path | Request | Expected response |
|---|---|---|
| `POST /api/assessment/generate` | Bearer JSON `{"skill_categories":["python"],"question_count":5,"roadmap_id":"optional owned id"}`. Categories max 20; count 1-20. | `201 {"id":"...","questions":[{"id":"...","prompt":"...","question_type":"short_answer","options":[],"skill_category":"...","difficulty":"...","evaluation_criteria":"..."}],"score_percent":null,"weak_concepts":[]}`. Expected answers are excluded. Non-owned roadmap: `404`. |
| `POST /api/assessment/submit` | Bearer JSON `{"assessment_id":"...","answers":{"<question id>":"answer"}}`; answers can be empty, unknown question IDs are rejected. | `200 {"assessment":{"id":"...","questions":[public question fields],"score_percent":0,"weak_concepts":[]},"updated_roadmap":null\|roadmap}`. Unknown assessment: `404`; repeated submission: `409`; unknown question id: `422`. Scoring uses the code's stored-answer matcher, not human or LLM grading. |
| `GET /api/assessment/history` | Bearer; no body. | `200 {"items":[{"id":"...","questions":[public question fields],"score_percent":null\|number,"weak_concepts":[]} ]}`. Expected answers are excluded. |

### Progress

| Method and path | Auth/body | Expected response |
|---|---|---|
| `GET /api/progress/dashboard` | Bearer; no body. | `200 {"completed_tasks":0,"pending_tasks":0,"assessment_count":0,"average_assessment_score":null\|number,"learning_days":0,"recent_activity":[]}`. Counts aggregate tasks in the user's roadmaps and submitted scores. |
| `GET /api/progress/history` | Bearer; no body. | `200 {"items":[progress record,...]}`; records contain event fields such as `event_type`, `task_id` or `assessment_id`, score/decision where applicable, and timestamps. |

### AI Mentor

| Method and path | Request | Expected response |
|---|---|---|
| `POST /api/chat` | Bearer JSON `{"message":"string (1-4000)"}`. | `200 {"answer":"string","created_at":"ISO timestamp"}`. When provider credentials are absent/unavailable, current code returns a fallback answer with the same shape. |
| `GET /api/chat/history` | Bearer; no body. | `200 {"items":[{"message":"...","answer":"...","created_at":"...","updated_at":"..."}]}` for the authenticated user. |

## Integration-test boundaries and current verification

- **FastAPI workflow suite:** use `pytest -q` from `backend`. The test fixture explicitly disables Mongo and external LLM calls; it uses `TestClient` plus in-memory persistence to exercise all API groups, auth, validation/ownership errors, roadmap generation, assessments, all three progress thresholds, and history preservation. It does not by itself prove MongoDB persistence.
- **QA fixes:** comma-separated `FRONTEND_ORIGINS` is parsed before Pydantic's JSON decoding; pytest fixtures are isolated from configured services; profile POST now creates only and PUT now replaces only, with consistent conflict/not-found statuses.
- **MongoDB:** a separate real MongoDB probe and a Mongo-backed API end-to-end flow passed during QA. They exercised ping, insert/read/update, registration, profile, LangGraph roadmap persistence, task completion, low-score adaptation, assessment history, progress, and chat; the temporary probe collection and uniquely identified test user were removed afterward. For future runs use a dedicated development/test database; never point the collection at production.
- **LLM:** a real-provider request was attempted separately but did not return valid structured output. This integration is **BLOCKED** pending a working provider configuration/response. The API's fallback behavior remains available; successful `/api/chat` fallback output is not counted as an LLM integration pass. No key is included in this repository or collection.
- **Postman runtime:** the collection/environment JSON parsed, every request method/path matches FastAPI OpenAPI, and all embedded JavaScript scripts compile. The collection has 29 requests for the 21 implemented method/path operations. It was not executed inside Postman Runner in this environment.
- **Exception handling:** unhandled errors return generic `500 {"detail":"Internal server error"}`; expected `HTTPException` statuses and FastAPI `422` validation bodies retain their application/framework response shapes.

### QA result summary

| Check | Result | Evidence |
|---|---|---|
| Full pytest/TestClient suite | **PASS** | 11 tests passed; the fixture avoids external services. |
| Every API method/path represented in Postman | **PASS** | 21 OpenAPI operations matched; no invented operations. |
| Postman JSON/environment and script syntax | **PASS** | Both JSON documents parse; 30 embedded scripts compile. |
| Real MongoDB connection and CRUD | **PASS** | Isolated development probe plus Mongo-backed API workflow; QA data cleaned. |
| LangGraph planning and low-score conditional path | **PASS** | API flow produced remedial tasks and preserved a completed task and prior assessment history. |
| Real LLM provider response | **BLOCKED** | Request did not produce validated structured output; no mocked response counted as success. |
| Run collection in Postman Runner | **BLOCKED** | Artifacts are ready to import, but Postman Runner was not executed here. |

For CI, keep a separate test database and API credentials in secret storage. Do not export a Postman environment containing live access tokens or production keys.
