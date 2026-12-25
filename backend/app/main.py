import asyncio
from app.routes.predictions import router as predictions_router
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from app.routes.auth import router as auth_router
from app.routes.matches import router as matches_router
from app.routes.websocket import router as websocket_router

from app.routes.chat import router as chat_router

from app.services.simulator import (
    prepare_demo_match,
    run_simulator,
)


def create_app(enable_simulator: bool = True) -> FastAPI:

    @asynccontextmanager
    async def lifespan(app: FastAPI):

        app.state.delivery_lock = asyncio.Lock()

        simulator_task = None

        try:
            if enable_simulator:
                await asyncio.to_thread(prepare_demo_match)

                simulator_task = asyncio.create_task(
                    run_simulator(app.state.delivery_lock)
                )

            yield

        finally:
            if simulator_task is not None:
                simulator_task.cancel()

                with suppress(asyncio.CancelledError):
                    await simulator_task

    app = FastAPI(
        title="Krikbuzz Live API",
        description="Realtime AI-powered cricket match centre",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.include_router(auth_router)
    app.include_router(matches_router)
    app.include_router(websocket_router)
    app.include_router(predictions_router)
    app.include_router(chat_router)

    @app.get("/api/health")
    async def health_check():
        return {"status": "ok"}

    return app


app = create_app()