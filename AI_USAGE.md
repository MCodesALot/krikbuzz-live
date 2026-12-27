# AI Usage Log — Krikbuzz Live

AI tools were used to assist development, debugging,
testing and documentation.

## Development Log

| Date | AI Tool | Task | AI Contribution | My Verification |
|---|---|---|---|---|
| 23 Dec | ChatGPT | Planning | Architecture, tech stack and implementation roadmap | Reviewed against hackathon requirements |
| 23 Dec | ChatGPT | Project setup | Folder structure, configuration and setup commands | Verified |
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
| 25–26 Dec | ChatGPT | Predictions and leaderboard | Assisted with prediction models, deadline enforcement, transactional settlement and ranking logic | Verified 26 prediction tests, live PostgreSQL submission, settlement and leaderboard scoring |
| 26 Dec | ChatGPT | WebSocket debugging | Identified missing replay function, restored streaming logic and updated mixed-event verification scripts | Verified replay recovery, leaderboard notifications and all 85 automated tests |
| 26 Dec | ChatGPT | Performance testing | Assisted with regression testing of 50 concurrent WebSocket clients | Verified 500/500 receptions, 317.07 ms average latency and 405.39 ms maximum latency |
| 26 Dec | ChatGPT | Chat infrastructure | Assisted with chat persistence, rate limiting, REST APIs and WebSocket broadcasting | Verified message persistence, authentication and rate-limit enforcement |
| 26 Dec | ChatGPT | Gemini integration and moderation | Assisted with model selection, timeout debugging and moderation prompts | Verified all four live moderation cases, including an abusive prompt injection attempt |
| 26 Dec | ChatGPT | Chat testing | Assisted with automated tests and live integration verification | Verified 112 automated tests and two-client chat broadcasting with 3.47s end-to-end response time |
| 26 Dec | ChatGPT | Commentary architecture | Assisted with model benchmarking, quota analysis and AI-selected commentary phrases | Verified all nine delivery categories and 10/10 live commentary events with database persistence |
| 26 Dec | ChatGPT | Grounded match Q&A | Assisted with intent classification, controlled SQL queries, deterministic answers and rate limiting | Verified 26 automated Q&A tests and three live Gemini questions with 0.95s average response time |
| 26 Dec | ChatGPT | Integration and regression testing | Assisted with background AI initialization, debugging and verification scripts | Verified all 138 automated tests passed |
| 26 Dec | ChatGPT | Live frontend dashboard | Assisted with API integration, scoreboard, ball feed and WebSocket reconnection | Verified live updates, automatic reconnection and missed-delivery recovery |
| 26 Dec | ChatGPT | Frontend authentication | Assisted with authentication hook, accessible login/signup modal, JWT persistence and admin controls | Passed all six manual authentication integration tests |
| 26 Dec | ChatGPT | Predictions and leaderboard UI | Assisted with cycle-aware prediction controls, duplicate handling and event-driven leaderboard updates | Passed all six UI checks and six end-to-end integration tests, including two-browser ranking updates |
| 26 Dec | ChatGPT | Real-time fan chat UI | Assisted with WebSocket event buffering, chat history recovery, message deduplication and moderation feedback | Passed all six UI checks and six integration tests, including two-browser messaging, moderation and rate limiting |
| 26 Dec | ChatGPT | Ask the Match frontend | Assisted with Q&A interface, suggested questions, loading states, rate-limit feedback and user-specific history | Passed all six UI checks and six integration tests, including factual grounding, unsupported questions and prompt injection resistance |
| 27 Dec | ChatGPT | Frontend quality assurance | Guided responsive layout testing, accessibility verification and regression testing | Passed 10 responsiveness checks across five viewport sizes, 8 accessibility checks, ESLint, production build and all 138 backend tests |
| 27 Dec | ChatGPT | Production deployment configuration | Assisted with same-origin frontend serving, multi-stage Docker configuration and Docker build exclusions | Passed 10 local production serving checks, Git exclusion checks and all 138 regression tests; cloud Docker build pending |
| 27 Dec 2026 | ChatGPT | Cloud deployment and production validation | Assisted with Render configuration, shutdown troubleshooting and production WebSocket load testing | Verified 7 smoke tests, 18 integration checks, 3 additional moderation cases and 500/500 ordered event receptions across 50 concurrent clients |

## AI Judgment

- Authoritative cricket statistics and prediction scoring
  use deterministic code rather than LLM-generated values.
- AI-generated code is reviewed and tested before acceptance.
- AI commentary and Q&A are designed to use stored match data.
- Prediction deadlines, bucket scoring, settlement and leaderboard rankings use deterministic backend logic rather than AI.
- AI-assisted WebSocket changes introduced a missing function that existing tests did not detect. Live testing exposed the issue, which was corrected and covered by a new regression test.
- AI is used for contextual chat moderation, while authentication, rate limiting, persistence and broadcasting remain deterministic.
- Moderation fails closed: messages are not published if the AI service fails or returns an invalid response.
- AI-generated implementation suggestions were corrected after live testing revealed an unavailable model and an unsupported timeout.
- Mocked AI responses are used in automated tests to conserve API quota and ensure reproducibility.
- Benchmarked Gemma 4 26B and rejected direct per-ball inference due to its 25.42-second response time and high thinking-token consumption.
- Selected reusable AI-ranked commentary phrases to conserve API quota. This is a deliberate compromise rather than fresh LLM generation for every ball.
- Kept commentary initialization independent of the live simulator, with deterministic fallback phrases.
- Restricted Q&A AI usage to allowlisted intent classification. All scores, statistics and answers are calculated from stored match data.
- Used mocked AI responses for automated testing and real Gemini requests for integration verification.
- Verified frontend WebSocket recovery by forcing a disconnection and checking missed-delivery replay. Removed temporary debugging code after testing.
- Used localStorage for JWT persistence to simplify the prototype, while retaining server-side token validation and role enforcement.
- Kept prediction eligibility, duplicate prevention, scoring and ranking authoritative on the backend. Frontend validation improves usability but does not replace server-side enforcement.
- Used bounded chat buffers and database message IDs to prevent duplicate messages and unlimited frontend memory growth.
- Kept AI moderation and rate limiting on the backend. Messages are displayed only after server approval, and recent history is recovered through the API.
- Used AI for question intent classification while keeping factual answers deterministic and grounded in recorded match data.
- Tested an unsupported player-statistics question and a prompt injection attempt to verify that fabricated match facts were not returned.
- Limited frontend Q&A history to ten exchanges and isolated displayed history by authenticated user.
- Verified the existing responsive layout before making unnecessary design changes.
- Validated keyboard navigation, focus visibility, modal accessibility and browser zoom manually.
- Ran frontend linting, production compilation and the complete backend regression suite before deployment.
- Selected a single-service deployment to simplify WebSocket connectivity and avoid cross-origin configuration.
- Configured a single backend worker to prevent multiple independent simulators.
- Excluded credentials and local dependencies from the Docker build context.
- Selected free hosting due to budget constraints, acknowledging the inactivity-based sleeping limitation.
- Distinguished broadcast reception spread from absolute end-to-end latency to avoid misleading performance claims caused by server/client clock differences.
- Retained persistent chat across simulation cycles instead of introducing unnecessary schema changes before submission.
- Selected free-tier hosting to meet the zero-cost constraint, acknowledging cold starts and service inactivity limitations.