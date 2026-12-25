# AI Usage Log — Krikbuzz Live

AI tools were used to assist development, debugging,
testing and documentation.

## Development Log

| Date | AI Tool | Task | AI Contribution | My Verification |
|---|---|---|---|---|
| 23 Dec | ChatGPT | Planning | Architecture, tech stack and implementation roadmap | Reviewed against hackathon requirements |
| 23 Dec | ChatGPT | Project setup | Folder structure, configuration and setup commands | Pending |
| 23 Dec | ChatGPT | Backend setup | FastAPI health endpoint, automated test and debugging assistance | Verified browser response, Swagger and pytest (1 passed) |
| 23 Dec | ChatGPT | Frontend setup | React component, Tailwind configuration, API proxy and documentation assistance | Verified API connectivity, error handling, recovery after refresh and production build |
| 24 Dec | ChatGPT | Database setup | SQLAlchemy configuration, connection troubleshooting, user model and Alembic migration assistance | Verified PostgreSQL connection, migration, table structure and RLS |
| 24 Dec | ChatGPT | Authentication and authorization | Argon2 hashing, JWT, signup, login and role-based access implementation | Verified registration, login, token validation and fan/admin permissions through Swagger |
| 24 Dec | ChatGPT | Automated testing | Pytest test cases and isolated SQLite test database | Executed complete test suite: 14 passed, 1 non-blocking warning |
| 24–25 Dec | ChatGPT | Cricket engine and simulator | Assisted with data models, scoring logic, concurrency and simulator lifecycle | Verified scoring, match transitions, restart persistence and 2.51s average delivery interval |
| 25 Dec | ChatGPT | Match APIs | Assisted with response schemas, history retrieval and admin simulation endpoint | Verified API responses, sequence filtering, permissions and database persistence |
| 25 Dec | ChatGPT | Automated testing and documentation | Assisted with cricket engine tests, API tests and architecture documentation | Executed full test suite: 50 passed, 1 warning |
| 25 Dec | ChatGPT | WebSocket implementation | Assisted with connection management, live broadcasting, sequence-based replay and slow-client isolation | Verified live streaming, admin broadcasts and recovery of all 4 missed deliveries |
| 25 Dec | ChatGPT | Performance testing | Assisted with 50-client load test and correction of database/client clock mismatch | Verified 500/500 receptions, 328.31 ms average latency and 385.15 ms maximum latency |
| 25 Dec | ChatGPT | Regression testing | Assisted with WebSocket unit tests and verification scripts | Executed full test suite: 58 passed, 1 warning |

## AI Judgment

- Authoritative cricket statistics and prediction scoring
  use deterministic code rather than LLM-generated values.
- AI-generated code is reviewed and tested before acceptance.
- AI commentary and Q&A are designed to use stored match data.