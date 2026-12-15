"""Smart Scrape: auto-detect structured data on the current page.

Flow it enables: the human clicks through buttons/menus in the live preview
(paused / waiting_human), reaches the final page, presses one "Scrape this
page" button, and the best structured list/table on that page is extracted to
scraped.csv / scraped.xlsx. Read-only: page.evaluate only, never mutates DOM.

Detection (injected JS, no dependencies):
  1. Tables: thead headers (or first-row headers) + tbody rows.
  2. Repeated sibling groups: children of a parent sharing tag+class signature,
     >= 3 items. Fields = leaf elements inside each item (text, a[href], img[src]),
     kept if present in >= 40% of items. Scored by count, column coverage,
     uniqueness, text volume; nav/header/menu/footer parents penalised.
Candidates are deduped and the top 5 returned; UI/REST caller picks by index
(default 0 = best score).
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

  // 1) Tables
  document.querySelectorAll('table').forEach(tbl => {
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

  // 2) Repeated sibling groups
  document.querySelectorAll('body *').forEach(parent => {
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
        return await fail("No structured list/table detected on this page. "
                          "Scroll so the items are loaded, or build an extract_list workflow manually.")

    idx = candidate if isinstance(candidate, int) and 0 <= candidate < len(cands) else 0
    chosen = cands[idx]
    rows, cols = chosen["rows"], chosen["columns"]
    run.results["scraped"] = rows
    run.results["scraped_columns"] = cols
    run.results["scraped_source"] = f"{chosen['source']}: {chosen['parent']}"
    (run.dir / "results.json").write_text(
        json.dumps(run.results, ensure_ascii=False, indent=2), encoding="utf-8")
    export_rows(rows, run.dir / "scraped.csv", "csv")
    try:
        export_rows(rows, run.dir / "scraped.xlsx", "xlsx")
    except Exception:
        pass

    payload = {
        "error": None, "source": chosen["source"], "candidate": idx,
        "count": len(rows), "columns": cols, "preview": rows[:50],
        "candidates": [{"source": c["source"], "count": len(c["rows"]),
                        "columns": c["columns"], "parent": c["parent"], "score": c["score"]}
                       for c in cands],
        "files": run.files(),
    }
    await run.emit("scrape_result", **payload)
    run.save()
    return payload
