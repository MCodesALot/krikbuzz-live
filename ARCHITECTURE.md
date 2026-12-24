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
