# Krikbuzz Live — System Architecture

## System Architecture (implemented and deployed)

```mermaid
flowchart TD
    A[React Frontend] <-->|REST API| B[FastAPI Backend]
    A <-->|WebSocket| C[WebSocket Hub]
    B <--> D[(PostgreSQL)]
    E[Match Simulator] --> D
    E --> C
    G[Gemini LLM Provider] --> T[Startup phrase selection and validation]
    T --> F[In-memory phrase cache]
    F --> E
    B --> H[Chat Service and Rate Limiter]
    H --> M[Gemini Moderation]
    M <--> G
    H --> D
    H --> C
    B --> Q[Grounded Match Q&A]
    Q --> G
    Q --> D
```

## Design Decisions

- React and Tailwind CSS for a responsive, mobile-first interface.
- FastAPI for asynchronous APIs and WebSocket support.
- PostgreSQL for persistent match data, users, predictions and chat.
- Deterministic cricket scoring to ensure accurate statistics.
- Background AI phrase initialization and deterministic per-ball rendering to avoid blocking live updates.
- Implemented Gemini moderation in worker threads, with deterministic rate limiting and persistence before chat broadcasting.
- Persistent sequence numbers for WebSocket reconnection and replay.
- Single backend instance for the initial deployment.

## Trade-offs

- A single backend instance simplifies development but limits horizontal scaling.
- AI is used for language-related tasks rather than authoritative cricket calculations.
- The match simulator removes dependency on external live cricket APIs.

## Data Model

### Implemented: Users

| Column | Type | Constraints |
|---|---|---|
| id | Integer | Primary key, auto-increment |
| name | VARCHAR(100) | Not null |
| email | VARCHAR(255) | Unique, indexed, not null |
| password_hash | VARCHAR(255) | Not null |
| role | VARCHAR(20) | fan or admin, defaults to fan |
| created_at | Timestamp with timezone | Defaults to current time |

Database schema changes are managed using SQLAlchemy and Alembic.

Initial migration: `d9359d96c58a`

### Additional Tables

- `matches` and `balls`: Implemented; see Cricket Simulation Architecture below.
- `predictions`: Implemented; see Predictions and Leaderboard Architecture below.
- `chat_messages`: Implemented; see Fan Chat and AI Moderation Architecture below.

The leaderboard is calculated from settled prediction points rather than maintained as a separate table.

Migrations: `e8cdb9237fd7` (matches and balls), `cba10b1cf128` (predictions), `34a4b4c1d5b3` (chat messages).

## Authentication and Authorization

```mermaid
flowchart TD
    A[Client] --> B[Signup or Login API]
    B --> C[Input Validation]
    C --> D[Argon2 Password Hashing or Verification]
    D --> E[(PostgreSQL Users Table)]
    E --> F[JWT Generation]
    F --> A

    A -->|Bearer Token| G[Protected API]
    G --> H[JWT Validation]
    H --> I[Retrieve Current User]
    I --> E
    I --> J{Required Role}
    J -->|Authorized| K[Execute Operation]
    J -->|Insufficient Permissions| L[403 Forbidden]
```

### Security Decisions

- Passwords are hashed using Argon2 with random salts.
- JWT access tokens are signed using HS256 and expire after 60 minutes by default.
- User roles are retrieved from the database for authorization.
- Public registration always assigns the fan role.
- Admin privileges require controlled database-level provisioning.
- Invalid or missing tokens return HTTP 401.
- Insufficient permissions return HTTP 403.
- Database credentials and JWT secrets are loaded from environment variables.
- Row Level Security is enabled on the users, matches, balls, predictions and chat_messages tables as an additional protection layer.
- Backend authorization remains mandatory because privileged database connections may bypass RLS.

## Testing Strategy

- Automated API testing using Pytest and FastAPI TestClient.
- Isolated in-memory SQLite databases for authentication tests.
- Manual PostgreSQL integration testing through Swagger.
- Manual verification of fan and admin access permissions.

Final post-deployment-configuration local regression: 138 automated tests passed in 5.31 seconds, with no warnings reported. Chat and Q&A API tests use isolated SQLite and mocked AI responses; live Gemini and PostgreSQL integration is verified separately.

## Database and Authentication Trade-offs

- Supabase PostgreSQL provides managed persistent storage without requiring a self-hosted database.
- SQLAlchemy and Alembic provide reproducible database schema management.
- SQLite makes automated tests fast and isolated but does not reproduce all PostgreSQL-specific behavior.
- JWT authentication avoids server-side session storage but requires token expiration and secure client-side handling.
- Database role lookups add a query to protected requests but ensure permission changes take effect immediately.
- Manual administrator provisioning is sufficient for the hackathon MVP but would require a more comprehensive management workflow in production.

## Verified Implementation

- FastAPI backend and health endpoint.
- React frontend foundation and backend connectivity.
- Frontend connection error handling and production build.
- Supabase PostgreSQL connection.
- SQLAlchemy user model and Alembic migration.
- Secure Argon2 password hashing.
- JWT generation and validation.
- Signup, login and authenticated profile endpoints.
- Fan and admin role-based authorization.
- Persistent cricket simulation and match APIs.
- Ordered WebSocket broadcasting and reconnect replay.
- Prediction submission, settlement and current-cycle leaderboard APIs.
- Real-time leaderboard refresh notifications.
- Persistent fan chat, authenticated submission, public history and per-user rate limiting.
- Gemini moderation with fail-closed error handling.
- Live chat broadcasting to two WebSocket clients and history recovery.
- AI-selected commentary phrases, persisted ball commentary and live streaming.
- Grounded match Q&A with allowlisted intents and deterministic answers.
- 138 passing automated backend tests.

The complete match dashboard and single-instance production deployment are implemented and manually verified. Fresh per-ball LLM inference is not implemented.

## Cricket Simulation Architecture

```mermaid
flowchart TD
    A[Automatic Simulator] --> C[Match Service]
    B[Admin Simulation API] --> C
    C --> D[PostgreSQL Row Lock]
    D --> E[Deterministic Cricket Engine]
    E --> F[Update Match State]
    E --> G[Create Ball Record and Render Commentary]
    F --> H[Database Transaction]
    G --> H
    H --> I[PostgreSQL]
    I --> J[Match and History APIs]
```

### Data Model

#### Matches

Stores the current authoritative match state:

- id: Primary key
- team_a, team_b
- total_overs
- cycle_id
- innings
- runs, wickets, legal_balls
- first innings statistics
- target
- last_seq
- status, result
- created_at, updated_at

#### Balls

Stores individual delivery events:

- id: Primary key
- match_id: Foreign key referencing matches
- seq: Monotonically increasing delivery sequence
- cycle_id, innings
- over, ball_number
- batting_team
- runs, extras, extra_type
- is_wicket, is_legal
- total_runs, total_wickets, legal_balls
- commentary
- created_at

A unique constraint on match_id and seq prevents duplicate
delivery sequences.

### Design Decisions and Trade-offs

- Randomness selects delivery outcomes, but deterministic
  Python logic calculates all cricket statistics.
- PostgreSQL row-level locking serializes concurrent
  updates to the same match.
- Match state and delivery records are committed together
  in a database transaction.
- Illegal deliveries increase the event sequence without
  increasing the legal-ball count.
- Match cycles reset the scoreboard but preserve sequence
  numbers and historical deliveries.
- Synchronous database operations run outside the
  asynchronous simulator event loop.
- The simulator currently assumes a single application
  worker. Multiple workers require coordination.
- Cricket rules are simplified: wides and no-balls add
  one extra run, without free-hit or complex dismissal rules.
- Unbounded historical retrieval satisfies the required
  API contract but may become expensive as history grows.
- WebSocket broadcasting and reconnect recovery are implemented.
- Prediction settlement is part of the delivery transaction.

## Real-Time Broadcasting Architecture

```mermaid
flowchart TD
    A[Automatic Simulator] --> C[Shared Delivery Service]
    B[Admin Simulation API] --> C
    C --> D[Async Delivery Lock]
    D --> E[Cricket Engine]
    E --> F[(PostgreSQL)]
    F --> G[Serialized Ball Event]
    F --> P[Leaderboard refresh notification when applicable]
    P --> H
    G --> H[WebSocket Connection Manager]
    Q[Committed approved chat message] --> H
    H --> I[Client Queue 1]
    H --> J[Client Queue 2]
    H --> K[Client Queue N]
    I --> L[Fan 1]
    J --> M[Fan 2]
    K --> N[Fan N]
```

### Delivery Pipeline

1. The automatic simulator or authorized administrator requests a new delivery.
2. A shared asynchronous lock serializes delivery generation.
3. The cricket engine calculates the outcome and updates the match state; commentary is rendered from the cached or fallback phrase and ball facts.
4. PostgreSQL commits the delivery, match state and any prediction settlement or voiding before broadcasting.
5. The connection manager distributes the serialized event to independent client queues.
6. Connected clients receive ball events in sequence order, alongside non-ball leaderboard refresh notifications and approved chat events.

### Reconnection and Replay

```mermaid
sequenceDiagram
    participant C as Client
    participant W as WebSocket Server
    participant D as PostgreSQL

    C->>W: Connect with last received sequence
    W->>W: Register client and buffer live events
    W->>D: Read latest persisted sequence
    W->>D: Fetch missed deliveries up to watermark
    D-->>W: Ordered historical deliveries
    W-->>C: Replay missed deliveries
    W->>W: Discard buffered duplicate sequences
    W-->>C: Continue live streaming
```

### Engineering Decisions and Trade-offs

- **Persist before broadcast:** Prevents broadcasting deliveries that have not been committed to the database.
- **Shared asynchronous lock:** Maintains delivery ordering between the automatic simulator and administrator requests.
- **Background database execution:** Prevents synchronous database operations from blocking the asynchronous event loop.
- **Independent client queues:** Prevents a slow client from delaying other connected clients.
- **Bounded queues:** Each connection has a maximum queue size of 256 events to limit memory consumption.
- **Sequence-based recovery:** Allows disconnected clients to recover persisted events without relying on an in-memory history.
- **Batched replay:** Historical deliveries are retrieved in batches of 200 records.
- **Send timeout:** Slow or unresponsive clients are disconnected after a five-second send timeout.
- **Generation timestamp:** Live events include backend-generated timing metadata for local latency measurement.
- **Single-instance deployment:** The current in-memory connection manager requires a single backend worker for consistent broadcasting. Horizontal scaling would require a shared event distribution mechanism such as Redis Pub/Sub.

### Verified Performance

The local backend successfully served 50 simultaneous WebSocket clients, delivering 500 out of 500 expected event receptions with zero missing, duplicate or out-of-order deliveries.

Latest Phase 5 regression load test: average 317.07 ms, median 306.55 ms, P95 387.82 ms, maximum 405.39 ms, 500/500 within one second, zero negative latency samples, duration 25.82 seconds. Measurements use the local backend/client clock and include persistence and broadcasting but exclude waiting for the delivery lock. Reconnection recovered sequences 2192–2195 and continued through 2198. Admin delivery 2205 matched the API response and persisted history after excluding live-only timing metadata.

Production single-instance load testing is documented below. Multi-instance broadcasting has not been implemented or verified.

## Predictions and Leaderboard Architecture

### Data Model: Predictions

| Column | Type | Constraints |
|---|---|---|
| id | Integer | Primary key |
| user_id | Integer | Foreign key to users, indexed |
| match_id | VARCHAR(50) | Foreign key to matches, indexed |
| cycle_id | Integer | Positive |
| innings | Integer | 1 or 2 |
| over | Integer | 1–20 |
| bucket | VARCHAR(10) | 0-5, 6-10 or 11+ |
| status | VARCHAR(20) | pending, settled or void; defaults to pending |
| points | Integer | 0, 3 or 10; defaults to 0 |
| actual_runs | Integer | Nullable, nonnegative when present |
| created_at | Timestamp with timezone | Defaults to current time |
| settled_at | Timestamp with timezone | Nullable |

A composite unique constraint on user_id, match_id, cycle_id, innings and over prevents duplicate predictions. RLS is enabled. Historical predictions are retained across match cycles.

```mermaid
erDiagram
    USERS ||--o{ PREDICTIONS : submits
    MATCHES ||--o{ PREDICTIONS : contains
    MATCHES ||--o{ BALLS : contains
```

### Submission and Locking

```mermaid
flowchart TD
    A[Authenticated fan] --> B[Validate request and role]
    B --> C[Acquire match row lock]
    C --> D{Live match and correct innings?}
    D -->|No| E[Reject request]
    D -->|Yes| F{Duplicate or unavailable over?}
    F -->|Yes| E
    F -->|No| G[Insert pending prediction]
    G --> H[Commit transaction]
```

The server determines the current cycle and predictable over. Before the first delivery of the current over, that over is open; after any delivery, including a wide or no-ball, only the next over is open if one remains. The same PostgreSQL match row lock is used by prediction submission and delivery generation, preventing a prediction from being accepted after its target over has started. The database uniqueness constraint provides a second safeguard. Duplicate or unavailable predictions return HTTP 409; unauthorized requests return 401 or 403 as appropriate.

### Settlement and Scoring

```mermaid
flowchart TD
    A[Persist delivery in transaction] --> B{Over or innings ended?}
    B -->|Yes| C[Sum runs and extras for target over]
    C --> D[Settle pending predictions]
    D --> E{Innings ended?}
    E -->|Yes| F[Void predictions for unplayed future overs]
    E -->|No| G[Commit]
    F --> G
    B -->|No| G
    G --> H[Broadcast ball and applicable refresh event]
```

The actual run total includes extras. A partial final over is settled when an innings ends; predictions for future unplayed overs are voided with zero points. All scoring is deterministic.

| Actual / Predicted | 0-5 | 6-10 | 11+ |
|---|---:|---:|---:|
| 0-5 | 10 | 3 | 0 |
| 6-10 | 3 | 10 | 3 |
| 11+ | 0 | 3 | 10 |

### Leaderboard and API Contract

- `POST /api/matches/{id}/predictions`: authenticated fans submit `innings`, `over` and `bucket`.
- `GET /api/matches/{id}/leaderboard`: public current-cycle rankings.
- Rankings aggregate settled predictions by user, ordered by total points descending, correct predictions descending, then user ID ascending for deterministic ties.
- Pending and void predictions are excluded. A new match cycle starts a fresh leaderboard without deleting historical predictions.

### Mixed WebSocket Events

Ball events retain their strictly increasing sequence numbers. Leaderboard notifications use the following payload:

```json
{"type":"leaderboard","match_id":"demo","cycle_id":10,"action":"refresh"}
```

The notification is an invalidation signal, not the authoritative leaderboard. Clients should fetch the REST leaderboard on receipt and after reconnecting. Non-ball events do not advance the ball sequence and are not independently replayed. Current notification logic conservatively emits refreshes on second-innings deliveries and possible cycle starts, so redundant refreshes are possible; the implemented frontend debounces refresh requests by 200 ms.

### Verification and Trade-offs

- 26 automated prediction tests passed, covering authorization, validation, duplicate prevention, first-delivery locking, scoring, settlement, extras, voiding and cycle isolation.
- One mixed-stream regression test verifies historical replay, duplicate filtering and non-ball event handling.
- Live PostgreSQL submission and adjacent-bucket settlement (3 points) were verified.
- Live leaderboard refresh notification and consecutive ball streaming were verified.
- Phase 5 regression suite: 85 passed, 1 warning in 2.99 seconds. Phase 6 contained 112 passing tests; Phase 7 contains 138.
- SQLite tests do not establish PostgreSQL row-lock behavior under concurrent prediction stress; that stress test remains pending.
- The leaderboard is computed on demand rather than cached; this simplifies consistency but may require caching or incremental aggregation at larger scale.
- The single-instance WebSocket manager and simulator remain deployment constraints. Absolute production latency is not conclusively verified; multi-instance coordination is not implemented.


## Fan Chat and AI Moderation Architecture

### Message Processing Pipeline

```mermaid
flowchart TD
    A[Authenticated chat request] --> B[Validate input and match]
    B --> C[Per-user sliding window rate limiter]
    C -->|Limit exceeded| R[429 Too Many Requests]
    C -->|Allowed| D[Release database transaction]
    D --> E[Gemini moderation in worker thread]
    E -->|BLOCK| F[422 Unprocessable Entity]
    E -->|Provider failure or invalid response| G[503 Service Unavailable]
    E -->|ALLOW| H[Persist approved message]
    H --> I[(PostgreSQL)]
    I --> J[WebSocket connection manager]
    J --> K[Connected clients]
    I --> L[REST chat history]
```

The authenticated user's ID and name are captured before releasing the database transaction. Blocking database and moderation work for message submission runs in a worker thread; broadcasting occurs on the asynchronous event loop after the database commit. The simulator does not wait for chat moderation.

### Data Model: Chat Messages

| Column | Type | Constraints |
|---|---|---|
| id | Integer | Primary key, auto-increment |
| match_id | VARCHAR(50) | Foreign key to matches, not null |
| user_id | Integer | Foreign key to users, not null |
| text | Text | Not null |
| created_at | Timestamp with timezone | Defaults to current time, not null |

Indexes: `(match_id, id)` and `(user_id, created_at)`. RLS is enabled by migration `34a4b4c1d5b3`. Only approved messages are persisted by the chat service. Chat history spans match cycles within the same match room.

```mermaid
erDiagram
    USERS ||--o{ CHAT_MESSAGES : sends
    MATCHES ||--o{ CHAT_MESSAGES : contains
    USERS ||--o{ PREDICTIONS : submits
    MATCHES ||--o{ PREDICTIONS : contains
    MATCHES ||--o{ BALLS : contains
```

### API Contract

| Method | Endpoint | Authentication |
|---|---|---|
| POST | `/api/matches/{id}/chat` | Bearer token |
| GET | `/api/matches/{id}/chat` | Public |

POST accepts `{"text":"Great shot!"}`. Input is trimmed, must not be blank and is limited to 500 characters. Sender identity comes from the authenticated account, not the request body. Successful submissions return HTTP 201; missing or invalid authentication returns 401, unknown matches return 404, invalid or rejected messages return 422, rate-limited requests return 429 with a Retry-After header, and moderation failures return 503.

GET returns `{"messages":[...]}`. The default limit is 50 and the maximum is 100. Without `after_id`, the latest messages are returned in ascending ID order. With a positive `after_id`, messages with greater IDs are returned in ascending order up to the limit.

### Rate Limiting

A thread-safe, in-memory sliding window limiter permits five submission attempts per user per ten seconds. Moderation-rejected attempts count towards the limit. The limiter runs before the external AI call to reduce unnecessary quota consumption. It uses a monotonic clock and removes expired entries. It is shared across match rooms within one backend process.

### Gemini Integration

- SDK: `google-genai`.
- Configured provider: `gemini`; verified model: `gemini-3.5-flash-lite`.
- Configuration is loaded from root `.env` using `LLM_PROVIDER`, `LLM_API_KEY` and `LLM_MODEL`. Secrets must not be committed.
- `llm_service.py` provides a reusable client and text generation wrapper with a 15-second configured HTTP timeout and one attempt.
- `moderation_service.py` treats user content as untrusted JSON data and instructs the model to return only ALLOW or BLOCK.
- Invalid or empty model responses and provider errors fail closed. No message is published when moderation is unavailable.
- Normal cricket discussion and friendly rivalry are allowed; abusive harassment, hate, threats, explicit sexual content and malicious spam are blocked according to the moderation prompt.

The initially selected model was unavailable to the configured account, and the initial eight-second timeout was rejected by the provider. Both settings were corrected and verified through live calls. API quotas and long-term availability have not been established.

### WebSocket Chat Events and Recovery

Approved chat messages use the existing connection manager and per-client queues. Example event (illustrative values):

```json
{
  "type": "chat",
  "id": 1,
  "match_id": "demo",
  "user_id": 1,
  "name": "Cricket Fan",
  "text": "Great shot!",
  "created_at": "2026-12-26T00:00:00Z"
}
```

| Event type | Purpose | Recovery |
|---|---|---|
| ball | Authoritative sequenced delivery | WebSocket replay using since |
| leaderboard | Ranking refresh notification | REST leaderboard refresh |
| chat | Approved persisted message | REST chat history |

Chat and leaderboard events do not advance ball sequence numbers and are not independently replayed by the WebSocket server. The implemented frontend deduplicates chat messages by ID and reconciles recent history after reconnecting. Concurrent submissions can commit or broadcast out of ID order, so a high-water ID alone is not a strict lossless chat recovery guarantee.

### Verification

- 27 automated chat tests passed in 4.27 seconds, covering authentication, validation, sender identity, persistence, history, moderation decisions, fail-closed behavior and rate limiting.
- All 112 backend tests passed in 3.84 seconds with no warnings reported.
- Four live Gemini moderation cases passed: normal cricket discussion, abusive message, friendly rivalry and an abusive prompt-injection attempt.
- Live `verify_chat.py` confirmed fan authentication, approved message persistence in PostgreSQL, identical chat payloads received by two WebSocket clients, HTTP 422 for abuse, no persistence of the rejected message, HTTP 401 for unauthenticated submission and history recovery.
- One live chat integration measurement was 3.47 seconds end-to-end, including moderation, persistence and client reception. This is not an average or isolated WebSocket latency measurement.

### Trade-offs and Limitations

- In-memory rate limiting resets on restart and is not shared across instances. A distributed deployment would require shared rate limiting and event distribution, such as Redis.
- Gemini moderation is probabilistic; the four live cases do not establish complete abuse or prompt-injection protection.
- Fail-closed moderation prioritizes safety over chat availability when the provider fails or quota is exhausted.
- Chat history is public by design and exposes sender names and approved messages, not emails or password hashes.
- Chat history is bounded per request, but storage retention and strict concurrent chat recovery are not yet implemented.
- The chat frontend and deployed manual integration tests passed. Chat history persists across simulation cycles because the room is keyed by match ID, not cycle ID.
- At 100,000 fans, the single-process connection manager, per-client queues, database load and provider quotas would require redesign. Shared event distribution, coordinated simulation, distributed rate limiting, bounded history and load testing are future work, not implemented features.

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

### AI Data Flow

```mermaid
flowchart TD
    S[Application startup] --> G[Gemini phrase selection in background thread]
    G --> V{Allowlist validation}
    V -->|Valid| C[Thread-safe phrase cache]
    V -->|Failure| F[Built-in fallback phrases]
    B[Authoritative ball record] --> R[Deterministic commentary renderer]
    C --> R
    F --> R
    R --> D[(PostgreSQL commit)]
    D --> W[WebSocket ball event]
```

```mermaid
flowchart TD
    U[Authenticated question] --> L[Validate and rate limit]
    L --> T[Release database transaction]
    T --> G[Gemini intent classification]
    G --> A{Allowlisted supported intent}
    A -->|No| N[Unsupported answer]
    A -->|Yes| Q[Controlled queries and calculations]
    Q --> D[(PostgreSQL)]
    D --> R[Deterministic answer]
    G -->|Provider failure| E[503 response]
```

No additional tables or migrations were needed. Commentary uses the existing `balls.commentary` field; questions and answers are not persisted. The shared Gemini client is used for moderation, startup phrase selection and Q&A. At larger scale, distributed rate limiting, provider quota budgeting, consistent read snapshots and coordinated cache initialization would be needed. These are future improvements, not implemented capabilities.


## Production Deployment Architecture

Public application: https://krikbuzz-live-le7h.onrender.com/

```mermaid
flowchart TD
    U[Browser - React dashboard] <-->|HTTPS and WSS| R[Render free Docker web service]
    subgraph S[Single application worker]
        R --> F[FastAPI static frontend and REST routes]
        R --> W[WebSocket connection manager]
        F --> D[Delivery and prediction services]
        T[Automatic simulator] --> D
        D --> W
        F --> A[Moderation and grounded Q&A]
    end
    D <-->|SQLAlchemy session pooler| P[(Supabase PostgreSQL)]
    F <--> P
    A <--> P
    A <-->|AI requests| G[Gemini API]
```

The root Dockerfile uses a Node 24 build stage (`npm ci`, `npm run build`) and a Python 3.13 runtime stage. The compiled frontend is copied into `/app/frontend/dist`; FastAPI mounts it at `/` after registering API and WebSocket routes. Same-origin HTTP and WebSocket URLs avoid separate frontend hosting and cross-origin configuration. The container applies Alembic migrations before starting Uvicorn on the Render-provided `PORT` with one worker. Render uses `/api/health` for health checks. Secrets are injected as environment variables, not baked into the image; `.dockerignore` excludes local credentials and development artifacts.

The deployed instance is in Singapore, on the free tier (0.1 CPU, 512 MB RAM). The local simulator was stopped before deployment to avoid competing producers against the shared database. Local shutdown required forced termination; committed database records are retained. Free hosting can suspend inactive services, interrupting simulation and causing cold starts. Continuous 24/7 availability through the judging period is not guaranteed. PostgreSQL preserves committed state across restarts. Database storage and AI quotas remain finite; long-duration capacity has not been verified.

## Frontend Architecture

- React, Vite, Tailwind CSS and Lucide React implement the responsive dashboard, with scoreboard, ball feed, authentication, admin controls, predictions, leaderboard, chat and Ask the Match.
- `services/api.js` centralizes REST requests, bearer tokens, error handling and same-origin WebSocket URL construction (WSS over HTTPS).
- `useMatch.js` loads a match snapshot and recent history, connects from the snapshot sequence, deduplicates events, detects gaps and reconnects with exponential backoff. It keeps a bounded 50-ball display buffer and refreshes match state on innings/cycle transitions.
- `useAuth.js` restores the JWT from localStorage and validates it through `/api/auth/me`. This simplifies persistence but creates token theft risk if XSS is introduced. Server authorization remains authoritative.
- Prediction UI derives the upcoming over from match state and recent balls; the backend enforces deadlines and uniqueness. Leaderboard refresh notifications trigger debounced REST retrieval, including after reconnection.
- Chat merges REST history, successful submissions and WebSocket events by message ID, retaining up to 100 messages in the frontend. Chat persists across cycles; cycle-specific rooms are a possible future schema change.
- Ask the Match retains up to ten exchanges in temporary frontend state scoped to the user and match. Answers are snapshots, not continuously updated facts.
- Loading, empty and error states are provided. Ten responsive checks across 320, 375, 430, 768 and 1440 pixel viewports and eight basic accessibility checks passed. Full WCAG and screen-reader audits were not performed.

## Final Verification (27 December 2026)

| Check | Result |
|---|---|
| Automated backend regression after deployment configuration | 138/138 passed, 5.31 s |
| Frontend lint and production build | Passed |
| Local same-origin production serving | 10/10 manual checks |
| Public smoke tests | 7/7 passed |
| Production feature integration | 18/18 passed |
| Additional production moderation cases | 3/3 blocked as expected |
| Production concurrent WebSocket clients | 50/50 connected |
| Production event receptions | 500/500, ordered |
| Missing / duplicate / out-of-order events | 0 / 0 / 0 |
| Mean / P95 / maximum reception spread | 23.19 / 30.57 / 30.57 ms |
| Reception spreads within one second | 10/10 |
| Mean / maximum observed delivery interval | 2.49 / 2.69 s |
| Estimated mean / P95 / maximum end-to-end latency | 948.54 / 1073.93 / 1079.81 ms |
| Production test duration | 31.04 s |

`backend/verify_production_load.py` connects 50 clients from one laptop to the deployed HTTPS/WSS endpoints and validates ten consecutive deliveries per client (sequences 5858–5867). Reception spread uses the local monotonic clock and measures the difference between first and last application-level receipt for a delivery. It does not measure absolute server-to-client latency. End-to-end estimates use separate server and laptop clocks without independent synchronization; the estimated maximum exceeds one second. The absolute one-second production requirement is therefore not conclusively verified. The earlier shared-clock local test received 500/500 events within one second. These short tests do not establish sustained performance or geographic scalability.

## Scaling Strategy: 100,000 Fans (Proposed, Not Implemented)

At 100,000 clients and a 2.5-second delivery interval, the system would need to fan out roughly 40,000 ball-event receptions per second, excluding chat and leaderboard traffic. A single free instance and process-local queues cannot be assumed to support this load.

1. Separate simulation from WebSocket gateways and coordinate a single authoritative producer with a distributed lease or equivalent fencing mechanism.
2. Publish committed events through a durable outbox and shared event distribution layer (for example Redis Streams or Pub/Sub with database-backed replay). Preserve sequence ordering and idempotency; Pub/Sub alone does not guarantee durable delivery.
3. Horizontally scale WebSocket gateways behind a load balancer; retain bounded queues, backpressure, reconnect jitter and sequence-based recovery.
4. Cache scoreboard snapshots and leaderboard aggregates, debounce invalidations, and partition or archive historical records while preserving the required replay contract. Monitor database storage, query latency and connection limits.
5. Use distributed rate limiting and provider quota budgets for moderation and Q&A. Keep authoritative scoring deterministic and isolate external AI calls from the delivery pipeline.
6. Measure end-to-end latency with synchronized clocks, test distributed clients and sustained traffic, and monitor resource utilization, reconnect rates and delivery gaps.

Redis multi-instance broadcasting, innings summaries, push notifications, offline PWA scorecards and voice Q&A are not implemented. Fresh per-ball LLM inference remains a partial requirement; the current validated phrase cache is a deliberate quota and latency trade-off.
