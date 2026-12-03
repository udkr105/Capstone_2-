from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import DeviceRow
from app.models.device import Device
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


def main() -> None:
    with TemporaryDirectory() as temporary_directory:
        database_path = Path(temporary_directory) / "crud_demo.db"
        engine = create_engine(
            f"sqlite:///{database_path}",
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(bind=engine)
        session_factory = sessionmaker(
            bind=engine,
            autoflush=False,
            expire_on_commit=False,
        )

        with session_factory() as session:
            repository = SQLAlchemyDeviceRepository(session)
            service = DeviceService(repository)
            service.register_device(
                Device(
                    device_id="DEMO-001",
                    name="CRUD Demo Device",
                    device_type="router",
                    ip_address="192.0.2.1",
                    status="online",
                )
            )
            session.commit()
            print("Create: registered DEMO-001")

            print("Read:", service.get_device("DEMO-001").model_dump())

            service.update_status("DEMO-001", "offline")
            session.commit()
            print("Update: changed DEMO-001 to offline")

            device_row = session.get(DeviceRow, "DEMO-001")
            session.delete(device_row)
            session.commit()
            print("Delete: removed DEMO-001 from the temporary demo database")

        engine.dispose()


if __name__ == "__main__":
    main()