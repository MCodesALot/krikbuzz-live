from fastapi import FastAPI

from app.routes.auth import router as auth_router


app = FastAPI(
    title="Krikbuzz Live API",
    description="Realtime AI-powered cricket match centre",
    version="0.1.0",
)


app.include_router(auth_router)


@app.get("/api/health")
async def health_check():
    return {"status": "ok"}
