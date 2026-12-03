import asyncio

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.db.database import Base, get_session
from app.models.device import Device, DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService
from app.services.exceptions import DeviceAlreadyExistsError, DeviceNotFoundError
from app.services.probe import simulate_device_probe


@pytest.fixture
def session_factory(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test_netpulse.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    yield factory
    engine.dispose()


@pytest.fixture
def session(session_factory):
    with session_factory() as database_session:
        yield database_session


@pytest.fixture
def service(session):
    return DeviceService(SQLAlchemyDeviceRepository(session))


def make_device(device_id: str = "RTR-101", status: str = "online") -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
        status=status,
    )


def test_empty_device_summary(service):
    summary = service.get_device_summary()

    assert summary.total_devices == 0
    assert summary.online_count == 0
    assert summary.offline_count == 0
    assert summary.device_types == []


def test_populated_summary_has_sorted_unique_types(service):
    service.register_device(make_device())
    service.register_device(
        DeviceCreate(
            device_id="SW-102",
            name="Floor Switch",
            device_type="switch",
            ip_address="192.168.10.2",
            status="online",
        )
    )
    service.update_status("RTR-101", "offline")

    summary = service.get_device_summary()

    assert summary.total_devices == 2
    assert summary.online_count == 1
    assert summary.offline_count == 1
    assert summary.device_types == ["router", "switch"]


def test_duplicate_device_raises_domain_exception(service):
    payload = make_device()
    service.register_device(payload)

    with pytest.raises(DeviceAlreadyExistsError):
        service.register_device(payload)


def test_missing_device_raises_domain_exception(service):
    with pytest.raises(DeviceNotFoundError):
        service.get_device("UNKNOWN")


def test_repeated_offline_update_creates_one_alert(service):
    service.register_device(make_device())

    service.update_status("RTR-101", "offline")
    service.update_status("RTR-101", "offline")

    alerts = service.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == "RTR-101"


def test_device_changes_persist_across_sessions(service, session, session_factory):
    service.register_device(make_device())
    service.update_status("RTR-101", "offline")
    session.commit()

    with session_factory() as new_session:
        fresh_service = DeviceService(SQLAlchemyDeviceRepository(new_session))
        assert fresh_service.get_device("RTR-101").status == "offline"
        assert len(fresh_service.list_alerts()) == 1


def test_failed_unit_of_work_rolls_back_status_and_alert(
    service, session_factory, monkeypatch
):
    service.register_device(make_device())
    service.repository.session.commit()
    monkeypatch.setattr(database, "SessionLocal", session_factory)

    session_scope = get_session()
    unit_of_work_session = next(session_scope)
    unit_of_work_service = DeviceService(
        SQLAlchemyDeviceRepository(unit_of_work_session)
    )
    unit_of_work_service.update_status("RTR-101", "offline")

    with pytest.raises(RuntimeError, match="injected failure"):
        session_scope.throw(RuntimeError("injected failure"))

    with session_factory() as verification_session:
        verification_service = DeviceService(
            SQLAlchemyDeviceRepository(verification_session)
        )
        assert verification_service.get_device("RTR-101").status == "online"
        assert verification_service.list_alerts() == []


def test_simulated_probe():
    result = asyncio.run(simulate_device_probe("RTR-101"))

    assert result["device_id"] == "RTR-101"
    assert result["reachable"] is True
    assert result["simulated"] is True
