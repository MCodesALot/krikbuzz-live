import asyncio
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from fastapi.staticfiles import StaticFiles

from fastapi import FastAPI

from app.routes.auth import router as auth_router
from app.routes.matches import router as matches_router
from app.routes.websocket import router as websocket_router
from app.routes.predictions import router as predictions_router
from app.routes.chat import router as chat_router

from app.services.simulator import (
    prepare_demo_match,
    run_simulator,
)

from app.services.commentary_service import (
    initialize_commentary_templates,
)

from app.routes.ask import router as ask_router

def create_app(enable_simulator: bool = True) -> FastAPI:

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.delivery_lock = asyncio.Lock()

        simulator_task = None
        commentary_task = None

        if enable_simulator:
            await asyncio.to_thread(prepare_demo_match)

            commentary_task = asyncio.create_task(
                asyncio.to_thread(
                    initialize_commentary_templates
                )
            )

            simulator_task = asyncio.create_task(
                run_simulator(app.state.delivery_lock)
            )

        try:
            yield

        finally:
            for task in (simulator_task, commentary_task):
                if task is not None:
                    task.cancel()

                    with suppress(asyncio.CancelledError):
                        await task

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
    app.include_router(ask_router)

    @app.get("/api/health")
    async def health_check():
        return {"status": "ok"}

        # Serve the compiled React frontend when available.
    frontend_dist = (
        Path(__file__).resolve().parents[2]
        / "frontend"
        / "dist"
    )

    if frontend_dist.is_dir():
        app.mount(
            "/",
            StaticFiles(
                directory=str(frontend_dist),
                html=True,
            ),
            name="frontend",
        )

    return app


app = create_app()