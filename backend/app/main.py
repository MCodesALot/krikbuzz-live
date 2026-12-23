from fastapi import FastAPI

app = FastAPI(
    title="Krikbuzz Live API",
    description="Realtime AI-powered cricket match centre",
    version="0.1.0"
)


@app.get("/api/health")
async def health_check():
    return {"status": "ok"}