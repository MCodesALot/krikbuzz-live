# Krikbuzz Live

A mobile-first, real-time, AI-powered cricket match centre built for the India AI Open challenge.

## Live Demo

- **Application:** https://krikbuzz-live-le7h.onrender.com/
- **Health:** https://krikbuzz-live-le7h.onrender.com/api/health
- **API documentation:** https://krikbuzz-live-le7h.onrender.com/docs
- **Demo fan:** `fan@example.com` / `DemoPassword123!` (disposable shared account)

Deployed on Render's free Docker web service in Singapore with Supabase PostgreSQL. The service may sleep when idle; allow time for a cold start. The simulator runs while the service is active, not during suspension. Continuous 24/7 availability through 31 January is not guaranteed by this hosting tier.

## Technology Stack

- **Frontend:** React, Vite, Tailwind CSS, Lucide React
- **Backend:** Python, FastAPI
- **Database:** Supabase PostgreSQL
- **ORM:** SQLAlchemy
- **Database migrations:** Alembic
- **Authentication:** JWT (PyJWT) and Argon2 (pwdlib)
- **Testing:** Pytest, FastAPI TestClient and SQLite
- **Real-time communication:** WebSockets (FastAPI, native WebSocket protocol)
- **AI:** Google Gemini via Google Gen AI SDK (chat moderation, AI-selected commentary phrases and grounded match Q&A implemented)

## Local Setup (Windows CMD)

### Backend

From the project root:

```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

### Environment and Database Setup

1. Create a Supabase PostgreSQL project.
2. Copy the Session Pooler connection URI from Supabase.
3. Create a `.env` file in the project root using `.env.example` as a template.
4. Configure `DATABASE_URL` using the `postgresql+psycopg://` driver.
5. URL-encode any special characters in the database password.
6. Generate a secure JWT secret:

```cmd
python -c "import secrets; print(secrets.token_hex(32))"
```

7. Set the generated value as `JWT_SECRET` in `.env`.
8. Keep the remaining environment variables as specified in `.env.example` unless customization is required.
9. Apply the database migrations from the backend directory:

```cmd
python -m alembic upgrade head
```

10. Verify that Row Level Security (RLS) is enabled on the `users`, `matches`, `balls`, `predictions` and `chat_messages` tables in Supabase.

Never commit the `.env` file, database credentials, JWT secrets or API keys to version control.

### AI Configuration

Create a Gemini API key in Google AI Studio and configure the following in the root `.env` file:

```dotenv
LLM_PROVIDER=gemini
LLM_API_KEY=your_api_key
LLM_MODEL=gemini-3.5-flash-lite
```

Replace the placeholder with your own key. The configured model was verified during development. API availability and quotas depend on your provider account. Never commit the actual key.

### Start the Backend

From the backend directory with the virtual environment active:

```cmd
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Backend: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

The demo match is automatically initialized when the backend starts. If the match already exists, its previous state is preserved.

The continuous cricket simulator starts automatically and generates deliveries at a configured interval of 2.5 seconds.

Run only one backend worker at this stage to avoid multiple independent simulators.

### Frontend

Open a separate CMD terminal at the project root:

```cmd
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

The frontend provides the complete live match dashboard: scoreboard, ball-by-ball feed, authentication, admin controls, predictions, leaderboard, moderated fan chat and Ask the Match. Vite proxies API and WebSocket requests to the local backend.

## Production Deployment

The root `Dockerfile` builds the React frontend using Node 24 and serves its compiled assets from FastAPI in a Python 3.13 image. API routes and WebSockets share the frontend origin; HTTPS/WSS are provided by Render. The container runs Alembic migrations before starting one Uvicorn worker on the platform-provided `PORT` (8000 fallback).

Render configuration: Docker runtime, `main` branch, repository root as build context, `./Dockerfile`, free instance, Singapore region, health check `/api/health`. Supply the eight settings from `.env.example` through the hosting environment, not through committed secrets. No custom start command is required. Public-repository deployment is manually redeployed when application changes need to go live.

To build and run locally with Docker installed, from the repository root:

```cmd
docker build -t krikbuzz-live .
docker run --rm --env-file .env -p 8000:8000 krikbuzz-live
```

Use a separate development database when running a local simulator while production is active. Do not run two simulators against the same demo match. The Docker build was verified on Render, not locally. The `.dockerignore` excludes local secrets, dependencies and generated artifacts.

## API Endpoints

### Implemented Endpoints

| Method | Endpoint | Authentication | Description |
|---|---|---|---|
| GET | `/api/health` | Public | Backend health check |
| POST | `/api/auth/signup` | Public | Register a fan account |
| POST | `/api/auth/login` | Public | Authenticate and receive a JWT |
| GET | `/api/auth/me` | Bearer token | Retrieve authenticated user details |
| GET | `/api/matches` | Public | Retrieve available matches and current scores |
| GET | `/api/matches/{id}/balls?since=0` | Public | Retrieve historical deliveries after a sequence number |
| POST | `/api/matches/{id}/simulate` | Admin only | Manually generate, persist and broadcast a delivery |
| POST | `/api/matches/{id}/predictions` | Fan bearer token | Submit an upcoming-over prediction |
| GET | `/api/matches/{id}/leaderboard` | Public | Retrieve current-cycle rankings |
| POST | `/api/matches/{id}/chat` | Bearer token | Submit a message for AI moderation and publication |
| GET | `/api/matches/{id}/chat` | Public | Retrieve approved chat history |
| POST | `/api/matches/{id}/ask` | Bearer token | Ask a grounded match question |
| WS | `/ws?matchId=demo&since=0` | Public | Replay missed deliveries and stream live events |

Interactive API documentation is available at `/docs`.

### Authentication

The signup and login endpoints return a JWT access token along with user details.

Protected endpoints require the following HTTP header:

```text
Authorization: Bearer YOUR_ACCESS_TOKEN
```

Access tokens expire after 60 minutes by default.

Passwords are securely hashed using Argon2 before being stored in the database. Passwords and password hashes are never included in API responses.

### User Roles

| Role | Permissions |
|---|---|
| Fan | Standard authenticated user access, including predictions |
| Admin | Chat, Q&A and manual delivery simulation; cannot submit fan predictions |

All publicly registered users receive the fan role by default. Users cannot assign themselves administrator privileges during registration.

Administrative operations are protected through server-side role-based authorization.

## Demo Fan Account

The deployed database has a disposable test fan account, verified during production testing:

- Email: `fan@example.com`
- Password: `DemoPassword123!`

For a fresh database, register a test fan through the signup endpoint before running the verification scripts. Use these credentials only for a disposable demo fan account, never for an administrator or personal account.

## Admin Account Setup

To provision an administrator:

1. Register a separate account using the signup endpoint and a strong, unique password.
2. Open the `users` table in the Supabase dashboard.
3. Locate the designated administrator account.
4. Change its role from `fan` to `admin`.
5. Save the changes and log in using the administrator credentials.

Admin privileges are enforced on the backend using the user's current database role.

Administrator credentials must not be committed to version control.

## Cricket Match Simulator

Krikbuzz Live includes a continuously running T20 cricket simulator featuring Bengaluru and Mumbai.

The demo match uses the permanent match ID `demo`.

### Simulator Features

- Automatic delivery generation at a configured interval of 2.5 seconds.
- Two innings of up to 20 overs each.
- Runs, wickets, wides and no-balls.
- Weighted random selection of delivery outcomes.
- Deterministic cricket scoring logic.
- Correct legal-ball counting and cricket over notation.
- Current and required run rate calculations.
- Automatic innings transitions and target calculation.
- Successful chases, wins, losses and ties.
- Continuous match cycling without resetting sequence numbers.
- Persistent match state and delivery history in PostgreSQL.
- Admin-only manual delivery generation.
- PostgreSQL row-level locking for concurrent delivery generation.
- Transactional updates to match state and delivery history.

### Cricket Rules

The simulator follows a simplified T20 cricket format:

- Each innings consists of a maximum of 20 overs or 10 wickets.
- Each over consists of six legal deliveries.
- Wides and no-balls add one extra run without increasing the legal-ball count.
- The second innings target is the first innings score plus one run.
- A successful run chase immediately completes the match.
- Equal scores at the end of the second innings result in a tie.
- A completed match automatically starts a new cycle on the next simulated delivery.

Advanced cricket rules such as free hits, individual player statistics, complex dismissals and super overs are outside the current implementation scope.

### Match Persistence and Sequence Numbers

Every delivery is assigned a unique, increasing sequence number within its match.

The `cycle_id` identifies individual match cycles, while the sequence number continues increasing across innings transitions, completed matches and server restarts.

Match state and delivery records are committed together in a database transaction to maintain consistency.

### Ball History Retrieval

The ball history endpoint returns all deliveries with sequence numbers greater than `since`, ordered in ascending sequence order.

Example:

```text
GET /api/matches/demo/balls?since=100
```

This retrieves all stored deliveries after sequence number 100.

Example response structure:

```json
{
  "balls": [
    {
      "type": "ball",
      "match_id": "demo",
      "seq": 101,
      "cycle_id": 1,
      "innings": 1,
      "over": 17,
      "ball_number": 2,
      "batting_team": "Bengaluru",
      "runs": 4,
      "extras": 0,
      "extra_type": "none",
      "is_wicket": false,
      "is_legal": true,
      "total_runs": 120,
      "total_wickets": 3,
      "legal_balls": 98,
      "overs": "16.2",
      "run_rate": 7.35,
      "commentary": "16.2: Four runs — Bengaluru are 120/3.",
      "created_at": "2026-12-25T00:00:00Z"
    }
  ]
}
```

The values above are illustrative.

Sequence-based retrieval provides the foundation for recovering missed deliveries during WebSocket reconnections.

### Simulator Verification

| Metric | Observed Result |
|---|---|
| Configured delivery interval | 2.5 seconds |
| Average measured interval | 2.51 seconds |
| Maximum measured interval | 2.52 seconds |
| Intervals within 3 seconds | 9/9 |
| Concurrent delivery requests tested | 5 |
| Unique consecutive sequences | Verified |
| Server restart persistence | Verified |
| Automatic match cycling | Verified |
| Manual delivery persistence | Verified |
| Admin-only simulation | Verified |

Interval measurements were collected locally across nine consecutive delivery intervals.

During restart verification, the match sequence remained at 849 while the server was stopped and subsequently increased to 1137 after restarting.

Production delivery intervals were also measured during the 50-client test: average 2.49 seconds and maximum 2.69 seconds across nine observed intervals. These short tests do not establish uninterrupted operation.

## Predictions and Leaderboard

- Authenticated fans predict the total runs in an upcoming over using the buckets `0-5`, `6-10` and `11+`.
- Only one prediction per fan, match cycle, innings and over is permitted.
- Predictions lock on the first delivery of the target over, including an illegal delivery.
- PostgreSQL row-level locking coordinates prediction submission with delivery generation.
- Settlement is automatic and transactional: 10 points for an exact bucket, 3 for an adjacent bucket and 0 otherwise.
- Runs and extras count towards the actual over total. A played partial over is settled when the innings ends; predictions for unplayed overs are voided.
- Rankings include settled predictions in the current cycle, ordered by points, correct predictions and user ID. Historical predictions remain stored.

Example authenticated request to `POST /api/matches/demo/predictions`:

```json
{"innings": 1, "over": 2, "bucket": "6-10"}
```

The innings and over must match the currently open prediction window; the values above are illustrative. Successful submission returns HTTP 201. Duplicate or closed-window predictions return HTTP 409.

Retrieve rankings using `GET /api/matches/demo/leaderboard`. WebSocket events of type `leaderboard` notify clients to refresh rankings. These notifications do not advance ball sequence numbers and are not replayed; clients should fetch rankings again after reconnecting.

Live PostgreSQL submission, settlement, adjacent-bucket scoring (3 points), leaderboard retrieval and mixed-event broadcasting have been verified. The prediction and leaderboard frontend has passed manual integration testing, including two-browser ranking updates.

## Fan Chat and AI Moderation

- Authenticated users can submit messages of up to 500 characters; blank messages are rejected.
- Sender identity is derived from the authenticated user, not the request body.
- Each user is limited to five submission attempts per rolling ten-second window, including rejected moderation attempts.
- Gemini classifies messages as ALLOW or BLOCK before publication. Normal cricket discussion and friendly rivalry are permitted.
- Approved messages are persisted in PostgreSQL before broadcasting to connected clients.
- Blocking moderation runs in a worker thread, and the database transaction is released before the external AI request.
- Moderation fails closed: provider failures or invalid responses do not publish messages.

Chat history is scoped to the permanent match ID, not `cycle_id`. Approved messages remain visible across simulation cycles, including approved test messages. Cycle-specific chat rooms are a future improvement.

### Chat API

Send an authenticated request to `POST /api/matches/demo/chat`:

```json
{"text": "What a brilliant six!"}
```

| HTTP status | Meaning |
|---|---|
| 201 | Approved message persisted and broadcast |
| 401 | Missing or invalid authentication |
| 404 | Match not found |
| 422 | Invalid input or message rejected by moderation |
| 429 | Rate limit exceeded; Retry-After header provided |
| 503 | Moderation unavailable |

Retrieve approved messages with `GET /api/matches/demo/chat?limit=50`. The default limit is 50 and the maximum is 100. Use `after_id` to retrieve messages with IDs greater than a known message ID, in ascending order.

WebSocket events of type `chat` contain the message ID, match ID, user ID, sender name, text and creation timestamp. Chat events do not advance ball sequence numbers. Clients should reconcile recent history after reconnecting and deduplicate by message ID. Concurrent chat submissions may arrive out of order.

### Chat Verification

- 27 automated chat tests passed using mocked moderation and isolated SQLite storage.
- Four live Gemini moderation cases passed: normal discussion, abuse, friendly rivalry and an abusive prompt injection attempt.
- Two simultaneous WebSocket clients received the same approved message.
- PostgreSQL persistence, HTTP 422 rejection, non-persistence of rejected messages, authentication and history recovery were verified.
- One local end-to-end chat test measured 3.47 seconds, including AI moderation, persistence and reception. This is not an average or isolated WebSocket latency measurement.

Run `python verify_chat.py` from the backend directory while the server is running. The script prompts for fan credentials and submits one approved test message and one abusive test message.

## AI Commentary and Grounded Match Q&A

### Commentary

At startup, `initialize_commentary_templates()` runs in a background thread and asks Gemini to select and order allowlisted phrases for nine delivery categories: dot, single, double, triple, four, six, wicket, wide and no-ball. The response is validated before populating a thread-safe in-memory cache. `generate_commentary(ball)` selects a phrase by sequence number and inserts the authoritative delivery position, batting team and score. The ball and commentary are committed together before WebSocket broadcast. Built-in phrases are used before initialization or if initialization fails; historical balls created before this feature may have null commentary.

This is AI-selected phrase rendering, **not fresh LLM inference for every ball**; the per-ball AI generation requirement is only partially met. At a 2.5-second interval, individual calls would require approximately 34,560 requests/day. The tested Gemini account allowed 500 requests/day for the configured model. Gemma 4 26B took 25.42 seconds and 1,174 total tokens (1,127 thinking tokens) on one simple request; disabling thinking via `thinking_budget=0` was rejected. These observations motivated the cached approach. Quotas may change. The cache is not persisted and initialization is attempted once per startup.

### Ask the Match

`POST /api/matches/{id}/ask` requires a bearer token and accepts `{"question":"What is the current score?"}`. It returns `{"answer":"..."}`. Questions are trimmed, limited to 500 characters and cannot be blank. The separate per-user sliding window limiter permits three attempts per 60 seconds before calling Gemini.

Gemini classifies untrusted question text into an allowlisted intent: current_score, batting_team, run_rate, chase_status, sixes, fours, wickets, last_ball, last_over, leaderboard, match_status or unsupported. Python and controlled SQLAlchemy queries construct the answer; the model cannot execute SQL or supply authoritative statistics. Ball statistics are scoped to the current cycle. The database transaction is released before classification and match state is fetched again afterward. The synchronous endpoint runs in FastAPI's thread pool.

Unsupported questions (including player-level data and future predictions) return HTTP 200 with an explanatory refusal. Missing authentication returns 401, unknown match 404, invalid input 422, rate limit 429 with Retry-After, and AI failure 503. Intent classification can be wrong; separate queries can observe different moments of the live match. Rate limits are process-local and do not guarantee protection against shared provider quota exhaustion.

### Verification

- `python verify_commentary.py`: successful Gemini initialization and all nine outcome checks.
- `python verify_live_commentary.py`: ten consecutive WebSocket deliveries with commentary, correct score/team and matching persisted history (sequences 2336–2345). This test does not distinguish AI-selected phrases from fallback phrases.
- `python verify_ask.py`: three live Gemini questions passed (score, sixes, unsupported player question), plus authentication and rate limiting; average response 0.95 seconds across three requests.
- 26 automated Q&A tests passed in 2.06 seconds; full regression suite: 138 passed in 4.48 seconds. Mocked classification tests verify controlled answers, not real-model classification accuracy.

## Real-Time WebSocket Streaming

Connect to the local backend using:

```text
ws://127.0.0.1:8000/ws?matchId=demo&since=0
```

Both automatic and admin-generated deliveries are persisted before being broadcast. Each client receives ordered ball events with strictly increasing sequence numbers. The shared asynchronous delivery lock coordinates automatic and manual generation, while synchronous database work runs outside the event loop.

### Reconnection and Replay

Clients retain their last received sequence and pass it as `since` when reconnecting. The server registers the client before reading the latest persisted sequence (watermark), buffers incoming live events, and retrieves historical deliveries up to that watermark in batches of 200. It then continues streaming buffered and new live events, discarding duplicate sequences. Unexpected sequence gaps or queue overflow cause the connection to close so the client can reconnect and recover from history.

Each client has an independent queue bounded to 256 events and a five-second send timeout. This isolates slow clients and limits per-connection queue memory.

Live ball events include an additional `generated_at` timestamp from the backend, used for latency measurement. Historical ball responses retain their database `created_at` timestamp and do not include this live-only metadata.

### Local Performance Test Results

A controlled local test used 50 simultaneous WebSocket clients and 10 consecutive deliveries per client.

| Metric | Observed result |
|---|---:|
| Concurrent clients | 50 |
| Expected event receptions | 500 |
| Actual event receptions | 500 |
| Delivery success rate | 100% |
| Average latency | 317.07 ms |
| Median latency | 306.55 ms |
| P95 latency | 387.82 ms |
| Maximum latency | 405.39 ms |
| Receptions within one second | 500/500 |
| Missing deliveries | 0 |
| Duplicate deliveries | 0 |
| Out-of-order deliveries | 0 |
| Negative latency samples | 0 |
| Total test duration | 25.82 seconds |

Latency was measured from the start of delivery generation after acquiring the delivery lock to client reception, including database persistence, serialization and broadcasting. An initial test using the database clock produced invalid negative latency samples; the corrected test uses the same machine clock for the backend and clients. These are local results with a remote PostgreSQL database, not production performance guarantees.

### Production Performance Test Results

On 27 December 2026, `verify_production_load.py` connected 50 simultaneous WSS clients from one laptop to the public Render deployment and verified ten consecutive deliveries per client (sequences 5858–5867).

| Metric | Observed result |
|---|---:|
| Connected clients | 50/50 |
| Event receptions | 500/500 |
| Delivery success | 100% |
| Missing / duplicate / out-of-order deliveries | 0 / 0 / 0 |
| Average reception spread | 23.19 ms |
| P95 / maximum reception spread | 30.57 / 30.57 ms |
| Reception spreads within one second | 10/10 |
| Average / maximum observed delivery interval | 2.49 / 2.69 s |
| Estimated average end-to-end latency | 948.54 ms |
| Estimated P95 end-to-end latency | 1073.93 ms |
| Estimated maximum end-to-end latency | 1079.81 ms |
| Negative estimated latency samples | 0 |
| Total test duration | 31.04 s |

Reception spread is the difference between earliest and latest application-level receipt timestamps for a delivery on the test laptop. It is not absolute server-to-client latency. End-to-end estimates compare server and client wall clocks without independent synchronization; some estimates exceed one second. The absolute one-second production requirement is therefore not conclusively verified. The test is short and uses one client location, not a distributed or sustained capacity test.

Reproduce from the backend directory with the virtual environment active, without starting a local server:

```cmd
python verify_production_load.py
```

### Reconnection Test Results

| Metric | Observed result |
|---|---:|
| Simulated disconnection | 12 seconds |
| Missed deliveries | 4 |
| Recovered deliveries | 4 |
| Recovery rate | 100% |
| Sequence gaps | 0 |
| Duplicate deliveries | 0 |

The client recovered sequences 2192–2195 and continued receiving sequences 2196–2198 in order.

### Reproducing Network Tests

Start the backend, then run these standalone verification scripts from the backend directory in a separate CMD terminal with the virtual environment active:

```cmd
python verify_websocket.py
python verify_reconnection.py
python verify_admin_broadcast.py
python verify_websocket_load.py
python verify_leaderboard_broadcast.py
python verify_chat.py
python verify_live_commentary.py
python verify_ask.py
```

The admin verification script expects an administrator account with email `admin@example.com` and prompts securely for its password. Provision that account or adjust the script email for your own administrator. These network tests use the running demo match and its configured database; the admin test generates a real simulated delivery. All four original scripts passed again after being updated to ignore non-ball events. The leaderboard broadcast script also passed, receiving five consecutive balls and a leaderboard notification.

## Testing

### Backend Tests

From the backend folder with the virtual environment active and the environment configuration completed:

```cmd
python -m pytest -v
```

Automated authentication, match API, prediction, chat and Q&A tests use an isolated in-memory SQLite database to avoid modifying actual Supabase data.

Cricket engine tests use predetermined delivery outcomes to verify scoring logic, innings transitions, match completion and sequence preservation.

The continuous simulator is disabled during automated API testing to ensure predictable and isolated test execution.

PostgreSQL delivery concurrency and persistence are verified separately through manual integration tests. Concurrent prediction submission stress testing remains pending.

### Frontend Lint and Build

From the frontend folder:

```cmd
npm run lint
npm run build
```

### Latest Test Results

| Test Category | Passed | Total |
|---|---:|---:|
| Registration and validation | 4 | 4 |
| Login | 2 | 2 |
| Bearer authentication | 3 | 3 |
| Password hashing | 1 | 1 |
| JWT validation | 1 | 1 |
| Role-based authorization | 2 | 2 |
| Health endpoint | 1 | 1 |
| Cricket engine | 25 | 25 |
| Match APIs and admin simulation | 11 | 11 |
| WebSocket connection manager | 8 | 8 |
| Predictions and leaderboard | 26 | 26 |
| WebSocket stream regression | 1 | 1 |
| Chat, moderation and rate limiting | 27 | 27 |
| Grounded match Q&A | 26 | 26 |
| **Total** | **138** | **138** |

Latest test execution:

```text
138 passed in 5.31s
```

### Manual Integration Verification

- PostgreSQL connection and database migrations: Passed
- User registration and database persistence: Passed
- Login and input validation: Passed
- Bearer token authentication: Passed
- Fan and admin authorization: Passed
- Row Level Security verification: Passed
- Production frontend build: Passed
- Cricket scoring and legal-ball counting: Passed
- Persistent match and delivery records: Passed
- Concurrent delivery generation: Passed
- Automatic innings and match transitions: Passed
- Simulator shutdown and restart persistence: Passed
- Local delivery interval verification: Passed
- Match API response validation: Passed
- Sequence-based history filtering and ordering: Passed
- Invalid sequence and nonexistent match handling: Passed
- Admin-only manual simulation: Passed
- Live WebSocket streaming: Passed
- Reconnection and recovery of four missed deliveries: Passed
- Admin broadcast and persisted payload comparison: Passed (excluding live-only timing metadata)
- Local 50-client load test: Passed (500/500 receptions)
- Live prediction submission and settlement: Passed
- Adjacent-bucket scoring and leaderboard retrieval: Passed
- Real-time leaderboard notifications and ball sequence continuity: Passed

- Live Gemini moderation: Passed (4/4 cases)
- Chat persistence and two-client WebSocket broadcast: Passed
- Abusive message rejection and non-persistence: Passed
- Chat history recovery: Passed
- Commentary initialization and nine delivery categories: Passed
- Ten live commentary events and persistence: Passed
- Three live Q&A questions, authentication and rate limiting: Passed

### Testing Notes

The earlier Starlette TestClient deprecation warning related to `httpx` did not appear in the latest 138-test run. Automated moderation tests use mocked responses; live provider behavior is verified separately.

## Frontend Integration Verification

- Live scoreboard, ball feed and forced WebSocket reconnection with missed-delivery recovery: passed.
- Authentication and admin controls: six manual integration tests passed.
- Predictions and leaderboard: six manual integration tests passed, including duplicate handling and two-browser ranking updates.
- Fan chat: six manual integration tests passed, including moderation, rate limiting and recent-history recovery.
- Ask the Match: six manual integration tests passed, including grounded answers, unsupported questions, rate limiting, one prompt injection scenario and user-specific history isolation.
- Responsive dashboard: ten checks passed across five viewport widths.
- Basic accessibility: eight manual checks passed.

## Production Integration Verification

Manual verification on 27 December 2026:

- Seven public smoke checks passed: incognito dashboard, health, Swagger, scoreboard, ball feed, WebSocket connection and refresh.
- Eighteen feature checks passed: authentication (4), predictions and leaderboard (4), fan chat (4), grounded Q&A (3), admin simulation and reconnection (3).
- Three additional moderation cases (targeted insult, threat and abusive prompt injection) were blocked. A borderline dismissive message was allowed; moderation is probabilistic.
- Ten local same-origin production-serving checks passed before deployment; the subsequent cloud Docker build and deployment succeeded.
- Production load test: 50 clients, 500/500 ordered receptions, no missing or duplicate events.

## Feature Status

### Foundation

- [x] Backend foundation
- [x] Health endpoint and automated test
- [x] React frontend foundation
- [x] Frontend-backend connectivity
- [x] Connection error handling
- [x] Production frontend build

### Database and Authentication

- [x] Supabase PostgreSQL integration
- [x] SQLAlchemy database configuration
- [x] User model and Alembic migrations
- [x] User registration and login APIs
- [x] Secure Argon2 password hashing
- [x] JWT bearer authentication
- [x] Fan and admin authorization
- [x] Automated authentication tests
- [x] Frontend authentication interface

### Cricket and Real-Time Features

- [x] Match and ball database models
- [x] Cricket scoring engine
- [x] Continuous match simulator
- [x] Persistent ball-by-ball events
- [x] Legal-ball counting and run rate calculations
- [x] Automatic innings transitions
- [x] Match completion and continuous cycling
- [x] Persistent sequence numbers
- [x] Concurrent delivery generation protection
- [x] Match scoreboard API
- [x] Sequence-based ball history API
- [x] Admin-only simulation endpoint
- [x] Automated cricket engine and match API tests
- [x] Live scoreboard frontend
- [x] WebSocket broadcasting
- [x] WebSocket reconnection and missed-event replay
- [x] Predictions and leaderboard backend
- [x] Prediction deadline enforcement and automatic settlement
- [x] Real-time leaderboard refresh notifications
- [x] Predictions and leaderboard frontend
- [x] Moderated fan chat backend
- [x] Persistent chat history and WebSocket broadcasting
- [x] Chat rate limiting and automated tests
- [x] Fan chat frontend

### AI Features

- [x] AI-selected commentary phrases with deterministic per-ball rendering
- [ ] Fresh LLM inference for every ball (partial requirement)
- [x] AI-powered chat moderation
- [x] Grounded match Q&A backend
- [x] Ask the Match frontend

### User Interface and Deployment

- [x] Responsive match dashboard
- [x] Loading, empty and error states across match features
- [x] Basic manual accessibility verification
- [x] Local WebSocket load testing
- [x] Deployed WebSocket load testing (absolute one-second latency not conclusively verified)
- [x] Production deployment (free tier; availability limitations)
- [ ] Multi-instance Redis coordination (G1)
- [ ] AI innings summary with three highlights (G2)
- [ ] Push wicket notifications, offline PWA and voice Q&A (bonus features)

## Security Practices

- Environment variables are used for sensitive configuration.
- Passwords are hashed using Argon2.
- JWT signatures and expiration times are validated on the server.
- Public registration cannot assign administrator privileges.
- User roles are retrieved from the database for authorization.
- Manual match simulation requires administrator privileges.
- Duplicate email addresses are prevented through database constraints.
- Duplicate delivery sequences are prevented through database constraints.
- Duplicate predictions are prevented through database constraints and server-side validation.
- Prediction submission and settlement coordinate through match row locking.
- PostgreSQL row-level locking protects concurrent match updates.
- Match state and delivery records are committed together in a transaction.
- Row Level Security is enabled on the `users`, `matches`, `balls`, `predictions` and `chat_messages` tables.
- Database access is performed through the backend, which enforces authentication and authorization independently of RLS.
- API inputs are validated using Pydantic and FastAPI.
- Automated API tests use an isolated database.
- Chat rate limiting occurs before AI moderation.
- Chat moderation fails closed; rejected messages are not persisted or broadcast.

## Current Limitations

- Frontend JWTs are stored in localStorage, which is vulnerable to token theft if an XSS flaw is introduced.
- Frontend chat recovery is bounded to the latest 100 messages. Q&A history is temporary, limited to ten exchanges and filtered by user.
- Accessibility verification is manual and basic; full screen-reader and WCAG compliance audits have not been performed.
- Q&A answers are snapshots, not continuously updated statistics.

- The simulator uses simplified T20 cricket rules.
- Only the continuously running demo match is automatically initialized.
- The simulator currently assumes a single application worker. Multi-instance coordination is not yet implemented.
- Ball history retrieval returns all deliveries after the requested sequence number. Large historical responses may become expensive as the database grows.
- Live WebSocket events include `generated_at` timing metadata; historical events do not.
- Production testing verified 50 clients for ten deliveries; sustained scalability and absolute one-second production latency remain unverified. Local latency measurements use a shared backend/client clock and exclude time waiting for the delivery lock.
- Concurrent prediction submission has not been stress-tested against PostgreSQL.
- Leaderboard notifications are not replayed; clients must refresh rankings after reconnection.
- Chat rate limiting is in-memory, assumes a single backend instance and resets on restart.
- Gemini availability and API quotas affect chat availability. Moderation is probabilistic; four live cases do not establish comprehensive abuse or prompt injection protection.
- Chat events are not replayed over WebSockets; clients must reconcile REST history. Concurrent submissions may arrive out of order, and ID-based incremental recovery alone may miss late-committed messages.
- Commentary uses cached AI-selected phrases rather than fresh per-ball inference. Q&A supports fixed intents; misclassification, provider outages and shared quotas remain risks.
- Render free hosting may suspend the service during inactivity; cold starts and simulator pauses are expected. Continuous availability through 31 January is not guaranteed.
- Persistent ball history grows continuously while the simulator runs. At 2.5 seconds per delivery, uninterrupted operation would produce about 34,560 balls per day; free database capacity and retention need monitoring. No history pruning is implemented.
- Chat history spans match cycles. Cycle-specific rooms are not implemented.
- Redis multi-instance coordination, AI innings summaries and optional push/PWA/voice features are not implemented.

## AI Usage

AI tools are used to assist with project planning, implementation, debugging, testing and documentation.

AI-assisted code is reviewed and verified through manual integration tests and automated tests.

Core cricket scoring and authorization use deterministic logic rather than LLM-generated decisions. Prediction deadlines, settlement, scoring and leaderboard rankings also use deterministic backend logic. Live testing identified a missing replay function after an AI-assisted edit; the function was restored and a regression test added.

Gemini is used for contextual chat moderation. Authentication, rate limiting, persistence and broadcasting remain deterministic. AI-assisted model selection and timeout configuration were corrected after live testing revealed an unavailable model and an unsupported timeout. Mocked moderation responses conserve API quota and make automated tests reproducible.

Gemini selects allowlisted commentary phrases at startup and classifies Q&A intents. Deterministic rendering and controlled queries supply the facts. See the AI Commentary and Grounded Match Q&A section for the benchmark and limitations.

Detailed AI contributions and verification activities are documented in the AI Usage Log. Production testing distinguishes reception spread from clock-dependent latency; the free-tier deployment and persistent chat design were retained to avoid unnecessary risk and cost.

## Documentation

- [System Architecture](ARCHITECTURE.md)
- [AI Usage Log](AI_USAGE.md)

## Final Local Validation

Validated on 27 December 2026.

| Check | Result |
|---|---|
| Backend automated tests | 138/138 passed |
| Backend test execution time | 5.09 seconds |
| Frontend ESLint | Passed; no reported errors or warnings |
| Frontend production build | Passed |
| Production build time | 1.76 seconds |
| Mobile responsiveness | 10/10 checks passed |
| Basic accessibility | 8/8 checks passed |
| Earlier local WebSocket load test | 50 concurrent clients |
| WebSocket deliveries received | 500/500 |
| Local WebSocket maximum latency | 405.39 ms |

Responsive layout verified at viewport widths of 320, 375, 430, 768 and 1440 pixels. Accessibility checks include keyboard navigation, focus visibility, modal interaction and 200% browser zoom.

These results represent local validation. A subsequent regression run after adding static frontend serving passed all 138 tests in 5.31 seconds. Separate production verification is documented above.
