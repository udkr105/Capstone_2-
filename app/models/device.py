from typing import Literal

from pydantic import BaseModel


class DeviceCreate(BaseModel):
    device_id: str
    name: str
    device_type: str
    ip_address: str
    status: Literal["online", "offline"] = "online"


class Device(BaseModel):
    device_id: str
    name: str
    device_type: str
    ip_address: str
    status: Literal["online", "offline"]


class DeviceStatusUpdate(BaseModel):
    status: Literal["online", "offline"]


class DeviceSummary(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[str]


class Alert(BaseModel):
    alert_id: str
    device_id: str
    message: str


class ProbeResult(BaseModel):
    device_id: str
    reachable: bool
    simulated: bool
