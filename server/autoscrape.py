"""Smart Scrape: auto-detect structured data on the current page.

Flow it enables: the human clicks through buttons/menus in the live preview
(paused / waiting_human), reaches the final page, presses one "Scrape this
page" button, and the best structured list/table on that page is extracted to
scraped.csv / scraped.xlsx. Read-only: page.evaluate only, never mutates DOM.

Detection (injected JS, no dependencies), across the main document, open
shadow roots and same-origin iframes:
  1. Tables: thead headers (or first-row headers) + tbody rows.
  2. Repeated sibling groups: children of a parent sharing tag+class signature,
     >= 3 items. Fields = leaf elements inside each item (text, a[href], img[src]),
     kept if present in >= 40% of items. Scored by count, column coverage,
     uniqueness, text volume; nav/header/menu/footer parents penalised.
  3. JSON-LD scripts (schema.org structured data): largest group of scalar objects.
  4. Embedded app-state JSON (__NEXT_DATA__): largest array of scalar objects.
Candidates are deduped and the top 5 returned; UI/REST caller picks by index
(default 0 = best score).

Accumulation: pressing Scrape again on the SAME block (e.g. after scrolling a
virtualised/infinite list, or paging with Next) merges rows and de-duplicates,
so a human can harvest more than one viewportful. Picking a different block
(candidate chip) starts fresh. This captures only what the page legitimately
renders for the human operator — login walls/CAPTCHAs are never bypassed;
they are detected and reported (DIAG_JS) so the human solves them in the
live screen (human_pause) instead.
"""
import json

from .exporter import export_rows

MAX_ROWS = 500
MAX_COLS = 20

DETECT_JS = r"""
() => {
  const clean = s => (s || '').replace(/\s+/g, ' ').trim();
  const tokens = el => (typeof el.className === 'string')
    ? el.className.trim().split(/\s+/).filter(c => c && !c.startsWith(':')).slice(0, 2) : [];
  const nameOf = el => { const t = tokens(el); return t.length ? t.join('_') : el.tagName.toLowerCase(); };
  const BAD = /(nav|menu|header|footer|sidebar|breadcrumb|pagination|toolbar|cookie)/i;
  const isBad = el => BAD.test(el.tagName) || BAD.test(el.className || '')
    || /navigation|banner|complementary/i.test(el.getAttribute('role') || '');
  const badAncestor = el => {
    let p = el;
    for (let i = 0; i < 5 && p; i++) {
      if (['ASIDE', 'NAV', 'HEADER', 'FOOTER'].includes(p.tagName) || isBad(p)) return true;
      p = p.parentElement;
    }
    return false;
  };
  const visible = el => { const r = el.getBoundingClientRect(); return r.width > 2 && r.height > 2; };

  // Element universe: main DOM + open shadow roots + same-origin iframes.
  // (Sites that block F12/Inspect still render all of this — we read the DOM
  //  Playwright already has; cross-origin iframes are skipped by the try/catch.)
  function collectFrom(rootEl, out) {
    if (!rootEl || !rootEl.querySelectorAll) return;
    rootEl.querySelectorAll('*').forEach(el => {
      out.push(el);
      if (el.shadowRoot) collectFrom(el.shadowRoot, out);
      if (el.tagName === 'IFRAME') {
        try { if (el.contentDocument) collectFrom(el.contentDocument.body || el.contentDocument, out); }
        catch (e) { /* cross-origin: skip */ }
      }
    });
  }
  const universe = [];
  if (document.body) collectFrom(document.body, universe);

  // Largest group (>=3) of objects with >=2 scalar props anywhere in parsed JSON.
  function scalarRowsFrom(value) {
    const groups = {};
    const visit = (v, depth) => {
      if (depth > 6 || !v || typeof v !== 'object') return;
      if (Array.isArray(v)) {
        const objs = v.filter(x => x && typeof x === 'object' && !Array.isArray(x));
        if (objs.length >= 3) {
          const rows = objs.map(o => {
            const r = {};
            for (const [k, val] of Object.entries(o))
              if (['string', 'number', 'boolean'].includes(typeof val)) r[k] = String(val).slice(0, 500);
            return r;
          }).filter(r => Object.keys(r).length >= 2);
          if (rows.length >= 3) {
            const key = Object.keys(rows[0]).sort().join(',');
            if (!groups[key] || rows.length > groups[key].length) groups[key] = rows;
          }
        }
        v.forEach(x => visit(x, depth + 1));
        return;
      }
      for (const val of Object.values(v)) visit(val, depth + 1);
    };
    visit(value, 0);
    const arr = Object.values(groups).sort((a, b) => b.length - a.length);
    return arr[0] || null;
  }

  function leafFields(item) {
    const fields = {}, order = [], used = {};
    const push = (name, val) => {
      if (val === undefined || val === null || val === '') return;
      let n = name;
      if (used[n]) { used[n]++; n = name + '_' + used[n]; } else used[n] = 1;
      fields[n] = String(val).slice(0, 500); order.push(n);
    };
    const walk = el => {
      for (const child of el.children) {
        const tag = child.tagName.toLowerCase();
        if (tag === 'img') {
          push(nameOf(child) + '_src', child.src || '');
          if (child.alt) push(nameOf(child) + '_alt', child.alt);
          continue;
        }
        if (tag === 'a') {
          let t = clean(child.innerText);
          const full = child.getAttribute('title');
          if (full && (t.endsWith('...') || t.endsWith('…'))) t = full;  // truncated link text -> full title attr
          if (t) push(nameOf(child), t);
          if (child.href) push(nameOf(child) + '_href', child.href);
          const im = child.querySelector('img');
          if (im) push(nameOf(im) + '_src', im.src || '');
          continue;
        }
        if (child.children.length === 0) {
          const t = clean(child.textContent);
          if (t) push(nameOf(child), t);
        } else walk(child);
      }
    };
    walk(item);
    return { fields, order };
  }

  const candidates = [];

  // 1) Tables (incl. shadow/iframe tables via universe)
  universe.filter(el => el.tagName === 'TABLE').forEach(tbl => {
    if (isBad(tbl) || !visible(tbl)) return;
    let header = [...tbl.querySelectorAll('thead th')].map(th => clean(th.innerText)).filter(Boolean);
    let rows = [...tbl.querySelectorAll('tbody tr')];
    if (!rows.length) rows = [...tbl.rows];
    let dataRows = rows;
    if (!header.length && rows.length > 1) {
      const first = [...rows[0].cells].map(c => clean(c.innerText));
      if (first.length > 1 && first.every(Boolean)) { header = first; dataRows = rows.slice(1); }
    }
    if (dataRows.length < 2) return;
    const ncols = Math.min(MAX_COLS, Math.max(header.length, ...dataRows.map(r => r.cells.length)));
    if (ncols < 1) return;
    const cols = header.slice(0, ncols);
    while (cols.length < ncols) cols.push('col' + (cols.length + 1));
    const outRows = dataRows.filter(r => visible(r)).slice(0, MAX_ROWS).map(r => {
      const o = {};
      [...r.cells].slice(0, ncols).forEach((c, i) => o[cols[i]] = clean(c.innerText).slice(0, 500));
      return o;
    }).filter(r => Object.values(r).some(Boolean));
    if (outRows.length >= 2)
      candidates.push({ source: 'table', score: 100 + outRows.length * 2 + ncols * 3,
        columns: cols, rows: outRows, parent: 'table x' + outRows.length });
  });

  // 2) Repeated sibling groups (incl. shadow/iframe parents via universe)
  universe.forEach(parent => {
    if (!parent.children) return;
    const kids = [...parent.children].filter(visible);
    if (kids.length < 3 || isBad(parent)) return;
    const groups = {};
    kids.forEach(k => { const s = k.tagName.toLowerCase() + '|' + tokens(k).join('.'); (groups[s] = groups[s] || []).push(k); });
    Object.entries(groups).forEach(([gsig, items]) => {
      if (items.length < 3) return;
      const extracted = items.slice(0, MAX_ROWS).map(leafFields);
      const counts = {}, firstOrder = [];
      extracted.forEach(ex => ex.order.forEach(f => {
        if (!(f in counts)) { counts[f] = 0; firstOrder.push(f); }
        counts[f]++;
      }));
      const cols = firstOrder.filter(f => counts[f] >= Math.max(2, extracted.length * 0.4));
      if (!cols.length || (cols.length === 1 && items.length < 5)) return;
      const coverage = cols.reduce((a, f) => a + counts[f], 0) / (cols.length * extracted.length);
      const uniq = new Set(extracted.map(ex => ex.order.map(f => ex.fields[f]).join('|'))).size / extracted.length;
      const avgLen = extracted.reduce((a, ex) => a + ex.order.reduce((b, f) => b + (ex.fields[f] || '').length, 0), 0) / extracted.length;
      const avgFields = extracted.reduce((a, ex) => a + ex.order.length, 0) / extracted.length;
      let score = items.length * 2 + cols.length * 10 + coverage * 30 + uniq * 20
        + Math.min(avgLen, 200) / 10 + avgFields * 8;
      if (/(nav|menu|header|footer)/i.test(gsig)) score -= 80;
      if (badAncestor(parent)) score -= 150;                    // sidebar/category menus, nav lists
      if (cols.length <= 2 && avgFields <= 2.2) score -= 60;    // link-only lists are almost always navigation
      if (parent.closest('main, section')) score += 20;        // main content area beats sidebars
      const useCols = cols.slice(0, MAX_COLS);
      const rows = extracted.map(ex => {
        const o = {};
        useCols.forEach(c => o[c] = ex.fields[c] || '');
        return o;
      }).filter(r => Object.values(r).some(Boolean));
      if (rows.length >= 3)
        candidates.push({ source: 'list', score: Math.round(score), columns: useCols,
          rows, parent: nameOf(parent) + ' > ' + gsig.replace('|', '.') + ' x' + items.length });
    });
  });

  // 3) JSON-LD structured data (schema.org) embedded in the page
  document.querySelectorAll('script[type="application/ld+json"]').forEach(sc => {
    try {
      const rows = scalarRowsFrom(JSON.parse(sc.textContent));
      if (rows) candidates.push({ source: 'json-ld', score: 90 + rows.length * 2 + Object.keys(rows[0]).length * 3,
        columns: Object.keys(rows[0]).slice(0, MAX_COLS), rows: rows.slice(0, MAX_ROWS), parent: 'JSON-LD script x' + rows.length });
    } catch (e) { /* malformed JSON-LD: skip */ }
  });

  // 4) Embedded app-state JSON (Next.js __NEXT_DATA__ and similar)
  const nd = document.querySelector('script#__NEXT_DATA__');
  if (nd) {
    try {
      const rows = scalarRowsFrom(JSON.parse(nd.textContent));
      if (rows) candidates.push({ source: 'embedded-json', score: 85 + rows.length * 2 + Object.keys(rows[0]).length * 3,
        columns: Object.keys(rows[0]).slice(0, MAX_COLS), rows: rows.slice(0, MAX_ROWS), parent: '__NEXT_DATA__ x' + rows.length });
    } catch (e) { /* malformed: skip */ }
  }

  candidates.sort((a, b) => b.score - a.score);
  const seen = new Set(), out = [];
  for (const c of candidates) {
    const key = c.source + '|' + c.columns.join(',') + '|' + c.rows.length;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push(c);
    if (out.length >= 5) break;
  }
  return out;
}
""".replace("MAX_COLS", str(MAX_COLS)).replace("MAX_ROWS", str(MAX_ROWS))

# Why did detection find nothing? Distinguish login wall / bot-check page from
# a genuinely unstructured page so the operator knows the fix (log in by hand
# via human_pause, headed mode, scroll to load items) instead of guessing.
DIAG_JS = r"""
() => {
  const t = (document.body ? document.body.innerText : '').slice(0, 4000).toLowerCase();
  return {
    title: document.title,
    hasPassword: !!document.querySelector('input[type="password"]'),
    hasCaptcha: !!document.querySelector('iframe[src*="captcha"],iframe[src*="recaptcha"],iframe[src*="hcaptcha"],iframe[src*="turnstile"]')
      || /captcha|verify you are human|checking your browser|are you a robot|unusual traffic/.test(t),
    // Site verification interstitials (e.g. Bengali "যাচাই সম্পন্ন করা যায়নি…
    // অ্যাড ব্লকার বন্ধ করে আবার চেষ্টা করুন"): shown when the site's checks
    // fail in headless/automation contexts — usually NOT an actual ad-blocker.
    verifyText: /যাচাই|অ্যাড ব্লকার|ad ?blocker|verification (could not|failed)|could not be verified/.test(t),
    looksBlank: t.trim().length < 50,
  };
}
"""


async def auto_scrape(run, candidate=None):
    """Detect structured data on run.page, export best (or chosen) candidate."""
    async def fail(msg):
        await run.emit("scrape_result", error=msg, count=0, columns=[], preview=[],
                       candidates=[], files=run.files())
        return {"error": msg}

    if not run.page:
        return await fail("No live page — start a run first.")
    if run.status not in ("paused", "waiting_human"):
        return await fail("Scrape is available while Paused or waiting_human "
                          "(click through the buttons in the live screen, then press Scrape).")
    try:
        cands = await run.page.evaluate(DETECT_JS)
    except Exception as e:
        return await fail(f"Detection failed: {str(e).splitlines()[0][:200]}")
    if not cands:
        hint = ("No structured list/table detected on this page. Scroll/click so the items are loaded, "
                "then press Scrape again — or build an extract_list workflow manually.")
        try:
            d = await run.page.evaluate(DIAG_JS)
            if d.get("verifyText"):
                hint = ("এটা site-এর verification page ('যাচাই সম্পন্ন করা যায়নি… অ্যাড ব্লকার বন্ধ করুন')। "
                        "আসল ad-blocker না থাকলেও headless/automation context-এ verification fail করলে site এই generic message দেখায়। "
                        "Fix: (1) Headless untick করে headed চালান, (2) settings.profile (persistent profile) ব্যবহার করুন, "
                        "(3) সবচেয়ে নির্ভরযোগ্য: নিজের Chrome --remote-debugging-port=9222 দিয়ে খুলে "
                        "settings.cdp_url=\"http://127.0.0.1:9222\" দিন, verification tab-এ নিজে complete করুন, তারপর Scrape।")
            elif d.get("hasCaptcha"):
                hint = ("This looks like a bot-check/CAPTCHA page — the site is blocking automation here. "
                        "Solve it by hand in the live screen (headed mode helps), then Scrape again. "
                        "Smart Scrape never bypasses CAPTCHAs.")
            elif d.get("hasPassword"):
                hint = ("This looks like a login page. Log in by hand in the live screen "
                        "(workflow human_pause + saved session), reach the data page, then Scrape.")
            elif d.get("looksBlank"):
                hint = ("Page appears blank/not loaded yet. Wait or scroll in the live screen, then Scrape again.")
        except Exception:
            pass
        blocked = run.config.get("settings", {}).get("block_resources") or []
        if "script" in blocked:
            hint += (" ⚠ আপনার settings.block_resources-এ 'script' আছে — এতে page/verification JS চলতে পারে না, "
                     "'script' সরিয়ে দিন।")
        return await fail(hint)

    idx = candidate if isinstance(candidate, int) and 0 <= candidate < len(cands) else 0
    chosen = cands[idx]
    new_rows, cols = chosen["rows"], list(chosen["columns"])
    source_tag = f"{chosen['source']}: {chosen['parent']}"

    # Accumulation: same block scraped again (after scroll / Next page) merges
    # and de-duplicates instead of overwriting — virtualised lists recycle DOM
    # nodes, so one viewport is rarely the whole dataset.
    rows, merged = new_rows, False
    existing = run.results.get("scraped")
    if (isinstance(existing, list) and existing
            and run.results.get("scraped_source") == source_tag):
        seen = {json.dumps(r, sort_keys=True, ensure_ascii=False) for r in existing}
        rows = list(existing)
        for r in new_rows:
            key = json.dumps(r, sort_keys=True, ensure_ascii=False)
            if key not in seen:
                seen.add(key)
                rows.append(r)
        merged = True
        for c in run.results.get("scraped_columns", []):
            if c not in cols:
                cols.insert(0, c)
    new_count = (len(rows) - len(existing)) if merged else len(new_rows)
    run.results["scraped"] = rows
    run.results["scraped_columns"] = cols
    run.results["scraped_source"] = source_tag
    (run.dir / "results.json").write_text(
        json.dumps(run.results, ensure_ascii=False, indent=2), encoding="utf-8")
    export_rows(rows, run.dir / "scraped.csv", "csv")
    try:
        export_rows(rows, run.dir / "scraped.xlsx", "xlsx")
    except Exception:
        pass

    payload = {
        "error": None, "source": chosen["source"], "candidate": idx,
        "count": len(rows), "new_rows": new_count, "merged": merged,
        "columns": cols, "preview": rows[:50],
        "candidates": [{"source": c["source"], "count": len(c["rows"]),
                        "columns": c["columns"], "parent": c["parent"], "score": c["score"]}
                       for c in cands],
        "files": run.files(),
    }
    await run.emit("scrape_result", **payload)
    run.save()
    return payload
