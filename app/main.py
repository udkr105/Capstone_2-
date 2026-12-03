from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.db.database import Base, engine, get_session
from app.db import models as db_models
from app.models.device import (
    Alert,
    Device,
    DeviceCreate,
    DeviceStatusUpdate,
    DeviceSummary,
    ProbeResult,
)
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService
from app.services.exceptions import DeviceAlreadyExistsError, DeviceNotFoundError
from app.services.probe import simulate_device_probe

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="NetPulse", version="3.0", lifespan=lifespan)


def get_device_service(
    session: Session = Depends(get_session, scope="function"),
) -> DeviceService:
    return DeviceService(SQLAlchemyDeviceRepository(session))


@app.exception_handler(DeviceAlreadyExistsError)
async def device_already_exists_handler(request, exc: DeviceAlreadyExistsError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(DeviceNotFoundError)
async def device_not_found_handler(request, exc: DeviceNotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.post("/devices", response_model=Device, status_code=201)
def register_device(
    payload: DeviceCreate,
    device_service: DeviceService = Depends(get_device_service),
) -> Device:
    return device_service.register_device(payload)


@app.get("/devices/summary", response_model=DeviceSummary)
def get_device_summary(
    device_service: DeviceService = Depends(get_device_service),
) -> DeviceSummary:
    return device_service.get_device_summary()


@app.get("/devices", response_model=list[Device])
def list_devices(
    device_service: DeviceService = Depends(get_device_service),
) -> list[Device]:
    return device_service.list_devices()


@app.get("/devices/{device_id}/probe", response_model=ProbeResult)
async def probe_device(
    device_id: str,
    device_service: DeviceService = Depends(get_device_service),
) -> ProbeResult:
    await run_in_threadpool(device_service.get_device, device_id)
    result = await simulate_device_probe(device_id)
    return ProbeResult(**result)


@app.get("/devices/{device_id}", response_model=Device)
def get_device(
    device_id: str,
    device_service: DeviceService = Depends(get_device_service),
) -> Device:
    return device_service.get_device(device_id)


@app.patch("/devices/{device_id}/status", response_model=Device)
def update_device_status(
    device_id: str,
    payload: DeviceStatusUpdate,
    device_service: DeviceService = Depends(get_device_service),
) -> Device:
    return device_service.update_status(device_id, payload.status)


@app.get("/alerts", response_model=list[Alert])
def list_alerts(
    device_service: DeviceService = Depends(get_device_service),
) -> list[Alert]:
    return device_service.list_alerts()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
