# Updated User Manual — Verification-Blocked Sites & the Human Way (CDP)

> **This update covers one specific problem:** a secured website shows a verification failure
> while your Smart Scrape script is running, even though no ad-blocker is installed.
> It explains *why*, then gives three fixes in order — with a complete worked example (Method 3, §5).
> Main manual: `user-manual-guide.md` (§14 has the short version). Example file: `data/workflows/cdp-attach-demo.json`.

---

## 1. The symptom (exact message)

While running a workflow / Smart Scrape in the preview (live screen), the target page refuses to enter and shows:

> **যাচাই সম্পন্ন করা যায়নি। ইন্টারনেট সংযোগ দেখুন এবং অ্যাড ব্লকার বন্ধ করে আবার চেষ্টা করুন। আবার চেষ্টা করুন**
>
> *"Verification could not be completed. Check your internet connection and turn off the ad blocker, then try again. Try again"*

…and automatic Smart Scrape finds no structured data there.

**First, the key fact:** in almost all such cases there is **no ad-blocker involved at all** — not on
your PC, and not "running in realtime" anywhere. That sentence is the site's *generic* failure text.
The site's verification script ran, some checks failed, and it prints this message (`আবার চেষ্টা করুন`
= the "Try again" button). Smart Scrape now recognizes this page type (Bengali + English text) and
shows a specific hint instead of a generic error.

## 2. Why it happens — 4 real causes

| # | Cause | What the site's verification script sees |
|---|---|---|
| 1 | **Headless automation context** | `HeadlessChrome` user-agent, `navigator.webdriver = true`, missing desktop-browser features — the classic bot tells |
| 2 | **Brand-new browser profile every run** | No cookies, no history, no localStorage — a "stranger" appearing for the first time, asking for protected data |
| 3 | **Verification JS blocked by your own settings** | If `settings.block_resources` contains `"script"`, the page's scripts (including its verification) cannot run — the site then assumes an ad-blocker is interfering and shows exactly the message above. (Smart Scrape warns you explicitly if this is set.) |
| 4 | **Rate / IP reputation** | Many requests, perfectly regular timing, or a flagged IP range score badly in behaviour analysis |

Cause 3 is a 10-second fix. Causes 1+2 need the browser itself to be genuinely yours — that's Methods 2 and 3 below.

## 3. Fix order (try in this sequence)

1. **Remove `"script"` from `block_resources`** (§4) — if present.
2. **Headed + persistent profile** (§5) — real window, accumulating profile.
3. **Attach your own Chrome via CDP** (§6) — strongest; verified end-to-end. Use this directly if 1–2 still fail.

---

## 4. Method 1 — Remove the script block (10 seconds)

**Before (broken on verification sites):**
```json
"block_resources": ["script", "image"]
```
**After (correct):**
```json
"block_resources": ["image", "font"]
```
Never block `"script"` on sites that must run JavaScript to load/verify — which is most modern sites. Blocking `image`/`font`/`media` for speed is fine.

## 5. Method 2 — Headed run + persistent profile

```json
"settings": { "browser": "chromium", "profile": "mysite", "block_resources": [] }
```

1. In the UI, **untick Headless**.
2. Workflow must contain `{ "type": "human_pause", "reason": "…" }` right after `goto`.
3. Run → real Chromium window opens → log in / complete verification **by hand** → **Resume**.
4. The profile now lives in `data/profiles/mysite/` (cookies/history — never share it). Later runs with the same `"profile"` start already logged in, as an established browser. One run at a time per profile; Chromium only.

If the verification wall *still* appears in headed persistent-profile mode, go to Method 3.

## 6. Method 3 — Attach your OWN Chrome (CDP) ★ worked example

Idea: instead of Playwright launching its own browser, it attaches to **your real Chrome** that you
started yourself. The site sees your genuine browser, your profile, your window — because it *is* yours.
You complete login/verification in that window; the tool only drives the open tab and reads its data.

### 6.1 Launch your Chrome with a debugging port (once per session)

Close any Chrome using this profile first (one instance per profile dir), then in **PowerShell**:

```powershell
& "C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\laragon\www\playwrite-scrapper\data\chrome-profile"
```

(In CMD, same line without the leading `&`. If Chrome is installed elsewhere, use its full `.exe` path.)

A normal Chrome window opens (separate profile folder `data\chrome-profile` — your everyday Chrome stays untouched). In that window, open your site, log in, and complete any verification yourself.

### 6.2 The example workflow — `data/workflows/cdp-attach-demo.json`

```json
{
  "settings": {
    "browser": "chromium",
    "cdp_url": "http://127.0.0.1:9222",
    "locale": "en-US",
    "timezone": "Asia/Dhaka",
    "timeout_ms": 45000,
    "max_run_seconds": 1800,
    "block_resources": []
  },
  "variables": {
    "start_url": "https://books.toscrape.com/catalogue/page-1.html"
  },
  "steps": [
    { "type": "goto", "url": "{{start_url}}" },
    { "type": "human_pause", "reason": "In your own Chrome window: complete any verification/login, click through to the final data page, then press Scrape this page in Playwright Studio" },
    { "type": "screenshot", "name": "final-page" }
  ]
}
```

Line-by-line (the parts that matter here):

| Line part | Meaning |
|---|---|
| `"browser": "chromium"` | Required for CDP attach (enforced) |
| `"cdp_url": "http://127.0.0.1:9222"` | Attach to your Chrome from §6.1. **Loopback only** — the server rejects any non-local address. Viewport/profile/session settings are ignored in this mode (it's your window) |
| `"block_resources": []` | Nothing blocked — verification/page JS runs freely (see §4) |
| `"start_url": "https://…"` | **The only line you change:** put your secured site's page here |
| `goto {{start_url}}` | Navigates *your attached tab* to that page |
| `human_pause` | Run waits (`waiting_human`) while **you** work in your Chrome window: verification, login, clicking buttons to the final page |
| `screenshot` (after Resume) | Proof image of the final page in the run folder |

### 6.3 Run it — step by step

1. Start Playwright Studio (`start.bat` → `http://127.0.0.1:8000`).
2. Launch your Chrome per §6.1. (Leave it open on any page/tab.)
3. In Studio, open workflow **`cdp-attach-demo`**. Edit `variables.start_url` to **your** site's page (the shipped value is a test bookshop page, so you can rehearse safely first).
4. Click **▶ Run** (Headless checkbox doesn't matter in CDP mode — your real Chrome is the browser).
5. Status becomes `waiting_human`. In **your Chrome window**: finish verification/login, click through menus/buttons to the final data page. Scroll so lazy items load. (The Studio live screen mirrors the same tab if you prefer clicking there.)
6. Back in Studio, press **🔎 Scrape this page**. Detection runs on your tab → preview table fills; `scraped.csv` + `scraped.xlsx` are saved in the run folder (`data/runs/<id>/`, also `results.json` → `scraped`).
   - Pressing Scrape again after scrolling/Next **accumulates** rows (merge + de-dup) — see main manual §7.1.
   - Wrong block picked? Click another candidate chip (`#2 list · N rows · …`).
7. Press **⏵ Resume** (run finishes, screenshot saved) or **⏹ Stop** if scraping was the whole job.
8. **Close that Chrome window when done.** While port 9222 is open, local programs can drive that Chrome — don't leave it running unattended.

### 6.4 What "good" looks like (verified with the shipped example)

Using the shipped `start_url` (books test page) with a separately launched browser on port 9223:
run reached `waiting_human` → Scrape → **20 rows** (`A Light in the Attic`, `£51.77`, …) in `scraped.csv/xlsx` →
Resume → `success` — and the attached browser was **still open afterwards** (cleanup never closes your Chrome).

## 7. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Hint shows the Bengali verification warning | You're on the verification page itself — complete it **in your Chrome window** (Method 3), then Scrape again |
| Hint warns about `block_resources` + `"script"` | Remove `"script"` (§4) — this alone causes the exact ad-blocker message |
| Run fails: `cdp_url must be a loopback URL…` | Use exactly `http://127.0.0.1:9222` (or `localhost`) — remote CDP is rejected by design |
| Run fails: connection refused / timeout on attach | Chrome from §6.1 isn't running, or `--remote-debugging-port` missing, or another Chrome instance is holding the same profile dir — close it and relaunch |
| Wrong tab gets driven | The run uses your first non-blank tab; keep the target page in that tab |
| Verification still fails even in your Chrome | Complete it manually in that window until the real page loads, *then* Scrape. If the site blocks you there too, it's an account/IP-level block — respect it (official API / manual collection); no automation setting fixes that |
| Scrape finds nothing on a normal loaded page | Scroll to load items, press Scrape again; or fall back to a manual `extract_list` workflow (main manual §5.5) |

## 8. Boundary (same as main manual §14)

The tool never solves CAPTCHAs, never fabricates fingerprints, and never enters credentials for you.
The human way is literally that: **a human operates a real browser** (yours), completes every gate
the site puts in front of a human, and the tool then reads the page the human reached. That's what
survives verification checks — because nothing is being disguised.

---

*Companions: `user-manual-guide.md` §7.1 (Smart Scrape) & §14 (blocking signals, persistent profile) · example `data/workflows/cdp-attach-demo.json` · `data/workflows/smart-scrape-demo.json` (non-CDP demo).*
