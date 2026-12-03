from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models.device import Alert, Device


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    @staticmethod
    def _to_device(row: DeviceRow) -> Device:
        return Device(
            device_id=row.device_id,
            name=row.name,
            device_type=row.device_type,
            ip_address=row.ip_address,
            status=row.status,
        )

    @staticmethod
    def _to_alert(row: AlertRow) -> Alert:
        return Alert(
            alert_id=row.alert_id,
            device_id=row.device_id,
            message=row.message,
        )

    def add_device(self, device: Device) -> Device:
        self.session.add(
            DeviceRow(
                device_id=device.device_id,
                name=device.name,
                device_type=device.device_type,
                ip_address=device.ip_address,
                status=device.status,
            )
        )
        self.session.flush()
        return device

    def get_device(self, device_id: str) -> Device | None:
        row = self.session.scalar(
            select(DeviceRow).where(DeviceRow.device_id == device_id)
        )
        return self._to_device(row) if row is not None else None

    def list_devices(self) -> list[Device]:
        rows = self.session.scalars(select(DeviceRow)).all()
        return [self._to_device(row) for row in rows]

    def update_status(self, device_id: str, status: str) -> Device:
        row = self.session.get(DeviceRow, device_id)
        if row is None:
            raise KeyError(device_id)
        row.status = status
        return self._to_device(row)

    def add_alert(self, alert: Alert) -> Alert:
        row = AlertRow(
            alert_id=alert.alert_id,
            device_id=alert.device_id,
            message=alert.message,
        )
        self.session.add(row)
        self.session.flush()
        return self._to_alert(row)

    def list_alerts(self) -> list[Alert]:
        rows = self.session.scalars(select(AlertRow).order_by(AlertRow.id)).all()
        return [self._to_alert(row) for row in rows]