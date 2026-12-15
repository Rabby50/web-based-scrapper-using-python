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
