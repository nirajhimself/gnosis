from dotenv import load_dotenv

load_dotenv()  # MUST run before app modules read the environment

import logging

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.analysis import router as analysis_router
from app.api.v1.backtest import router as backtest_router
from app.api.v1.endpoints.investment import router as investment_router
from app.api.v1.market import router as market_router
from app.api.v1.prediction import router as prediction_router
from app.api.v1.sentiment import router as sentiment_router
from app.core.config import settings
from app.services.websocket_manager import manager

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

app = FastAPI(title="GNOSIS Backend", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(prediction_router, prefix="/api/v1")
app.include_router(analysis_router, prefix="/api/v1")
app.include_router(market_router, prefix="/api/v1")
app.include_router(sentiment_router, prefix="/api/v1")
app.include_router(backtest_router, prefix="/api/v1")
app.include_router(investment_router, prefix="/api/v1/investment")


@app.get("/")
def root():
    return {"service": "GNOSIS Backend", "status": "running", "version": app.version}


@app.get("/health")
def health_check():
    return {"status": "live", "service": "gnosis-backend"}


@app.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket)
