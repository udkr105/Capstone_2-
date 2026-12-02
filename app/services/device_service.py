from app.models.device import Alert, Device, DeviceCreate, DeviceSummary
from app.repositories.contracts import DeviceRepository
from app.services.exceptions import DeviceAlreadyExistsError, DeviceNotFoundError


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self.repository = repository

    def register_device(self, payload: DeviceCreate) -> Device:
        if self.repository.get_device(payload.device_id) is not None:
            raise DeviceAlreadyExistsError(payload.device_id)

        device = Device(**payload.model_dump())
        return self.repository.add_device(device)

    def get_device(self, device_id: str) -> Device:
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def list_devices(self) -> list[Device]:
        return self.repository.list_devices()

    def update_status(self, device_id: str, status: str) -> Device:
        device = self.get_device(device_id)

        if device.status == "online" and status == "offline":
            alert = Alert(
                alert_id=f"offline-{device_id}",
                device_id=device_id,
                message=f"Device {device_id} changed from online to offline",
            )
            existing_alert_ids = {item.alert_id for item in self.repository.list_alerts()}
            if alert.alert_id not in existing_alert_ids:
                self.repository.add_alert(alert)

        return self.repository.update_status(device_id, status)

    def list_alerts(self) -> list[Alert]:
        return self.repository.list_alerts()

    def get_device_summary(self) -> DeviceSummary:
        devices = self.repository.list_devices()
        online_count = sum(device.status == "online" for device in devices)
        offline_count = sum(device.status == "offline" for device in devices)
        unique_types = sorted({device.device_type for device in devices})

        return DeviceSummary(
            total_devices=len(devices),
            online_count=online_count,
            offline_count=offline_count,
            device_types=unique_types,
        )
