"""Smart Café OS dashboard API.

Run from the dashboard folder:
    uvicorn backend.app:app --port 8000
Then open http://127.0.0.1:8000
"""
from pathlib import Path

from fastapi import Body, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import os

from .adapters import NotSupported, TABLE_STATES, get_adapter
from .agent import EFFORT, MODEL, AgentError, OrderAgent

FRONTEND = Path(__file__).resolve().parents[1] / "frontend"

app = FastAPI(title="Smart Café OS Dashboard", version="0.2.0")
data = get_adapter()
agent = OrderAgent(data)


def _call(fn, *args):
    """Maps adapter errors to HTTP codes so the UI gets clean messages."""
    try:
        return fn(*args)
    except NotSupported as e:
        raise HTTPException(501, str(e))
    except KeyError as e:
        raise HTTPException(404, f"Not found: {e}")
    except ValueError as e:
        raise HTTPException(409, str(e))


class Decision(BaseModel):
    note: str = ""


class TableState(BaseModel):
    state: str


class AgentOrder(BaseModel):
    text: str


def _has_credentials():
    if os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"):
        return True
    return (Path.home() / ".config" / "anthropic").exists()   # `ant auth login` profile


@app.get("/api/agent/status")
def agent_status():
    return {"model": MODEL, "effort": EFFORT, "credentials": _has_credentials()}


@app.post("/api/agent/order")
def agent_order(body: AgentOrder):
    """Cashier free-text order -> Claude agent -> order (auto-approved or queued for a human)."""
    try:
        return agent.run(body.text[:2000])
    except AgentError as e:
        raise HTTPException(e.status, str(e))
    except NotSupported as e:
        raise HTTPException(501, str(e))


@app.get("/api/health")
def health():
    return {"ok": True, "source": data.name, "table_states": TABLE_STATES}


@app.get("/api/menu")
def menu():
    return _call(data.get_menu)


@app.get("/api/menu/schema")
def menu_schema():
    return _call(data.get_menu_schema)


@app.get("/api/tables")
def tables():
    return _call(data.get_tables)


@app.post("/api/tables/{table_id}/state")
def table_state(table_id: str, body: TableState):
    return _call(data.set_table_state, table_id, body.state)


@app.get("/api/approvals")
def approvals(status: str | None = None):
    return _call(data.get_approvals, status)


@app.post("/api/approvals/{approval_id}/approve")
def approve(approval_id: str, body: Decision = Decision()):
    return _call(data.decide, approval_id, "approve", body.note)


@app.post("/api/approvals/{approval_id}/reject")
def reject(approval_id: str, body: Decision = Decision()):
    return _call(data.decide, approval_id, "reject", body.note)


@app.get("/api/vision/latest")
def vision():
    return _call(data.get_vision)


@app.post("/api/vision/ingest")
def vision_ingest(payload: dict = Body(...)):
    """The Blender/YOLO pipeline POSTs its detection JSON here."""
    return _call(data.ingest_vision, payload)


@app.get("/api/audit")
def audit():
    return _call(data.get_audit)


app.mount("/static", StaticFiles(directory=FRONTEND), name="static")


@app.get("/")
def index():
    return FileResponse(FRONTEND / "index.html")
