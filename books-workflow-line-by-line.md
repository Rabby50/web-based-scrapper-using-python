# Real Example, Line by Line — `books-to-scrape.json`

> **Target website:** `https://books.toscrape.com/catalogue/page-1.html` (a practice bookshop — 20 books per page)
> **JSON file:** `data/workflows/books-to-scrape.json` (33 lines, below — tested live in Playwright Studio, run `20261215-230333-2d3a` → **success**)
> **Output:** `books.csv` / `books.xlsx` with 20 rows: full title, price, rating, availability, link, cover image.
>
> **How to use this file:** §1 shows the *real HTML* of one book card. §2 is the complete JSON.
> §3 explains **every line** and ties it to that HTML. §4 teaches the CSS selector grammar using only
> the selectors in this file. §5 is a fill-in worksheet so you can analyze *your* website the same way.
> §7 tells you exactly what to send me so I return an exact JSON like this for your link.

---

## 1. The real HTML of one book card (fetched from the live page)

Every book on the page is one `<article class="product_pod">…</article>` block. This is the **actual
first block**, whitespace trimmed, nothing invented:

```html
<article class="product_pod">                                   <!-- ① one book card -->
  <div class="image_container">
    <a href="a-light-in-the-attic_1000/index.html">             <!-- ② cover link -->
      <img src="../media/cache/2c/da/2cdad67c44b002e7ead0cc35693c0e8b.jpg"
           alt="A Light in the Attic" class="thumbnail">       <!-- ③ cover image -->
    </a>
  </div>
  <p class="star-rating Three">                                 <!-- ④ rating: word is in the CLASS -->
    <i class="icon-star"></i><i class="icon-star"></i><i class="icon-star"></i>
    <i class="icon-star"></i><i class="icon-star"></i>
  </p>
  <h3><a href="a-light-in-the-attic_1000/index.html"
         title="A Light in the Attic">A Light in the ...</a></h3>   <!-- ⑤ title link: visible text TRUNCATED, full title in title="…" -->
  <div class="product_price">
    <p class="price_color">£51.77</p>                           <!-- ⑥ price: visible text -->
    <p class="instock availability">                            <!-- ⑦ stock: BOTH classes -->
      <i class="icon-ok"></i> In stock
    </p>
    <form><button type="submit" class="btn btn-primary">Add to basket</button></form>
  </div>
</article>
```

### Match counts on the real page (verified by fetching the HTML)

| CSS selector | Matches found | Meaning |
|---|---:|---|
| `article.product_pod` | **20** | 20 book cards on the page |
| `h3 a` | **20** | One title link per card |
| `.price_color` | **20** | One price per card |
| `.star-rating` | **20** | One rating per card |
| `p.instock.availability` | **20** | One stock note per card |
| `img` | **20** | One cover per card |

**This is the single most important habit in web automation:** before writing a workflow, count how many
elements your selector matches. In Chrome DevTools Console: `document.querySelectorAll('article.product_pod').length`
→ should print `20`. If it prints `0`, fix the selector *now*, not after a failed run.
(No DevTools on that site? Use `inspect_page.py URL --selectors "article.product_pod"` — same counts,
no F12 needed; see `user-manual-guide.md` §6 Step C-alt.)

---

## 2. The complete JSON file (the exact file that was tested)

File: `data/workflows/books-to-scrape.json`

```json
{
  "settings": {
    "browser": "chromium",
    "viewport": { "width": 1366, "height": 768 },
    "locale": "en-US",
    "timezone": "Asia/Dhaka",
    "timeout_ms": 30000,
    "max_run_seconds": 600
  },
  "variables": {
    "start_url": "https://books.toscrape.com/catalogue/page-1.html"
  },
  "steps": [
    { "type": "goto", "url": "{{start_url}}" },
    { "type": "wait_for",
      "selector": { "by": "css", "value": "article.product_pod" } },
    { "type": "screenshot", "name": "books-page1" },
    { "type": "extract_list",
      "container": { "by": "css", "value": "article.product_pod" },
      "fields": {
        "title":        { "value": "h3 a", "attr": "title" },
        "url":          { "value": "h3 a", "attr": "href" },
        "price":        { "value": ".price_color" },
        "rating":       { "value": ".star-rating", "attr": "class" },
        "availability": { "value": "p.instock.availability" },
        "image":        { "value": "img", "attr": "src" }
      },
      "save_as": "books",
      "limit": 20 },
    { "type": "export", "from": "books", "format": "csv", "name": "books" },
    { "type": "export", "from": "books", "format": "xlsx", "name": "books" }
  ]
}
```

---

## 3. Line-by-line explanation

### 3.1 Settings (lines 2–9) — *how* to run

| Line | JSON | Plain meaning | Why this value / what breaks if changed |
|---|---|---|---|
| 3 | `"browser": "chromium"` | Use Chromium (Chrome engine). Live screen + later remote control only work here | Firefox/WebKit would still extract, but no live canvas |
| 4 | `"viewport": { "width": 1366, "height": 768 }` | Fake screen size the site sees | Wider = desktop layout. Too narrow (e.g. 375px) and many sites switch to mobile HTML with different classes |
| 5 | `"locale": "en-US"` | Browser language/region | Keeps UI text predictable ("Add to basket"); also affects date/number formats |
| 6 | `"timezone": "Asia/Dhaka"` | Clock the browser reports | Timestamps on pages render in this zone |
| 7 | `"timeout_ms": 30000` | Each step waits up to 30 s for its element before failing | Slow site → raise to `45000`/`60000`. This is *per step*, not total |
| 8 | `"max_run_seconds": 600` | Whole run is killed after 10 minutes → status `timeout` | Safety net so a stuck run never hangs forever |

> No `session` here — this site needs no login. Login sites add `"session": "sitename", "save_session": …`
> (see `user-manual-guide.md` §5.1, Facebook example).

### 3.2 Variables (lines 10–12) — write once, reuse

| Line | JSON | Meaning |
|---|---|---|
| 11 | `"start_url": "https://books.toscrape.com/catalogue/page-1.html"` | The page to open. Named `start_url` (any name works) |

To scrape page 2, change **only this line** to `…/page-2.html` and re-run. The step on line 14 never changes.

### 3.3 Steps (lines 13–32) — *what* to do, in order

**Line 14 — open the page**
```json
{ "type": "goto", "url": "{{start_url}}" }
```
`{{start_url}}` is replaced with the variable's value *at run time* → robot opens
`https://books.toscrape.com/catalogue/page-1.html` and waits for the basic HTML (`domcontentloaded`).

**Lines 15–16 — wait until books actually exist**
```json
{ "type": "wait_for",
  "selector": { "by": "css", "value": "article.product_pod" } }
```
Reads as: *"wait until at least one `article.product_pod` is visible"* (① in §1).
This replaces guessing with `wait_ms` sleeps. If this line fails after 30 s (`timeout_ms`), you get an
error screenshot and the log tells you exactly which step died — almost always a wrong selector or wrong URL.

> Selector anatomy: `"by": "css"` = use CSS syntax · `"value": "article.product_pod"` = **tag** `article`
> **AND** **class** `product_pod` (dot = class). Both must match the same element: `<article class="product_pod">` ✓

**Line 17 — proof screenshot**
```json
{ "type": "screenshot", "name": "books-page1" }
```
Saves `books-page1_3.png` into the run folder (the `_3` is the step counter — automatic, unique per run).
Not needed for data, but gold during debugging: you see exactly what the robot saw.

**Lines 18–29 — the extraction step (the heart of the workflow)**

Line 19: `"container": { "by": "css", "value": "article.product_pod" }`
→ *"Repeat once per book card."* The robot finds all 20 matches of `article.product_pod` and processes
each card separately. **Every field selector below is searched INSIDE one card only** — that's why the
same selector `h3 a` returns a *different* link for every row.

Lines 20–27: `"fields": { … }` — one entry per output column:

| Line | JSON | Searches inside the card for… | Takes… | Real HTML (§1) | CSV result |
|---|---|---|---|---|---|
| 21 | `"title": { "value": "h3 a", "attr": "title" }` | an `<a>` inside an `<h3>` (⑤) | its **`title` attribute** | `title="A Light in the Attic"` | `A Light in the Attic` ✔ full title |
| 22 | `"url": { "value": "h3 a", "attr": "href" }` | same `<a>` (⑤) | its **`href` attribute** | `href="a-light-in-the-attic_1000/index.html"` | `a-light-in-the-attic_1000/index.html` |
| 23 | `"price": { "value": ".price_color" }` | any tag with class `price_color` (⑥) | **visible text** (no `attr` = text) | `£51.77` | `£51.77` |
| 24 | `"rating": { "value": ".star-rating", "attr": "class" }` | any tag with class `star-rating` (④) | its **`class` attribute** | `class="star-rating Three"` | `star-rating Three` |
| 25 | `"availability": { "value": "p.instock.availability" }` | a `<p>` with **both** classes `instock` and `availability` (⑦) | visible text, trimmed | `In stock` (icon `<i>` contributes no text) | `In stock` |
| 26 | `"image": { "value": "img", "attr": "src" }` | the `<img>` tag (③) | its **`src` attribute** | `src="../media/cache/2c/da/…jpg"` | `../media/cache/2c/da/…jpg` |

Three lessons hiding in this table — they apply to **every** website:

1. **Visible text ≠ best data (line 21).** The page *shows* `A Light in the ...` (truncated with `...`),
   but the full title hides in the `title="…"` attribute. If line 21 had no `"attr"`, your CSV would contain
   useless truncated titles. **Always inspect the element's attributes in DevTools, not just its text.**
2. **Data can hide in `class` (line 24).** The stars are just empty `<i class="icon-star">` icons — no text.
   The real rating (`Three`) is the second word of the class attribute. Map it in Excel: One→1 … Five→5.
3. **Missing field = empty cell, not a crash (for fields).** If one card has no price element, that row's
   `price` is empty and extraction continues. (The *container* failing is fatal — hence `wait_for` on line 15.)

Line 28: `"save_as": "books"` → the 20 rows are stored in a variable/list named `books`.
Line 29: `"limit": 20` → stop after 20 cards (page has exactly 20; a safety cap on endless feeds).

**Lines 30–31 — save files**
```json
{ "type": "export", "from": "books", "format": "csv", "name": "books" },
{ "type": "export", "from": "books", "format": "xlsx", "name": "books" }
```
`"from": "books"` = the list from line 28 · `"format"` = `csv` (UTF-8-BOM, Bangla-safe in Excel) or `xlsx` ·
`"name"` = file name inside `data/runs/<run-id>/` → `books.csv`, `books.xlsx`.
A `results.json` with the same data is always written automatically.

### 3.4 Verified output (first rows of the real run)

```
title,url,price,rating,availability,image
A Light in the Attic,a-light-in-the-attic_1000/index.html,£51.77,star-rating Three,In stock,../media/cache/2c/da/2cdad67c44b002e7ead0cc35693c0e8b.jpg
Tipping the Velvet,tipping-the-velvet_999/index.html,£53.74,star-rating One,In stock,../media/cache/26/0c/260c6ae16bce31c8f8c95daddd9f4a1c.jpg
Soumission,soumission_998/index.html,£50.10,star-rating One,In stock,../media/cache/3e/ef/3eef99c9d9adef34639f510662022830.jpg
Sharp Objects,sharp-objects_997/index.html,£47.82,star-rating Four,In stock,../media/cache/32/51/3251cf3a3412f53f339e42cac2134093.jpg
```

Every cell traces back: `title`→line 21→`title="…"` · `price`→line 23→visible text · `rating`→line 24→`class="…"`.

**One honest limitation:** `url` and `image` are *relative* (`a-light-…`, `../media/…`) because that's
what the HTML literally contains. To absolutize in Excel, add a helper column:
`= "https://books.toscrape.com/catalogue/" & B2` for links, and
`= "https://books.toscrape.com" & F2` won't work for `../` — use
`="https://books.toscrape.com/media/cache/"&MID(F2,FIND("/cache/",F2)+1,99)` for images,
or simply open links from within the site. (A built-in "make absolute" option is a future upgrade.)

---

## 4. CSS selector grammar — only the 5 patterns in this file

Think of a CSS selector as a **description filter**. Each part narrows which elements match:

| Pattern | Example in this file | Means | Matches on a typical page |
|---|---|---|---|
| `tag` | `img` (line 26) | tag name only | every `<img>` |
| `.class` | `.price_color` (line 23) | **dot** = has this class (any tag) | elements whose `class="…price_color…"` |
| `tag.class` | `article.product_pod` (line 19) | tag **AND** class together | `<article>` elements that also have class `product_pod` |
| `tag.class.class` | `p.instock.availability` (line 25) | tag + **both** classes | `<p class="instock availability">` — order in HTML doesn't matter |
| `ancestor descendant` (space) | `h3 a` (line 21) | an `<a>` **anywhere inside** an `<h3>` | the title link (and only that one per card) |

More patterns you'll meet on other sites (same grammar):
`#id` (element with that `id`, e.g. `#searchbox`) · `tag[attr="value"]` / `a[href*="/posts/"]`
(attribute equals / **contains** — `*=` is the workhorse for links) · `div > p` (`>` = direct child only,
stricter than space) · `li, li` (comma = OR list).

**The two searches in this engine (don't confuse them):**
- **Container selector** (line 19) searches the **whole page** → defines your rows.
- **Field selectors** (lines 21–26) search **inside one row's HTML only** → define your columns.
  That's why `img` here means "this book's cover", not "all 20 images on the page".

**`attr` cheat-sheet:** omit `attr` → visible text · `"attr": "href"` → link target · `"src"` → image/file URL ·
`"title"` → often the full un-truncated text · `"class"` → class string (ratings, states) · `"html"` → raw inner HTML.

---

## 5. Worksheet — analyze YOUR website the same way

Fill this in per site (10 minutes with F12 open). Then the JSON writes itself.

**Step 1 — Find the repeating card (→ `container`).**
View Source / F12 → Elements on a list page. Look for the block that repeats once per item
(`<article>`, `<li>`, `<div class="product-card">`…). Write down its tag + a stable class.
Verify: Console → `document.querySelectorAll('<tag.class>').length` equals the item count.

**Step 2 — Inside one card, hunt each data piece (→ `fields`).**
Click each piece (title, price, date, image…), read its tag/classes/attributes in the inspector.
For each, decide: visible **text**, or an **attribute** (`href`, `src`, `title`, `data-*`, `class`)?

**Step 3 — Fill the mapping table.**

| Output column (your name) | Tag | Class(es) | Extra (parent tag? attribute?) | CSS selector | Take text or attr? |
|---|---|---|---|---|---|
| _(e.g. title)_ | `a` | — | inside `<h3>` | `h3 a` | attr `title` |
| _(e.g. price)_ | any | `price_color` | — | `.price_color` | text |
| … | | | | | |

**Step 4 — Assemble the skeleton JSON** (copy §2, swap selectors/names):

```json
{ "type": "goto", "url": "https://YOUR-SITE/PAGE" },
{ "type": "wait_for", "selector": { "by": "css", "value": "YOUR_CONTAINER_CSS" } },
{ "type": "extract_list",
  "container": { "by": "css", "value": "YOUR_CONTAINER_CSS" },
  "fields": {
    "FIELD1": { "value": "CSS_INSIDE_CARD" },
    "FIELD2": { "value": "CSS_INSIDE_CARD", "attr": "href" }
  },
  "save_as": "items", "limit": 20 },
{ "type": "export", "from": "items", "format": "csv", "name": "items" }
```

**Step 5 — Test tiny, headed.** Set `"limit": 5`, untick Headless in the UI, Run. Check the preview table
column by column against the live page. Fix selectors *here* (cheapest), then raise the limit, add
fallbacks (`"selector": [ {role…}, {css…} ]` for `wait_for`/`click` steps), and switch Headless on.

### Worked transfer example (a generic shop card → JSON)

Suppose F12 on your shop shows:
```html
<div class="product-card">
  <a class="p-name" href="/item/42">Samsung Phone</a>
  <span class="p-price">৳25,999</span>
  <img class="p-img" src="/img/42.jpg">
  <span class="badge">Sale</span>
</div>
```
Mapping: container `div.product-card` → fields:
`title: { "value": "a.p-name" }` (text) · `url: { "value": "a.p-name", "attr": "href" }` ·
`price: { "value": ".p-price" }` · `image: { "value": "img.p-img", "attr": "src" }` ·
`badge: { "value": ".badge" }`. Same skeleton as §2 — only the strings change. That is the whole skill.

---

## 6. Try-it exercises on this file (5 minutes each)

1. **Page 2:** change line 11 to `page-2.html`, re-run → 20 new books, first row should be
   *In Her Wake* (verified against the live page). Change it back afterwards.
2. **Tiny test:** set `"limit": 5` (line 29) → exactly 5 rows. This is how you test any new site safely.
3. **The truncation trap:** delete `"attr": "title"` on line 21 → re-run → titles become `A Light in the ...`.
   Put it back. Now you *feel* why attributes matter.
4. **Rating as text:** remove `"attr": "class"` on line 24 → rating cells come back empty (the `<p>` has no
   visible text, only icon elements). Put it back.
5. **Break it on purpose:** change line 19 to `article.product` (missing `_pod`) → `wait_for` (line 16, same
   wrong selector) times out after 30 s with an error screenshot. Fix the typo → success. This is exactly
   what a site redesign does to you — and §5 Step 1 is the repair.

---

## 7. Now send me your website link

Send the target URL (and, if you know it: the page that lists the items, whether login is needed,
and which columns you want — title/price/link/image/date…). I will, for your link:

1. Fetch and inspect the real HTML + count selector matches (like §1),
2. Write the exact tested JSON file into `data/workflows/` and run it live here like `books-to-scrape`,
3. Return a line-by-line explanation file in this same format, tied to your site's real tags/classes.

Notes: public pages work best. If your site needs login, send the public URL — we'll build the
manual-login + saved-session flow (`user-manual-guide.md` §5.1) and I'll mark which logged-in
selectors you must verify in your own session. Prefer sites whose `robots.txt`/terms allow your use-case,
and only collect data you have a right to (own store/Page, public listings, your own account data).

---

*Companions: `user-manual-guide.md` (full manual incl. Facebook §5) · `paywrite-guide.md` (builder's guide) · tested file `data/workflows/books-to-scrape.json`.*
