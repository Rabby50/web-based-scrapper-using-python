"""Inspect a page WITHOUT browser DevTools.

Why: some sites block F12 / right-click Inspect. That only blocks the DevTools UI,
not the page itself. Playwright can still read the *rendered* DOM (after JavaScript
runs) via page.content(), and print an aria_snapshot() role/name tree that maps
directly to {by: role, ...} selectors. This script does that + tests candidate
selectors by counting matches.

Usage:
  .venv\\Scripts\\python.exe inspect_page.py https://example.com/page
  .venv\\Scripts\\python.exe inspect_page.py https://example.com/page --selectors "article.product_pod,.price_color,h3 a"
  .venv\\Scripts\\python.exe inspect_page.py https://example.com/page --headed --wait-ms 5000 --save

Selectors are Playwright selector strings: CSS by default, or engines like
"text=Log in", "xpath=//h1", 'role=button[name="Submit"]'.
--save writes data/inspect/page.html and data/inspect/page.aria.txt to search
in your editor (VS Code Ctrl+F for class names) — no DevTools needed.
"""
import argparse
import asyncio
from pathlib import Path

from playwright.async_api import async_playwright


async def main() -> None:
    ap = argparse.ArgumentParser(description="DOM + aria_snapshot inspector (no DevTools needed)")
    ap.add_argument("url")
    ap.add_argument("--selectors", default="", help='Comma-separated Playwright selectors to count, e.g. "article.product_pod,.price_color"')
    ap.add_argument("--wait-ms", type=int, default=3000, help="Wait after load before dumping (JS sites need time)")
    ap.add_argument("--headed", action="store_true", help="Show a real browser window (helps if headless is detected)")
    ap.add_argument("--save", action="store_true", help="Save rendered HTML + aria tree under data/inspect/")
    ap.add_argument("--aria-chars", type=int, default=3000, help="How many aria_snapshot characters to print")
    args = ap.parse_args()

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=not args.headed)
        page = await browser.new_page(viewport={"width": 1366, "height": 768})
        await page.goto(args.url, wait_until="domcontentloaded")
        await page.wait_for_timeout(args.wait_ms)

        html = await page.content()  # rendered DOM after JS — not view-source (pre-JS)
        try:
            aria = await page.locator("body").aria_snapshot()
        except Exception as e:  # very old pages / frames quirks
            aria = f"(aria_snapshot failed: {e})"

        print(f"URL: {page.url}")
        print(f"Rendered HTML length: {len(html)} chars")
        print("\n--- aria_snapshot (first %d chars) ---" % args.aria_chars)
        print(aria[: args.aria_chars] if aria else "(empty)")

        if args.selectors.strip():
            print("\n--- selector counts (locator.count()) ---")
            for sel in [s.strip() for s in args.selectors.split(",") if s.strip()]:
                try:
                    print(f"{await page.locator(sel).count():>4}  {sel}")
                except Exception as e:
                    print(f" ERR  {sel}  -> {str(e).splitlines()[0][:120]}")

        if args.save:
            out = Path("data/inspect")
            out.mkdir(parents=True, exist_ok=True)
            (out / "page.html").write_text(html, encoding="utf-8")
            (out / "page.aria.txt").write_text(aria or "", encoding="utf-8")
            print(f"\nSaved: {out / 'page.html'} , {out / 'page.aria.txt'}  (search them in VS Code)")

        await browser.close()


if __name__ == "__main__":
    asyncio.run(main())
