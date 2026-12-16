import asyncio
import json
import re
import shutil
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import RUNS, UI, WORKFLOWS
from .runner import LIVE, start_run

app = FastAPI(title="Playwright Studio")
NAME = re.compile(r"^[\w\- ]{1,60}$")          # Bangla naam-o cholbe
RUN_ID = re.compile(r"^[\w\-]{1,60}$")


def wf_path(name: str) -> Path:
    if not NAME.match(name):
        raise HTTPException(400, "Invalid workflow name")
    return WORKFLOWS / f"{name}.json"


def get_run(run_id: str):
    if not RUN_ID.match(run_id):
        raise HTTPException(400, "Invalid run id")
    run = LIVE.get(run_id)
    if not run:
        raise HTTPException(404, "Run not live (see files on disk)")
    return run


# ---------------- workflows ----------------
@app.get("/api/workflows")
def list_workflows():
    return sorted(p.stem for p in WORKFLOWS.glob("*.json"))


@app.get("/api/workflows/{name}")
def read_workflow(name: str):
    p = wf_path(name)
    if not p.exists():
        raise HTTPException(404, "Not found")
    return json.loads(p.read_text(encoding="utf-8"))


@app.put("/api/workflows/{name}")
def save_workflow(name: str, config: dict):
    wf_path(name).write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True}


@app.delete("/api/workflows/{name}")
def delete_workflow(name: str):
    p = wf_path(name)
    if p.exists():
        p.unlink()
    return {"ok": True}


# ---------------- runs ----------------
class RunReq(BaseModel):
    workflow: str | None = None
    config: dict
    headless: bool = True
    input: dict = {}


@app.post("/api/runs")
async def create_run(req: RunReq):
    if not isinstance(req.config.get("steps"), list) or not req.config["steps"]:
        raise HTTPException(400, "Workflow needs a non-empty 'steps' list")
    run = start_run(req.workflow, req.config, req.headless, req.input)
    return run.meta()


@app.get("/api/runs")
def list_runs():
    out = []
    for d in sorted(RUNS.iterdir(), reverse=True)[:50]:
        if d.name in LIVE:
            out.append(LIVE[d.name].meta())
        elif (d / "run.json").exists():
            m = json.loads((d / "run.json").read_text(encoding="utf-8"))
            m.pop("logs", None)
            out.append(m)
    return out


@app.post("/api/runs/{run_id}/pause")
async def pause(run_id: str):
    await get_run(run_id).pause()
    return {"ok": True}


@app.post("/api/runs/{run_id}/resume")
async def resume(run_id: str):
    await get_run(run_id).resume()
    return {"ok": True}


@app.post("/api/runs/{run_id}/cancel")
async def cancel(run_id: str):
    get_run(run_id).cancel()
    return {"ok": True}


ACTIVE = ("queued", "running", "paused", "waiting_human")


@app.delete("/api/runs/{run_id}")
def delete_run(run_id: str):
    """Remove a finished run's history (folder + live registry). Active runs: stop first."""
    if not RUN_ID.match(run_id):
        raise HTTPException(400, "Invalid run id")
    run = LIVE.get(run_id)
    if run and run.status in ACTIVE:
        raise HTTPException(409, "Run is active — Stop it first, then delete")
    d = RUNS / run_id
    if not d.is_dir():
        raise HTTPException(404, "Run not found")
    LIVE.pop(run_id, None)
    shutil.rmtree(d)
    return {"ok": True}


class ScrapeReq(BaseModel):
    candidate: int | None = None


@app.post("/api/runs/{run_id}/scrape")
async def scrape(run_id: str, req: ScrapeReq | None = None):
    """Smart Scrape: auto-detect structured data on the current (human-navigated) page."""
    asyncio.create_task(get_run(run_id).auto_scrape(req.candidate if req else None))
    return {"ok": True}


@app.get("/api/runs/{run_id}/files/{filename}")
def download(run_id: str, filename: str):
    if not RUN_ID.match(run_id) or Path(filename).name != filename:
        raise HTTPException(400, "Bad path")
    f = RUNS / run_id / filename
    if not f.is_file():
        raise HTTPException(404, "File not found")
    return FileResponse(f)


# ---------------- live websocket ----------------
@app.websocket("/ws/runs/{run_id}")
async def live(ws: WebSocket, run_id: str):
    await ws.accept()
    if not RUN_ID.match(run_id):
        await ws.close()
        return
    run = LIVE.get(run_id)
    if not run:                                  # purano run: saved log pathao
        f = RUNS / run_id / "run.json"
        if f.exists():
            await ws.send_json({"type": "snapshot", **json.loads(f.read_text(encoding="utf-8"))})
        await ws.close()
        return
    await ws.send_json({"type": "snapshot", **run.meta(), "logs": run.logs})
    run.subs.add(ws)
    try:
        while True:
            await run.apply_input(await ws.receive_json())
    except Exception:
        pass
    finally:
        run.subs.discard(ws)


# UI shobar sheshe mount korte hobe
app.mount("/", StaticFiles(directory=UI, html=True), name="ui")
