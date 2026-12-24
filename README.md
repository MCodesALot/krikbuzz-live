# Krikbuzz Live

A mobile-first, real-time, AI-powered cricket match centre
built for the India AI Open challenge.

## Technology Stack

- **Frontend:** React, Vite, Tailwind CSS, Lucide React
- **Backend:** Python, FastAPI
- **Database:** Supabase PostgreSQL
- **ORM:** SQLAlchemy
- **Database migrations:** Alembic
- **Authentication:** JWT (PyJWT) and Argon2 (pwdlib)
- **Testing:** Pytest, FastAPI TestClient and SQLite
- **Real-time communication:** WebSockets (planned)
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

10. Verify that Row Level Security (RLS) is enabled on the users table in Supabase.

Never commit the `.env` file, database credentials, JWT secrets or API keys to version control.

### Start the Backend

From the backend directory with the virtual environment active:

```cmd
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

## API Endpoints

### Implemented Endpoints

| Method | Endpoint | Authentication | Description |
|---|---|---|---|
| GET | `/api/health` | Public | Backend health check |
| POST | `/api/auth/signup` | Public | Register a fan account |
| POST | `/api/auth/login` | Public | Authenticate and receive a JWT |
| GET | `/api/auth/me` | Bearer token | Retrieve authenticated user details |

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
| Admin | Standard access and permission to access admin-protected operations |

All publicly registered users receive the fan role by default. Users cannot assign themselves administrator privileges during registration.

Admin-protected match simulation will be implemented in a later phase.

## Admin Account Setup

To provision an administrator:

1. Register a separate account using the signup endpoint and a strong, unique password.
2. Open the users table in the Supabase dashboard.
3. Locate the designated administrator account.
4. Change its role from `fan` to `admin`.
5. Save the changes and log in using the administrator credentials.

Admin privileges are enforced on the backend using the user's current database role.

Administrator credentials must not be committed to version control.

## Testing

### Backend Tests

From the backend folder with the virtual environment active and the environment configuration completed:

```cmd
python -m pytest -v
```

Automated authentication tests use an isolated in-memory SQLite database to avoid modifying actual Supabase user accounts.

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
| **Total** | **14** | **14** |

Latest test execution time: 2.47 seconds.

Additional manual verification:

- PostgreSQL connection and database migrations: Passed
- User registration and database persistence: Passed
- Login and input validation: Passed
- Bearer token authentication: Passed
- Fan and admin authorization: Passed
- Row Level Security verification: Passed
- Production frontend build: Passed

Known issue: A non-blocking Starlette TestClient deprecation warning related to httpx.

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

- [ ] Cricket scoring engine
- [ ] Continuous match simulator
- [ ] Persistent ball-by-ball events
- [ ] Live scoreboard
- [ ] WebSocket broadcasting
- [ ] WebSocket reconnection and missed-event replay
- [ ] Predictions and leaderboard
- [ ] Moderated fan chat

### AI Features

- [ ] AI-generated ball-by-ball commentary
- [ ] AI-powered chat moderation
- [ ] Grounded match Q&A

### User Interface and Deployment

- [ ] Responsive match dashboard
- [ ] Loading, empty and error states across match features
- [ ] Accessibility verification
- [ ] WebSocket load testing
- [ ] Production deployment

## Security Practices

- Environment variables are used for sensitive configuration.
- Passwords are hashed using Argon2.
- JWT signatures and expiration times are validated on the server.
- Public registration cannot assign administrator privileges.
- User roles are retrieved from the database for authorization.
- Duplicate email addresses are prevented through database constraints.
- Row Level Security is enabled on the users table.
- Automated tests use an isolated database.

## AI Usage

AI tools are used to assist with project planning, implementation, debugging, testing and documentation.

AI-assisted code is reviewed and verified through manual integration tests and automated tests.

Core cricket scoring, prediction scoring and authorization are designed to use deterministic logic rather than LLM-generated decisions.

Detailed AI contributions and verification activities are documented in the AI Usage Log.

## Documentation

- [System Architecture](ARCHITECTURE.md)
- [AI Usage Log](AI_USAGE.md)
