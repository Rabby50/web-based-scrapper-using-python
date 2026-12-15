# How to Run the Inspector — Step by Step (Windows)

> **What this does:** opens your website link in a robot browser, then prints (1) the page's real
> HTML structure, (2) a readable list of every button/link/heading, and (3) how many elements match
> selectors you give it. **No DevTools / F12 needed.** Output files land in `data\inspect\`.
> Script: `inspect_page.py` · Launcher: `inspect.bat` · Project folder: `C:\laragon\www\playwrite-scrapper`

You have **two ways**: Method A (double-click, easiest) and Method B (terminal, more control).

---

## Method A — Double-click launcher (easiest, no terminal typing)

1. Open **File Explorer** (yellow folder icon on taskbar, or press `Win + E`).
2. In the **address bar** at the top, click it, type this path, press **Enter**:
   ```
   C:\laragon\www\playwrite-scrapper
   ```
   You should see files like `start.bat`, `inspect.bat`, `inspect_page.py`, `run.py`.
   *(If `.venv` folder is missing, double-click `start.bat` once first — it creates everything — close that window with Ctrl+C or the X, then continue.)*
3. **Double-click `inspect.bat`.** A black window opens.
4. It asks `Paste your website link here, then press Enter:` — paste your link (`Ctrl+V`, right-click → Paste also works), press **Enter**.
5. It asks for optional selectors — just press **Enter** again (no selectors), or type candidates like:
   ```
   article.product_pod,.price_color,h3 a
   ```
   then press **Enter**.
6. Wait 10–30 seconds. A browser may flash open/close (normal). Output scrolls in the black window (reading it: §3 below).
7. When it says `Done. Saved files: data\inspect\page.html …` press any key to close.
8. Open the results: in the same Explorer window go into folder `data` → `inspect` → open `page.html` and `page.aria.txt` in **VS Code** (right-click → Open with) and press `Ctrl+F` to search (`product-card`, `price`, your text…).

> Links containing `&` (long URLs with `?a=1&b=2`) can confuse the `.bat` prompts — for those use Method B.

---

## Method B — Terminal (full control: headed mode, slow sites, complex selectors)

### Step 1 — Open a terminal inside the project folder (pick ONE way)

**Way 1 — Explorer address bar (simplest):**
1. Open File Explorer → address bar → type `C:\laragon\www\playwrite-scrapper` → **Enter**.
2. Click the address bar again, type `cmd` → **Enter**. A black CMD window opens *already inside the project folder*. Done.

**Way 2 — VS Code (you already have the project open):**
1. Top menu **Terminal → New Terminal** (shortcut `Ctrl + \``).
2. A terminal opens at the project folder. (Its prompt usually shows `PS C:\laragon\www\playwrite-scrapper>` — that's PowerShell; commands below work there too, with the quoting notes in §4.)

**Way 3 — Laragon terminal:** open Laragon → **Terminal** button, then type and press Enter:
```
cd C:\laragon\www\playwrite-scrapper
```

Check you're in the right folder: type `dir` (CMD) or `ls` (PowerShell) + Enter → you should see `inspect_page.py` in the list.

### Step 2 — Type the command, with YOUR link swapped in

Template (copy this whole line, replace `YOUR-LINK` with your website address):

```
.venv\Scripts\python.exe inspect_page.py "YOUR-LINK" --selectors "SELECTOR1,SELECTOR2" --save
```

**Filled example 1 (books site — works exactly as written):**
```
.venv\Scripts\python.exe inspect_page.py "https://books.toscrape.com/catalogue/page-1.html" --selectors "article.product_pod,.price_color,h3 a" --save
```

**Filled example 2 (Facebook — note `--headed` + longer wait, because FB shows a login wall headless):**
```
.venv\Scripts\python.exe inspect_page.py "https://www.facebook.com" --headed --wait-ms 6000 --save
```
A real Chromium window opens. (If a login wall/checkpoint appears, this anonymous inspect only sees the wall — for logged-in pages, first save a session via the Studio login workflow in `user-manual-guide.md` §5.1, then inspect with that session. For public pages, no login needed.)

**Press Enter once.** Wait for `Saved:` / back-to-prompt. Do not paste while it's still running.

### Step 3 — Optional flags

| Flag | Effect | Example |
|---|---|---|
| `--selectors "a,b,c"` | Count matches per selector | `--selectors "img,.price"` |
| `--save` | Write `data\inspect\page.html` + `page.aria.txt` | always add it |
| `--headed` | Show real browser window (sites that detect headless) | `--headed` |
| `--wait-ms 8000` | Wait longer for JS to build the page | `--wait-ms 8000` |
| `--aria-chars 8000` | Print more of the aria tree | `--aria-chars 8000` |

Selector strings can also use Playwright engines: `text=Log in` · `xpath=//h1` · role syntax below (§4 quoting).

---

## 3. Reading the output (what each part means)

```
URL: https://books.toscrape.com/catalogue/page-1.html      ← final page address (after redirects)
Rendered HTML length: 50180 chars                          ← page size AFTER JavaScript ran (good sign if > a few KB)
--- aria_snapshot ---
- banner:
  - link "Books to Scrape":                                ← a <link> with visible name "Books to Scrape"
  - listitem:
    - link "Travel":                                       ← menu item "Travel"
- heading "…"                                              ← a heading → selector {by:role, role:heading, name:"…"}
--- selector counts (locator.count()) ---
  20  article.product_pod                                  ← 20 matches = your repeating card/container ✔
  20  .price_color                                         ← 20 prices ✔
   0  .wrong-class                                         ← 0 = selector wrong, fix it before writing JSON ✘
Saved: data\inspect\page.html , data\inspect\page.aria.txt ✔ open these in VS Code, Ctrl+F to search
```

**How to turn findings into workflow JSON:**

- Aria line `- link "Travel":` → `{ "by": "role", "role": "link", "name": "Travel" }`
- Aria line `- heading "Shoes":` → `{ "by": "role", "role": "heading", "name": "Shoes" }`
- Count `20` on a card selector → that's your `extract_list` **container**; then open `page.html`, search the card's class, read the tags inside it for **fields** (follow `books-workflow-line-by-line.md` §5 worksheet).
- Count `1` → good for a single `wait_for`/`click` target. Count `0` → do not put it in JSON yet; try class/text variants until non-zero.

---

## 4. Quoting rules (the #1 beginner headache)

- The **URL goes in double quotes**: `"https://example.com/page?id=3"`.
- The **selector list goes in double quotes**, selectors separated by commas, **no spaces after commas needed**:
  `--selectors "article.product_pod,.price_color,h3 a"` (a space *inside* one selector like `h3 a` is fine — it's inside the quotes).
- Selector containing double quotes, e.g. `role=link[name="Travel"]`:
  - In **CMD**: `--selectors "role=link[name=\"Travel\"]"` works.
  - In **PowerShell**: use single quotes outside: `--selectors 'role=link[name="Travel"]'`.
- One selector with a comma inside an attribute value → avoid; pick a simpler selector.

---

## 5. Troubleshooting

| What you see | Cause | Fix (exact) |
|---|---|---|
| `'.venv\Scripts\python.exe' is not recognized` | Wrong folder, or venv never created | `cd C:\laragon\www\playwrite-scrapper` then double-click `start.bat` once (creates `.venv`), retry |
| `No module named playwright` / `Executable doesn't exist` | Packages/browser not installed in venv | `.venv\Scripts\python.exe -m pip install -r requirements.txt` then `.venv\Scripts\python.exe -m playwright install chromium` |
| Black window closes instantly (Method A) | Error thrown before pause, or wrong folder | Run Method B instead — error text stays visible; or check you double-clicked the `inspect.bat` inside the project folder |
| Output shows login wall / tiny HTML (<2 KB, `<div id="root">`) | Site needs login or more JS time | Add `--headed --wait-ms 8000`; for logged-in content use the saved-session flow (§2 example 2 note) |
| All counts `0` but page looks fine | Selector guessed wrong (expected!) | Open saved `page.html`, Ctrl+F the visible text/class, copy the *real* class; re-run with corrected selectors |
| `ERR ...` after a selector | Syntax/quoting error in that selector | Simplify it (drop quotes/extra spaces per §4), re-run |
| PowerShell red errors about `&` or brackets | Unquoted URL/selectors in PS | Put URL **and** selector list in quotes (§4) |
| Nothing happens for 30+ s | Slow site / big page | Wait longer (first run downloads nothing, but slow sites need `--wait-ms 8000`); check internet |

**You are done when:** the terminal prints selector counts, and `data\inspect\page.html` + `page.aria.txt` exist. Next step: build the workflow JSON from those findings (`user-manual-guide.md` §6, or send me the link + counts and I'll write the exact JSON — see `books-workflow-line-by-line.md` §7).
