import asyncio
import json
import re
import secrets
from datetime import datetime
from urllib.parse import urlparse

from playwright.async_api import async_playwright

from .autoscrape import auto_scrape as detect_and_export
from .config import MAX_PARALLEL, PROFILES, RUNS, SESSIONS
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
    "profile": None,
    "cdp_url": None,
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
            elif t == "scrape":
                # Smart Scrape: human navigated here, now auto-detect + export.
                # Background task so the WS loop keeps receiving input.
                asyncio.create_task(self.auto_scrape(ev.get("candidate")))
        except Exception:
            pass

    async def auto_scrape(self, candidate=None):
        return await detect_and_export(self, candidate)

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
                    opts = {"viewport": s["viewport"], "locale": s["locale"],
                            "timezone_id": s["timezone"]}
                    if s["proxy"]:
                        opts["proxy"] = s["proxy"]
                    sess_file = None
                    browser = None
                    attached = False
                    cdp_url = s.get("cdp_url")
                    profile_name = s.get("profile")
                    if cdp_url:
                        # Attach to the USER'S OWN Chrome (started by them with
                        # --remote-debugging-port, loopback only). This is their
                        # real browser/profile/tab — no headless or webdriver
                        # fingerprints — the most human setup there is. The user
                        # navigates/logs in there; we only drive the open tab and
                        # never close their browser/context on cleanup.
                        u = urlparse(str(cdp_url))
                        if u.scheme not in ("http", "https") or u.hostname not in ("127.0.0.1", "localhost", "::1"):
                            raise ValueError("cdp_url must be a loopback URL like http://127.0.0.1:9222")
                        if s["browser"] != "chromium":
                            raise ValueError("cdp_url requires browser=chromium")
                        browser = await pw.chromium.connect_over_cdp(str(cdp_url))
                        attached = True
                        context = browser.contexts[0] if browser.contexts else await browser.new_context()
                    elif profile_name:
                        # Persistent profile: a REAL browser profile under
                        # data/profiles/<name>/ — cookies/history/cache accumulate
                        # like your own Chrome, so the site sees an established
                        # browser you logged into by hand (headed + human_pause),
                        # not a fresh ephemeral bot context every run.
                        # One run at a time per profile (Chromium locks the dir).
                        if s["browser"] != "chromium":
                            raise ValueError("profile requires browser=chromium")
                        if not SAFE_NAME.match(str(profile_name)):
                            raise ValueError("Invalid profile name")
                        profile_dir = PROFILES / str(profile_name)
                        profile_dir.mkdir(parents=True, exist_ok=True)
                        if s["record"]["video"]:
                            opts["record_video_dir"] = str(self.dir / "video")
                        context = await pw.chromium.launch_persistent_context(
                            str(profile_dir), headless=self.headless, **opts)
                    else:
                        browser = await getattr(pw, s["browser"]).launch(headless=self.headless)
                        if s["session"]:
                            if not SAFE_NAME.match(s["session"]):
                                raise ValueError("Invalid session name")
                            sess_file = SESSIONS / f"{s['session']}.json"
                            if sess_file.exists():
                                opts["storage_state"] = str(sess_file)
                        if s["record"]["video"]:
                            opts["record_video_dir"] = str(self.dir / "video")
                        context = await browser.new_context(**opts)
                    if not attached:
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

                    if attached:
                        pages = [p for p in context.pages if p.url not in ("", "about:blank")]
                        self.page = pages[0] if pages else (context.pages[0] if context.pages else await context.new_page())
                        self.page.set_default_timeout(s["timeout_ms"])
                    else:
                        self.page = context.pages[0] if context.pages else await context.new_page()
                    if s["browser"] == "chromium":
                        await self.start_screencast()
                    try:
                        await asyncio.wait_for(Executor(self).run_steps(self.config["steps"]),
                                               s["max_run_seconds"])
                        final = "success"
                    finally:
                        if s["record"]["trace"] and not attached:
                            await context.tracing.stop(path=str(self.dir / "trace.zip"))
                        if sess_file and s["save_session"]:
                            await context.storage_state(path=str(sess_file))
                        if not attached:  # never close the user's own browser/context
                            await context.close()
                            if browser is not None:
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
