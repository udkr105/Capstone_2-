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
python -m pytest -q
```

## In-memory data

Devices and alerts are stored only in process memory. Restarting Uvicorn creates a fresh repository, so all registered devices and alerts reset.

Hands-on 2 does not use SQL, SQLite, an ORM, or an external device service.
