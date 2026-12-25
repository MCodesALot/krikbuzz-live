# Krikbuzz Live

A mobile-first, real-time, AI-powered cricket match centre built for the India AI Open challenge.

## Technology Stack

- **Frontend:** React, Vite, Tailwind CSS, Lucide React
- **Backend:** Python, FastAPI
- **Database:** Supabase PostgreSQL
- **ORM:** SQLAlchemy
- **Database migrations:** Alembic
- **Authentication:** JWT (PyJWT) and Argon2 (pwdlib)
- **Testing:** Pytest, FastAPI TestClient and SQLite
- **Real-time communication:** WebSockets (FastAPI, native WebSocket protocol)
- **AI:** Commentary, moderation and match Q&A (planned)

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

10. Verify that Row Level Security (RLS) is enabled on the `users`, `matches`, `balls` and `predictions` tables in Supabase.

Never commit the `.env` file, database credentials, JWT secrets or API keys to version control.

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

The frontend currently provides the application foundation and backend connectivity verification. The complete match dashboard will be implemented in a later phase.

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
| Fan | Standard authenticated user access |
| Admin | Standard access and permission to manually simulate deliveries |

All publicly registered users receive the fan role by default. Users cannot assign themselves administrator privileges during registration.

Administrative operations are protected through server-side role-based authorization.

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
      "commentary": null,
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

Production performance has not yet been verified. Local WebSocket latency results are documented below.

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

Live PostgreSQL submission, settlement, adjacent-bucket scoring (3 points), leaderboard retrieval and mixed-event broadcasting have been verified. The prediction and leaderboard frontend remains pending.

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
```

The admin verification script expects an administrator account with email `admin@example.com` and prompts securely for its password. Provision that account or adjust the script email for your own administrator. These network tests use the running demo match and its configured database; the admin test generates a real simulated delivery. All four original scripts passed again after being updated to ignore non-ball events. The leaderboard broadcast script also passed, receiving five consecutive balls and a leaderboard notification.

## Testing

### Backend Tests

From the backend folder with the virtual environment active and the environment configuration completed:

```cmd
python -m pytest -v
```

Automated authentication, match API and prediction tests use an isolated in-memory SQLite database to avoid modifying actual Supabase data.

Cricket engine tests use predetermined delivery outcomes to verify scoring logic, innings transitions, match completion and sequence preservation.

The continuous simulator is disabled during automated API testing to ensure predictable and isolated test execution.

PostgreSQL delivery concurrency and persistence are verified separately through manual integration tests. Concurrent prediction submission stress testing remains pending.

### Frontend Build

From the frontend folder:

```cmd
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
| **Total** | **85** | **85** |

Latest test execution:

```text
85 passed, 1 warning in 2.99s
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
- Admin broadcast and persisted payload comparison: Passed (including live timing metadata)
- Local 50-client load test: Passed (500/500 receptions)
- Live prediction submission and settlement: Passed
- Adjacent-bucket scoring and leaderboard retrieval: Passed
- Real-time leaderboard notifications and ball sequence continuity: Passed

### Known Testing Issue

A non-blocking Starlette TestClient deprecation warning related to `httpx` is present.

All 85 automated tests pass despite this warning.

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
- [ ] Frontend authentication interface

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
- [ ] Live scoreboard frontend
- [x] WebSocket broadcasting
- [x] WebSocket reconnection and missed-event replay
- [x] Predictions and leaderboard backend
- [x] Prediction deadline enforcement and automatic settlement
- [x] Real-time leaderboard refresh notifications
- [ ] Predictions and leaderboard frontend
- [ ] Moderated fan chat

### AI Features

- [ ] AI-generated ball-by-ball commentary
- [ ] AI-powered chat moderation
- [ ] Grounded match Q&A

### User Interface and Deployment

- [ ] Responsive match dashboard
- [ ] Loading, empty and error states across match features
- [ ] Accessibility verification
- [x] Local WebSocket load testing
- [ ] Deployed WebSocket load testing
- [ ] Production deployment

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
- Row Level Security is enabled on the `users`, `matches`, `balls` and `predictions` tables.
- Database access is performed through the backend, which enforces authentication and authorization independently of RLS.
- API inputs are validated using Pydantic and FastAPI.
- Automated API tests use an isolated database.

## Current Limitations

- The simulator uses simplified T20 cricket rules.
- Only the continuously running demo match is automatically initialized.
- The simulator currently assumes a single application worker. Multi-instance coordination is not yet implemented.
- Ball history retrieval returns all deliveries after the requested sequence number. Large historical responses may become expensive as the database grows.
- Live WebSocket events include `generated_at` timing metadata; historical events do not.
- Production scalability and deployed delivery latency have not yet been verified. Local latency measurements use a shared backend/client clock and exclude time waiting for the delivery lock.
- Concurrent prediction submission has not been stress-tested against PostgreSQL.
- Leaderboard notifications are not replayed; clients must refresh rankings after reconnection.
- Fan chat and AI integration are pending.
- The complete frontend match dashboard and production deployment are pending.

## AI Usage

AI tools are used to assist with project planning, implementation, debugging, testing and documentation.

AI-assisted code is reviewed and verified through manual integration tests and automated tests.

Core cricket scoring and authorization use deterministic logic rather than LLM-generated decisions. Prediction deadlines, settlement, scoring and leaderboard rankings also use deterministic backend logic. Live testing identified a missing replay function after an AI-assisted edit; the function was restored and a regression test added.

AI will be used for language-based features such as commentary, chat moderation and grounded match Q&A rather than authoritative cricket calculations.

Detailed AI contributions and verification activities are documented in the AI Usage Log.

## Documentation

- [System Architecture](ARCHITECTURE.md)
- [AI Usage Log](AI_USAGE.md)