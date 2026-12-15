# Playwright Studio: Pure HTML/CSS/JS + Python Automation Tool (No Laravel)

> **Ki banabo:** ekta web-based browser automation tool. UI = shudhu **HTML + CSS + vanilla JavaScript**. Backend = **Python (FastAPI + Playwright)**. Kono Laravel, MySQL, Redis, Docker lagbe na.
> **Kothay chalabe:** Windows PC-te, Laragon-er terminal theke. Ekta command (`start.bat`) diye pura tool chalu hobe.

---

## 1. Ki change holo (Laravel bad dewar por)

| Aage (Laravel version) | Ekhon (Simple version) |
|---|---|
| Laravel UI + API + Queue | **Python FastAPI** nijei API ar UI file serve kore |
| MySQL database | **JSON file** (`data/workflows/*.json`, `data/runs/<id>/`). Transparent, nijer haate edit kora jay |
| Redis queue | Python-er **asyncio** (ekta process-e sob) |
| Reverb WebSocket | FastAPI-er built-in **WebSocket** |
| HMAC callback, Sanctum | Dorkar nai, sob ekই process-e |
| Docker, Nginx, Supervisor | Dorkar nai. `start.bat` diye chalu |

**Result:** ekta folder, ekta process, ekta browser tab. Kono hidden jinish nai. Workflow mane ekta `.json` file, run-er result mane ekta folder-e CSV/JSON/XLSX/screenshot.

---

## 2. Architecture

```
┌──────────────────── Browser tab (http://127.0.0.1:8000) ────────────────────┐
│  ui/index.html + style.css + app.js                                         │
│  Workflow editor | Run controls | Live screen (canvas) | Logs | Results     │
└───────────┬─────────────────────────────────────────▲───────────────────────┘
            │ fetch() REST                            │ WebSocket (frames + events)
┌───────────▼─────────────────────────────────────────┴───────────────────────┐
│                     Python process (FastAPI + uvicorn)                      │
│   server/main.py     -> API + static UI + WebSocket                         │
│   server/runner.py   -> Run manager (asyncio tasks, pause/resume/cancel)    │
│   server/executor.py -> Step executor (goto, click, fill, extract, loop...) │
└───────────┬─────────────────────────────────────────────────────────────────┘
            │ Playwright (async)
        Chromium / Firefox / WebKit  ->  Target websites
            │
   data/workflows/*.json   data/runs/<run_id>/{run.json, results.json, *.csv, *.png, trace.zip}
```

Laragon-er bhumika: shudhu **terminal (Cmder)** ar **folder** (`C:\laragon\www\playwright-studio`). Laragon-er Apache/Nginx/MySQL ei project-e **lagbe na**, off thakleo cholbe.

---

## 3. Environment / Requirements (Windows + Laragon)

| Jinish | Version | Note |
|---|---|---|
| Windows | 10 / 11 | |
| Python | **3.11+** | Laragon-e thakle `python --version` diye dekho. Na thakle python.org theke install koro, **"Add Python to PATH"** tick dao |
| Internet | | Prothombar Chromium download hobe (~150-200 MB) |
| RAM | 4 GB+ | Protiti browser ~300-500 MB |
| Disk | 1 GB free | Browser binary + run artifact |
| Code editor | VS Code | |

Python packages (`requirements.txt`):

```
playwright
fastapi
uvicorn[standard]
openpyxl
python-dotenv
```

`.env.example` (optional, copy kore `.env` naam dao):

```env
HOST=127.0.0.1
PORT=8000
MAX_PARALLEL_BROWSERS=2
# Online server-e host korle 0 koro (SSRF protection chalu hobe)
ALLOW_PRIVATE_URLS=1
```

---

## 4. Project Structure

```
playwright-studio/
├── start.bat                 # double-click korlei chalu
├── run.py                    # server launcher
├── requirements.txt
├── .env.example
├── server/
│   ├── __init__.py           # (khali file)
│   ├── config.py
│   ├── control.py            # pause/resume/cancel
│   ├── locators.py           # selector resolver (fallback support)
│   ├── security.py           # URL check
│   ├── exporter.py           # CSV / JSON / XLSX
│   ├── executor.py           # step engine
│   ├── runner.py             # Run class + live screencast
│   └── main.py               # FastAPI app
├── ui/
│   ├── index.html
│   ├── style.css
│   └── app.js
└── data/                     # auto toiri hoy
    ├── workflows/            # example.json ekhane
    ├── runs/
    └── sessions/             # saved login session (storage_state)
```

---

## 5. Setup: Step by Step

1. Laragon open koro -> **Terminal** button chapo.
2. Folder toiri:
   ```bat
   cd C:\laragon\www
   mkdir playwright-studio
   cd playwright-studio
   ```
3. Upore-r structure onujayi file gulo toiri koro (code Section 8 ar 9-e ache).
4. `start.bat` double click koro (ba terminal-e `start.bat`).
   - Prothombar: virtual env toiri, package install, Chromium download hobe (kichu minute).
   - Tarpor browser-e `http://127.0.0.1:8000` nijei khulbe.
5. Pore shudhu `start.bat` chalaleই hobe.

Manual command (jodi chao):

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
python run.py
```

Onno browser lagle: `playwright install firefox webkit`.

---

## 6. Feature List

### 6.1 Phase 1: Core (ei guide-er code-e already ache)

- [x] Workflow create / edit / save / delete (JSON file)
- [x] Step types: `goto, click, dblclick, fill, type, select, check, hover, press, scroll, wait_for, wait_ms, screenshot, extract_text, extract_list, set_var, loop, if, human_pause, export`
- [x] Variables: `{{keyword}}`, `{{item.title}}`
- [x] Multiple-selector **fallback** (ekta fail korle porerta try kore)
- [x] Run now, headless / headed toggle
- [x] **Live screen** (CDP screencast -> WebSocket -> canvas)
- [x] **Pause / Resume / Stop**
- [x] **Human-in-the-loop**: `human_pause` step e CAPTCHA/OTP/login nijer haate solve kore Resume
- [x] **Remote control**: pause thakle canvas-e click / scroll / type
- [x] Step-by-step live log, error-e auto screenshot
- [x] Retry per step (`"retries": 2`), `continue_on_error`
- [x] Export CSV (Excel-e Bangla thik thakbe), JSON, XLSX
- [x] Result preview table
- [x] Persistent login session (`storage_state`)
- [x] Proxy, locale, timezone, viewport, resource block (image/font block kore speed barano)
- [x] Trace (`trace.zip`) ar video record
- [x] Max run time, max parallel browser limit

### 6.2 Phase 2: Aro kaj-e lagbe (porer dhape add korbo)

- [ ] **Recorder**: browser-e click korle step auto toiri (Playwright codegen-er moto)
- [ ] **Element picker**: live screen-e click korle selector auto detect
- [ ] Visual step editor (drag-drop), JSON er sathe sync
- [ ] CSV upload kore bulk run (protiti row-er jonne run)
- [ ] Scheduler (**APScheduler**, same process-e): "protidin 9tay chalao"
- [ ] Notification: Telegram / Email / Webhook (run shesh hole)
- [ ] Run compare (aager run-er sathe data diff)
- [ ] Pagination helper step (`next page` loop)
- [ ] Multi-tab / popup / iframe / file upload-download step
- [ ] Simple password lock (jodi LAN/online-e khulo)

### 6.3 Phase 3: AI features (aro kajer gati ar perfection-er jonne)

1. **Natural language -> workflow**: "quotes.toscrape.com theke prothom 20 ta quote nao" likhle LLM workflow JSON toiri kore.
2. **Self-healing selector**: selector fail hole page-er `aria_snapshot()` LLM-ke diye notun selector suggest, tumi approve korle save.
3. **AI extraction**: schema dile LLM page theke structured data ber kore (CSS selector lekha lagbe na).
4. **Error explainer**: fail-er screenshot + log dekhe karon ar fix bole.
5. **Workflow -> Python code export**.

> Tip: LLM-ke puro HTML pathiyo na. `page.locator("body").aria_snapshot()` pathao. Token kom lage, accuracy beshi.

---

## 7. Workflow JSON Format

Ekta workflow = ekta `.json` file (`data/workflows/<name>.json`). UI, API, AI sob ei ek-i format use kore.

```json
{
  "settings": {
    "browser": "chromium",
    "viewport": { "width": 1280, "height": 720 },
    "locale": "en-US",
    "timezone": "Asia/Dhaka",
    "timeout_ms": 30000,
    "max_run_seconds": 600,
    "block_resources": [],
    "proxy": null,
    "session": null,
    "save_session": false,
    "record": { "video": false, "trace": false }
  },
  "variables": { "pages": 1 },
  "steps": [
    { "type": "goto", "url": "https://quotes.toscrape.com" },
    { "type": "wait_for", "selector": { "by": "css", "value": ".quote" } },
    { "type": "extract_list",
      "container": { "by": "css", "value": ".quote" },
      "fields": {
        "text":   { "value": ".text" },
        "author": { "value": ".author" },
        "link":   { "value": "a", "attr": "href" }
      },
      "save_as": "quotes" },
    { "type": "export", "from": "quotes", "format": "csv", "name": "quotes" }
  ]
}
```

### Selector format

```json
{ "by": "css",         "value": ".title" }
{ "by": "xpath",       "value": "//h1" }
{ "by": "text",        "value": "Login" }
{ "by": "role",        "role": "button", "name": "Submit" }
{ "by": "label",       "value": "Email" }
{ "by": "placeholder", "value": "Search" }
{ "by": "testid",      "value": "login-btn" }
```

Fallback: `"selector": [ {role...}, {css...} ]` dile prothom-ta fail hole porerta try hoy.
Stable selector priority: `role` > `label` > `testid` > `text` > `css` > `xpath`.

### Step reference

| Step | Fields |
|---|---|
| `goto` | `url`, `wait_until` (default `domcontentloaded`) |
| `click`, `dblclick`, `hover`, `check` | `selector` |
| `fill` | `selector`, `value` |
| `type` | `selector`, `value`, `delay` (ms) |
| `select` | `selector`, `value` |
| `press` | `key` (e.g. `Enter`) |
| `scroll` | `y` (pixel), ba `"to": "bottom"` |
| `wait_for` | `selector`, `state` (`visible`/`attached`/`hidden`) |
| `wait_ms` | `ms` |
| `screenshot` | `name`, `full_page` |
| `extract_text` | `selector`, `save_as` |
| `extract_list` | `container`, `fields{name:{value(css), attr}}`, `save_as`, `limit` |
| `set_var` | `name`, `value` |
| `loop` | `over` (variable naam) ba `times`, `steps[]` (loop-er bhitor `{{item}}`, `{{index}}`) |
| `if` | `selector`, `then[]`, `else[]` (selector ache kina check kore) |
| `human_pause` | `reason` |
| `export` | `from`, `format` (`csv`/`json`/`xlsx`), `name` |

Sob step-e optional: `"retries": 2`, `"continue_on_error": true`.
`attr` er man: `text` (default), `html`, ba kono attribute (`href`, `src`...).

---

## 8. Backend Code (Python)

### `start.bat`

```bat
@echo off
cd /d %~dp0
if not exist .venv (
  echo First time setup...
  python -m venv .venv
  call .venv\Scripts\activate
  pip install -r requirements.txt
  playwright install chromium
) else (
  call .venv\Scripts\activate
)
python run.py
pause
```

### `run.py`

```python
import os, threading, webbrowser
import uvicorn
from dotenv import load_dotenv

load_dotenv()
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))

if __name__ == "__main__":
    from server.main import app
    threading.Timer(1.5, lambda: webbrowser.open(f"http://{HOST}:{PORT}")).start()
    # NOTE: reload=True dio na. Windows-e Playwright-er sathe shomossha kore.
    uvicorn.run(app, host=HOST, port=PORT)
```

### `server/config.py`

```python
import os
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"
WORKFLOWS = DATA / "workflows"
RUNS = DATA / "runs"
SESSIONS = DATA / "sessions"
UI = BASE / "ui"
for d in (WORKFLOWS, RUNS, SESSIONS):
    d.mkdir(parents=True, exist_ok=True)

MAX_PARALLEL = int(os.getenv("MAX_PARALLEL_BROWSERS", "2"))
ALLOW_PRIVATE_URLS = os.getenv("ALLOW_PRIVATE_URLS", "1") == "1"
```

### `server/control.py`

```python
import asyncio


class RunCancelled(Exception):
    pass


class RunControl:
    def __init__(self):
        self._go = asyncio.Event()
        self._go.set()
        self.cancelled = False

    def pause(self):
        self._go.clear()

    def resume(self):
        self._go.set()

    def cancel(self):
        self.cancelled = True
        self._go.set()

    async def checkpoint(self):
        """Proti step-er aage call hoy: pause thakle ekhane atke thake."""
        await self._go.wait()
        if self.cancelled:
            raise RunCancelled()

    async def wait_for_resume(self):
        self._go.clear()
        await self._go.wait()
        if self.cancelled:
            raise RunCancelled()
```

### `server/locators.py`

```python
from playwright.async_api import Page, Locator


def one(page: Page, sel: dict) -> Locator:
    by = sel.get("by", "css")
    if by == "css":
        return page.locator(sel["value"])
    if by == "xpath":
        return page.locator(f"xpath={sel['value']}")
    if by == "text":
        return page.get_by_text(sel["value"], exact=sel.get("exact", False))
    if by == "role":
        return page.get_by_role(sel["role"], name=sel.get("name"))
    if by == "label":
        return page.get_by_label(sel["value"])
    if by == "placeholder":
        return page.get_by_placeholder(sel["value"])
    if by == "testid":
        return page.get_by_test_id(sel["value"])
    raise ValueError(f"Unknown selector type: {by}")


def as_list(sel) -> list:
    return sel if isinstance(sel, list) else [sel]


async def resolve_any(page: Page, sel, timeout=None) -> Locator:
    """Selector list-er prothom je-ta pawa jay seta return kore."""
    options = as_list(sel)
    per_try = timeout if timeout is not None else (5000 if len(options) > 1 else None)
    last = None
    for s in options:
        loc = one(page, s).first
        try:
            await loc.wait_for(state="attached", timeout=per_try)
            return loc
        except Exception as e:
            last = e
    raise last


async def exists(page: Page, sel) -> bool:
    for s in as_list(sel):
        if await one(page, s).count() > 0:
            return True
    return False
```

### `server/security.py`

```python
import ipaddress
import socket
from urllib.parse import urlparse

from .config import ALLOW_PRIVATE_URLS


def check_url(url: str) -> None:
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError(f"Invalid URL: {url}")
    if ALLOW_PRIVATE_URLS:      # local PC-te localhost test korar jonne allowed
        return
    try:
        for info in socket.getaddrinfo(p.hostname, None):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                raise ValueError("Blocked: private/internal address")
    except socket.gaierror:
        raise ValueError("Cannot resolve host")
```

### `server/exporter.py`

```python
import csv
import json
from pathlib import Path


def export_rows(rows, path: Path, fmt: str) -> None:
    if not isinstance(rows, list):
        rows = [rows]
    rows = [r if isinstance(r, dict) else {"value": r} for r in rows]
    keys = list({k: None for r in rows for k in r})   # order thikh rekhe unique

    if fmt == "json":
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    elif fmt == "csv":
        # utf-8-sig: Excel-e Bangla/Unicode thik dekhabe
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            w.writerows(rows)
    elif fmt == "xlsx":
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.append(keys)
        for r in rows:
            ws.append([r.get(k) for k in keys])
        wb.save(path)
    else:
        raise ValueError(f"Unsupported export format: {fmt}")
```

### `server/executor.py`

```python
import asyncio
import re
import time

from .control import RunCancelled
from .exporter import export_rows
from .locators import exists, one, resolve_any
from .security import check_url

VAR = re.compile(r"\{\{\s*([\w\.]+)\s*\}\}")


def get_path(ctx, path: str):
    cur = ctx
    for part in path.split("."):
        if isinstance(cur, dict):
            cur = cur.get(part)
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return ""
    return "" if cur is None else cur


def render(value, ctx):
    if isinstance(value, str):
        return VAR.sub(lambda m: str(get_path(ctx, m.group(1))), value)
    return value


class Executor:
    def __init__(self, run):
        self.run = run
        self.n = 0                       # global step counter (nested step-o gune)

    @property
    def page(self):
        return self.run.page

    async def run_steps(self, steps: list):
        for step in steps:
            await self.run.control.checkpoint()
            idx = self.n
            self.n += 1
            t0 = time.time()
            base = {"index": idx, "stype": step["type"]}
            await self.run.emit("step", status="running", **base)
            attempts = int(step.get("retries", 0)) + 1
            try:
                for a in range(attempts):
                    try:
                        await self.exec(step)
                        break
                    except RunCancelled:
                        raise
                    except Exception:
                        if a == attempts - 1:
                            raise
                        await asyncio.sleep(1 + a)
                await self.run.emit("step", status="success",
                                    ms=int((time.time() - t0) * 1000), **base)
            except RunCancelled:
                raise
            except Exception as e:
                try:
                    await self.page.screenshot(path=str(self.run.dir / f"error_{idx + 1}.png"))
                except Exception:
                    pass
                await self.run.emit("step", status="failed", error=str(e).splitlines()[0][:300], **base)
                if not step.get("continue_on_error"):
                    raise

    async def exec(self, s: dict):
        t, p, run = s["type"], self.page, self.run
        ctx = run.ctx
        sel = s.get("selector")

        if t == "goto":
            url = render(s["url"], ctx)
            check_url(url)
            await p.goto(url, wait_until=s.get("wait_until", "domcontentloaded"))
        elif t == "click":
            await (await resolve_any(p, sel)).click()
        elif t == "dblclick":
            await (await resolve_any(p, sel)).dblclick()
        elif t == "hover":
            await (await resolve_any(p, sel)).hover()
        elif t == "check":
            await (await resolve_any(p, sel)).check()
        elif t == "fill":
            await (await resolve_any(p, sel)).fill(str(render(s["value"], ctx)))
        elif t == "type":
            await (await resolve_any(p, sel)).press_sequentially(
                str(render(s["value"], ctx)), delay=s.get("delay", 50))
        elif t == "select":
            await (await resolve_any(p, sel)).select_option(str(render(s["value"], ctx)))
        elif t == "press":
            await p.keyboard.press(s["key"])
        elif t == "scroll":
            if s.get("to") == "bottom":
                await p.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            else:
                await p.mouse.wheel(0, s.get("y", 800))
        elif t == "wait_for":
            await (await resolve_any(p, sel)).wait_for(state=s.get("state", "visible"))
        elif t == "wait_ms":
            await asyncio.sleep(s["ms"] / 1000)
        elif t == "screenshot":
            name = s.get("name", "shot")
            await p.screenshot(path=str(run.dir / f"{name}_{self.n}.png"),
                               full_page=s.get("full_page", False))
        elif t == "extract_text":
            loc = await resolve_any(p, sel)
            value = (await loc.inner_text()).strip()
            ctx[s["save_as"]] = value
            run.results[s["save_as"]] = value
        elif t == "extract_list":
            items = one(p, s["container"])
            if s.get("wait", True):
                await items.first.wait_for(state="attached")
            count = await items.count()
            rows = []
            for i in range(min(count, int(s.get("limit", count)))):
                item, row = items.nth(i), {}
                for name, f in s["fields"].items():
                    loc = item.locator(f["value"]).first if f.get("value") else item
                    if await loc.count() == 0:
                        row[name] = None
                        continue
                    attr = f.get("attr", "text")
                    if attr == "text":
                        row[name] = (await loc.inner_text()).strip()
                    elif attr == "html":
                        row[name] = await loc.inner_html()
                    else:
                        row[name] = await loc.get_attribute(attr)
                rows.append(row)
            ctx[s["save_as"]] = rows
            run.results[s["save_as"]] = rows
        elif t == "set_var":
            ctx[s["name"]] = render(s["value"], ctx)
        elif t == "loop":
            items = ctx.get(s["over"], []) if "over" in s else range(int(s["times"]))
            for i, item in enumerate(items):
                ctx["index"], ctx["item"] = i, item
                await self.run_steps(s["steps"])
        elif t == "if":
            branch = s.get("then", []) if await exists(p, sel) else s.get("else", [])
            await self.run_steps(branch)
        elif t == "human_pause":
            await run.set_status("waiting_human", reason=s.get("reason", "Manual action needed"))
            await run.control.wait_for_resume()
            await run.set_status("running")
        elif t == "export":
            fmt = s.get("format", "csv")
            fname = f"{s.get('name', s['from'])}.{fmt}"
            export_rows(ctx.get(s["from"], []), run.dir / fname, fmt)
        else:
            raise ValueError(f"Unsupported step type: {t}")
```

### `server/runner.py`

```python
import asyncio
import json
import re
import secrets
from datetime import datetime

from playwright.async_api import async_playwright

from .config import MAX_PARALLEL, RUNS, SESSIONS
from .control import RunCancelled, RunControl
from .executor import Executor

SEM = asyncio.Semaphore(MAX_PARALLEL)
LIVE: dict[str, "Run"] = {}

DEFAULTS = {
    "browser": "chromium",
    "viewport": {"width": 1280, "height": 720},
    "locale": "en-US",
    "timezone": "Asia/Dhaka",
    "timeout_ms": 30000,
    "max_run_seconds": 600,
    "block_resources": [],
    "proxy": None,
    "session": None,
    "save_session": False,
    "record": {"video": False, "trace": False},
}
SAFE_NAME = re.compile(r"^[\w\- ]{1,60}$")


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class Run:
    def __init__(self, workflow: str | None, config: dict, headless: bool, input_vars: dict):
        self.id = datetime.now().strftime("%Y%m%d-%H%M%S-") + secrets.token_hex(2)
        self.workflow = workflow
        self.config = config
        self.headless = headless
        self.ctx = {**config.get("variables", {}), **(input_vars or {})}
        self.results: dict = {}
        self.status = "queued"
        self.error = None
        self.started = None
        self.finished = None
        self.control = RunControl()
        self.page = None
        self.task = None
        self.subs: set = set()
        self.logs: list = []
        self.dir = RUNS / self.id
        self.dir.mkdir(parents=True)
        self.viewport = DEFAULTS["viewport"]

    # ---------- state / events ----------
    def files(self) -> list:
        return sorted(f.name for f in self.dir.iterdir() if f.is_file() and f.name != "run.json")

    def meta(self) -> dict:
        return {"id": self.id, "workflow": self.workflow, "status": self.status,
                "headless": self.headless, "error": self.error, "started": self.started,
                "finished": self.finished, "viewport": self.viewport, "files": self.files()}

    def save(self):
        (self.dir / "run.json").write_text(
            json.dumps({**self.meta(), "logs": self.logs}, ensure_ascii=False, indent=2),
            encoding="utf-8")

    async def emit(self, type_: str, **data):
        msg = {"type": type_, **data}
        if type_ != "frame":
            self.logs.append(msg)
        for ws in list(self.subs):
            try:
                await ws.send_json(msg)
            except Exception:
                self.subs.discard(ws)

    async def set_status(self, status: str, **extra):
        self.status = status
        await self.emit("status", status=status, **extra)
        self.save()

    # ---------- user controls ----------
    async def pause(self):
        if self.status == "running":
            self.control.pause()
            await self.set_status("paused")

    async def resume(self):
        if self.status in ("paused", "waiting_human"):
            self.control.resume()
            await self.set_status("running")

    def cancel(self):
        self.control.cancel()
        if self.task and not self.task.done():
            self.task.cancel()

    async def apply_input(self, ev: dict):
        """Remote control: shudhu paused / waiting_human obosthay."""
        if not self.page or self.status not in ("paused", "waiting_human"):
            return
        try:
            t = ev.get("type")
            if t == "click":
                await self.page.mouse.click(float(ev["x"]), float(ev["y"]))
            elif t == "scroll":
                await self.page.mouse.wheel(0, float(ev.get("dy", 0)))
            elif t == "type":
                await self.page.keyboard.type(str(ev["text"]))
            elif t == "key":
                await self.page.keyboard.press(str(ev["key"]))
        except Exception:
            pass

    # ---------- live screen ----------
    async def start_screencast(self):
        cdp = await self.page.context.new_cdp_session(self.page)

        async def on_frame(p):
            if self.subs:
                await self.emit("frame", data=p["data"])
            try:
                await cdp.send("Page.screencastFrameAck", {"sessionId": p["sessionId"]})
            except Exception:
                pass

        cdp.on("Page.screencastFrame", lambda p: asyncio.create_task(on_frame(p)))
        await cdp.send("Page.startScreencast", {
            "format": "jpeg", "quality": 60, "maxWidth": 1280, "maxHeight": 720, "everyNthFrame": 2})

    # ---------- main ----------
    async def execute(self):
        final, error = "failed", None
        try:
            async with SEM:
                self.started = now()
                await self.set_status("running")
                s = {**DEFAULTS, **self.config.get("settings", {})}
                s["record"] = {**DEFAULTS["record"], **s.get("record", {})}
                self.viewport = s["viewport"]
                if s["browser"] not in ("chromium", "firefox", "webkit"):
                    raise ValueError("browser must be chromium, firefox or webkit")

                async with async_playwright() as pw:
                    browser = await getattr(pw, s["browser"]).launch(headless=self.headless)
                    opts = {"viewport": s["viewport"], "locale": s["locale"],
                            "timezone_id": s["timezone"]}
                    if s["proxy"]:
                        opts["proxy"] = s["proxy"]
                    sess_file = None
                    if s["session"]:
                        if not SAFE_NAME.match(s["session"]):
                            raise ValueError("Invalid session name")
                        sess_file = SESSIONS / f"{s['session']}.json"
                        if sess_file.exists():
                            opts["storage_state"] = str(sess_file)
                    if s["record"]["video"]:
                        opts["record_video_dir"] = str(self.dir / "video")

                    context = await browser.new_context(**opts)
                    context.set_default_timeout(s["timeout_ms"])
                    if s["block_resources"]:
                        blocked = set(s["block_resources"])

                        async def handler(route):
                            if route.request.resource_type in blocked:
                                await route.abort()
                            else:
                                await route.continue_()
                        await context.route("**/*", handler)
                    if s["record"]["trace"]:
                        await context.tracing.start(screenshots=True, snapshots=True)

                    self.page = await context.new_page()
                    if s["browser"] == "chromium":
                        await self.start_screencast()
                    try:
                        await asyncio.wait_for(Executor(self).run_steps(self.config["steps"]),
                                               s["max_run_seconds"])
                        final = "success"
                    finally:
                        if s["record"]["trace"]:
                            await context.tracing.stop(path=str(self.dir / "trace.zip"))
                        if sess_file and s["save_session"]:
                            await context.storage_state(path=str(sess_file))
                        await context.close()
                        await browser.close()
        except asyncio.TimeoutError:
            final, error = "timeout", "Max run time exceeded"
        except (RunCancelled, asyncio.CancelledError):
            final = "cancelled"
        except Exception as e:
            final, error = "failed", str(e)
        finally:
            self.finished = now()
            self.error = error
            self.page = None
            if self.results:
                (self.dir / "results.json").write_text(
                    json.dumps(self.results, ensure_ascii=False, indent=2), encoding="utf-8")
            await self.set_status(final)
            await self.emit("finished", status=final, error=error, files=self.files())
            self.save()


def start_run(workflow, config, headless, input_vars) -> Run:
    run = Run(workflow, config, headless, input_vars)
    LIVE[run.id] = run
    run.task = asyncio.create_task(run.execute())
    return run
```

### `server/main.py`

```python
import json
import re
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
```

`server/__init__.py` khali file hobe.

---

## 9. Frontend Code (HTML + CSS + JS)

### `ui/index.html`

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Playwright Studio</title>
  <link rel="stylesheet" href="style.css">
</head>
<body>
<header>
  <h1>▶ Playwright Studio</h1>
  <span id="status" class="pill idle">idle</span>
</header>

<main>
  <aside>
    <h2>Workflows</h2>
    <ul id="wfList"></ul>
    <button id="newBtn">+ New workflow</button>
    <h2>Recent runs</h2>
    <ul id="runList"></ul>
  </aside>

  <section id="editor">
    <div class="row">
      <input id="wfName" placeholder="workflow-name">
      <button id="saveBtn">Save</button>
      <button id="delBtn" class="danger">Delete</button>
    </div>
    <div class="row">
      <select id="stepType"></select>
      <button id="addStep">+ Add step</button>
      <button id="fmtBtn">Format</button>
    </div>
    <textarea id="json" spellcheck="false"></textarea>
    <div id="jsonErr" class="err"></div>
    <div class="row">
      <label><input type="checkbox" id="headless" checked> Headless (live screen tabeo dekha jay)</label>
      <button id="runBtn" class="primary">▶ Run</button>
    </div>
  </section>

  <section id="live">
    <div class="row">
      <button id="pauseBtn" disabled>⏸ Pause</button>
      <button id="resumeBtn" disabled>⏵ Resume</button>
      <button id="stopBtn" class="danger" disabled>⏹ Stop</button>
      <span id="hint" class="hint"></span>
    </div>
    <div class="screen">
      <canvas id="screen" width="1280" height="720" tabindex="0"></canvas>
      <div id="noScreen">Run korle live screen ekhane dekhabe</div>
    </div>
    <h3>Steps</h3>
    <div id="steps" class="log"></div>
    <h3>Files</h3>
    <div id="files"></div>
    <h3>Result preview</h3>
    <div id="preview" class="tablewrap"></div>
  </section>
</main>
<script src="app.js"></script>
</body>
</html>
```

### `ui/style.css`

```css
:root {
  --bg: #f5f6f8; --card: #fff; --text: #1d2330; --muted: #6b7384; --border: #dde1e8;
  --primary: #2563eb; --danger: #dc2626; --ok: #16a34a; --warn: #d97706;
}
@media (prefers-color-scheme: dark) {
  :root { --bg: #12151c; --card: #1b202b; --text: #e6e9ef; --muted: #98a1b3; --border: #2c3342; }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--text);
  font: 14px/1.45 system-ui, "Segoe UI", sans-serif; }
header { display: flex; align-items: center; gap: 12px; padding: 10px 16px;
  background: var(--card); border-bottom: 1px solid var(--border); }
h1 { font-size: 18px; margin: 0; }
h2 { font-size: 13px; text-transform: uppercase; color: var(--muted); margin: 14px 0 6px; }
h3 { font-size: 13px; color: var(--muted); margin: 14px 0 6px; }
main { display: grid; grid-template-columns: 220px minmax(320px, 1fr) minmax(380px, 1.3fr);
  gap: 12px; padding: 12px; align-items: start; }
@media (max-width: 1100px) { main { grid-template-columns: 1fr; } }
aside, section { background: var(--card); border: 1px solid var(--border);
  border-radius: 8px; padding: 12px; min-width: 0; }
ul { list-style: none; margin: 0; padding: 0; }
li { padding: 6px 8px; border-radius: 6px; cursor: pointer; font-size: 13px;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
li:hover { background: var(--bg); }
.row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-bottom: 8px; }
input[type=text], input:not([type]), select, textarea {
  background: var(--bg); color: var(--text); border: 1px solid var(--border);
  border-radius: 6px; padding: 6px 8px; font: inherit; }
#wfName { flex: 1; min-width: 120px; }
textarea { width: 100%; height: 420px; resize: vertical;
  font: 12.5px/1.5 Consolas, "Courier New", monospace; }
button { background: var(--card); color: var(--text); border: 1px solid var(--border);
  border-radius: 6px; padding: 6px 12px; cursor: pointer; font: inherit; }
button:hover:not(:disabled) { border-color: var(--primary); }
button:disabled { opacity: .45; cursor: not-allowed; }
button.primary { background: var(--primary); border-color: var(--primary); color: #fff; }
button.danger { color: var(--danger); }
.err { color: var(--danger); font-size: 12px; min-height: 16px; }
.hint { color: var(--warn); font-size: 12px; }
.pill { padding: 2px 10px; border-radius: 999px; font-size: 12px; background: var(--border); }
.pill.running { background: var(--primary); color: #fff; }
.pill.success { background: var(--ok); color: #fff; }
.pill.failed, .pill.timeout { background: var(--danger); color: #fff; }
.pill.paused, .pill.waiting_human { background: var(--warn); color: #fff; }
.screen { position: relative; background: #000; border-radius: 6px; overflow: hidden; }
canvas { width: 100%; height: auto; display: block; outline: none; cursor: crosshair; }
canvas:focus { box-shadow: inset 0 0 0 2px var(--primary); }
#noScreen { position: absolute; inset: 0; display: grid; place-items: center;
  color: #888; pointer-events: none; }
.log { max-height: 180px; overflow: auto; font: 12px Consolas, monospace;
  background: var(--bg); border-radius: 6px; padding: 6px; }
.step.running { color: var(--primary); } .step.success { color: var(--ok); }
.step.failed { color: var(--danger); }
#files a { display: inline-block; margin: 0 10px 4px 0; color: var(--primary); }
.tablewrap { overflow: auto; max-height: 240px; }
table { border-collapse: collapse; font-size: 12px; width: 100%; }
th, td { border: 1px solid var(--border); padding: 4px 8px; text-align: left;
  max-width: 260px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
th { background: var(--bg); position: sticky; top: 0; }
```

### `ui/app.js`

```js
const $ = (id) => document.getElementById(id);
const S = { ws: null, runId: null, vp: { width: 1280, height: 720 }, status: "idle", stepEls: {} };
const canvas = $("screen"), ctx2d = canvas.getContext("2d");
const FINAL = ["success", "failed", "timeout", "cancelled"];

const TEMPLATES = {
  goto: { type: "goto", url: "https://example.com" },
  click: { type: "click", selector: { by: "css", value: "button" } },
  fill: { type: "fill", selector: { by: "css", value: "input" }, value: "text" },
  type: { type: "type", selector: { by: "css", value: "input" }, value: "text", delay: 50 },
  select: { type: "select", selector: { by: "css", value: "select" }, value: "option" },
  check: { type: "check", selector: { by: "css", value: "input[type=checkbox]" } },
  hover: { type: "hover", selector: { by: "css", value: ".menu" } },
  press: { type: "press", key: "Enter" },
  scroll: { type: "scroll", to: "bottom" },
  wait_for: { type: "wait_for", selector: { by: "css", value: ".item" } },
  wait_ms: { type: "wait_ms", ms: 1000 },
  screenshot: { type: "screenshot", name: "shot", full_page: false },
  extract_text: { type: "extract_text", selector: { by: "css", value: "h1" }, save_as: "title" },
  extract_list: { type: "extract_list", container: { by: "css", value: ".item" },
    fields: { title: { value: ".title" }, link: { value: "a", attr: "href" } }, save_as: "items" },
  set_var: { type: "set_var", name: "x", value: "1" },
  loop: { type: "loop", over: "items", steps: [] },
  if: { type: "if", selector: { by: "css", value: ".popup" }, then: [], else: [] },
  human_pause: { type: "human_pause", reason: "Solve CAPTCHA / login, then press Resume" },
  export: { type: "export", from: "items", format: "csv", name: "items" },
};
const BLANK = { settings: { browser: "chromium" }, variables: {}, steps: [{ type: "goto", url: "https://example.com" }] };

async function api(path, opts = {}) {
  const r = await fetch(path, { headers: { "Content-Type": "application/json" }, ...opts });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r.json();
}
const showErr = (m) => ($("jsonErr").textContent = m || "");
const readJson = () => { try { showErr(""); return JSON.parse($("json").value); } catch (e) { showErr("JSON error: " + e.message); return null; } };
const setJson = (o) => ($("json").value = JSON.stringify(o, null, 2));

// ---------- workflows ----------
async function loadWorkflows() {
  const list = await api("/api/workflows");
  $("wfList").replaceChildren(...list.map((n) => {
    const li = document.createElement("li"); li.textContent = n;
    li.onclick = async () => { $("wfName").value = n; setJson(await api("/api/workflows/" + encodeURIComponent(n))); };
    return li;
  }));
}
$("newBtn").onclick = () => { $("wfName").value = ""; setJson(BLANK); };
$("saveBtn").onclick = async () => {
  const cfg = readJson(), name = $("wfName").value.trim();
  if (!cfg) return;
  if (!name) return showErr("Workflow-er naam dao");
  try { await api("/api/workflows/" + encodeURIComponent(name), { method: "PUT", body: JSON.stringify(cfg) }); loadWorkflows(); }
  catch (e) { showErr(e.message); }
};
$("delBtn").onclick = async () => {
  const name = $("wfName").value.trim();
  if (name && confirm(`Delete "${name}"?`)) { await api("/api/workflows/" + encodeURIComponent(name), { method: "DELETE" }); $("wfName").value = ""; loadWorkflows(); }
};
$("fmtBtn").onclick = () => { const c = readJson(); if (c) setJson(c); };
$("stepType").replaceChildren(...Object.keys(TEMPLATES).map((k) => new Option(k, k)));
$("addStep").onclick = () => {
  const c = readJson(); if (!c) return;
  (c.steps = c.steps || []).push(structuredClone(TEMPLATES[$("stepType").value]));
  setJson(c);
};

// ---------- runs ----------
async function loadRuns() {
  const runs = await api("/api/runs");
  $("runList").replaceChildren(...runs.map((r) => {
    const li = document.createElement("li");
    li.textContent = `${r.status} · ${r.workflow || "unsaved"} · ${r.id.slice(9, 15)}`;
    li.title = r.id; li.onclick = () => connect(r.id);
    return li;
  }));
}
$("runBtn").onclick = async () => {
  const cfg = readJson(); if (!cfg) return;
  try {
    const r = await api("/api/runs", { method: "POST", body: JSON.stringify({ workflow: $("wfName").value.trim() || null, config: cfg, headless: $("headless").checked }) });
    connect(r.id); loadRuns();
  } catch (e) { showErr(e.message); }
};
const ctl = (action) => () => S.runId && api(`/api/runs/${S.runId}/${action}`, { method: "POST" });
$("pauseBtn").onclick = ctl("pause"); $("resumeBtn").onclick = ctl("resume"); $("stopBtn").onclick = ctl("cancel");

function setStatus(st, reason) {
  S.status = st;
  $("status").textContent = st; $("status").className = "pill " + st;
  const live = ["running", "paused", "waiting_human"].includes(st);
  $("pauseBtn").disabled = st !== "running";
  $("resumeBtn").disabled = !["paused", "waiting_human"].includes(st);
  $("stopBtn").disabled = !(live || st === "queued");
  $("runBtn").disabled = live || st === "queued";
  $("hint").textContent =
    st === "waiting_human" ? `${reason || "Manual action needed"} → screen-e click/type koro, tarpor Resume.` :
    st === "paused" ? "Paused. Screen-e click/scroll/type kore control nite paro." : "";
}

// ---------- live websocket ----------
function connect(id) {
  if (S.ws) S.ws.close();
  S.runId = id;
  const proto = location.protocol === "https:" ? "wss" : "ws";
  S.ws = new WebSocket(`${proto}://${location.host}/ws/runs/${id}`);
  S.ws.onmessage = (e) => { const m = JSON.parse(e.data); m.type === "snapshot" ? onSnapshot(m) : handle(m); };
}
function onSnapshot(m) {
  S.vp = m.viewport || S.vp; canvas.width = S.vp.width; canvas.height = S.vp.height;
  $("steps").replaceChildren(); S.stepEls = {}; $("noScreen").style.display = "grid";
  (m.logs || []).forEach(handle);
  setStatus(m.status); renderFiles(m.files || []);
  if (FINAL.includes(m.status)) loadPreview();
}
function handle(m) {
  if (m.type === "frame") drawFrame(m.data);
  else if (m.type === "step") renderStep(m);
  else if (m.type === "status") setStatus(m.status, m.reason);
  else if (m.type === "finished") { setStatus(m.status); renderFiles(m.files || []); loadPreview(); loadRuns(); if (m.error) showErr("Run error: " + m.error); }
}
function drawFrame(b64) {
  const img = new Image();
  img.onload = () => { ctx2d.drawImage(img, 0, 0, canvas.width, canvas.height); $("noScreen").style.display = "none"; };
  img.src = "data:image/jpeg;base64," + b64;
}
function renderStep(m) {
  let el = S.stepEls[m.index];
  if (!el) { el = document.createElement("div"); S.stepEls[m.index] = el; $("steps").appendChild(el); }
  el.className = "step " + m.status;
  el.textContent = `#${m.index + 1} ${m.stype} — ${m.status}` + (m.ms != null ? ` (${m.ms} ms)` : "") + (m.error ? ` — ${m.error}` : "");
  el.scrollIntoView({ block: "nearest" });
}
function renderFiles(files) {
  $("files").replaceChildren(...files.map((f) => {
    const a = document.createElement("a"); a.href = `/api/runs/${S.runId}/files/${encodeURIComponent(f)}`;
    a.textContent = f; a.target = "_blank"; return a;
  }));
}
async function loadPreview() {
  $("preview").replaceChildren();
  try {
    const data = await api(`/api/runs/${S.runId}/files/results.json`);
    const key = Object.keys(data).find((k) => Array.isArray(data[k]));
    if (!key || !data[key].length) return;
    const rows = data[key].slice(0, 50), cols = Object.keys(rows[0]);
    const t = document.createElement("table");
    t.innerHTML = "<thead><tr></tr></thead><tbody></tbody>";
    cols.forEach((c) => { const th = document.createElement("th"); th.textContent = c; t.tHead.rows[0].appendChild(th); });
    rows.forEach((r) => { const tr = t.tBodies[0].insertRow(); cols.forEach((c) => { tr.insertCell().textContent = r[c] ?? ""; }); });
    $("preview").appendChild(t);
  } catch { /* results.json nai */ }
}

// ---------- remote control (canvas) ----------
const send = (o) => S.ws && S.ws.readyState === 1 && S.ws.send(JSON.stringify(o));
const pos = (e) => { const r = canvas.getBoundingClientRect(); return { x: (e.clientX - r.left) * S.vp.width / r.width, y: (e.clientY - r.top) * S.vp.height / r.height }; };
canvas.addEventListener("click", (e) => { canvas.focus(); send({ type: "click", ...pos(e) }); });
canvas.addEventListener("wheel", (e) => { e.preventDefault(); send({ type: "scroll", dy: e.deltaY }); }, { passive: false });
canvas.addEventListener("keydown", (e) => {
  e.preventDefault();
  if (e.key.length === 1 && !e.ctrlKey && !e.metaKey) send({ type: "type", text: e.key });
  else send({ type: "key", key: e.key });
});

// ---------- init ----------
setJson(BLANK); setStatus("idle"); loadWorkflows(); loadRuns();
```

### `data/workflows/example.json` (practice site, scraping-er jonne legal)

```json
{
  "settings": { "browser": "chromium", "viewport": { "width": 1280, "height": 720 } },
  "variables": {},
  "steps": [
    { "type": "goto", "url": "https://quotes.toscrape.com" },
    { "type": "wait_for", "selector": { "by": "css", "value": ".quote" } },
    { "type": "extract_list",
      "container": { "by": "css", "value": ".quote" },
      "fields": {
        "text": { "value": ".text" },
        "author": { "value": ".author" }
      },
      "save_as": "quotes" },
    { "type": "export", "from": "quotes", "format": "csv", "name": "quotes" },
    { "type": "export", "from": "quotes", "format": "xlsx", "name": "quotes" }
  ]
}
```

---

## 10. Live View ar Remote Control: kivabe kaj kore

1. Python CDP-er `Page.startScreencast` diye browser-er frame (JPEG) pay.
2. Frame WebSocket diye browser tab-e jay, `<canvas>`-e ankhe.
3. Tumi canvas-e click/scroll/type korle UI x,y-ke viewport-er scale-e convert kore WebSocket diye pathay, Python `page.mouse.click` / `keyboard.type` chalay.

**Control rule:** remote input shudhu **Paused** ba **waiting_human** obosthay kaj kore. Automation cholar somoy tumi click korle step-er sathe gondogol hoye jaye. Chaile `apply_input`-er `status` check-ta tule dite paro.

**Login/CAPTCHA flow (sobcheye kajer):**
1. Workflow-e login page-e `goto` kore `human_pause` step rakho.
2. Run koro (headless on thakleo live screen-e dekhte paro).
3. Screen-e nijer haate login/CAPTCHA solve koro, **Resume** chapo.
4. Settings-e `"session": "mysite", "save_session": true` dile login save hoy. Porer run-e `"session": "mysite"` diye login charai shuru.

**Limitation:** live screen shudhu **Chromium**-e (CDP). Naya tab/popup khulle screen prothom page-ei thakbe (Phase 2-te tab switch asbe).

---

## 11. Common Shomossha ar Shomadhan (Windows)

| Shomossha | Shomadhan |
|---|---|
| `python` command pay na | Python install-e "Add to PATH" tick dao, Laragon terminal restart koro |
| `NotImplementedError` (asyncio subprocess) | `--reload` use korcho? Bondho koro. `run.py` already reload charai chalay |
| `Executable doesn't exist` | `playwright install chromium` chalao (venv active kore) |
| Port 8000 busy | `.env`-e `PORT=8010` dao |
| Excel-e Bangla bhanga | CSV already `utf-8-sig`-e save hoy. Na hole XLSX nao |
| Element pay na | `role`/`label` selector try koro, selector-er list (fallback) dao, `wait_for` age rakho |
| Run hang kore | `max_run_seconds` kombao, **Stop** chapo |
| Site headless detect kore | `Headless` untick kore headed chalao, `human_pause` use koro |
| Ram shesh | `MAX_PARALLEL_BROWSERS=1`, `block_resources: ["image","font","media"]` |

**Best practice:** `wait_ms` kom use koro. `wait_for` ar Playwright-er auto-wait-i beshi reliable.

---

## 12. Security

**Local PC-te (default):**
- Server `127.0.0.1`-e bind kora, shudhu tumi access korte paro. Eta-i nirapod.
- Password/login credential workflow JSON-e plain text-e likho na. Tar bodole `session` (storage_state) use koro.
- `data/sessions/*.json`-e login cookie thake. Eta kauke share koro na, git-e dio na (`.gitignore`-e `data/` dao).

**Jodi online server / LAN-e khulo:**
- `HOST=0.0.0.0` korar aage **password/token lock** add koro (Phase 2), na hole je keu tomar browser chalate parbe.
- `ALLOW_PRIVATE_URLS=0` koro (SSRF block).
- HTTPS (reverse proxy) ar firewall use koro.
- `eval_js` type step ei guide-e ghotano hoy nai, ata tobei rakho jodi user trusted hoy.

---

## 13. Anti-bot ar Legal (satti kotha)

- Kichu site CAPTCHA/Cloudflare dey. Eta **bypass** korar tool bananor bodole **human_pause** use koro. Eta nirapod ar legit.
- Aage dekho site-er **official API** ache kina.
- Shudhu public data nao. Login-er pichoner ba personal data scrape korle ToS ar ain-er (Bangladesh Cyber Security Act, GDPR ityadi) shomossha hote pare.
- `robots.txt` mano, request-er majhe delay rakho, site-er upor load dio na.
- Practice-er jonne `quotes.toscrape.com`, `books.toscrape.com` use koro.

---

## 14. Roadmap

| Phase | Kaj | Somoy |
|---|---|---|
| 1 | Ei guide-er code boshaao, example workflow chalao, live view test koro | 1 din |
| 2 | Recorder + element picker, visual step editor | 1-2 shoptaho |
| 3 | CSV bulk run, pagination step, tab/iframe/upload, scheduler (APScheduler) | 1-2 shoptaho |
| 4 | Notification (Telegram/Webhook), run compare, password lock | 1 shoptaho |
| 5 | AI: natural language -> workflow, self-heal, AI extract | 1-2 shoptaho |
| 6 | Optional: PyInstaller diye `.exe` package, ba VPS-e deploy | 1 shoptaho |

---

## 15. AI Assistant-er jonne Master Prompt

Claude Code / Cursor / ChatGPT-te eta dao. Phase ek ek kore korte bolo.

```text
You are a senior engineer. I have a working "Playwright Studio" project: a pure
HTML/CSS/vanilla-JS UI served by a Python FastAPI backend that runs Playwright
(async API). There is NO Laravel, NO database, NO Redis, NO Docker. It runs on
Windows via start.bat (Python 3.11+, venv). Data is stored as JSON files under data/.

EXISTING STRUCTURE
server/{main,runner,executor,locators,security,exporter,control,config}.py
ui/{index.html,style.css,app.js}
data/{workflows,runs,sessions}

RULES
1. Keep it simple, transparent and dependency-light. No frontend build step, no frameworks.
2. Never use reload=True with uvicorn (Windows + Playwright issue).
3. Each run uses an isolated browser context; always close browser in finally.
4. Prefer Playwright auto-waiting and explicit wait_for. Avoid fixed sleeps.
5. Workflows are JSON (settings, variables, steps[]). Keep the step format backward compatible.
6. Selectors are { by: css|xpath|text|role|label|placeholder|testid, ... } or an ordered fallback list.
7. Server binds to 127.0.0.1 by default. Do not weaken security defaults.
8. Use textContent (not innerHTML) for any data from websites.
9. Explain every change briefly, show full changed files, and tell me how to test.

TASK (do one phase at a time and stop for my confirmation)
Phase 2: (a) Recorder: inject a script into the page that captures clicks/inputs and
returns steps with best-practice selectors (role > label > testid > text > css) into the
editor. (b) Element picker: let me click in the live canvas and return a suggested selector.
(c) Visual step list in the UI synced with the JSON editor.
Phase 3: CSV bulk run, pagination step, tab/iframe/upload steps, APScheduler schedules.
Phase 4: Telegram/webhook notification, run compare, optional password lock.
Phase 5: LLM features (natural language -> workflow JSON, self-healing selectors using
aria_snapshot, AI extraction with a user-provided schema). API key from .env.
```

---

## 16. Final Checklist

- [ ] `python --version` >= 3.11
- [ ] Sob file Section 4 onujayi ache, `server/__init__.py` khali file hishebe ache
- [ ] `start.bat` diye server chalu, `http://127.0.0.1:8000` khule
- [ ] `example` workflow chalao -> `quotes.csv` / `quotes.xlsx` pao
- [ ] Headless untick kore run -> browser window ar live screen dui-i dekha jay
- [ ] `human_pause` + Resume test koro
- [ ] `.gitignore`-e `data/`, `.venv/`, `.env` ache

---

## 17. Useful Links

- Playwright Python docs: https://playwright.dev/python/
- Locators (selector best practice): https://playwright.dev/python/docs/locators
- Trace Viewer: https://playwright.dev/python/docs/trace-viewer
- FastAPI WebSockets: https://fastapi.tiangolo.com/advanced/websockets/
- CDP `Page.startScreencast`: https://chromedevtools.github.io/devtools-protocol/tot/Page/

---

**Shesh kotha:** age Phase 1 chalao. Example workflow-ta ekbar sompurno chalate parle baki sob feature ekta ekta kore add kora shohoj. Recorder ar element picker add hole tumi code na likheo workflow banate parbe, ar AI features dile tool-ta onek bhalo hoye jabe.
