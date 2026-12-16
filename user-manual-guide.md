# Playwright Studio — User Manual (Example-Based Guide)

> **Who this is for:** you have Playwright Studio running locally (`start.bat` → `http://127.0.0.1:8000`)
> and you want to automate **any website** — worked through Facebook first, then the same method for
> any other site. Every feature is shown with a copy-paste JSON example.
>
> Companion file: `paywrite-guide.md` (the builder's guide). This manual is the *user's* guide.

---

## 0. Before you start — read this first

1. **Legal / safety:** Only automate sites and accounts you are allowed to use. Facebook's Terms restrict
   automated collection. Use this tool on **your own account / your own Page**, take only data you have a
   right to, keep requests slow and small, and check the site's `robots.txt` / official API first.
   Never scrape other people's private data.
2. **Never put passwords in workflow JSON.** Login is done by *you*, by hand, in the live screen
   (`human_pause` step, §5.1), then saved as a session file. The password never touches disk in the workflow.
3. **Selectors break.** Sites change their HTML often (Facebook changes constantly). Expect to fix a
   selector every few weeks. This manual teaches you *how to find and fix* selectors (§6, §9), not just copy them.
4. Facebook example selectors marked **"verify"** are starting points — confirm them on your own
   logged-in session with the method in §6 before trusting a long run.

---

## 1. The 2-minute mental model

A **workflow** is one JSON file with three parts:

```json
{
  "settings":  { },          // HOW to run: browser, viewport, session, speed limits…
  "variables": { },          // reusable values you can plug into steps with {{name}}
  "steps":     [ ]           // WHAT to do, in order, top to bottom
}
```

Think of a run as a robot following a recipe:

```
goto page → wait until ready → (maybe click / fill / scroll) → pull data out → save CSV/XLSX/JSON
```

Everything in this manual is just different recipes built from the same 19 step types (§4).

**The three files you will touch daily:**

| File | What it is |
|---|---|
| `data/workflows/<name>.json` | Your saved workflows (editable in the UI *and* by hand in VS Code) |
| `data/runs/<run-id>/` | Output of each run: `results.json`, `*.csv`, `*.xlsx`, screenshots, `run.json` log |
| `data/sessions/<name>.json` | Saved login cookies (created by the login workflow, §5.1 — **never share or commit**) |

---

## 2. Starting the app and the UI tour

**Start:** double-click `start.bat` (first time it creates the venv + downloads Chromium; after that it
just launches the server and opens `http://127.0.0.1:8000`).

**UI areas:**

| Area | What you do there |
|---|---|
| Left sidebar → Workflows | Click a name to load it into the editor; **+ New workflow** starts blank |
| Left sidebar → Recent runs | Click any past run to see its log, files and result preview again |
| Middle → name box + Save / Delete | Name the workflow (letters, numbers, `-`, `_`, spaces — Bangla names work), Save writes the JSON file |
| Middle → step-type dropdown + **+ Add step** | Inserts a ready-made template step into your JSON (then you edit the values) |
| Middle → **Format** | Pretty-prints the JSON |
| Middle → Headless checkbox + **▶ Run** | Headless = no physical browser window (live screen still works). Untick it to *watch* a real Chromium window open — best while building/debugging |
| Right → Pause / Resume / Stop | Pause freezes between steps; Resume continues; Stop cancels |
| Right → live canvas | The site as the robot sees it. While **Paused** or **waiting_human** you can click/scroll/type in it (§7) |
| Right → Steps / Files / Result preview | Live step-by-step log, download links for outputs, first 50 rows as a table |

> **Pro tip:** build every new workflow **headed, step by tiny step** (§6 recipe), and only switch
> Headless back on once it runs cleanly twice in a row.

---

## 3. Configuration — `settings` (configure it perfectly)

Put these in the `settings` object. Anything missing falls back to the default shown.

```json
"settings": {
  "browser": "chromium",
  "viewport": { "width": 1366, "height": 768 },
  "locale": "en-US",
  "timezone": "Asia/Dhaka",
  "timeout_ms": 45000,
  "max_run_seconds": 900,
  "block_resources": [],
  "proxy": null,
  "session": "facebook",
  "save_session": true,
  "record": { "video": false, "trace": false }
}
```

| Setting | Default | When to change it | Example values |
|---|---|---|---|
| `browser` | `chromium` | Live screen + remote control work **only on Chromium** (CDP). Use Firefox/WebKit only for compatibility testing | `"chromium"` |
| `viewport.width/height` | `1280×720` | **Bigger = more desktop-like layout.** Facebook/search results need width. Too small → hidden menus, different DOM. Too big → slower screenshots | `1366×768`, `1920×1080` |
| `locale` | `en-US` | Controls the browser's language/region. **Important:** role/text selectors (§4.2) match the *visible UI language* — `en-US` keeps Facebook buttons labelled "Log in", "Search Facebook"predictably. If your account UI is Bangla, either set `"bn-BD"` **and** use Bangla selector text, or keep `en-US` (recommended for automation) | `"en-US"`, `"bn-BD"` |
| `timezone` | `Asia/Dhaka` | Dates/times on pages (post timestamps) render in this zone | `"Asia/Dhaka"`, `"UTC"` |
| `timeout_ms` | `30000` | How long a step waits for an element before failing. Slow sites / slow connections → raise to `45000`–`60000` | `45000` |
| `max_run_seconds` | `600` | Hard stop for the whole run ("timeout" status). Long scroll/extract jobs → raise | `900`, `1800` |
| `block_resources` | `[]` | Block heavy resources to speed up + save RAM, e.g. `["image","font","media"]`. **Caution:** blocking images can change layouts/scroll height — test before trusting results | `["image","font"]` |
| `proxy` | `null` | Route via a proxy (country-specific sites, corporate network). Format below | see §3.1 |
| `session` | `null` | **Name of a saved login** in `data/sessions/`. Set it → run starts already logged in | `"facebook"`, `"myshop"` |
| `save_session` | `false` | `true` → after the run, current login cookies are written back to `data/sessions/<session>.json`. Only useful together with `session` | `true` (login workflow), `false` (normal runs) |
| `profile` | `null` | **Persistent real-browser profile** (§13): a named Chromium profile in `data/profiles/<name>/` whose cookies/history accumulate like your own Chrome. Log in by hand once (headed), later runs start logged in. Chromium only, one run at a time per profile | `"facebook"`, `"myshop"` |
| `record.video` | `false` | Saves a `.webm` video of the run into the run folder (big files — debugging only) | `true` |
| `record.trace` | `false` | Saves `trace.zip` (open in Playwright Trace Viewer for frame-by-frame debugging) | `true` |

### 3.1 Proxy example

```json
"proxy": { "server": "http://127.0.0.1:8080", "username": "user", "password": "pass" }
```

(Omit `username`/`password` if your proxy needs none.)

### 3.2 Server-level config (`.env`)

Copy `.env.example` → `.env` once. Restart the server after editing.

```env
HOST=127.0.0.1            # keep 127.0.0.1 — never expose this tool on a LAN/internet as-is
PORT=8000                 # if 8000 is busy (Laragon Apache etc.), use 8010
MAX_PARALLEL_BROWSERS=2   # 2+ simultaneous runs. Keep 1 on a 4 GB PC
ALLOW_PRIVATE_URLS=1      # 1 = allow localhost/private targets (local dev sites). Set 0 before any online hosting
```

---

## 4. The building blocks

### 4.1 Variables — write once, reuse everywhere

Define values under `"variables"`, then reference them as `{{name}}` (dotted paths like `{{item.title}}` work too):

```json
"variables": { "keyword": "playwright tutorial", "pages": 3 }
```

```json
{ "type": "goto", "url": "https://www.facebook.com/search/top?q={{keyword}}" }
```

Variables are substituted in: `goto.url`, `fill.value`, `type.value`, `select.value`, `set_var.value`.
Change the search word in **one place** (`variables`) and every step using it updates. This is how you
avoid editing ten steps for every new keyword.

### 4.2 Selectors — telling the robot *which element*

Every click/fill/extract step needs a **selector**. Format:

```json
{ "by": "css",         "value": ".quote" }
{ "by": "xpath",       "value": "//h1" }
{ "by": "text",        "value": "Log in" }
{ "by": "role",        "role": "button", "name": "Submit" }
{ "by": "label",       "value": "Email" }
{ "by": "placeholder", "value": "Search" }
{ "by": "testid",      "value": "login-btn" }
```

**Priority — most stable first (use in this order):**

1. `role` — semantic role + visible name. Survives CSS redesigns. **Best for buttons/links/inputs.**
2. `label` — the form label text ("Email", "Password").
3. `testid` — `data-testid="…"` added by developers for tests. Very stable when present.
4. `text` — visible text ("Log in", "See more"). Breaks when the text/language changes.
5. `css` — class/ID syntax (`.title`, `#email`, `a[href*="/posts/"]`). Fast but classes get renamed often (Facebook!).
6. `xpath` — last resort for weird structures. Powerful, fragile.

**Fallback lists (strongly recommended for real sites):** give an *array* of selectors — the robot
tries them in order and uses the first that exists:

```json
"selector": [
  { "by": "role", "role": "button", "name": "Log in" },
  { "by": "text", "value": "Log in" },
  { "by": "css",  "value": "button[name='login']" }
]
```

> Rule of thumb: **role/text first, CSS as backup** — the opposite of what most tutorials do,
> and the reason these workflows survive redesigns.

### 4.3 Step reference (all 19 types, each with a mini-example)

Optional on **every** step: `"retries": 2` (retry a failing step) and `"continue_on_error": true`
(log the failure, screenshot it, keep going instead of aborting the run).

| Step | Example JSON | Notes |
|---|---|---|
| `goto` | `{ "type": "goto", "url": "https://example.com", "wait_until": "domcontentloaded" }` | `wait_until`: `domcontentloaded` (default, fast) or `networkidle` (slow, waits for all requests — use sparingly) |
| `click` | `{ "type": "click", "selector": { "by": "role", "role": "button", "name": "See more" } }` | Auto-waits for the element to be clickable |
| `dblclick` / `hover` / `check` | `{ "type": "dblclick", "selector": … }` | `check` ticks a checkbox/radio |
| `fill` | `{ "type": "fill", "selector": { "by": "label", "value": "Email" }, "value": "you@example.com" }` | Clears then sets the value instantly. **Never store real passwords** (§0) |
| `type` | `{ "type": "type", "selector": { "by": "placeholder", "value": "Search" }, "value": "dhaka food", "delay": 60 }` | Types character-by-character (triggers autocomplete/search suggestions). `delay` = ms between keys |
| `select` | `{ "type": "select", "selector": { "by": "css", "value": "select[name=country]" }, "value": "BD" }` | For `<select>` dropdowns; value = option value or label |
| `press` | `{ "type": "press", "key": "Enter" }` | Keys: `Enter`, `Escape`, `Tab`, `ArrowDown`… use after `type` to submit a search |
| `scroll` | `{ "type": "scroll", "to": "bottom" }` or `{ "type": "scroll", "y": 900 }` | `y` = pixels via mouse wheel. Infinite-scroll feeds: loop `scroll` + `wait_ms` (§5.5) |
| `wait_for` | `{ "type": "wait_for", "selector": { "by": "css", "value": ".quote" }, "state": "visible" }` | **The most important step.** Wait for real content instead of fixed sleeps. `state`: `visible` (default) / `attached` / `hidden` |
| `wait_ms` | `{ "type": "wait_ms", "ms": 1500 }` | Fixed sleep. Use only when nothing else can be waited for (animations, lazy-load pauses) |
| `screenshot` | `{ "type": "screenshot", "name": "after-login", "full_page": true }` | Saves PNG into the run folder. On any step failure an error screenshot is auto-saved anyway |
| `extract_text` | `{ "type": "extract_text", "selector": { "by": "css", "value": "h1" }, "save_as": "title" }` | Pulls one element's visible text into a variable + `results.json` |
| `extract_list` | see §5.4 | Pulls repeating items (posts, products, quotes) into rows |
| `set_var` | `{ "type": "set_var", "name": "url2", "value": "{{base}}/page2" }` | Build/reassign a variable mid-run |
| `loop` | see §5.6 | Repeat `steps[]` over a list (`"over"`) or N times (`"times"`); inside, use `{{item}}` and `{{index}}` |
| `if` | see §5.3 | Run `then[]` or `else[]` depending on whether a selector exists (cookie popups!) |
| `human_pause` | `{ "type": "human_pause", "reason": "Login / solve CAPTCHA, then press Resume" }` | Hands control to **you** in the live screen (§5.1) |
| `export` | `{ "type": "export", "from": "quotes", "format": "csv", "name": "quotes" }` | Writes `csv` / `json` / `xlsx` from a variable. CSV is `utf-8-sig` so **Bangla opens correctly in Excel** |

**`extract_list` anatomy** (the workhorse):

```json
{ "type": "extract_list",
  "container": { "by": "css", "value": ".quote" },
  "fields": {
    "text":   { "value": ".text" },
    "author": { "value": ".author" },
    "link":   { "value": "a", "attr": "href" }
  },
  "save_as": "quotes",
  "limit": 20 }
```

- `container` — selector matching **each repeated item** (one `.quote` card, one post, one product row).
- `fields.<name>.value` — a **CSS selector relative to the container** (e.g. inside a post card, `.text` finds that card's text). Note: fields are CSS-only in this version.
- `fields.<name>.attr` — what to take: `"text"` (default), `"html"`, or any attribute like `"href"`, `"src"`, `"data-testid"`. Omit `value` to use the container element itself.
- `limit` — cap the rows (always set one on infinite feeds, otherwise you extract thousands).

---

## 5. Worked example — Facebook, end to end

> **Reality check first:** Facebook is one of the hardest possible targets — login-walled, JS-heavy,
> class names like `x1n2onr6` that rotate weekly, anti-bot checkpoints, infinite scroll.
> That's exactly why it's a good teacher: if your method works here, it works anywhere.
> Everything below runs on **your own account**. Expect to adjust selectors per §6 when Facebook ships a redesign.

Recommended settings for all Facebook examples (put in `settings`):

```json
"settings": {
  "browser": "chromium",
  "viewport": { "width": 1366, "height": 768 },
  "locale": "en-US",
  "timezone": "Asia/Dhaka",
  "timeout_ms": 45000,
  "max_run_seconds": 900
}
```

### 5.1 Step 1 — Log in once, save the session (do this first, always)

You log in **by hand** in the live screen; the robot remembers the cookies so later runs skip login.

**Workflow `facebook-login-save`** (also saved for you in `data/workflows/facebook-login-save.json`):

```json
{
  "settings": {
    "browser": "chromium",
    "viewport": { "width": 1366, "height": 768 },
    "locale": "en-US",
    "timezone": "Asia/Dhaka",
    "timeout_ms": 45000,
    "max_run_seconds": 900,
    "session": "facebook",
    "save_session": true
  },
  "variables": {},
  "steps": [
    { "type": "goto", "url": "https://www.facebook.com/login" },
    { "type": "human_pause", "reason": "Log in with YOUR account, finish any checkpoint/2FA, then press Resume" },
    { "type": "wait_for", "selector": { "by": "role", "role": "link", "name": "Facebook" }, "state": "visible", "retries": 1 },
    { "type": "screenshot", "name": "logged-in" }
  ]
}
```

**How to run it:**

1. Load `facebook-login-save`, name box should say `facebook-login-save`, **untick Headless** the first time (so you see the real window; live canvas also works headless).
2. **▶ Run.** The robot opens the login page and stops: status becomes `waiting_human`, hint bar tells you to act.
3. In the live canvas (or the real window): click *Email or phone number*, type your credentials, solve CAPTCHA / 2FA checkpoint if shown, click *Log in*.
4. Press **⏵ Resume**. The robot waits for the feed to appear, screenshots proof, ends.
5. `save_session: true` wrote your cookies to `data/sessions/facebook.json`. **Never share this file** — it *is* your login.

> **Why not `fill` steps for email/password?** Plain-text passwords in JSON are a security incident waiting
> to happen, and Facebook often forces a checkpoint after scripted logins anyway. Manual login + saved
> session is both safer and more reliable. Re-run this login workflow only when the session expires
> (symptom in §9).

### 5.2 Step 2 — Reuse the session on every later run

Any normal workflow just declares the session. **No login steps at all:**

```json
"settings": { "…": "…", "session": "facebook", "save_session": false }
```

The robot starts already logged in as you. `save_session` stays `false` so a normal run never
overwrites your good login file with a half-loaded state.

### 5.3 Step 3 — Dismiss popups/cookie banners with `if`

Facebook (and most sites) throw "Allow cookies / notification" dialogs. Handle them conditionally —
if the dialog is absent, nothing happens:

```json
{ "type": "if",
  "selector": { "by": "role", "role": "button", "name": "Allow all cookies" },
  "then": [ { "type": "click", "selector": { "by": "role", "role": "button", "name": "Allow all cookies" } } ],
  "else": [] }
```

Put this right after `goto` + `wait_for` on any site with banners. `if` only checks *existence* — perfect for popups.

### 5.4 Step 4 — Extract your profile name / page title (`extract_text`)

The smallest useful Facebook workflow — proves the session works before you attempt anything bigger.
(Saved for you as `data/workflows/facebook-my-profile.json`.)

```json
{
  "settings": {
    "browser": "chromium",
    "viewport": { "width": 1366, "height": 768 },
    "locale": "en-US", "timezone": "Asia/Dhaka",
    "timeout_ms": 45000, "max_run_seconds": 600,
    "session": "facebook", "save_session": false
  },
  "variables": {},
  "steps": [
    { "type": "goto", "url": "https://www.facebook.com/me" },
    { "type": "wait_for",
      "selector": [
        { "by": "role", "role": "heading", "name": "Your Name" },
        { "by": "css", "value": "h1" }
      ] },
    { "type": "extract_text",
      "selector": [ { "by": "role", "role": "heading" }, { "by": "css", "value": "h1" } ],
      "save_as": "profile_name" }
  ]
}
```

Run it → Result preview shows your name; `results.json` contains `{"profile_name": "…"}`.
If the heading selector fails, the `h1` CSS fallback catches it — and §9 tells you how to fix it properly.

### 5.5 Step 5 — Extract posts from a public Page (`extract_list` + scroll)

Facebook posts are `<div role="article">` blocks. Fields are CSS *inside* each post.
**Verify the field selectors on your account first (§6)** — treat this as a template, not gospel:

```json
{
  "settings": {
    "browser": "chromium",
    "viewport": { "width": 1366, "height": 768 },
    "locale": "en-US", "timezone": "Asia/Dhaka",
    "timeout_ms": 45000, "max_run_seconds": 900,
    "session": "facebook", "save_session": false
  },
  "variables": { "page_url": "https://www.facebook.com/<your-page-or-profile>" },
  "steps": [
    { "type": "goto", "url": "{{page_url}}" },
    { "type": "wait_for", "selector": { "by": "role", "role": "article" } },
    { "type": "scroll", "to": "bottom" },
    { "type": "wait_ms", "ms": 2000 },
    { "type": "extract_list",
      "container": { "by": "role", "role": "article" },
      "fields": {
        "text":  { "value": "div[dir='auto']" },
        "link":  { "value": "a[href*='/posts/']", "attr": "href" },
        "time":  { "value": "abbr", "attr": "title" }
      },
      "save_as": "posts",
      "limit": 20 },
    { "type": "export", "from": "posts", "format": "csv", "name": "fb-posts" },
    { "type": "export", "from": "posts", "format": "xlsx", "name": "fb-posts" }
  ]
}
```

Reading it step by step:

1. `goto {{page_url}}` — change the URL in `variables` only.
2. `wait_for role=article` — wait until real posts exist (no fixed sleep guessing).
3. `scroll to bottom` + `wait_ms 2000` — Facebook lazy-loads older posts as you scroll; give it a moment.
4. `extract_list` — `container` = every post card. Each field is CSS **relative to that card**:
   `div[dir='auto']` = the post body text divs; `a[href*='/posts/']` = the permalink (take its `href`);
   `abbr[title]` = the human-readable timestamp tooltip. `limit: 20` keeps the run polite and bounded.
5. `export` ×2 — same data as CSV (Excel-safe Bangla) and XLSX.

> **If `text` comes back empty:** posts with only a photo/link have no body div. That's fine — the row
> still has `link`/`time`. If *every* row is empty, your field CSS is wrong (§6/§9): re-inspect one post
> in DevTools and adjust. If `link` is empty, try `"value": "a[href*='permalink']"` or `"a[href*='/watch']"` variants per post type.

### 5.6 Step 6 — Infinite-scroll loop (load more, then extract once)

Feeds load ~5–10 posts per scroll. Loop the scroll, *then* extract everything on the page at the end:

```json
{ "type": "loop", "times": 4, "steps": [
  { "type": "scroll", "to": "bottom" },
  { "type": "wait_ms", "ms": 2500 }
] }
```

Insert this **before** `extract_list` (replace the single scroll in §5.5). `times: 4` ≈ 20–40 posts.
Keep polite: 2–3 s pauses, `limit` set, `max_run_seconds` generous. Hammering = checkpoints.

### 5.7 Step 7 — Search Facebook (`type` + `press` + extract)

```json
"steps": [
  { "type": "goto", "url": "https://www.facebook.com" },
  { "type": "wait_for", "selector": { "by": "role", "role": "searchbox", "name": "Search Facebook" } },
  { "type": "type",
    "selector": [
      { "by": "role", "role": "searchbox", "name": "Search Facebook" },
      { "by": "placeholder", "value": "Search Facebook" }
    ],
    "value": "{{keyword}}", "delay": 80 },
  { "type": "press", "key": "Enter" },
  { "type": "wait_for", "selector": { "by": "role", "article" } },
  { "type": "extract_list", "container": { "by": "role", "role": "article" },
    "fields": { "text": { "value": "div[dir='auto']" } },
    "save_as": "results", "limit": 10 },
  { "type": "export", "from": "results", "format": "csv", "name": "fb-search" }
]
```

Why `type` not `fill`? Typing like a human triggers Facebook's suggestion dropdown logic; `fill` can be
ignored by predictive-search UIs. `press Enter` submits.

### 5.8 Step 8 — Clicking things (Like / See more / Follow) — carefully

```json
{ "type": "click",
  "selector": [
    { "by": "role", "role": "button", "name": "See more" },
    { "by": "text", "value": "See more" }
  ],
  "retries": 1, "continue_on_error": true }
```

Use `continue_on_error` on cosmetic clicks (a missing "See more" shouldn't kill a harvest run).
**Do not automate mass liking/following/messaging** — it's spam under Facebook's terms and gets
accounts restricted. Click automation is for navigation (expanding your *own* Page's content, opening
your own post's permalink, paging through results), not engagement farming.

### 5.9 Complete Facebook file (copy-paste starter)

Save as `data/workflows/facebook-posts.json`, change `page_url`, run §5.1 login first, then run this:

```json
{
  "settings": {
    "browser": "chromium",
    "viewport": { "width": 1366, "height": 768 },
    "locale": "en-US",
    "timezone": "Asia/Dhaka",
    "timeout_ms": 45000,
    "max_run_seconds": 900,
    "session": "facebook",
    "save_session": false
  },
  "variables": { "page_url": "https://www.facebook.com/<your-page>" },
  "steps": [
    { "type": "goto", "url": "{{page_url}}" },
    { "type": "if",
      "selector": { "by": "role", "role": "button", "name": "Allow all cookies" },
      "then": [ { "type": "click", "selector": { "by": "role", "role": "button", "name": "Allow all cookies" } } ],
      "else": [] },
    { "type": "wait_for", "selector": { "by": "role", "role": "article" } },
    { "type": "loop", "times": 3, "steps": [
      { "type": "scroll", "to": "bottom" },
      { "type": "wait_ms", "ms": 2500 }
    ] },
    { "type": "extract_list",
      "container": { "by": "role", "role": "article" },
      "fields": {
        "text": { "value": "div[dir='auto']" },
        "link": { "value": "a[href*='/posts/']", "attr": "href" },
        "time": { "value": "abbr", "attr": "title" }
      },
      "save_as": "posts",
      "limit": 20 },
    { "type": "export", "from": "posts", "format": "csv", "name": "fb-posts" },
    { "type": "export", "from": "posts", "format": "xlsx", "name": "fb-posts" }
  ]
}
```

### 5.10 Facebook gotchas checklist

| Gotcha | What you'll see | Fix |
|---|---|---|
| Session expired | Login page appears instead of feed; `wait_for` times out | Re-run `facebook-login-save` (§5.1) |
| Checkpoint / "confirm it's you" | Run stops making progress; screenshot shows checkpoint | Add `human_pause` after `goto`; solve by hand in live screen, Resume |
| UI language mismatch | `role name: "Log in"` never matches | Keep `locale: "en-US"` (§3) or use selectors in your account's actual UI language |
| Rotated CSS classes | `css` selectors suddenly match nothing | Switch to `role`/`text`/attribute selectors (§4.2); re-inspect (§6) |
| Virtualised feed | Only ~10 posts in DOM at once; older ones vanish | Extract *per scroll batch* if you need deep history, or accept the visible window + `limit` |
| Popup overlays (notifications permission, cookies) | Click fails / element "not visible" |-dismiss with `if` step (§5.3) before interacting |
| Headless detection | Blank feed / extra checkpoints headless | Run headed (untick Headless) for Facebook; keep live screen either way |

---

## 6. The universal recipe — any website, in 7 steps

Use this for **every** new site (a shop, a news site, an ERP, a government portal…). Facebook §5 is just this recipe applied.

### Step A — Recon (5 minutes, headed, by hand)

1. Open the site in your normal browser. Note: does it need login? Search? Pagination or infinite scroll? Popups?
2. Check `robots.txt` and whether an official API/RSS exists — prefer those when available.
3. In Playwright Studio: untick **Headless**, create a new workflow (name it after the site, e.g. `daraz-search`), skeleton only:

```json
{ "settings": { "browser": "chromium", "viewport": { "width": 1366, "height": 768 }, "locale": "en-US", "timezone": "Asia/Dhaka" },
  "variables": {},
  "steps": [ { "type": "goto", "url": "https://example-shop.com" } ] }
```

Run it. Watch the real window + live canvas. If the wrong page/redirect appears, fix the URL now — cheapest moment to fix anything.

### Step B — If login is required: login workflow first

Copy §5.1's pattern with that site's URL and a session name (`"session": "daraz"`, `save_session: true`),
`human_pause` after `goto`, then `wait_for` something that only exists when logged in, then `screenshot`.
Run once, log in by hand, Resume. From then on every workflow for that site just sets `"session": "daraz"`.

### Step C — Find selectors with DevTools (the core skill)

1. Open the target page in Chrome/Edge headed. Press **F12** → **Elements**.
2. Click the picker icon (top-left of DevTools), then click the element you care about (the search box, a product card, a price).
3. Read the highlighted element and decide the *most stable* identifier, in priority order (§4.2):
   - Has visible text / is a button/link/input? → `role` (+ name) or `text`.
   - Form field with a label? → `label`.
   - Has `data-testid="…"`? → `testid`.
   - Only a class/ID? → `css` — pick the **semantic part** (`.product-title`, `[data-id]`, `a[href*="/item/"]`), never auto-generated junk (`.x1n2onr6`, `:nth-child(3)`).
4. Verify uniqueness: in DevTools **Console**, run `document.querySelectorAll('<your-css>').length` — want `1` for a single target, or exactly the row count for a list container.
5. Translate DevTools findings into selector JSON. DevTools "Copy selector" gives you CSS/XPath starting points — *rewrite* them toward role/text where possible.

**Worked mini-example (generic shop):** you inspect a product card and see
`<div class="product-card"><a class="p-title" href="/item/42">Samsung…</a><span class="price">৳25,999</span></div>`
→ container `{ "by": "css", "value": ".product-card" }`, fields `{ "title": { "value": "a.p-title" }, "price": { "value": ".price" }, "link": { "value": "a.p-title", "attr": "href" } }`.
On Facebook the same inspection shows `<div role="article">…<div dir="auto">post text…` → container `role: article`, field `div[dir='auto']`. Same skill, different site.

#### Step C-alt — Site blocks DevTools (F12 / right-click Inspect disabled)?

Some sites block the DevTools *UI* (F12 key handler, disabled context menu, anti-debugger tricks).
That does **not** block the page itself — your browser still downloaded the full HTML, and Playwright
can read the rendered DOM directly. Use these methods instead (best first):

**Method 1 — Use this project's inspector script (works even when F12 is blocked, best for JS sites):**

```bat
.venv\Scripts\python.exe inspect_page.py "https://YOUR-SITE/PAGE" --selectors "article.product_pod,.price_color,h3 a" --save
```

- Opens the page in Chromium and reads `page.content()` = DOM **after JavaScript runs** (unlike
  `view-source:`, which shows only the pre-JS server HTML — misleading on React/Vue/Next sites).
- Prints an **`aria_snapshot()`** tree, e.g. `- link "Travel":` / `- heading "…"`. Every line maps
  straight to a selector: `link "Travel"` → `{ "by": "role", "role": "link", "name": "Travel" }`.
  This is often *better* than CSS hunting because role/name selectors survive redesigns (§4.2).
- `--selectors "a,b,c"` counts matches for each candidate (the no-DevTools replacement for
  `querySelectorAll(...).length`): want `1` for a single target, N for a list container.
  Accepts CSS plus Playwright engines (`text=Log in`, `role=button[name="Submit"]`, `xpath=//h1`).
- `--save` writes `data/inspect/page.html` + `page.aria.txt` — open them in **VS Code** and Ctrl+F
  for class names / text. That replaces the Elements panel entirely.
- If the site detects headless browsers: add `--headed`, raise `--wait-ms 6000` for slow JS pages.
  If login is required, run the headed browser, handle login/checkpoint by hand in that window,
  re-run the script — or run the workflow's `human_pause` flow (§5.1) and inspect after Resume.

Verified example: on `books.toscrape.com` the script reports `20 article.product_pod`,
`20 .price_color`, `20 h3 a` and a full aria tree — identical conclusions to DevTools, zero F12.

**Method 2 — Save / view-source (no tools at all, static pages only):**
Address bar `view-source:URL`, or `Ctrl+S` → save "Webpage, Complete", open the `.html` in VS Code
and search for repeated blocks (`product-card`, `price`…). Caveat: this is the *server* HTML —
JS-rendered content (product grids built by React etc.) will be missing or just a shell `<div id="root">`.
If you see an empty shell, fall back to Method 1.

**Method 3 — Let the workflow itself test selectors (trial runs):**
Build a 2-step test workflow — `goto` → `wait_for(candidate selector)` → `screenshot` — and Run it.
Step success = selector matches (and the screenshot shows the page); `timeout` + error screenshot =
it doesn't. Iterate candidates this way; when one passes, promote it into your real workflow.
This is slow but foolproof, and works for login sites (add `human_pause` after `goto`, log in, Resume).

**Method 4 — Another browser:** blocks are usually Chrome-specific (F12/`javascript:` handling).
Firefox or Edge DevTools (`Ctrl+Shift+I`) may simply open. 30-second check before anything else.

> Honesty note: bypassing a DevTools block *to inspect a site you're allowed to automate* (your own
> store/Page, public listings) is normal debugging. Using these tricks to evade CAPTCHAs/anti-bot
> controls or scrape against a site's rules is not — solve checkpoints with `human_pause` (§5.1) instead.

### Step D — Build the skeleton, test tiny

Order of steps for almost every extraction job:

```
goto → wait_for (proof page loaded) → [optional interacts: fill/type/click/scroll] → extract → export
```

First version: **one page, `limit: 5`, no loop.** Make it succeed. Then grow it. A workflow that
extracts 5 rows reliably beats one that aims for 5,000 and dies on step 2.

### Step E — Harden it

- Add **fallback selector lists** (§4.2) to every critical selector.
- Add `"retries": 1` to clicks/fills on flaky pages; `"continue_on_error": true` only to *optional* steps.
- Replace every `wait_ms` you can with `wait_for`. Keep `wait_ms` only for lazy-load/animation pauses.
- Add the `if`-dismissal step for cookie/newsletter popups (§5.3).
- Add a `"timeout"` sanity: `max_run_seconds` comfortably above expected runtime.

### Step F — Add interactivity checkpoints where needed

Login walls, CAPTCHAs, OTPs, payment confirmations → `{ "type": "human_pause", "reason": "…" }`
right before the robot would get stuck. You solve it in the live screen and press Resume (§7).

### Step G — Save, run twice, then schedule your life around it

Save in the UI. Run **twice headless**. Same row count both times? Now it's a tool, not an experiment.
Outputs land in `data/runs/<id>/` (`results.json`, CSV/XLSX, screenshots) — download from the Files links.

---

## 7. Running & controlling (Pause / Resume / live screen)

- **▶ Run** starts a run (`queued → running → success/failed/timeout/cancelled`). `MAX_PARALLEL_BROWSERS`
  runs proceed at once; extras wait as `queued`.
- **⏸ Pause** freezes the robot *between* steps. **⏵ Resume** continues. **⏹ Stop** cancels immediately.
- **`waiting_human`** (during `human_pause`): the run is paused *for you*. Use the live canvas:
  click to focus it, then click/scroll/type/keyboard works — input goes to the robot's browser.
  Shortcuts: canvas click = mouse click at that point; wheel = scroll; keys/typing = keyboard (after clicking canvas to focus).
  **Remote input only works while Paused / waiting_human** — by design, so your clicks never fight the robot mid-step.
- **Live screen** is Chromium-only (CDP screencast). It shows the *first* page/tab of the run; popups/new tabs are a known Phase-2 limitation.
- **Headless + live screen:** both work together — you can watch a headless run in the canvas and take over during `human_pause` without any visible window.

### 7.1 Smart Scrape — you click, the machine extracts (no selectors needed)

For pages where *you* know where to click but don't want to write selectors: navigate by hand,
then let the detector find the structured data for you.

1. Workflow reaches the login/dynamic part with a `human_pause` step (or you **⏸ Pause** a running job).
2. In the live screen, click/scroll/type through the buttons yourself (remote input works while paused) until the final data page is showing. Scroll to load lazy items first.
3. Press **🔎 Scrape this page**. The detector (`server/autoscrape.py`) scans the rendered page and picks the best structured block:
   - **Tables** — header row + data rows.
   - **Repeated lists/cards** — sibling groups (≥3 items) sharing a shape; fields = text inside each item, link `href`s and image `src`s (made absolute). Truncated link text is healed from the `title` attribute when present.
   - Scoring prefers field-rich main-content groups (product cards, posts, rows) and penalises sidebar/navigation/link-only menus. Top 5 candidates are returned; if the wrong block was picked, click its **candidate chip** (`#2 list · 20 rows · …`) under the screen to re-scrape with that one.
   - The scan covers the main document **plus open shadow DOM and same-origin iframes**, and also parses embedded structured data: `JSON-LD` scripts (schema.org) and `__NEXT_DATA__` app-state JSON — sites that hide data in those (instead of list HTML) are captured too.
4. Results preview fills instantly; `scraped.csv` + `scraped.xlsx` are saved in the run folder (also in `results.json` under `scraped`). Caps: 500 rows × 20 columns per scrape.
   **Accumulation for infinite/virtualised lists:** scroll (or click Next) and press **Scrape** again — if it's the same block, new rows are merged and de-duplicated instead of overwriting, so you can harvest well beyond one viewport. Picking a different candidate chip starts a fresh dataset.
5. **⏵ Resume** continues the workflow after the pause (or **⏹ Stop** if the scrape was the whole job).

Try it now: load **`smart-scrape-demo`** workflow → Run → on the books page press **Scrape this page** → 20 books in CSV/XLSX, zero selectors written. (Verified live: product card list scored top over the sidebar category menu.)

> **Honest limits:** column names are heuristic (class names like `price_color`, duplicates like `a_href_2`, occasional button text like `Add to basket`). Smart Scrape is for *quick harvesting* of the page you're looking at. When you need exact clean columns, take the detected structure as a map and write an `extract_list` step (§5.5) — or click through once with Smart Scrape to learn what data exists, then automate that path properly.
> **Blocked pages:** if detection finds nothing, the hint now tells you *why* — login wall, bot-check/CAPTCHA page, or not-loaded-yet. Smart Scrape deliberately does **not** bypass CAPTCHAs, logins, or paywalls: solve those by hand in the live screen (that's what `human_pause` is for), then scrape the page you can legitimately see. Sites may also block *headless* automation at the door — run headed (untick Headless) for such sites; your manual navigation is then indistinguishable from normal browsing, and the capture is read-only.

---

## 8. Pattern library (copy-adapt for any site)

### 8.1 Public list site (no login) — the `example` workflow pattern

```json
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
```

Same shape for books, products, jobs, notices — only `container` and `fields` change.

### 8.2 Search + results (e-commerce / jobs / news)

`goto` → `wait_for searchbox` → `type {{keyword}}` (or `fill`) → `press Enter` (or `click` the search button)
→ `wait_for results container` → `extract_list` → `export`. Full example: §5.7.

### 8.3 Paged results ("Next" button)

No built-in pagination step — compose it: `loop times=N` containing `extract_list(append?)`…
simpler: collect per page with distinct `save_as` names and merge mentally, or click Next inside a loop and extract once at the end if the page keeps old items (usually it doesn't). Practical approach for most sites:

```json
{ "type": "loop", "times": 3, "steps": [
  { "type": "extract_list", "container": … , "save_as": "page_items", "limit": 24 },
  { "type": "click", "selector": { "by": "role", "role": "link", "name": "Next" }, "continue_on_error": true },
  { "type": "wait_for", "selector": …containers…, "state": "visible" }
] }
```

> Note: re-extracting into the same `save_as` *overwrites* — you get the last page only.
> For full multi-page harvesting today: run the loop once per page (edit a `{{page}}` variable between runs),
> or collect on infinite-scroll pages where old items stay in the DOM (§5.6).
> (A true multi-page merge step = Phase-2 roadmap, see builder's guide §6.2.)

### 8.4 Multi-step form (fill → select → check → submit)

```json
{ "type": "fill",   "selector": { "by": "label", "value": "Full name" }, "value": "{{name}}" },
{ "type": "fill",   "selector": { "by": "label", "value": "Phone" }, "value": "{{phone}}" },
{ "type": "select", "selector": { "by": "css", "value": "select[name=district]" }, "value": "Dhaka" },
{ "type": "check",  "selector": { "by": "role", "role": "checkbox", "name": "I agree" } },
{ "type": "click",  "selector": { "by": "role", "role": "button", "name": "Submit" } },
{ "type": "wait_for", "selector": { "by": "text", "value": "Thank you" } },
{ "type": "screenshot", "name": "submitted" }
```

Rule: **never auto-submit payments/orders/money actions** without a `human_pause` confirmation step
in front of the final click — you review, then Resume. Cheap insurance against expensive mistakes.

### 8.5 Loop over extracted items (visit every link on a list page)

```json
{ "type": "extract_list", "container": { "by": "css", "value": ".row a" },
  "fields": { "url": { "value": "", "attr": "href" } }, "save_as": "links", "limit": 10 },
{ "type": "loop", "over": "links", "steps": [
  { "type": "goto", "url": "{{item.url}}" },
  { "type": "extract_text", "selector": { "by": "css", "value": "h1" }, "save_as": "detail_title" },
  { "type": "screenshot", "name": "detail" }
] }
```

> Note: `{{…}}` templating applies to step *values* (`goto.url`, `fill`/`type`/`select`/`set_var` value, `selector` text), not to variable names.
> Re-extracting into the same `save_as` overwrites it each iteration — the loop keeps the **last** item's
> value in `results.json`, while the static `screenshot` name still saves a uniquely-numbered PNG per iteration.
> Keep loops small (`limit` 5–10) until trusted.

Inside `loop`, `{{item}}` is the current element (here `item.url` because fields made it an object),
`{{index}}` is 0-based position.

### 8.6 Flaky-site armour (apply to any step)

```json
{ "type": "click", "selector": […fallback list…], "retries": 2, "continue_on_error": false }
```

`retries: 2` = 3 attempts total with backoff. Reserve `continue_on_error: true` for steps whose failure
shouldn't kill the harvest (ads, "See more", optional tabs).

---

## 9. Debugging playbook — when a run fails

**First moves (always):** read the failing step line in the Steps log → open its auto-saved
`error_<n>.png` → re-run **headed** and watch. 90% of failures are one of:

| Symptom | Likely cause | Fix |
|---|---|---|
| Step fails: timeout waiting for selector | Wrong/stale selector, element below fold, login wall | Re-inspect (§6C); add `scroll`/`wait_for` before it; add fallback selectors; check you're logged in (session) |
| `wait_for` passes but extract returns empty/`null` fields | Container matched, but inner field CSS wrong (or items are virtualised away) | DevTools-inspect ONE item; fix field CSS; for feeds extract right after scroll (§5.5/5.6) |
| Run succeeds but only 1–10 rows | You only extracted the first viewport/page | Add scroll loop (§5.6) or accept + paginate (§8.3) |
| Login page instead of content | Session expired / never saved | Re-run the login workflow (§5.1); confirm `session` name matches exactly; check `data/sessions/` file exists |
| Checkpoint/CAPTCHA freeze | Site anti-bot after scripted actions | `human_pause` before that point; solve by hand; slow down (`wait_ms`, fewer scrolls, headed mode) |
| Click "not visible"/intercepted | Popup/banner overlay, element off-screen | Dismiss popup via `if` step (§5.3); `scroll` element into view area first; headed run to see what's covering it |
| Text selector never matches | UI language ≠ selector language | `locale: "en-US"` (§3) or rewrite selector text in the account's actual language |
| Whole run ends `timeout` | `max_run_seconds` too small, or a step looping forever | Raise `max_run_seconds`; check `wait_ms`/loops aren't excessive |
| CSV looks broken in Excel (Bangla mojibake) | File opened with wrong encoding | CSVs are already UTF-8-BOM (`utf-8-sig`) — open via double-click/Excel; or export `xlsx` instead |
| `queued` forever | `MAX_PARALLEL_BROWSERS` runs already active | Wait, Stop a stuck run, or raise the limit in `.env` (RAM permitting) |
| Live screen black but run works | Non-Chromium browser, or screencast tab closed | Use `browser: "chromium"`; headed mode shows real window as fallback |

**Selector repair drill (5 min):** run headed → pause (`human_pause` inserted temporarily after `goto`)
→ in the live canvas/DevTools find the element again → update JSON (prefer role/text → add old CSS as
fallback) → remove the temporary pause → run twice. Done.

**Enable extra evidence when debugging:** `"record": { "video": true, "trace": true }` in settings →
run folder gets video + `trace.zip` for frame-by-frame replay.

---

## 10. Output files — where results go

Each run creates `data/runs/<YYYYMMDD-HHMMSS-xxxx>/` containing:

| File | Contents |
|---|---|
| `results.json` | Every extracted variable (`extract_text`/`extract_list` outputs) |
| `<name>.csv` / `.json` / `.xlsx` | Your `export` steps. CSV = Excel-ready UTF-8 (Bangla-safe), XLSX = native Excel |
| `error_<n>.png` | Screenshot auto-saved when step *n* fails |
| `<name>_<n>.png` | Your explicit `screenshot` steps |
| `run.json` | Full run metadata + complete step log (the replayable record) |
| `trace.zip` / `video/` | Only if enabled in `settings.record` |

In the UI: **Files** links download them; **Result preview** tables the first list found in `results.json` (max 50 rows).

---

## 11. Safety & security checklist (non-negotiable)

- [ ] Bind stays `127.0.0.1` (`.env`). **Never** expose on LAN/internet without a password lock + HTTPS (roadmap Phase 2/4) — anyone reaching it could drive your browser.
- [ ] `data/sessions/*.json` = live login cookies. Keep private, add `data/` to `.gitignore` (already done), never share/commit/screenshot-share.
- [ ] No passwords/API keys in workflow JSON. Use sessions; if tokens are unavoidable, they belong in `.env`, not workflows.
- [ ] `ALLOW_PRIVATE_URLS=0` before any non-local hosting (SSRF protection).
- [ ] Respect site rules: `robots.txt`, rate limits, your account's terms. Slow down, cap `limit`, prefer official APIs.
- [ ] `human_pause` + your eyes in front of money/commit/delete actions (§8.4).

---

## 12. Quick-reference card (pin this)

**Workflow skeleton**

```json
{
  "settings": { "browser": "chromium", "viewport": { "width": 1366, "height": 768 },
                "locale": "en-US", "timezone": "Asia/Dhaka",
                "timeout_ms": 45000, "max_run_seconds": 900,
                "session": null, "save_session": false },
  "variables": { "keyword": "your-search-term" },
  "steps": [
    { "type": "goto", "url": "https://www.example.com" },
    { "type": "wait_for", "selector": { "by": "role", "role": "heading" } },
    { "type": "extract_list", "container": { "by": "css", "value": ".item" },
      "fields": { "title": { "value": ".title" }, "link": { "value": "a", "attr": "href" } },
      "save_as": "items", "limit": 20 },
    { "type": "export", "from": "items", "format": "csv", "name": "items" }
  ]
}
```

**Selector priority:** `role > label > testid > text > css > xpath` — always ship a fallback list.

**Golden rules**

1. Login by hand once (`human_pause`), reuse the session forever after — passwords never in JSON.
2. `wait_for` real content; `wait_ms` only when nothing else exists to wait for.
3. Test tiny (`limit: 5`, headed), harden (fallbacks, retries), *then* scale (loops, scrolls, headless).
4. Screenshot proof + read the error image before guessing.
5. Polite automation: small limits, pauses, own-account data only.

---

## 13. Example workflows shipped with this manual

| File | Run order | What it proves |
|---|---|---|
| `data/workflows/facebook-login-save.json` | **1st, once** | Manual login → saved session `facebook` (run headed first time) |
| `data/workflows/facebook-my-profile.json` | 2nd | Session reuse + `extract_text` (smoke test) |
| `data/workflows/example.json` | anytime | Public-site pattern: list extract → CSV/XLSX (from builder's guide) |

For your first real Facebook harvest, copy §5.9 into a new workflow, set `page_url` to your own
Page/profile, verify the three field selectors on that page (§6C), then run headed once before headless.

---

## 14. Why secured sites block automation — and the human way

Sites don't block "scrapers" by magic; they score signals. The ones that matter most:

| Signal the site sees | Headless fresh-context run (default) | Human-way setup (this tool) |
|---|---|---|
| `navigator.webdriver` / automation flags, `HeadlessChrome` UA | Present — instant tell | Headed mode in a real window looks like normal browsing |
| Browser fingerprint gaps (no plugins, SwiftShader WebGL, odd window size, no fonts) | Headless Chromium fingerprints differently from a desktop Chrome | Same headed browser you use normally |
| **No history**: brand-new profile, zero cookies/localStorage, first visit ever | Every run is a stranger | **`settings.profile`** persistent profile accumulates cookies/history over time like your own browser |
| IP + rate: datacenter/VPN IP, dozens of requests/sec, perfect regularity | Flagged by rate/behaviour analysis | Home connection, human pacing: `wait_ms` pauses, small `limit`s, manual navigation between pages |
| No mouse/keyboard entropy: teleports, instant fills | Behaviour scoring | You click/type in the live screen (`human_pause`); robot steps use `type` with `delay` where feel matters |
| CDP/automation artifacts in page JS | Detectable by determined anti-bot scripts | Can't be fully hidden — which is why the strategy is *be* a genuine browser, not *look* like one |

**The implemented human way — persistent profile:**

```json
"settings": { "browser": "chromium", "profile": "facebook" }
```

1. First run for that profile: **untick Headless**, workflow has `human_pause` right after `goto`.
2. Log in by hand in the real window/live screen, solve any checkpoint, **Resume** to finish.
3. Cookies etc. now live in `data/profiles/facebook/` (treat like `data/sessions/` — never share).
   Later runs with the same `"profile"` start already logged in, with browsing history intact.
   (Profile supersedes `session`/`save_session`; Chromium only; run one job per profile at a time.)

**Most reliable for verification-walled sites — attach your OWN Chrome (`cdp_url`):**

Some sites' verification (e.g. *"যাচাই সম্পন্ন করা যায়নি… অ্যাড ব্লকার বন্ধ করুন"* / "verification could not be completed") fails in **any** Playwright-launched browser — headless or headed — because the checks look for automation artefacts, not a real ad-blocker. The robust answer is not to disguise the robot, but to drive the browser you already own:

1. Close any Chrome using your profile (Chromium allows one process per profile dir), then launch Chrome with a debugging port — PowerShell:
   ```powershell
   & "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\laragon\www\playwrite-scrapper\data\chrome-profile"
   ```
   (CMD: same line without `&`.)
2. In **that** Chrome window, open the site, log in, and complete any verification **yourself** — it's your normal browser.
3. In the workflow, set `"browser": "chromium", "cdp_url": "http://127.0.0.1:9222"` (loopback only — enforced). The run attaches to your Chrome, uses your open tab (`goto` navigates it), and on cleanup leaves your browser open.
4. Navigate the final steps by hand if needed, press **🔎 Scrape this page**, then Resume/Stop as usual.
   Close that Chrome window when done — port 9222 lets local programs drive it while it's open.

Also check: `block_resources` must **not** contain `"script"` on such sites — blocking scripts breaks the site's own verification JS and produces exactly that "turn off your ad blocker" message. (Smart Scrape now warns you about both cases automatically.)

**What is deliberately NOT implemented:** fingerprint spoofing ("stealth" plugins), CAPTCHA-solving, or
credential automation. Those exist to deceive bot checks — they break constantly, risk account bans,
and usually violate site terms. If a site still blocks a headed, persistent-profile, manually-logged-in
session, respect that block: use the site's official API, or collect the data by hand and paste it in.

**Deleting run history:** each item in **Recent runs** has a **✕** button (asks to confirm, then removes
that run's folder/files). An actively running/paused run can't be deleted — **⏹ Stop** it first (server replies `409`).

---

*End of manual. Builder's reference & roadmap: `paywrite-guide.md`.*
