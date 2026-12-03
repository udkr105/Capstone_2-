# NetPulse

Python and FastAPI device monitoring lab.

## Run

```bash
python -m uvicorn app.main:app --reload
```

Open `/docs` for Swagger UI.

## Demo

```bash
python -m examples.async_probe_demo
python -m examples.sqlite_crud_demo
python -m pytest -q
```

## SQLite data

Devices and alerts are stored in the local `netpulse.db` SQLite file. The file is created in the current project directory when the app starts and persists across Uvicorn restarts. It is intentionally ignored by Git.

## Runtime model

FastAPI is the ASGI application, and Uvicorn is the ASGI server that runs it. ASGI supports asynchronous endpoints such as the simulated probe. Database-backed endpoints use synchronous SQLAlchemy sessions in synchronous `def` handlers; the probe performs its database lookup in a worker thread before awaiting the simulation, so synchronous database work does not block the async event loop. This differs from the older synchronous WSGI interface, which does not provide ASGI's native async request handling.

Hands-on 3 uses local SQLite only. It does not add a cloud database, migrations, authentication, or a public delete endpoint.
