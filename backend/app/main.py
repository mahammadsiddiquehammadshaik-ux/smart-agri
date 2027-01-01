"""SMART AGRI v1.0 — FastAPI Backend Entrypoint."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.ai_engine.engine import ai_engine
from app.api.routes import router
from app.api.websocket import ws_manager
from app.config import get_settings
from app.database.db import Base, SessionLocal, engine
from app.database.seed import seed_database
from app.devices.weather_service import weather_service
from app.models import Farm
from app.simulator.virtual_farm import simulator

settings = get_settings()


async def _background_simulation_loop() -> None:
    """Periodic virtual farm tick + autonomous AI evaluation loop."""
    while True:
        await asyncio.sleep(10)
        db = SessionLocal()
        try:
            farm = db.query(Farm).first()
            if farm:
                tick_data = simulator.step(db, farm.id)
                weather = await weather_service.get_current_weather(simulator.weather_state)
                decisions = ai_engine.run_cycle(db, farm.id, weather)
                await ws_manager.broadcast(
                    {
                        "type": "live_update",
                        "telemetry": tick_data,
                        "decisions": decisions,
                        "is_simulated": True,
                    }
                )
        except Exception:
            pass
        finally:
            db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    task = asyncio.create_task(_background_simulation_loop())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(
    title="SMART AGRI API",
    description="Autonomous Agriculture Intelligence System — Monitor. Think. Decide. Act.",
    version="1.0.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.cors_origins.split(",")] if settings.cors_origins != "*" else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "SMART AGRI", "version": "1.0.0"}


@app.websocket("/ws/live")
async def websocket_live(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
