# Krikbuzz Live

A mobile-first, real-time, AI-powered cricket match centre
built for the India AI Open challenge.

## Technology Stack

- Frontend: React, Vite, Tailwind CSS
- Backend: Python, FastAPI
- Database: PostgreSQL (planned)
- Real-time communication: WebSockets (planned)
- AI: Commentary, moderation and match Q&A (planned)

## Local Setup (Windows CMD)

### Backend

From the project root:

```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Backend: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

### Frontend

Open a separate CMD terminal at the project root:

```cmd
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

## Testing

From the backend folder with the virtual environment active:

```cmd
python -m pytest -v
```

From the frontend folder:

```cmd
npm run build
```

## Feature Status

- [x] Backend foundation
- [x] Health endpoint and automated test
- [x] React frontend foundation
- [x] Frontend-backend connectivity
- [x] Connection error handling
- [x] Production frontend build
- [ ] Database integration
- [ ] Authentication and authorization
- [ ] Cricket scoring engine
- [ ] Continuous match simulator
- [ ] WebSocket broadcasting and replay
- [ ] Predictions and leaderboard
- [ ] Moderated fan chat
- [ ] AI commentary
- [ ] Match Q&A
- [ ] Responsive match dashboard
- [ ] Deployment and load testing

## Documentation

- [System Architecture](ARCHITECTURE.md)
- [AI Usage Log](AI_USAGE.md)
