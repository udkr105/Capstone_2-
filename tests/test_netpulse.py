import asyncio

import pytest

from app.models.device import DeviceCreate
from app.repositories.memory import InMemoryDeviceRepository
from app.services.device_service import DeviceService
from app.services.exceptions import DeviceAlreadyExistsError, DeviceNotFoundError
from app.services.probe import simulate_device_probe


def make_service() -> DeviceService:
    return DeviceService(InMemoryDeviceRepository())


def test_empty_device_summary():
    summary = make_service().get_device_summary()

    assert summary.total_devices == 0
    assert summary.online_count == 0
    assert summary.offline_count == 0
    assert summary.device_types == []


def test_populated_summary_has_sorted_unique_types():
    service = make_service()
    service.register_device(DeviceCreate(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
        status="online",
    ))
    service.register_device(DeviceCreate(
        device_id="SW-102",
        name="Floor Switch",
        device_type="switch",
        ip_address="192.168.10.2",
        status="online",
    ))
    service.update_status("RTR-101", "offline")

    summary = service.get_device_summary()

    assert summary.total_devices == 2
    assert summary.online_count == 1
    assert summary.offline_count == 1
    assert summary.device_types == ["router", "switch"]


def test_duplicate_device_raises_domain_exception():
    service = make_service()
    payload = DeviceCreate(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
    )
    service.register_device(payload)

    with pytest.raises(DeviceAlreadyExistsError):
        service.register_device(payload)


def test_missing_device_raises_domain_exception():
    service = make_service()

    with pytest.raises(DeviceNotFoundError):
        service.get_device("UNKNOWN")


def test_repeated_offline_update_creates_one_alert():
    service = make_service()
    service.register_device(DeviceCreate(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
        status="online",
    ))

    service.update_status("RTR-101", "offline")
    service.update_status("RTR-101", "offline")

    assert len(service.list_alerts()) == 1


def test_simulated_probe():
    result = asyncio.run(simulate_device_probe("RTR-101"))

    assert result["device_id"] == "RTR-101"
    assert result["reachable"] is True
    assert result["simulated"] is True
