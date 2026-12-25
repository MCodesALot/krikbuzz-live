# Krikbuzz Live — System Architecture

## Proposed Architecture

```mermaid
flowchart TD
    A[React Frontend] <-->|REST API| B[FastAPI Backend]
    A <-->|WebSocket| C[WebSocket Hub]
    B <--> D[(PostgreSQL)]
    E[Match Simulator] --> D
    E --> C
    E --> F[AI Commentary Service]
    F <--> G[LLM Provider]
    F --> D
    F --> C
    B --> H[Match Q&A and Moderation]
    H <--> G
```

## Design Decisions

- React and Tailwind CSS for a responsive, mobile-first interface.
- FastAPI for asynchronous APIs and WebSocket support.
- PostgreSQL for persistent match data, users, predictions and chat.
- Deterministic cricket scoring to ensure accurate statistics.
- Asynchronous AI commentary to avoid blocking live updates.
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

### Planned Tables

- `matches`: Match metadata and current scoreboard state.
- `balls`: Persistent ball events with increasing sequence numbers.
- `predictions`: User predictions and awarded points.
- `chat_messages`: Approved fan chat messages.

The leaderboard will be calculated from prediction points rather than maintained as a separate table.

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
- Row Level Security is enabled on the users table as an additional protection layer.
- Backend authorization remains mandatory because privileged database connections may bypass RLS.

## Testing Strategy

- Automated API testing using Pytest and FastAPI TestClient.
- Isolated in-memory SQLite databases for authentication tests.
- Manual PostgreSQL integration testing through Swagger.
- Manual verification of fan and admin access permissions.

Current result: 14 automated tests passed.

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
- 14 passing automated backend tests.

Cricket simulation, WebSocket broadcasting, predictions, chat, AI features and the complete match dashboard remain planned.

## Cricket Simulation Architecture

```mermaid
flowchart TD
    A[Automatic Simulator] --> C[Match Service]
    B[Admin Simulation API] --> C
    C --> D[PostgreSQL Row Lock]
    D --> E[Deterministic Cricket Engine]
    E --> F[Update Match State]
    E --> G[Create Ball Record]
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
- WebSocket broadcasting and reconnect recovery will be
  implemented in the next phase.

  ## Real-Time Broadcasting Architecture

```mermaid
flowchart TD
    A[Automatic Simulator] --> C[Shared Delivery Service]
    B[Admin Simulation API] --> C
    C --> D[Async Delivery Lock]
    D --> E[Cricket Engine]
    E --> F[(PostgreSQL)]
    F --> G[Serialized Ball Event]
    G --> H[WebSocket Connection Manager]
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
3. The cricket engine calculates the outcome and updates the match state.
4. PostgreSQL persists the delivery before broadcasting.
5. The connection manager distributes the serialized event to independent client queues.
6. Connected clients receive events in sequence order.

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

Average observed latency was 328.31 ms, with a maximum of 385.15 ms. All measured receptions satisfied the one-second latency requirement.

Production performance and multi-instance broadcasting have not yet been verified.