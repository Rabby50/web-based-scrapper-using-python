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
    const label = document.createElement("span");
    label.textContent = `${r.status} · ${r.workflow || "unsaved"} · ${r.id.slice(9, 15)}`;
    const del = document.createElement("button");
    del.className = "delBtn"; del.textContent = "✕"; del.title = "Delete this run history";
    del.onclick = async (e) => {
      e.stopPropagation();
      if (!confirm(`Delete run ${r.id} and all its files?`)) return;
      try {
        await api(`/api/runs/${r.id}`, { method: "DELETE" });
        if (S.runId === r.id) {
          if (S.ws) S.ws.close();
          S.runId = null;
          $("steps").replaceChildren(); $("files").replaceChildren();
          $("preview").replaceChildren(); $("candRow").replaceChildren();
          setStatus("idle");
        }
        loadRuns();
      } catch (err) { showErr(err.message); }
    };
    li.append(label, del);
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
  $("scrapeBtn").disabled = !["paused", "waiting_human"].includes(st);
  $("runBtn").disabled = live || st === "queued";
  $("hint").textContent =
    st === "waiting_human" ? `${reason || "Manual action needed"} → screen-e click/type kore final page-e jao, tarpor 🔎 Scrape this page.` :
    st === "paused" ? "Paused. Screen-e click/scroll kore final page-e jao, tarpor 🔎 Scrape this page — ba Resume." : "";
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
  $("candRow").replaceChildren();
  (m.logs || []).forEach(handle);
  setStatus(m.status); renderFiles(m.files || []);
  if (FINAL.includes(m.status)) loadPreview();
}
function handle(m) {
  if (m.type === "frame") drawFrame(m.data);
  else if (m.type === "step") renderStep(m);
  else if (m.type === "status") setStatus(m.status, m.reason);
  else if (m.type === "finished") { setStatus(m.status); renderFiles(m.files || []); loadPreview(); loadRuns(); if (m.error) showErr("Run error: " + m.error); }
  else if (m.type === "scrape_result") onScrape(m);
}
function onScrape(m) {
  if (m.error) { $("hint").textContent = m.error; return; }
  $("hint").textContent = `🔎 Scraped ${m.count} rows total (${m.source}${m.merged ? `, +${m.new_rows ?? 0} new` : ""}) → scraped.csv / scraped.xlsx saved. Scroll/Next page & Scrape again to accumulate, Resume to continue, or pick another candidate below.`;
  renderPreviewRows(m.preview || []);
  renderFiles(m.files || []);
  renderCandChips(m);
}
function renderCandChips(m) {
  const row = $("candRow");
  row.replaceChildren();
  (m.candidates || []).forEach((c, i) => {
    const b = document.createElement("button");
    b.className = "chip" + (i === m.candidate ? " active" : "");
    b.textContent = `#${i + 1} ${c.source} · ${c.count} rows · ${c.columns.slice(0, 3).join(", ")}`;
    b.title = c.parent;
    b.onclick = () => send({ type: "scrape", candidate: i });
    row.appendChild(b);
  });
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
    renderPreviewRows(data[key].slice(0, 50));
  } catch { /* results.json nai */ }
}
function renderPreviewRows(rows) {
  $("preview").replaceChildren();
  if (!rows.length) return;
  const cols = Object.keys(rows[0]);
  const t = document.createElement("table");
  t.innerHTML = "<thead><tr></tr></thead><tbody></tbody>";
  cols.forEach((c) => { const th = document.createElement("th"); th.textContent = c; t.tHead.rows[0].appendChild(th); });
  rows.forEach((r) => { const tr = t.tBodies[0].insertRow(); cols.forEach((c) => { tr.insertCell().textContent = r[c] ?? ""; }); });
  $("preview").appendChild(t);
}

// ---------- remote control (canvas) ----------
const send = (o) => S.ws && S.ws.readyState === 1 && S.ws.send(JSON.stringify(o));
$("scrapeBtn").onclick = () => send({ type: "scrape" });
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
