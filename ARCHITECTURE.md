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

To be defined during Phase 2.

## Current Implementation

- FastAPI backend and health endpoint.
- React frontend with Tailwind CSS.
- Frontend-backend connectivity.
- Connection error handling.
- Automated health endpoint test.
- Successful frontend production build.

All remaining components are planned.
